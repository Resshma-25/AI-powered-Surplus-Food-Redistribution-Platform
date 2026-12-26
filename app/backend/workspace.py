from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys
from fastapi import APIRouter, Depends, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select, or_
from auth import current, require_header
from db import Session, settings
from models import (Donation, DonationImage, DonationRequest as Claim, User, Organization,
                    OrganizationDocument, PickupTask, Notification, AuditLog, NgoPreference)
from operations import expire, now, need, permit, available, active, capacity, PROVIDER, IST
import documents

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ai_modules.matching import distance, recommend
from ai_modules.analysis import trends
from ai_modules.vision import recognize

router=APIRouter(prefix="/api",dependencies=[Depends(require_header)])


def fields(item,names):
    result={}
    for name in names.split():
        value=getattr(item,name)
        result[name]=value.replace(tzinfo=timezone.utc) if isinstance(value,datetime) else value
    return result


def matches(db,item):
    candidates=[]
    for pref in db.scalars(select(NgoPreference).where(NgoPreference.unit==item.unit,NgoPreference.available==True)):
        org=pref.organization
        if active(org):
            _,free=capacity(db,org.id,item.pickup_deadline)
            candidates.append(dict(name=org.name,available=free>0,km=distance(item,org),
                area=any(s.lower() in item.address.lower() for s in pref.service_areas),
                category=item.category.lower() in [s.lower() for s in pref.categories],
                detail=f"{free.normalize():f} {item.unit} capacity left"))
    return recommend(candidates)


def volunteers(db,item):
    return recommend([dict(name=u.full_name,km=distance(item,u),
                 area=bool(u.service_area and u.service_area.lower() in item.address.lower()),
                 detail=str(u.availability),available=bool(u.availability and str(u.availability).lower() not in ("no","unavailable","none")))
                 for u in db.scalars(select(User).where(User.role=="VOLUNTEER",User.status=="ACTIVE"))])


def report(items,requests):
    delivered=Counter()
    donated=Counter()
    contributors=Counter()
    ngos=Counter()
    for item in items:
        if item.status!="CANCELLED":
            donated[item.unit]+=float(item.quantity)
    for r in requests:
        if r["status"]=="RECEIVED":
            delivered[r["unit"]]+=float(r["quantity"])
            ngos[r["ngo"]]+=1
        if r["task"]=="DELIVERED":
            contributors[r["volunteer"]]+=1
    return dict(offered=donated,received=delivered,volunteers=contributors,participation=ngos,
                pickups=sum(contributors.values()),statuses=Counter(i.status for i in items),
                uncollected=sum(i.status=="EXPIRED" and i.remaining==i.quantity for i in items),
                **trends([i for i in items if i.status!="CANCELLED"],(now()+IST).date()))


@router.get("/workspace")
def workspace(user=Depends(current)):
    with Session.begin() as db:
        expire(db)
    with Session() as db:
        role=user.role
        admin=role=="ADMIN"
        org=db.scalar(select(Organization).where(Organization.owner_id==user.id))
        result={"role":role,"notes":[fields(n,"id message read_at created_at") for n in db.scalars(
            select(Notification).where(Notification.user_id==user.id).order_by(Notification.id.desc()).limit(60))],
            "location":fields(org or user,"address latitude longitude")}
        if org:
            result["number"]=org.registration_number or org.fssai_number
        if role=="NGO":
            result["available"]=db.scalar(select(NgoPreference.available).where(NgoPreference.organization_id==org.id))
        if admin:
            result["organizations"]=[dict(**fields(o,"id name kind registration_number fssai_number address status review_reason latitude longitude"),
                contact=o.owner.full_name,email=o.owner.email,phone=o.owner.phone,
                documents=list(db.scalars(select(OrganizationDocument.id).where(OrganizationDocument.organization_id==o.id))))
                for o in db.scalars(select(Organization).order_by(Organization.id.desc()))]
            result["users"]=[fields(u,"id full_name role email status") for u in db.scalars(select(User))]
            result["logs"]=[fields(a,"id actor_id organization_id action details created_at") for a in db.scalars(
                select(AuditLog).order_by(AuditLog.id.desc()).limit(150))]
        query=select(Claim).join(Donation).outerjoin(PickupTask,PickupTask.request_id==Claim.id)
        if role==PROVIDER:
            query=query.where(Donation.provider_id==org.id)
        elif role=="NGO":
            query=query.where(Claim.ngo_id==org.id)
        elif role=="VOLUNTEER":
            query=query.where(or_(PickupTask.status=="OPEN",PickupTask.volunteer_id==user.id))
        requests=[]
        for req in db.scalars(query.order_by(Claim.id.desc())):
            task=db.scalar(select(PickupTask).where(PickupTask.request_id==req.id))
            item=req.donation
            if role=="VOLUNTEER" and task.status=="OPEN" and not (active(req.ngo) and active(item.provider)):
                continue
            row=dict(**fields(req,"id donation_id quantity status self_pickup created_at"),
                     task=task.status if task else None,volunteer=task.volunteer.full_name if task and task.volunteer else None,
                     ngo=req.ngo.name,provider=item.provider.name,name=item.name,unit=item.unit,
                     pickup=fields(item,"address latitude longitude pickup_deadline use_by"),
                     destination=fields(req.ngo,"address latitude longitude"))
            if task and task.status=="OPEN" and role in (PROVIDER,"ADMIN"):
                row["suggestions"]=volunteers(db,item)
            if role=="VOLUNTEER":
                row["km"]=distance(user,item)
                row["near"]=bool(user.service_area and user.service_area.lower() in item.address.lower())
            if req.status=="APPROVED" and (role!="VOLUNTEER" or task.volunteer_id==user.id):
                row["contacts"]=[item.provider.owner.phone,req.ngo.owner.phone]
            requests.append(row)
        result["requests"]=requests
        ids={r["donation_id"] for r in requests}
        listings=select(Donation).order_by(Donation.id.desc())
        if role==PROVIDER:
            listings=listings.where(Donation.provider_id==org.id)
        elif role=="NGO":
            listings=listings.where(or_(Donation.id.in_(ids),Donation.status=="AVAILABLE"))
        elif role=="VOLUNTEER":
            listings=listings.where(Donation.id.in_(ids))
        items=[]
        for item in db.scalars(listings):
            if role=="NGO" and item.id not in ids and not (active(org) and available(item)):
                continue
            row=dict(**fields(item,"id name description category quantity remaining unit prepared_at pickup_deadline use_by diet storage allergens address latitude longitude status"),
                provider=item.provider.name,image=db.scalar(select(DonationImage.id).where(DonationImage.donation_id==item.id)))
            if role=="NGO":
                row["km"]=distance(org,item)
                pref,free=capacity(db,org.id,item.pickup_deadline)
                row["capacity"]=max(0,free) if pref.available and pref.unit==item.unit else 0
            if role==PROVIDER and available(item):
                row["matches"]=matches(db,item)
            items.append(row)
        result["items"]=items
        if admin:
            result["report"]=report(list(db.scalars(select(Donation))),requests)
        return result


@router.get("/images/{ident}")
def photo(ident:int,user=Depends(current)):
    with Session() as db:
        img=db.get(DonationImage,ident)
        need(img,"Image unavailable.",404)
        path=(documents.ROOT/img.storage_key).resolve()
        need(path.parent==documents.ROOT.resolve() and path.is_file(),"Image unavailable.",404)
        return FileResponse(path,media_type="image/png" if path.read_bytes()[:4]==b"\x89PNG" else "image/jpeg",
                            headers={"X-Content-Type-Options":"nosniff"})


@router.post("/recognize")
def vision(image:UploadFile,description:str=Form(max_length=500),user=Depends(current)):
    permit(user,PROVIDER)
    key=settings.gemini_api_key.get_secret_value()
    need(key,"Gemini is not configured. Enter the category manually.",503)
    need(image.content_type in ("image/jpeg","image/png"),"Choose a food image.")
    raw=documents.validate(image)
    try:
        return recognize(raw,image.content_type,description,key,settings.gemini_model)
    except Exception:
        raise HTTPException(503,"Recognition unavailable. Enter the category manually.")
