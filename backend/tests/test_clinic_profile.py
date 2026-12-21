"""US-03: clinic profile (specialties, doctors, working hours, slot length, emergency slots)."""
import pytest

from tests.conftest import auth_header

WEEKDAYS = [{"day": d, "start": "09:00", "end": "17:00"} for d in ["mon", "tue", "wed", "thu", "fri"]]
PROFILE = {
    "specialties": ["DENTAL", "GENERAL_PHYSICIAN"],
    "slot_length_minutes": 15,
    "emergency_slots_per_day": 2,
    "opening_hours": WEEKDAYS + [{"day": "sat", "start": "10:00", "end": "14:00"}],
}
DOCTOR = {
    "full_name": "Dr. Ayesha Khan",
    "specialty": "DENTAL",
    "working_hours": [{"day": "mon", "start": "09:00", "end": "13:00"}, {"day": "wed", "start": "14:00", "end": "18:00"}],
}


@pytest.fixture
async def admin_a(client, seed_users):
    return await auth_header(client, "admin@clinica.pk")


async def save(client, headers, body=PROFILE):
    return await client.put("/clinics/me/profile", json=body, headers=headers)


async def test_new_clinic_starts_unconfigured(client, admin_a):
    r = await client.get("/clinics/me/profile", headers=admin_a)
    assert r.status_code == 200
    assert r.json()["configured"] is False
    assert r.json()["clinic_id"] == "clinic-a"


async def test_admin_saves_and_reads_profile(client, admin_a):
    r = await save(client, admin_a)
    assert r.status_code == 200
    body = r.json()
    assert body["specialties"] == ["DENTAL", "GENERAL_PHYSICIAN"]
    assert body["slot_length_minutes"] == 15
    assert body["emergency_slots_per_day"] == 2
    assert len(body["opening_hours"]) == 6

    r = await client.get("/clinics/me/profile", headers=admin_a)
    assert r.json()["configured"] is True


async def test_admin_adds_updates_and_removes_doctor(client, admin_a):
    await save(client, admin_a)
    r = await client.post("/clinics/me/doctors", json=DOCTOR, headers=admin_a)
    assert r.status_code == 201
    doctor_id = r.json()["id"]

    updated = {**DOCTOR, "full_name": "Dr. Ayesha Khan (BDS)"}
    r = await client.put(f"/clinics/me/doctors/{doctor_id}", json=updated, headers=admin_a)
    assert r.status_code == 200
    profile = (await client.get("/clinics/me/profile", headers=admin_a)).json()
    assert profile["doctors"][0]["full_name"] == "Dr. Ayesha Khan (BDS)"

    assert (await client.delete(f"/clinics/me/doctors/{doctor_id}", headers=admin_a)).status_code == 204
    profile = (await client.get("/clinics/me/profile", headers=admin_a)).json()
    assert profile["doctors"] == []


async def test_doctor_specialty_must_be_offered_by_clinic(client, admin_a):
    await save(client, admin_a, {**PROFILE, "specialties": ["GENERAL_PHYSICIAN"]})
    r = await client.post("/clinics/me/doctors", json=DOCTOR, headers=admin_a)  # DENTAL
    assert r.status_code == 422
    assert "does not offer DENTAL" in r.json()["detail"]


async def test_cannot_remove_specialty_still_in_use(client, admin_a):
    await save(client, admin_a)
    await client.post("/clinics/me/doctors", json=DOCTOR, headers=admin_a)
    r = await save(client, admin_a, {**PROFILE, "specialties": ["GENERAL_PHYSICIAN"]})
    assert r.status_code == 409


async def test_doctor_needs_saved_profile_first(client, admin_a):
    r = await client.post("/clinics/me/doctors", json=DOCTOR, headers=admin_a)
    assert r.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"specialties": []},
        {"specialties": ["CARDIOLOGY"]},
        {"specialties": ["DENTAL", "DENTAL"]},
        {"slot_length_minutes": 7},
        {"emergency_slots_per_day": -1},
        {"emergency_slots_per_day": 11},
        {"opening_hours": [{"day": "mon", "start": "17:00", "end": "09:00"}]},
        {"opening_hours": [{"day": "mon", "start": "9am", "end": "17:00"}]},
        {"opening_hours": [{"day": "mon", "start": "09:00", "end": "12:00"}, {"day": "mon", "start": "13:00", "end": "17:00"}]},
        {"opening_hours": []},
    ],
)
async def test_invalid_profile_is_rejected(client, admin_a, change):
    r = await save(client, admin_a, {**PROFILE, **change})
    assert r.status_code == 422


async def test_receptionist_and_doctor_can_read_but_not_edit(client, seed_users, admin_a):
    await save(client, admin_a)
    for email in ["reception@clinica.pk", "doctor@clinica.pk"]:
        headers = await auth_header(client, email)
        assert (await client.get("/clinics/me/profile", headers=headers)).status_code == 200
        assert (await save(client, headers)).status_code == 403
        assert (await client.post("/clinics/me/doctors", json=DOCTOR, headers=headers)).status_code == 403


async def test_clinics_cannot_see_each_other(client, seed_users, admin_a):
    await save(client, admin_a)
    admin_b = await auth_header(client, "admin@clinicb.pk")
    r = await client.get("/clinics/me/profile", headers=admin_b)
    assert r.json()["clinic_id"] == "clinic-b"
    assert r.json()["configured"] is False


async def test_clinic_b_cannot_edit_clinic_a_doctor(client, seed_users, admin_a):
    await save(client, admin_a)
    doctor_id = (await client.post("/clinics/me/doctors", json=DOCTOR, headers=admin_a)).json()["id"]
    admin_b = await auth_header(client, "admin@clinicb.pk")
    await save(client, admin_b)
    assert (await client.delete(f"/clinics/me/doctors/{doctor_id}", headers=admin_b)).status_code == 404
    assert len((await client.get("/clinics/me/profile", headers=admin_a)).json()["doctors"]) == 1


async def test_super_admin_has_no_clinic_profile(client, seed_users):
    headers = await auth_header(client, "super@careline.ai")
    assert (await client.get("/clinics/me/profile", headers=headers)).status_code == 403


async def test_requires_login(client):
    assert (await client.get("/clinics/me/profile")).status_code == 401
