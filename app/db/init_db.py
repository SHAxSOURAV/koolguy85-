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
    posts_col = db["posts"]
    admin_notifs_col = db["admin_notifications"]

    # Create unique indexes
    await users_col.create_index("email", unique=True)
    await tokens_col.create_index("token", unique=True)
    await user_details_col.create_index("user_id", unique=True)
    await user_details_col.create_index("username", unique=True)

    # Create post indexes
    await posts_col.create_index("user_id")
    await posts_col.create_index("created_at")
    await posts_col.create_index("hashtags")
    await posts_col.create_index("city")

    # Create admin notification indexes
    await admin_notifs_col.create_index("created_at")
    await admin_notifs_col.create_index("is_read")

    # Create community interaction indexes
    await db["post_likes"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["post_comments"].create_index("post_id")
    await db["post_comments"].create_index("user_id")
    await db["user_follows"].create_index([("follower_id", 1), ("following_id", 1)], unique=True)
    await db["user_blocks"].create_index([("blocker_id", 1), ("blocked_id", 1)], unique=True)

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
