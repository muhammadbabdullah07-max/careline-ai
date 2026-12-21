"""US-02: secure login and logout with role-based access.

Acceptance criteria (SRS Table 18):
  5) Wrong email or password -> "Invalid credentials. Please enter valid credentials."
  6) 5 consecutive failed attempts -> account locked for 15 minutes.
  7) Successful login -> dashboard for the user's role, scoped to their clinic.
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import settings
from app.db import get_db
from app.deps import get_current_user, get_token_payload, user_to_public
from app.models import ROLE_DASHBOARD, LoginRequest, LoginResponse, Role, UserPublic
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

INVALID_CREDENTIALS = "Invalid credentials. Please enter valid credentials."


def utcnow() -> datetime:
    # MongoDB stores naive UTC datetimes, so we compare naive UTC values.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def locked_message(locked_until: datetime) -> str:
    minutes = max(1, int((locked_until - utcnow()).total_seconds() // 60) + 1)
    return f"Account locked after {settings.max_failed_logins} failed attempts. Try again in {minutes} minutes."


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, db=Depends(get_db)):
    email = body.email.lower()
    user = await db.users.find_one({"email": email})

    # Unknown email: same message as a wrong password, so attackers cannot tell which one failed.
    if user is None or user.get("is_active") is False:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS)

    locked_until = user.get("locked_until")
    if locked_until and locked_until > utcnow():
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail=locked_message(locked_until))

    if not body.password or not verify_password(body.password, user["password_hash"]):
        failed = user.get("failed_logins", 0) + 1
        if failed >= settings.max_failed_logins:
            until = utcnow() + timedelta(minutes=settings.lockout_minutes)
            await db.users.update_one(
                {"_id": user["_id"]}, {"$set": {"failed_logins": 0, "locked_until": until}}
            )
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail=locked_message(until))
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"failed_logins": failed}})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=INVALID_CREDENTIALS)

    # Success: reset the counter and issue a token carrying role and clinic.
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"failed_logins": 0, "locked_until": None, "last_login_at": utcnow()}},
    )
    public = user_to_public(user)
    token, _ = create_access_token(public.id, public.role.value, public.clinic_id)
    return LoginResponse(
        access_token=token,
        expires_in=settings.jwt_expire_minutes * 60,
        dashboard=ROLE_DASHBOARD[Role(public.role)],
        user=public,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: dict = Depends(get_token_payload), db=Depends(get_db)):
    """Revoke the current token so it can no longer be used."""
    expires = datetime.fromtimestamp(payload["exp"], tz=timezone.utc).replace(tzinfo=None)
    await db.revoked_tokens.insert_one({"jti": payload["jti"], "expires_at": expires})


@router.get("/me", response_model=UserPublic)
async def me(user: UserPublic = Depends(get_current_user)):
    return user
