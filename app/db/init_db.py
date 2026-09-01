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
    await db["post_shares"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["saved_posts"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["user_hidden_posts"].create_index([("user_id", 1), ("post_id", 1)], unique=True)
    await db["post_comments"].create_index("post_id")
    await db["post_comments"].create_index("user_id")
    await db["user_follows"].create_index([("follower_id", 1), ("following_id", 1)], unique=True)
    await db["user_blocks"].create_index([("blocker_id", 1), ("blocked_id", 1)], unique=True)

    # Create Fish ID Vision and Regulations Caching indexes
    await db["fish_vision_cache"].create_index("image_hash", unique=True)
    await db["fish_regulations_cache"].create_index("cache_key", unique=True)
    await db["fish_scans_history"].create_index([("user_id", 1), ("scanned_at", -1)])

    # Marine navigation indexes: vessel profiles, saved routes, live sessions,
    # and the coastline tile cache that powers ocean land-avoidance routing.
    await db["vessel_profiles"].create_index([("user_id", 1), ("created_at", -1)])
    await db["vessel_profiles"].create_index([("user_id", 1), ("is_default", 1)])
    await db["saved_routes"].create_index([("user_id", 1), ("created_at", -1)])
    await db["saved_routes"].create_index([("user_id", 1), ("name", 1)])
    await db["saved_routes"].create_index([("location", "2dsphere")])
    await db["navigation_sessions"].create_index([("user_id", 1), ("status", 1)])
    await db["navigation_sessions"].create_index([("user_id", 1), ("started_at", -1)])
    # A tile is unique per (grid cell, source) so an operator import and the
    # OpenStreetMap copy of the same cell can coexist and be merged at read time.
    await db["marine_coastline_tiles"].create_index([("tile_key", 1), ("source", 1)], unique=True)
    await db["marine_coastline_tiles"].create_index([("fetched_at", 1)])

    # Pre-seed top fish regulations cache from built-in high accuracy library
    from app.services.fish_id_service import US_FISH_REGULATIONS_LIBRARY
    from datetime import datetime, timezone
    cache_col = db["fish_regulations_cache"]
    for reg in US_FISH_REGULATIONS_LIBRARY:
        c_key = f"{reg['species_name'].lower()}_florida"
        await cache_col.update_one(
            {"cache_key": c_key},
            {
                "$setOnInsert": {
                    "cache_key": c_key,
                    "data": reg,
                    "created_at": datetime.now(timezone.utc),
                }
            },
            upsert=True,
        )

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
