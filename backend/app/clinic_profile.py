"""US-03: configure the clinic profile (specialties, doctors, working hours, slot length, emergency slots).

"As a clinic admin, I want to set up our specialties, doctors and working hours,
so that the AI books patients according to our real schedule."

Every query is scoped to the clinic in the logged-in user's token (NFR-S2), so one
clinic can never read or change another clinic's profile.
Only the clinic admin can change the profile; receptionists and doctors can read it.
"""
import uuid
from enum import Enum
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator, model_validator

from app.db import get_db
from app.deps import require_roles
from app.models import Role, UserPublic

router = APIRouter(prefix="/clinics/me", tags=["clinic profile"])

Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
ALLOWED_SLOT_LENGTHS = (10, 15, 20, 30, 45, 60)


class Specialty(str, Enum):
    DENTAL = "DENTAL"
    GENERAL_PHYSICIAN = "GENERAL_PHYSICIAN"


class WorkingDay(BaseModel):
    day: Weekday
    start: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["09:00"])
    end: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["17:00"])

    @model_validator(mode="after")
    def start_before_end(self):
        if self.start >= self.end:
            raise ValueError(f"{self.day}: start time must be before end time")
        return self


def _no_duplicate_days(days: list[WorkingDay]) -> list[WorkingDay]:
    seen = [d.day for d in days]
    if len(seen) != len(set(seen)):
        raise ValueError("each day can appear only once in working hours")
    return days


class DoctorIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    specialty: Specialty
    working_hours: list[WorkingDay] = Field(min_length=1)

    _check_days = field_validator("working_hours")(_no_duplicate_days)


class Doctor(DoctorIn):
    id: str


class ProfileIn(BaseModel):
    specialties: list[Specialty] = Field(min_length=1)
    slot_length_minutes: int
    emergency_slots_per_day: int = Field(ge=0, le=10)
    opening_hours: list[WorkingDay] = Field(min_length=1)

    _check_days = field_validator("opening_hours")(_no_duplicate_days)

    @field_validator("specialties")
    @classmethod
    def unique_specialties(cls, v):
        if len(v) != len(set(v)):
            raise ValueError("specialties must not repeat")
        return v

    @field_validator("slot_length_minutes")
    @classmethod
    def allowed_slot_length(cls, v):
        if v not in ALLOWED_SLOT_LENGTHS:
            raise ValueError(f"slot length must be one of {ALLOWED_SLOT_LENGTHS} minutes")
        return v


class Profile(ProfileIn):
    clinic_id: str
    doctors: list[Doctor] = []
    configured: bool = True


EMPTY_PROFILE = {"specialties": [], "slot_length_minutes": 15, "emergency_slots_per_day": 0,
                 "opening_hours": [], "doctors": []}

can_read = require_roles(Role.CLINIC_ADMIN, Role.RECEPTIONIST, Role.DOCTOR)
can_edit = require_roles(Role.CLINIC_ADMIN)


def _clinic_id(user: UserPublic) -> str:
    if not user.clinic_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is not linked to a clinic")
    return user.clinic_id


async def _load(db, clinic_id: str) -> dict | None:
    doc = await db.clinic_profiles.find_one({"clinic_id": clinic_id}, {"_id": 0})
    return doc


def _check_doctor_specialty(profile: dict, specialty: Specialty) -> None:
    if specialty.value not in profile.get("specialties", []):
        raise HTTPException(
            status_code=422,
            detail=f"The clinic does not offer {specialty.value}. Add it to the clinic's specialties first.",
        )


@router.get("/profile")
async def get_profile(user: UserPublic = Depends(can_read), db=Depends(get_db)):
    clinic_id = _clinic_id(user)
    doc = await _load(db, clinic_id)
    if doc is None:
        return {"clinic_id": clinic_id, **EMPTY_PROFILE, "configured": False}
    return Profile(**doc)


@router.put("/profile", response_model=Profile)
async def save_profile(body: ProfileIn, user: UserPublic = Depends(can_edit), db=Depends(get_db)):
    clinic_id = _clinic_id(user)
    existing = await _load(db, clinic_id) or {"doctors": []}

    # Do not allow removing a specialty that doctors still practise.
    new_specialties = {s.value for s in body.specialties}
    in_use = {d["specialty"] for d in existing["doctors"]} - new_specialties
    if in_use:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot remove {', '.join(sorted(in_use))}: doctors are still assigned to it.",
        )

    data = body.model_dump(mode="json")
    await db.clinic_profiles.update_one(
        {"clinic_id": clinic_id}, {"$set": data, "$setOnInsert": {"doctors": []}}, upsert=True
    )
    return Profile(**await _load(db, clinic_id))


@router.post("/doctors", response_model=Doctor, status_code=status.HTTP_201_CREATED)
async def add_doctor(body: DoctorIn, user: UserPublic = Depends(can_edit), db=Depends(get_db)):
    clinic_id = _clinic_id(user)
    profile = await _load(db, clinic_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Save the clinic profile before adding doctors.")
    _check_doctor_specialty(profile, body.specialty)

    doctor = {"id": uuid.uuid4().hex, **body.model_dump(mode="json")}
    await db.clinic_profiles.update_one({"clinic_id": clinic_id}, {"$push": {"doctors": doctor}})
    return doctor


@router.put("/doctors/{doctor_id}", response_model=Doctor)
async def update_doctor(doctor_id: str, body: DoctorIn, user: UserPublic = Depends(can_edit), db=Depends(get_db)):
    clinic_id = _clinic_id(user)
    profile = await _load(db, clinic_id)
    if profile is None or not any(d["id"] == doctor_id for d in profile["doctors"]):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    _check_doctor_specialty(profile, body.specialty)

    doctor = {"id": doctor_id, **body.model_dump(mode="json")}
    doctors = [doctor if d["id"] == doctor_id else d for d in profile["doctors"]]
    await db.clinic_profiles.update_one({"clinic_id": clinic_id}, {"$set": {"doctors": doctors}})
    return doctor


@router.delete("/doctors/{doctor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_doctor(doctor_id: str, user: UserPublic = Depends(can_edit), db=Depends(get_db)):
    clinic_id = _clinic_id(user)
    profile = await _load(db, clinic_id)
    if profile is None or not any(d["id"] == doctor_id for d in profile["doctors"]):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    doctors = [d for d in profile["doctors"] if d["id"] != doctor_id]
    await db.clinic_profiles.update_one({"clinic_id": clinic_id}, {"$set": {"doctors": doctors}})
