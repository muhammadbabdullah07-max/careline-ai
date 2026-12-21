"""Test fixtures: an in-memory MongoDB (mongomock) and an HTTP client for the app."""
import pytest
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.db import get_db
from app.main import app
from app.security import hash_password

PASSWORD = "Clinic@2026"


@pytest.fixture
def db():
    return AsyncMongoMockClient()["careline_test"]


@pytest.fixture
async def client(db):
    app.dependency_overrides[get_db] = lambda: db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def seed_users(db):
    """One user per role. Clinic A has an admin, a receptionist and a doctor; clinic B has an admin."""
    users = [
        ("super@careline.ai", "Super Admin", "super_admin", None),
        ("admin@clinica.pk", "Clinic A Admin", "clinic_admin", "clinic-a"),
        ("reception@clinica.pk", "Clinic A Reception", "receptionist", "clinic-a"),
        ("doctor@clinica.pk", "Dr. A", "doctor", "clinic-a"),
        ("admin@clinicb.pk", "Clinic B Admin", "clinic_admin", "clinic-b"),
    ]
    hashed = hash_password(PASSWORD)
    for email, name, role, clinic in users:
        await db.users.insert_one(
            {"email": email, "full_name": name, "role": role, "clinic_id": clinic,
             "password_hash": hashed, "is_active": True, "failed_logins": 0}
        )
    return users


async def login(client, email, password=PASSWORD):
    return await client.post("/auth/login", json={"email": email, "password": password})


async def auth_header(client, email):
    r = await login(client, email)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
