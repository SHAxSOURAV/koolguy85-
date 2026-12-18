import argparse
import asyncio
import os
import subprocess
import sys

# Auto-detect and switch to .venv python if running from global python
try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:
    venv_python = os.path.join(os.path.dirname(__file__), ".venv", "Scripts", "python.exe")
    if os.path.exists(venv_python) and sys.executable != venv_python:
        result = subprocess.run([venv_python] + sys.argv)
        sys.exit(result.returncode)
    else:
        print("Error: Virtual environment not found or 'motor' package is missing.")
        sys.exit(1)

from datetime import datetime, timezone
from app.core.config import settings
from app.core.security import hash_password
from app.models.user import UserRole


async def create_admin(
    email: str,
    password: str,
    name: str = "Marine Social Navigation Admin",
    username: str = "@admin",
    phone: str = "+1 512 555 0199",
):
    """Create or update an Admin user and their profile directly in MongoDB."""
    client = AsyncIOMotorClient(settings.MONGO_URL)
    db = client[settings.MONGO_DB_NAME]
    users_col = db["users"]
    user_details_col = db["user_details"]

    # Ensure unique indexes
    await users_col.create_index("email", unique=True)
    await user_details_col.create_index("user_id", unique=True)
    await user_details_col.create_index("username", unique=True)

    now = datetime.now(timezone.utc)
    hashed_pwd = hash_password(password)

    # Clean username to ensure no leading @
    clean_username = username.strip().lstrip("@")
    if not clean_username:
        clean_username = email.split("@")[0]

    # Upsert user record
    await users_col.update_one(
        {"email": email},
        {
            "$set": {
                "email": email,
                "hashed_password": hashed_pwd,
                "role": UserRole.ADMIN.value,
                "is_verified": True,
                "is_active": True,
                "is_blocked": False,
                "is_identity_verified": True,
                "is_onboarding_complete": True,
                "updated_at": now,
            },
            "$setOnInsert": {
                "created_at": now,
            },
        },
        upsert=True,
    )

    user_doc = await users_col.find_one({"email": email})
    user_id_str = str(user_doc["_id"])

    # Upsert user_details profile
    await user_details_col.update_one(
        {"user_id": user_id_str},
        {
            "$set": {
                "user_id": user_id_str,
                "full_name": name.strip(),
                "username": clean_username,
                "phone_number": phone.strip() if phone else None,
                "city": "Austin",
                "state": "TX",
                "experience_label": "advanced",
                "profile_picture": "",
                "updated_at": now,
            },
            "$setOnInsert": {
                "created_at": now,
            },
        },
        upsert=True,
    )

    print(f"[OK] Admin user successfully created/updated in database '{settings.MONGO_DB_NAME}':")
    print(f"     Full Name: {name}")
    print(f"     Username:  {clean_username}")
    print(f"     Email:     {email}")
    print(f"     Password:  {password}")
    print(f"     Phone:     {phone}")
    print(f"     Role:      Admin")
    print(f"     User ID:   {user_id_str}")

    client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create or update an Admin user in MongoDB.")
    parser.add_argument("--name", default="Marine Social Navigation Admin", help="Admin full name (default: Marine Social Navigation Admin)")
    parser.add_argument("--username", default="@admin", help="Admin username handle (default: @admin)")
    parser.add_argument("--email", default="admin@example.com", help="Admin email address (default: admin@example.com)")
    parser.add_argument("--password", default="Admin@2026!", help="Admin password (default: Admin@2026!)")
    parser.add_argument("--phone", default="+1 512 555 0199", help="Admin phone number (default: +1 512 555 0199)")
    args = parser.parse_args()

    asyncio.run(create_admin(
        email=args.email,
        password=args.password,
        name=args.name,
        username=args.username,
        phone=args.phone,
    ))
