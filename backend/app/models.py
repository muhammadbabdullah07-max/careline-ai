"""Request/response models shared by the API routers."""
from enum import Enum

from pydantic import BaseModel, EmailStr


class Role(str, Enum):
    SUPER_ADMIN = "super_admin"
    CLINIC_ADMIN = "clinic_admin"
    RECEPTIONIST = "receptionist"
    DOCTOR = "doctor"


# Where the frontend sends each role after login (US-02 AC 7).
ROLE_DASHBOARD = {
    Role.SUPER_ADMIN: "/admin",
    Role.CLINIC_ADMIN: "/clinic",
    Role.RECEPTIONIST: "/reception",
    Role.DOCTOR: "/doctor",
}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: Role
    clinic_id: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    dashboard: str
    user: UserPublic
