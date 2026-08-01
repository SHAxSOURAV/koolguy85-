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

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import UserRole


async def create_admin(email: str, password: str):
    """Create or update an Admin user directly in MongoDB."""
    client = AsyncIOMotorClient(settings.MONGO_URL)
    db = client[settings.MONGO_DB_NAME]
    users_col = db["users"]

    # Ensure unique index on email
    await users_col.create_index("email", unique=True)

    hashed_pwd = hash_password(password)

    await users_col.update_one(
        {"email": email},
        {
            "$set": {
                "email": email,
                "hashed_password": hashed_pwd,
                "role": UserRole.ADMIN.value,
                "is_verified": True,
                "is_active": True,
            }
        },
        upsert=True,
    )

    print(f"[OK] Admin user ready in database '{settings.MONGO_DB_NAME}':")
    print(f"     Email:    {email}")
    print(f"     Password: {password}")
    print(f"     Role:     Admin")

    client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create or update an Admin user in MongoDB.")
    parser.add_argument("--email", default="a@yopmail.com", help="Admin email address (default: a@yopmail.com)")
    parser.add_argument("--password", default="Secure123@", help="Admin password (default: Secure123@)")
    args = parser.parse_args()

    asyncio.run(create_admin(args.email, args.password))
