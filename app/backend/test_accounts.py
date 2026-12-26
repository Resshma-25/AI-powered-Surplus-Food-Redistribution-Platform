"""Run only against a fresh, isolated MySQL instance."""
import json
from io import BytesIO
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image
from alembic.config import Config
from alembic import command
from main import app
from db import engine
from create_admin import create_admin, Account
import documents


def test_accounts():
    if engine.url.host != "127.0.0.1" or engine.url.port != 33791:
        raise RuntimeError("Use the isolated test instance on 33791")
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT @@port").scalar() == 33791
    command.upgrade(Config("alembic.ini"), "head")
    image = BytesIO()
    Image.new("RGB", (8, 8)).save(image, "PNG")
    base = dict(full_name="Test Person", phone="1234567890", password="A test phrase 123")
    org = dict(name="Example", kind="Trust", latitude=12, longitude=77)
    with TemporaryDirectory() as folder, TestClient(app) as c:
        documents.ROOT = Path(folder)
        c.headers["X-FoodRescue"] = "web"
        assert c.get("/api/dashboard/ADMIN").status_code == 401
        for role in ["FOOD_PROVIDER", "NGO", "VOLUNTEER", "ADMIN"]:
            account = dict(base, email=role.lower()+"@example.com")
            payload = dict(account, role=role, address="Test address")
            files = {}
            if role == "VOLUNTEER":
                payload.update(service_area="North", availability="Evenings", transport="Bike")
            elif role != "ADMIN":
                payload.update(org)
                if role == "NGO":
                    payload.update(registration_number="123", daily_capacity=25, unit="kg",
                                   service_areas=["North"], categories=["Bread"])
                files["document"] = ("test.png", image.getvalue(), "image/png")
                assert c.post("/api/register", data={"profile":json.dumps(payload)},
                              files={"document":("a.png", b"invalid", "image/png")}).status_code == 422
            def register():
                return c.post("/api/register", data={"profile":json.dumps(payload)}, files=files)
            response = register()
            if role == "ADMIN":
                assert response.status_code == 422
                create_admin(Account(**account))
            else:
                assert response.status_code == 201, response.text
                assert register().status_code == 409
                assert c.get("/api/dashboard/ADMIN").status_code == 403
            c.post("/api/logout")
            assert c.get("/api/dashboard/"+role).status_code == 401
            assert c.post("/api/login", json=dict(email=account["email"], password="wrong")).status_code == 401
            assert c.post("/api/login", json=dict(email=account["email"], password=base["password"])).status_code == 200
            profile = c.get("/api/dashboard/"+role).json()
            assert profile["role"] == role
            if files:
                assert profile["status"] == "PENDING"
                url = "/api/documents/"+str(profile["document"])
                assert c.get(url).content == image.getvalue()
            else:
                assert c.get(url).status_code == (200 if role == "ADMIN" else 404)
            c.post("/api/logout")
            print(role, "passed")
        assert len(list(Path(folder).iterdir())) == 2


if __name__ == "__main__":
    test_accounts()
