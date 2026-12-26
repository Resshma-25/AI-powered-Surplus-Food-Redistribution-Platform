from datetime import datetime, timedelta, timezone
import jwt
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from accounts import Login, Volunteer, Charity, registration, new_user, hasher
from db import Session, settings
from models import User, Organization, OrganizationDocument, NgoPreference, AuditLog
import documents


def require_header(request: Request):
    if request.method == "POST" and request.headers.get("X-FoodRescue") != "web":
        raise HTTPException(403, "Missing application header.")


router = APIRouter(prefix="/api", dependencies=[Depends(require_header)])
COOKIE = "fr_session"


def key():
    value = settings.jwt_secret.get_secret_value()
    if len(value) < 32:
        raise HTTPException(503, "Configure JWT_SECRET in backend/.env.")
    return value


def sign_in(response, user):
    expires = datetime.now(timezone.utc) + timedelta(minutes=60)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, key(), algorithm="HS256")
    response.set_cookie(COOKIE, token, max_age=3600, httponly=True,
                        secure=settings.cookie_secure, samesite="strict", path="/api")
    return {"role": user.role}


def current(request: Request):
    try:
        payload = jwt.decode(request.cookies.get(COOKIE, ""), key(), algorithms=["HS256"],
                             options={"require": ["sub", "exp"]})
        uid = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(401, "Sign in to continue.")
    with Session() as db:
        user = db.get(User, uid)
        if not user or user.status != "ACTIVE":
            raise HTTPException(401, "Account unavailable.")
        return user


@router.post("/register", status_code=201)
def register(response: Response, profile: str = Form(), document: UploadFile | None = File(None)):
    try:
        data = registration.validate_json(profile)
    except ValidationError as exc:
        issue = exc.errors(include_input=False)[0]
        field = str(issue["loc"][-1]) if issue["loc"] else "role"
        raise HTTPException(422, field.replace("_", " ") + " — " + issue["msg"])
    volunteer = isinstance(data, Volunteer)
    if volunteer and document:
        raise HTTPException(422, "Volunteer accounts do not require documents.")
    if not volunteer and not document:
        raise HTTPException(422, "Supporting document required.")
    raw = documents.validate(document) if document else None
    user = new_user(data, data.role)
    user.address = data.address
    path = None
    try:
        with Session.begin() as db:
            db.add(user)
            db.flush()
            org = None
            if volunteer:
                user.service_area = data.service_area
                user.availability = data.availability
                user.transport = data.transport
            else:
                org = Organization(owner=user, **data.model_dump(include={
                    "name", "kind", "registration_number", "fssai_number", "address", "latitude", "longitude"}))
                db.add(org)
                db.flush()
                if isinstance(data, Charity):
                    db.add(NgoPreference(organization=org, **data.model_dump(include={
                        "service_areas", "categories", "daily_capacity", "unit"})))
                path = documents.store(raw)
                db.add(OrganizationDocument(organization=org, storage_key=path.name,
                                            media_type=document.content_type))
            db.add(AuditLog(actor_id=user.id, organization_id=org.id if org else None,
                            action="ACCOUNT_REGISTERED"))
            result = sign_in(response, user)
        return result
    except Exception as exc:
        if path:
            path.unlink(missing_ok=True)
        if isinstance(exc, IntegrityError) and exc.orig.args[0] == 1062:
            raise HTTPException(409, "Email already registered. Sign in instead.")
        raise


@router.post("/login")
def login(data: Login, response: Response):
    with Session() as db:
        user = db.scalar(select(User).where(User.email == data.email.lower()))
        try:
            if user and hasher.verify(user.password_hash, data.password.get_secret_value()):
                if user.status != "ACTIVE":
                    raise HTTPException(403, "This account is suspended.")
                return sign_in(response, user)
        except (VerificationError, InvalidHashError):
            pass
    raise HTTPException(401, "Incorrect email or password.")


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/api")
    return {"signed_out": True}


@router.get("/dashboard/{role}")
def dashboard(role: str, user=Depends(current)):
    if user.role != role:
        raise HTTPException(403, "This dashboard belongs to another role.")
    result = dict(role=role, name=user.full_name, email=user.email, phone=user.phone)
    with Session() as db:
        if role == "ADMIN":
            result["pending"] = db.scalar(select(func.count()).select_from(Organization)
                                          .where(Organization.status == "PENDING"))
            result["accounts"] = db.scalar(select(func.count()).select_from(User))
        elif role == "VOLUNTEER":
            result.update(area=user.service_area, availability=user.availability, transport=user.transport)
        else:
            org = db.scalar(select(Organization).where(Organization.owner_id == user.id))
            if not org:
                raise HTTPException(409, "Organization profile missing.")
            result.update(organization=org.name, status=org.status, reason=org.review_reason,
                          address=org.address, document=db.scalar(select(OrganizationDocument.id)
                          .where(OrganizationDocument.organization_id == org.id).order_by(OrganizationDocument.id.desc())))
            if role == "NGO":
                pref = db.scalar(select(NgoPreference).where(NgoPreference.organization_id == org.id))
                if pref:
                    result.update(capacity=f"{pref.daily_capacity} {pref.unit}", categories=pref.categories)
    return result


@router.get("/documents/{doc_id}")
def download(doc_id: int, user=Depends(current)):
    with Session() as db:
        doc = db.get(OrganizationDocument, doc_id)
        if not doc or (user.role != "ADMIN" and doc.organization.owner_id != user.id):
            raise HTTPException(404, "Document unavailable.")
        path = (documents.ROOT / doc.storage_key).resolve()
        if path.parent != documents.ROOT.resolve() or not path.is_file():
            raise HTTPException(404, "Document unavailable.")
        extension = {"application/pdf":"pdf", "image/jpeg":"jpg", "image/png":"png"}[doc.media_type]
        return FileResponse(path, filename=f"registration.{extension}", media_type="application/octet-stream",
                            headers={"X-Content-Type-Options":"nosniff", "Cache-Control":"private, no-store"})
