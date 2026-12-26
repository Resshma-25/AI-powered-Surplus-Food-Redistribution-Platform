import secrets
from argon2 import PasswordHasher
from sqlalchemy import select
from db import Session
from models import User

if __name__ == "__main__":
    email = "volunteer@example.invalid"
    with Session.begin() as session:
        if not session.scalar(select(User.id).where(User.email == email)):
            session.add(User(email=email, full_name="Development Volunteer",
                             phone="0000000000", role="VOLUNTEER",
                             password_hash=PasswordHasher().hash(secrets.token_urlsafe(32))))
