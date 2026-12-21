"""US-02 acceptance criteria 5, 6 and 7 (SRS Table 18) and logout."""
from datetime import timedelta

import pytest

from app.auth import INVALID_CREDENTIALS, utcnow
from tests.conftest import PASSWORD, auth_header, login


@pytest.mark.parametrize(
    "email,role,dashboard,clinic",
    [
        ("super@careline.ai", "super_admin", "/admin", None),
        ("admin@clinica.pk", "clinic_admin", "/clinic", "clinic-a"),
        ("reception@clinica.pk", "receptionist", "/reception", "clinic-a"),
        ("doctor@clinica.pk", "doctor", "/doctor", "clinic-a"),
    ],
)
async def test_login_opens_dashboard_for_role(client, seed_users, email, role, dashboard, clinic):
    r = await login(client, email)
    assert r.status_code == 200
    body = r.json()
    assert body["dashboard"] == dashboard
    assert body["user"]["role"] == role
    assert body["user"]["clinic_id"] == clinic
    assert body["expires_in"] == 3600  # NFR-S1: 60 minutes
    assert "password_hash" not in body["user"]


async def test_email_is_case_insensitive(client, seed_users):
    r = await login(client, "Admin@ClinicA.pk")
    assert r.status_code == 200


async def test_wrong_password_gives_invalid_credentials(client, seed_users):
    r = await login(client, "admin@clinica.pk", "Wrong@2026")
    assert r.status_code == 401
    assert r.json()["detail"] == INVALID_CREDENTIALS


async def test_unregistered_email_gives_same_message(client, seed_users):
    r = await login(client, "nobody@clinica.pk")
    assert r.status_code == 401
    assert r.json()["detail"] == INVALID_CREDENTIALS


async def test_malformed_email_is_rejected(client, seed_users):
    r = await login(client, "not-an-email")
    assert r.status_code == 422


async def test_account_locks_after_5_failed_attempts(client, seed_users, db):
    for _ in range(4):
        r = await login(client, "doctor@clinica.pk", "Wrong@2026")
        assert r.status_code == 401
    r = await login(client, "doctor@clinica.pk", "Wrong@2026")
    assert r.status_code == 423
    assert "Try again in 15 minutes" in r.json()["detail"]

    # Even the correct password is refused while locked.
    r = await login(client, "doctor@clinica.pk", PASSWORD)
    assert r.status_code == 423


async def test_lock_expires_after_15_minutes(client, seed_users, db):
    past = utcnow() - timedelta(minutes=1)
    await db.users.update_one({"email": "doctor@clinica.pk"}, {"$set": {"locked_until": past}})
    r = await login(client, "doctor@clinica.pk", PASSWORD)
    assert r.status_code == 200


async def test_successful_login_resets_failed_counter(client, seed_users, db):
    for _ in range(4):
        await login(client, "doctor@clinica.pk", "Wrong@2026")
    assert (await login(client, "doctor@clinica.pk")).status_code == 200
    user = await db.users.find_one({"email": "doctor@clinica.pk"})
    assert user["failed_logins"] == 0
    # Four more failures do not lock, because the count started again.
    for _ in range(4):
        assert (await login(client, "doctor@clinica.pk", "Wrong@2026")).status_code == 401


async def test_inactive_user_cannot_log_in(client, seed_users, db):
    await db.users.update_one({"email": "doctor@clinica.pk"}, {"$set": {"is_active": False}})
    r = await login(client, "doctor@clinica.pk")
    assert r.status_code == 401


async def test_me_requires_token(client, seed_users):
    assert (await client.get("/auth/me")).status_code == 401
    assert (await client.get("/auth/me", headers={"Authorization": "Bearer garbage"})).status_code == 401


async def test_me_returns_current_user(client, seed_users):
    headers = await auth_header(client, "reception@clinica.pk")
    r = await client.get("/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "reception@clinica.pk"


async def test_logout_revokes_token(client, seed_users):
    headers = await auth_header(client, "admin@clinica.pk")
    assert (await client.post("/auth/logout", headers=headers)).status_code == 204
    assert (await client.get("/auth/me", headers=headers)).status_code == 401
