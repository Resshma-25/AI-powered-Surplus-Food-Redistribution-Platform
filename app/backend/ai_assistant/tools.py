from datetime import timedelta
from sqlalchemy import select, func
from models import User, Donation, Organization, HandoverRecord, DonationRequest, PickupTask
from operations import now, IST, active, available
from workspace import matches, volunteers
from ai_modules.matching import distance


def aggregates(db, start=None, end=None):
    query = (select(Donation.unit, func.sum(HandoverRecord.quantity))
             .select_from(HandoverRecord).join(DonationRequest).join(Donation)
             .where(DonationRequest.status == "RECEIVED"))
    if start is not None:
        query = query.where(HandoverRecord.created_at >= start, HandoverRecord.created_at < end)
    return dict(db.execute(query.group_by(Donation.unit)).all())


def public_impact(db):
    totals = aggregates(db)
    ngos = db.scalar(select(func.count(Organization.id)).join(User, Organization.owner_id == User.id)
                     .where(Organization.status == "APPROVED", User.role == "NGO", User.status == "ACTIVE"))
    deliveries = db.scalar(select(func.count(PickupTask.id)).join(DonationRequest)
                           .where(PickupTask.status == "DELIVERED", DonationRequest.status == "RECEIVED"))
    return {"food": totals, "meals": totals.get("meals", 0), "ngos": ngos, "deliveries": deliveries}


def get_monthly_impact(db, user, ident):
    # MySQL server-generated timestamps use the configured database clock.
    start = db.scalar(select(func.now())).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end = (start + timedelta(days=32)).replace(day=1)
    totals = aggregates(db, start, end)
    meals = totals.get("meals", 0)
    return f"NGOs confirmed receipt of {meals:g} meals across FoodRescue in {start:%B %Y}. Weight and volume are counted separately.", []


def listings(db, user, ident=None):
    query = (select(Donation).join(Organization, Donation.provider_id == Organization.id)
             .join(User, User.id == Organization.owner_id)
             .where(Donation.status == "AVAILABLE", Donation.remaining > 0,
                    Donation.pickup_deadline > now(), Organization.status == "APPROVED",
                    User.status == "ACTIVE"))
    if user.role == "FOOD_PROVIDER":
        query = query.where(Organization.owner_id == user.id)
    elif user.role == "VOLUNTEER":
        query = (select(Donation).join(DonationRequest).join(PickupTask)
                 .where(PickupTask.volunteer_id == user.id, PickupTask.status == "ACCEPTED",
                        Donation.pickup_deadline > now(), DonationRequest.status == "APPROVED"))
    if ident:
        query = query.where(Donation.id == ident)
    return list(db.scalars(query.order_by(Donation.pickup_deadline, Donation.id)).unique())


def get_expiring_donations(db, user, ident):
    items = [i for i in listings(db, user, ident) if i.pickup_deadline <= now()+timedelta(hours=24)]
    return ("Pickup deadlines in the next 24 hours, earliest first." if items else
            "No visible pickups are due in the next 24 hours."), [
                f"#{i.id} · {i.name} · {(i.pickup_deadline+IST):%d %b, %H:%M} IST" for i in items[:8]]


def get_nearby_donations(db, user, ident):
    org = db.scalar(select(Organization).where(Organization.owner_id == user.id))
    if not org or org.latitude is None or org.longitude is None:
        return "Add your organization location to use nearby search.", []
    rows = [(distance(org,i), i) for i in listings(db,user,ident)]
    nearest = sorted((r for r in rows if r[0] is not None), key=lambda r:r[0])[:8]
    return ("Nearest available donations by straight-line distance from your NGO." if nearest else
            "No available donations with coordinates."), [
                f"#{i.id} · {i.name} · {i.remaining.normalize():f} {i.unit} · {km} km" for km,i in nearest]


def find_suitable_ngos(db, user, ident):
    items = listings(db,user,ident)
    if not items:
        return "No matching active donation is available to your account.", []
    item = items[0]
    rows = [f"{m['name']} · {m['reason']}" for m in matches(db,item)]
    return (f"Suggested NGOs for #{item.id} · {item.name}. Use a donation number to choose another listing."
            if rows else f"No available NGO has matching units and spare capacity for #{item.id}."), rows


def get_available_volunteers(db, user, ident):
    query = (select(Donation).join(DonationRequest).join(PickupTask)
             .where(PickupTask.status=="OPEN", DonationRequest.status=="APPROVED", Donation.pickup_deadline>now()))
    if user.role=="FOOD_PROVIDER":
        query=query.join(Organization,Donation.provider_id==Organization.id).where(Organization.owner_id==user.id)
    if ident:
        query=query.where(Donation.id==ident)
    item=db.scalar(query.order_by(Donation.pickup_deadline))
    if not item:
        return "No open pickup needs a volunteer for this selection.", []
    rows=[f"{v['name']} · {v['reason']}" for v in volunteers(db,item)]
    return f"Self-reported availability for #{item.id} · {item.name}. A volunteer must accept the task." if rows else "No volunteer currently lists availability.", rows
