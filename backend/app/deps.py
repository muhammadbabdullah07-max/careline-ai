"""Shared FastAPI dependencies: current user and role guards."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.db import get_db
from app.models import Role, UserPublic
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)


def user_to_public(user: dict) -> UserPublic:
    return UserPublic(
        id=str(user["_id"]),
        email=user["email"],
        full_name=user.get("full_name", ""),
        role=user["role"],
        clinic_id=user.get("clinic_id"),
    )


async def get_token_payload(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db=Depends(get_db),
) -> dict:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise unauthorized
    # Tokens are revoked on logout.
    if await db.revoked_tokens.find_one({"jti": payload.get("jti")}):
        raise unauthorized
    return payload


async def get_current_user(payload: dict = Depends(get_token_payload), db=Depends(get_db)) -> UserPublic:
    from bson import ObjectId

    try:
        oid = ObjectId(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = await db.users.find_one({"_id": oid, "is_active": {"$ne": False}})
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user_to_public(user)


def require_roles(*roles: Role):
    """Allow the request only for the given roles (US-02 AC 7, NFR-S2)."""

    async def checker(user: UserPublic = Depends(get_current_user)) -> UserPublic:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have access to this feature")
        return user

    return checker
