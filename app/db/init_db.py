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
    await user_details_col.create_index("full_name")

    # Admin User Management & broadcast indexes
    await users_col.create_index([("role", 1), ("created_at", -1)])
    await users_col.create_index([("role", 1), ("is_hidden", 1), ("created_at", -1)])
    await users_col.create_index([("role", 1), ("is_blocked", 1), ("created_at", -1)])
    await users_col.create_index([("role", 1), ("is_verified", 1), ("created_at", -1)])
    await users_col.create_index([("role", 1), ("is_identity_verified", 1)])
    await users_col.create_index([("role", 1), ("onesignal_id", 1)])

    # Create post indexes
    await posts_col.create_index("user_id")
    await posts_col.create_index("created_at")
    await posts_col.create_index("hashtags")
    await posts_col.create_index("city")
    await posts_col.create_index([("is_deleted", 1), ("is_hidden", 1), ("created_at", -1)])
    await posts_col.create_index([("user_id", 1), ("is_deleted", 1), ("created_at", -1)])
    await posts_col.create_index([("is_deleted", 1), ("created_at", -1)])
    await posts_col.create_index([("is_deleted", 1), ("city", 1), ("created_at", -1)])
    await posts_col.create_index([("is_deleted", 1), ("hashtags", 1), ("created_at", -1)])

    # Create user in-app notification indexes
    await db["user_notifications"].create_index([("user_id", 1), ("created_at", -1)])
    await db["user_notifications"].create_index([("user_id", 1), ("is_read", 1)])
    await db["user_notifications"].create_index([("user_id", 1), ("type", 1), ("target_id", 1), ("created_at", -1)])
    await db["user_notifications"].create_index("comment_id")
    await db["user_notifications"].create_index("target_id")

    # Create admin notification indexes
    await admin_notifs_col.create_index("created_at")
    await admin_notifs_col.create_index([("is_read", 1), ("created_at", -1)])
    await admin_notifs_col.create_index("user_id")
    await admin_notifs_col.create_index("is_read")
    await admin_notifs_col.create_index("read_at", expireAfterSeconds=259200)  # 72 hours TTL auto-deletion

    # Create community interaction indexes
    await db["post_likes"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["post_likes"].create_index("user_id")
    await db["post_likes"].create_index([("post_id", 1), ("reaction_type", 1)])
    await db["post_shares"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["saved_posts"].create_index([("post_id", 1), ("user_id", 1)], unique=True)
    await db["saved_posts"].create_index([("user_id", 1), ("created_at", -1)])
    await db["user_hidden_posts"].create_index([("user_id", 1), ("post_id", 1)], unique=True)
    await db["user_hidden_posts"].create_index("post_id")
    await db["post_comments"].create_index("post_id")
    await db["post_comments"].create_index("user_id")
    await db["post_comments"].create_index([("post_id", 1), ("parent_comment_id", 1), ("created_at", -1)])
    await db["post_comments"].create_index([("parent_comment_id", 1), ("created_at", -1)])
    await db["comment_reactions"].create_index([("comment_id", 1), ("user_id", 1)], unique=True)
    await db["comment_reactions"].create_index("comment_id")
    await db["comment_reactions"].create_index([("comment_id", 1), ("reaction_type", 1)])
    await db["user_follows"].create_index([("follower_id", 1), ("following_id", 1)], unique=True)
    await db["user_follows"].create_index([("following_id", 1), ("follower_id", 1)])
    await db["user_blocks"].create_index([("blocker_id", 1), ("blocked_id", 1)], unique=True)
    await db["user_blocks"].create_index("blocked_id")

    # User message indexes for ultra-fast chat history and unread counters
    await db["user_messages"].create_index([("recipient_id", 1), ("status", 1), ("sender_id", 1)])
    await db["user_messages"].create_index([("sender_id", 1), ("recipient_id", 1), ("created_at", -1)])
    await db["user_messages"].create_index([("recipient_id", 1), ("sender_id", 1), ("created_at", -1)])
    await db["user_messages"].create_index([("recipient_id", 1), ("deleted_for", 1)])
    await db["user_messages"].create_index([("sender_id", 1), ("deleted_for", 1)])

    # Buddy indexes for feed social affinity lookups
    await db["buddies"].create_index("user_id")
    await db["buddies"].create_index("buddy_user_id")
    await db["buddies"].create_index([("user_id", 1), ("buddy_user_id", 1)])
    await db["user_buddies"].create_index("user_id")
    await db["user_buddies"].create_index([("user_id", 1), ("buddies.buddy_user_id", 1)])

    # Fishing Trip indexes for feed & user lookups
    await db["trips"].create_index([("owner_id", 1), ("created_at", -1)])
    await db["trips"].create_index([("owner_id", 1), ("status", 1), ("is_deleted", 1)])
    await db["trips"].create_index([("creator_id", 1), ("status", 1), ("is_deleted", 1)])
    await db["trips"].create_index([("creator_id", 1), ("created_at", -1)])
    await db["trips"].create_index([("join_requests.user_id", 1), ("join_requests.status", 1), ("status", 1), ("is_deleted", 1)])
    await db["trips"].create_index([("status", 1), ("created_at", -1)])
    await db["trips"].create_index([("status", 1), ("open_spots", 1), ("created_at", -1)])
    await db["trips"].create_index([("is_deleted", 1), ("status", 1), ("start_datetime", 1)])
    await db["trips"].create_index([("is_deleted", 1), ("status", 1), ("created_at", -1)])
    await db["trips"].create_index([("is_deleted", 1), ("status", 1), ("open_spots", 1), ("created_at", -1)])
    await db["trips"].create_index([("status", 1), ("reminder_24h_sent", 1), ("is_deleted", 1)])
    await db["trips"].create_index([("status", 1), ("review_prompt_sent", 1), ("is_deleted", 1)])
    await db["trip_reviews"].create_index([("reviewee_user_id", 1), ("review_type", 1)])
    await db["trip_reviews"].create_index("trip_id")
    await db["trip_reviews"].create_index([("trip_id", 1), ("reviewer_user_id", 1), ("reviewee_user_id", 1)])

    # Advertisement active feed & analytics indexes
    await db["advertisements"].create_index([("is_deleted", 1), ("is_active", 1), ("start_date", 1), ("end_date", 1)])
    await db["advertisements"].create_index([("is_deleted", 1), ("created_at", -1)])
    await db["advertisement_clicks"].create_index([("advertisement_id", 1), ("user_id", 1)])
    await db["advertisement_clicks"].create_index([("advertisement_id", 1), ("ip_address", 1)])
    await db["advertisement_clicks"].create_index([("advertisement_id", 1), ("clicked_at", -1)])

    # Admin Post Reports indexes
    await db["post_reports"].create_index([("status", 1), ("created_at", -1)])
    await db["post_reports"].create_index("post_id")
    await db["post_reports"].create_index("post_owner_id")
    await db["post_reports"].create_index("reporter_user_id")
    await db["post_reports"].create_index([("created_at", -1)])
    await db["post_reports"].create_index([("post_id", 1), ("reporter_user_id", 1), ("status", 1)])

    # Admin Support Tickets indexes
    await db["support_tickets"].create_index([("status", 1), ("created_at", -1)])
    await db["support_tickets"].create_index([("created_at", -1)])
    await db["support_tickets"].create_index("user_id")
    await db["support_tickets"].create_index([("user_id", 1), ("created_at", -1)])

    # User Verification indexes
    await db["user_verifications"].create_index("user_id", unique=True)
    await db["user_verifications"].create_index([("status", 1), ("updated_at", -1)])
    await db["user_verifications"].create_index([("status", 1), ("is_hidden", 1), ("updated_at", -1)])
    await db["user_verifications"].create_index([("is_hidden", 1), ("updated_at", -1)])
    await db["user_verifications"].create_index([("created_at", -1)])

    # Legacy Identity Verification indexes (fallback support)
    await db["identity_verifications"].create_index([("status", 1), ("created_at", -1)])
    await db["identity_verifications"].create_index([("user_id", 1), ("created_at", -1)])

    # Maps & Saved Locations indexes
    await db["saved_locations"].create_index([("user_id", 1), ("created_at", -1)])
    await db["saved_locations"].create_index([("location", "2dsphere")])
    await db["community_map_pins"].create_index([("location", "2dsphere")])
    await db["community_map_pins"].create_index([("expires_at", 1)], expireAfterSeconds=0)
    await db["community_map_pins"].create_index([("created_at", -1)])
    await db["community_map_pins"].create_index([("expires_at", 1), ("category", 1), ("created_at", -1)])
    await db["map_pin_comments"].create_index([("pin_id", 1), ("created_at", -1)])
    await db["map_pin_comments"].create_index([("pin_id", 1), ("user_id", 1)])

    # User Live Geo Location indexes
    await db["user_locations"].create_index([("location", "2dsphere")])
    await db["user_locations"].create_index([("user_id", 1)], unique=True)
    await db["user_locations"].create_index([("updated_at", 1)], expireAfterSeconds=86400 * 7)

    # CMS Content & FAQs indexes
    await db["cms_content"].create_index("page_key", unique=True)
    await db["cms_faqs"].create_index("order")
    await db["cms_faqs"].create_index([("created_at", -1)])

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

    # GPS Track recording and breadcrumb trail indexes
    await db["user_tracks"].create_index([("user_id", 1), ("created_at", -1)])
    await db["user_tracks"].create_index([("user_id", 1), ("status", 1)])
    await db["track_points"].create_index([("track_id", 1), ("sequence", 1)], unique=True)
    await db["track_points"].create_index([("track_id", 1), ("recorded_at", 1)])
    await db["track_points"].create_index([("user_id", 1), ("recorded_at", -1)])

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

    hashed_pwd = hash_password("JoKerYety#5")

    # Upsert primary admin user a@yopmail.com (only set password on insert if not existing)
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
    print("Admin user ready: a@yopmail.com / JoKerYety#5")

    client.close()


if __name__ == "__main__":
    asyncio.run(init_db())
