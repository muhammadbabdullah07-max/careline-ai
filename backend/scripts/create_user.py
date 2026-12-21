"""Create a staff user for local testing.

Usage (from the backend folder):
    python -m scripts.create_user admin@clinica.pk "Clinic A Admin" clinic_admin clinic-a
    python -m scripts.create_user super@careline.ai "Super Admin" super_admin

The script asks for the password and checks it against the US-02 password policy.
"""
import asyncio
import getpass
import sys

from app.db import get_db
from app.models import Role
from app.security import hash_password, password_meets_policy


async def main() -> None:
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    email, full_name, role = sys.argv[1].lower(), sys.argv[2], Role(sys.argv[3])
    clinic_id = sys.argv[4] if len(sys.argv) > 4 else None
    if role != Role.SUPER_ADMIN and not clinic_id:
        sys.exit("Every role except super_admin needs a clinic_id.")

    password = getpass.getpass("Password: ")
    if not password_meets_policy(password):
        sys.exit("Password must be 8-20 characters with upper, lower, digit and special character.")

    db = get_db()
    if await db.users.find_one({"email": email}):
        sys.exit(f"A user with email {email} already exists.")
    await db.users.insert_one(
        {"email": email, "full_name": full_name, "role": role.value, "clinic_id": clinic_id,
         "password_hash": hash_password(password), "is_active": True, "failed_logins": 0}
    )
    print(f"Created {role.value} {email}")


if __name__ == "__main__":
    asyncio.run(main())
