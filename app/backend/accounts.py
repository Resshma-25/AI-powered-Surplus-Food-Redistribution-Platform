from decimal import Decimal
from typing import Annotated, Literal
from argon2 import PasswordHasher
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints, TypeAdapter
from models import User

hasher = PasswordHasher()
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Choices = Annotated[list[Name], Field(min_length=1, max_length=50)]


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)


class Account(Login):
    full_name: Name
    phone: str = Field(pattern=r"^\+?[0-9]{7,15}$")
    password: SecretStr = Field(min_length=12, max_length=128)


class Volunteer(Account):
    role: Literal["VOLUNTEER"]
    address: Address
    service_area: Address
    availability: Name
    transport: Name


class Partner(Account):
    address: Address
    name: Name
    kind: Name
    latitude: Decimal = Field(ge=-90, le=90, decimal_places=6)
    longitude: Decimal = Field(ge=-180, le=180, decimal_places=6)


class Provider(Partner):
    role: Literal["FOOD_PROVIDER"]
    fssai_number: str | None = Field(default=None, pattern=r"^[0-9]{14}$")


class Charity(Partner):
    role: Literal["NGO"]
    registration_number: Name
    service_areas: Choices
    categories: Choices
    daily_capacity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit: Literal["kg", "meals", "litres"]


registration = TypeAdapter(Annotated[Volunteer | Provider | Charity, Field(discriminator="role")])


def new_user(data: Account, role: str):
    return User(email=data.email.lower(), role=role, full_name=data.full_name, phone=data.phone,
                password_hash=hasher.hash(data.password.get_secret_value()))
