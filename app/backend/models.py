from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Column, DateTime,
                        Enum, ForeignKey, JSON, Numeric, String, Text, UniqueConstraint, func)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True
    __table_args__ = {"mysql_engine": "InnoDB"}
    id = Column(BigInteger, primary_key=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())


class Location:
    address = Column(Text)
    latitude = Column(Numeric(9, 6))
    longitude = Column(Numeric(9, 6))


def link(table, *, unique=False, optional=False):
    return Column(BigInteger, ForeignKey(table + ".id"), nullable=optional,
                  unique=unique, index=True)


def required(kind):
    return Column(kind, nullable=False)


def state(first, *others):
    return Column(Enum(first, *others), nullable=False, server_default=first, index=True)


class User(Location, Record):
    __tablename__ = "users"
    email = Column(String(254), nullable=False, unique=True)
    password_hash = required(String(255))
    full_name = required(String(150))
    phone = required(String(24))
    role = Column(Enum("FOOD_PROVIDER", "NGO", "VOLUNTEER", "ADMIN"), nullable=False, index=True)
    status = state("ACTIVE", "SUSPENDED")
    service_area = Column(Text)
    availability = Column(JSON)
    transport = Column(String(100))


class Organization(Location, Record):
    __tablename__ = "organizations"
    owner_id = link("users", unique=True)
    owner = relationship(User)
    name = required(String(200))
    kind = required(String(100))
    registration_number = Column(String(100))
    fssai_number = Column(String(30))
    status = state("PENDING", "APPROVED", "REJECTED", "CORRECTIONS", "SUSPENDED")
    review_reason = Column(Text)


class OrganizationDocument(Record):
    __tablename__ = "organization_documents"
    organization_id = link("organizations")
    organization = relationship(Organization)
    storage_key = Column(String(255), unique=True, nullable=False)
    media_type = required(String(100))


class NgoPreference(Record):
    __tablename__ = "ngo_preferences"
    organization_id = link("organizations", unique=True)
    organization = relationship(Organization)
    service_areas = required(JSON)
    categories = required(JSON)
    daily_capacity = required(Numeric(12, 3))
    unit = required(String(20))
    available = Column(Boolean, nullable=False, server_default="1")
    __table_args__ = (CheckConstraint("daily_capacity > 0"), Record.__table_args__)


class Donation(Location, Record):
    __tablename__ = "donations"
    provider_id = link("organizations")
    provider = relationship(Organization)
    name = required(String(180))
    description = required(Text)
    category = Column(String(100), nullable=False, index=True)
    quantity = required(Numeric(12, 3))
    remaining = required(Numeric(12, 3))
    unit = required(String(20))
    prepared_at = required(DateTime)
    use_by = Column(DateTime)
    diet = Column(String(40))
    pickup_deadline = Column(DateTime, nullable=False, index=True)
    storage = required(Text)
    allergens = required(Text)
    manually_verified = Column(Boolean, nullable=False, server_default="0")
    status = state("DRAFT", "AVAILABLE", "RESERVED", "COMPLETED", "EXPIRED", "CANCELLED")
    __table_args__ = (
        CheckConstraint("quantity > 0 AND remaining BETWEEN 0 AND quantity"),
        CheckConstraint("pickup_deadline > prepared_at"), Record.__table_args__)


class DonationImage(Record):
    __tablename__ = "donation_images"
    donation_id = link("donations")
    donation = relationship(Donation)
    storage_key = Column(String(255), nullable=False, unique=True)


class DonationRequest(Record):
    __tablename__ = "donation_requests"
    self_pickup = Column(Boolean, nullable=False, server_default="0")
    donation_id = link("donations")
    donation = relationship(Donation)
    ngo_id = link("organizations")
    ngo = relationship(Organization)
    quantity = required(Numeric(12, 3))
    status = state("PENDING", "APPROVED", "REJECTED", "CANCELLED", "RECEIVED", "EXPIRED")
    __table_args__ = (UniqueConstraint("donation_id", "ngo_id"),
                      CheckConstraint("quantity > 0"), Record.__table_args__)


class PickupTask(Record):
    __tablename__ = "pickup_tasks"
    request_id = link("donation_requests", unique=True)
    request = relationship(DonationRequest)
    volunteer_id = link("users", optional=True)
    volunteer = relationship(User)
    status = state("OPEN", "ACCEPTED", "COLLECTED", "DELIVERED", "CANCELLED")
    collected_at = Column(DateTime)
    delivered_at = Column(DateTime)


class HandoverRecord(Record):
    __tablename__ = "handover_records"
    request_id = link("donation_requests", unique=True)
    request = relationship(DonationRequest)
    received_by = link("users")
    recipient = relationship(User)
    quantity = required(Numeric(12, 3))
    notes = Column(Text)
    __table_args__ = (CheckConstraint("quantity > 0"), Record.__table_args__)


class Notification(Record):
    __tablename__ = "notifications"
    user_id = link("users")
    user = relationship(User)
    message = required(Text)
    read_at = Column(DateTime)


class AuditLog(Record):
    __tablename__ = "audit_logs"
    actor_id = link("users", optional=True)
    actor = relationship(User)
    organization_id = link("organizations", optional=True)
    organization = relationship(Organization)
    action = Column(String(100), nullable=False, index=True)
    details = Column(JSON)
