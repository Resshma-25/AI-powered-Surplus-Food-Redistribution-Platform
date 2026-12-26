from getpass import getpass
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from accounts import Account, new_user
from db import Session
from models import AuditLog


def create_admin(data):
    with Session.begin() as db:
        user = new_user(data, "ADMIN")
        db.add(user)
        db.flush()
        db.add(AuditLog(actor_id=user.id, action="ADMIN_CREATED"))


if __name__ == "__main__":
    try:
        data = Account(full_name=input("Name: "), email=input("Email: "), phone=input("Phone: "),
                       password=getpass("Password (12–128 characters): "))
        if data.password.get_secret_value() != getpass("Repeat password: "):
            raise SystemExit("Passwords differ.")
        create_admin(data)
        print("Administrator created.")
    except IntegrityError:
        raise SystemExit("Account already exists.")
    except ValidationError as error:
        raise SystemExit(error.errors(include_input=False, include_context=False)[0]["msg"])
