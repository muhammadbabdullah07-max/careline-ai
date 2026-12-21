"""Password hashing (bcrypt) and JWT helpers.

Unit-tested in tests/test_security.py (SRS Table 17: hash_password() / verify_password()).
"""
import re
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings

# US-02 AC 1b: 8-20 characters, at least one uppercase, one lowercase, one digit
# and one special character.
PASSWORD_POLICY = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,20}$"
)


def password_meets_policy(password: str) -> bool:
    return bool(PASSWORD_POLICY.match(password or ""))


def hash_password(password: str) -> str:
    """Return a bcrypt hash of the password. Raises ValueError for empty input."""
    if not password:
        raise ValueError("Password must not be empty")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """True only if the password matches the stored bcrypt hash.

    Raises ValueError for empty input.
    """
    if not password:
        raise ValueError("Password must not be empty")
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        # Malformed hash stored in the database.
        return False


def create_access_token(user_id: str, role: str, clinic_id: str | None) -> tuple[str, str]:
    """Create a signed JWT. Returns (token, jti). The jti lets us revoke it on logout."""
    now = datetime.now(timezone.utc)
    jti = uuid.uuid4().hex
    payload = {
        "sub": user_id,
        "role": role,
        "clinic_id": clinic_id,
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, jti


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT. Raises jwt.PyJWTError if invalid or expired."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
