import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.core.security import hash_password
from app.models.user import UserRole


async def init_db():
    """Create MongoDB indexes and seed/update default admin users."""
    client = AsyncIOMotorClient(settings.MONGO_URL)
    db = client[settings.MONGO_DB_NAME]

    users_col = db["users"]
    tokens_col = db["token_blacklist"]
    user_details_col = db["user_details"]

    # Create unique indexes
    await users_col.create_index("email", unique=True)
    await tokens_col.create_index("token", unique=True)
    await user_details_col.create_index("user_id", unique=True)
    await user_details_col.create_index("username", unique=True)

    hashed_pwd = hash_password("Secure123@")

    # Upsert primary admin user a@yopmail.com
    await users_col.update_one(
        {"email": "a@yopmail.com"},
        {
            "$set": {
                "email": "a@yopmail.com",
                "hashed_password": hashed_pwd,
                "role": UserRole.ADMIN.value,
                "is_verified": True,
                "is_active": True,
                "is_blocked": False,
            }
        },
        upsert=True,
    )
    print("Admin user ready: a@yopmail.com / Secure123@")

    client.close()


if __name__ == "__main__":
    asyncio.run(init_db())
