from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, UploadFile, Form
from pydantic import BaseModel, AwareDatetime, Field, ValidationError
from sqlalchemy import select, func, or_
from accounts import Name, Address
from auth import current, require_header
from db import Session
from models import (User, Organization, OrganizationDocument, NgoPreference, AuditLog,
                    Notification, Donation, DonationImage, DonationRequest as Claim,
                    PickupTask, HandoverRecord)
import documents

router = APIRouter(prefix="/api", dependencies=[Depends(require_header)])
PROVIDER = "FOOD_PROVIDER"
IST = timedelta(hours=5, minutes=30)


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def need(ok, message="Action unavailable.", code=409):
    if not ok:
        raise HTTPException(code, message)


def permit(user, role):
    need(user.role == role, "Permission denied.", 403)


def locked(db, model, ident):
    item = db.get(model, ident, with_for_update=True, populate_existing=True)
    need(item, "Record unavailable.", 404)
    return item


def partner(db, user, role):
    permit(user, role)
    org = db.scalar(select(Organization).where(Organization.owner_id == user.id).with_for_update())
    need(org and org.status == "APPROVED", "Organization approval required.", 403)
    return org


def active(org):
    return org.status == "APPROVED" and org.owner.status == "ACTIVE"


def notify(db, uid, message):
    db.add(Notification(user_id=uid, message=message))


def audit(db, user, action, org=None, **details):
    db.add(AuditLog(actor_id=user.id, action=action, organization_id=org, details=details))


def capacity(db, org_id, day, omit=None):
    pref = db.scalar(select(NgoPreference).where(NgoPreference.organization_id == org_id))
    need(pref, "Set NGO preferences first.")
    start = (day + IST).replace(hour=0, minute=0, second=0, microsecond=0) - IST
    used = db.scalar(select(func.sum(Claim.quantity)).join(Donation).where(
        Claim.ngo_id == org_id, Claim.id != omit, Donation.unit == pref.unit,
        Donation.pickup_deadline >= start, Donation.pickup_deadline < start + timedelta(days=1),
        Claim.status.in_(["APPROVED","RECEIVED","PENDING"]),
        (Donation.pickup_deadline > now()) | (Claim.status != "PENDING")))
    return pref, pref.daily_capacity - (used or 0)


class Review(BaseModel):
    status: Literal["APPROVED","REJECTED","CORRECTIONS","SUSPENDED"]
    reason: str = Field(default="", max_length=500)


@router.post("/organizations/{ident}/review")
def review(ident: int, body: Review, user=Depends(current)):
    permit(user, "ADMIN")
    with Session.begin() as db:
        org = locked(db, Organization, ident)
        choices = {"PENDING":["APPROVED","REJECTED","CORRECTIONS"], "APPROVED":["SUSPENDED"],
                   "SUSPENDED":["APPROVED"], "CORRECTIONS":["APPROVED","REJECTED"],
                   "REJECTED":["CORRECTIONS"]}
        need(body.status in choices[org.status], "Invalid review transition.")
        need(body.status == "APPROVED" or body.reason.strip(), "Give a reason.")
        org.status, org.review_reason = body.status, body.reason.strip()
        audit(db,user,body.status,ident,reason=org.review_reason)
        notify(db,org.owner_id,f"{org.name}: {org.status} {org.review_reason}")


@router.post("/users/{ident}/toggle")
def toggle(ident: int, user=Depends(current)):
    permit(user,"ADMIN")
    with Session.begin() as db:
        target = locked(db,User,ident)
        need(target.role != "ADMIN","Administrators cannot be changed here.",403)
        target.status = "ACTIVE" if target.status == "SUSPENDED" else "SUSPENDED"
        audit(db,user,"ACCOUNT_"+target.status,target=ident)


class Settings(BaseModel):
    phone: str = Field(pattern=r"^\+?[0-9]{7,15}$")
    full_name: Name
    service_area: Address | None = None
    availability: Name | None = None
    transport: Name | None = None
    latitude: Decimal | None = Field(None,ge=-90,le=90,decimal_places=6)
    longitude: Decimal | None = Field(None,ge=-180,le=180,decimal_places=6)
    available: bool = True


@router.post("/settings")
def settings(body: Settings,user=Depends(current)):
    with Session.begin() as db:
        u = locked(db,User,user.id)
        u.phone,u.full_name = body.phone,body.full_name
        if u.role == "VOLUNTEER":
            need(body.service_area and body.availability and body.transport,"Complete volunteer details.")
            for key in ("service_area","availability","transport","latitude","longitude"):
                setattr(u,key,getattr(body,key))
        if u.role == "NGO":
            org = db.scalar(select(Organization).where(Organization.owner_id == u.id))
            db.scalar(select(NgoPreference).where(NgoPreference.organization_id == org.id)).available = body.available


@router.post("/resubmit")
def resubmit(document: UploadFile, name: Name = Form(), address: Address = Form(),
             number: Name = Form(), user=Depends(current)):
    raw = documents.validate(document)
    path = None
    try:
        with Session.begin() as db:
            org = db.scalar(select(Organization).where(Organization.owner_id == user.id).with_for_update())
            need(org and org.status == "CORRECTIONS")
            org.name, org.address = name,address
            if user.role == PROVIDER:
                need(number.isascii() and number.isdigit() and len(number)==14,"Enter a 14-digit FSSAI number.")
                org.fssai_number = number
            else:
                org.registration_number = number
            org.status,org.review_reason = "PENDING",None
            path = documents.store(raw)
            db.add(OrganizationDocument(organization=org, storage_key=path.name,media_type=document.content_type))
            audit(db,user,"RESUBMITTED",org.id)
    except Exception:
        if path:
            path.unlink(missing_ok=True)
        raise


class Listing(BaseModel):
    name: Name
    category: Name
    description: Address
    quantity: Decimal = Field(gt=0,max_digits=12,decimal_places=3)
    unit: Literal["kg","meals","litres"]
    prepared_at: AwareDatetime
    pickup_deadline: AwareDatetime
    use_by: AwareDatetime
    diet: Literal["Vegetarian","Non-vegetarian","Vegan","Contains egg"]
    storage: Address
    allergens: Address
    address: Address
    latitude: Decimal = Field(ge=-90,le=90,decimal_places=6)
    longitude: Decimal = Field(ge=-180,le=180,decimal_places=6)
    manually_verified: Literal[True]


@router.post("/donations")
def publish(profile: str = Form(), image: UploadFile | None = None, user=Depends(current)):
    permit(user,PROVIDER)
    try:
        data = Listing.model_validate_json(profile).model_dump()
    except ValidationError as exc:
        raise HTTPException(422,"Check " + str(exc.errors()[0]["loc"][0]).replace("_"," "))
    for key in ("prepared_at","pickup_deadline","use_by"):
        data[key] = data[key].astimezone(timezone.utc).replace(tzinfo=None,microsecond=0)
    need(data["prepared_at"] <= now() < data["pickup_deadline"] < data["use_by"],
         "Prepare before listing and allow time for delivery before use-by.")
    if image:
        need(image.content_type in ("image/jpeg","image/png"),"Choose a JPEG or PNG.")
        raw = documents.validate(image)
    path = None
    try:
        with Session.begin() as db:
            org = partner(db,user,PROVIDER)
            item = Donation(**data,provider=org,remaining=data["quantity"],status="AVAILABLE")
            db.add(item)
            db.flush()
            if image:
                path = documents.store(raw)
                db.add(DonationImage(donation=item,storage_key=path.name))
            audit(db,user,"PUBLISHED",org.id,donation=item.id)
            for pref in db.scalars(select(NgoPreference).where(NgoPreference.unit==item.unit,
                                                                 NgoPreference.available==True)):
                if active(pref.organization) and item.category.lower() in [c.lower() for c in pref.categories]:
                    notify(db,pref.organization.owner_id,f"New {item.category} listing: {item.name} · {item.address}")
            return {"id":item.id}
    except Exception:
        if path:
            path.unlink(missing_ok=True)
        raise


class RequestFood(BaseModel):
    quantity: Decimal = Field(gt=0,max_digits=12,decimal_places=3)
    self_pickup: bool = False


def available(item):
    return item.status == "AVAILABLE" and item.pickup_deadline > now() and active(item.provider)


@router.post("/donations/{ident}/request")
def request_food(ident:int,body:RequestFood,user=Depends(current)):
    with Session.begin() as db:
        item = locked(db,Donation,ident)
        org = partner(db,user,"NGO")
        need(available(item) and body.quantity <= item.remaining,"Insufficient food or listing closed.")
        need(not db.scalar(select(Claim.id).where(Claim.donation_id==ident,Claim.ngo_id==org.id)),
             "Already requested.")
        pref,free = capacity(db,org.id,item.pickup_deadline)
        need(pref.available and pref.unit == item.unit and free >= body.quantity,"Check availability, capacity and unit.")
        db.add(Claim(donation=item,ngo=org,**body.model_dump()))
        notify(db,item.provider.owner_id,f"{org.name} requested {body.quantity} {item.unit} of {item.name}.")


def expire(db):
    for item in db.scalars(select(Donation).where(or_(Donation.status.in_(["AVAILABLE","RESERVED"]),
                        (Donation.status=="EXPIRED") & (Donation.use_by<=now()) &
                        Donation.id.in_(select(Claim.donation_id).where(Claim.status=="APPROVED"))),
                        Donation.pickup_deadline <= now()).order_by(Donation.id).with_for_update()):
        for req in db.scalars(select(Claim).where(Claim.donation_id==item.id,Claim.status.in_(["PENDING","APPROVED"]))):
            task = db.scalar(select(PickupTask).where(PickupTask.request_id==req.id))
            if task and task.status in ("COLLECTED","DELIVERED") and item.use_by and item.use_by > now():
                continue
            if task:
                task.status="CANCELLED"
            if req.status=="APPROVED":
                item.remaining += req.quantity
            req.status="EXPIRED"
            notify(db,req.ngo.owner_id,f"Pickup expired: {item.name}")
        if item.remaining:
            item.status="EXPIRED"


@router.post("/donations/{ident}/cancel")
def cancel(ident:int,user=Depends(current)):
    with Session.begin() as db:
        item=locked(db,Donation,ident)
        need(user.role=="ADMIN" or item.provider.owner_id==user.id,"Permission denied.",403)
        need(item.status=="AVAILABLE" and item.quantity==item.remaining,"Only unallocated listings can be cancelled.")
        item.status="CANCELLED"
        for req in db.scalars(select(Claim).where(Claim.donation_id==ident,Claim.status=="PENDING")):
            req.status="CANCELLED"
            notify(db,req.ngo.owner_id,f"Cancelled: {item.name}")
        audit(db,user,"CANCELLED",item.provider_id,donation=ident)


@router.post("/requests/{ident}/{action}")
def transition(ident:int,action:Literal["approve","reject","accept","collect","deliver","receive","release"],
               user=Depends(current)):
    with Session.begin() as db:
        did=db.scalar(select(Claim.donation_id).where(Claim.id==ident))
        need(did,"Unknown request.",404)
        item=locked(db,Donation,did)
        req=locked(db,Claim,ident)
        org=locked(db,Organization,req.ngo_id)
        task=db.scalar(select(PickupTask).where(PickupTask.request_id==ident).with_for_update())
        need(active(org) and active(item.provider),"Organization unavailable.")
        need(item.use_by and now()<item.use_by,"Use-by time has passed.")
        if action not in ("deliver","receive") or req.self_pickup:
            need(now()<item.pickup_deadline,"Pickup deadline passed.")
        if action in ("approve","reject"):
            need(user.id==item.provider.owner_id,"Only the listing owner can decide.",403)
            need(req.status=="PENDING")
            req.status="REJECTED"
            if action=="approve":
                pref,free=capacity(db,org.id,item.pickup_deadline,ident)
                need(pref.available and free>=req.quantity and pref.unit==item.unit,"NGO capacity unavailable.")
                need(available(item) and item.remaining>=req.quantity,"Insufficient quantity.")
                item.remaining-=req.quantity
                req.status="APPROVED"
                if not req.self_pickup:
                    db.add(PickupTask(request=req))
                if not item.remaining:
                    item.status="RESERVED"
                for other in db.scalars(select(Claim).where(Claim.donation_id==did,Claim.status=="PENDING",
                                                             Claim.quantity>item.remaining)):
                    other.status="REJECTED"
                    notify(db,other.ngo.owner_id,f"Insufficient quantity: {item.name}")
        elif action=="receive":
            need(user.id==org.owner_id,"Only the receiving NGO can confirm.",403)
            need(req.status=="APPROVED" and (req.self_pickup or task and task.status=="DELIVERED"))
            req.status="RECEIVED"
            db.add(HandoverRecord(request=req,received_by=user.id,quantity=req.quantity))
            if not item.remaining and not db.scalar(select(Claim.id).where(Claim.donation_id==did,Claim.status=="APPROVED")):
                item.status="COMPLETED"
        else:
            permit(user,"VOLUNTEER")
            need(task and req.status=="APPROVED")
            if action=="accept":
                need(task.status=="OPEN","Task already taken.")
                need(str(user.availability).lower() not in ("unavailable","no","none"),"Update availability in your profile first.")
                task.volunteer_id,task.status=user.id,"ACCEPTED"
            else:
                need(task.volunteer_id==user.id,"Task assigned to another volunteer.",403)
                if action=="release":
                    need(task.status=="ACCEPTED")
                    task.status,task.volunteer_id="OPEN",None
                elif action=="collect":
                    need(task.status=="ACCEPTED")
                    task.status,task.collected_at="COLLECTED",now()
                else:
                    need(task.status=="COLLECTED")
                    task.status,task.delivered_at="DELIVERED",now()
        state=task.status if task and req.status=="APPROVED" else req.status
        for uid in {item.provider.owner_id,org.owner_id,task.volunteer_id if task else None}-{None,user.id}:
            notify(db,uid,f"{item.name} · request #{ident}: {state}")
        audit(db,user,action.upper(),org.id,request=ident,donation=did)


@router.post("/read")
def read(user=Depends(current)):
    with Session.begin() as db:
        for note in db.scalars(select(Notification).where(Notification.user_id==user.id,Notification.read_at==None)):
            note.read_at=now()
