import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.buddy import BuddyMemberResponse, BuddyListResponse, BuddyCheckResponse


class BuddyService:
    async def get_my_buddies(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves the paginated list of saved buddies for the current user.
        Combines information from user_buddies, users, and user_details collections.
        """
        user_id_str = str(user["_id"])
        user_buddies_col = db["user_buddies"]
        users_col = db["users"]
        user_details_col = db["user_details"]

        doc = await user_buddies_col.find_one({"user_id": user_id_str})
        buddies_raw: List[dict] = doc.get("buddies", []) if doc else []

        total = len(buddies_raw)
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        paged_items = buddies_raw[skip : skip + size]
        buddy_ids = [item.get("buddy_user_id") for item in paged_items if item.get("buddy_user_id")]
        valid_obj_ids = [ObjectId(b) for b in buddy_ids if ObjectId.is_valid(b)]

        users_task = (
            users_col.find(
                {"_id": {"$in": valid_obj_ids}},
                {"email": 1, "is_identity_verified": 1},
            ).to_list(length=len(valid_obj_ids))
            if valid_obj_ids
            else asyncio.sleep(0, result=[])
        )
        details_task = (
            user_details_col.find(
                {"user_id": {"$in": buddy_ids}},
                {
                    "user_id": 1,
                    "full_name": 1,
                    "username": 1,
                    "profile_picture": 1,
                    "city": 1,
                    "state": 1,
                    "experience_label": 1,
                    "favorite_fishing": 1,
                },
            ).to_list(length=len(buddy_ids))
            if buddy_ids
            else asyncio.sleep(0, result=[])
        )

        users_res, details_res = await asyncio.gather(users_task, details_task)
        users_map = {str(u["_id"]): u for u in users_res}
        details_map = {d["user_id"]: d for d in details_res if "user_id" in d}

        items: List[dict] = []
        for item in paged_items:
            buddy_id = item.get("buddy_user_id")
            if not buddy_id:
                continue

            # Fetch account document (from map, with test mock fallback)
            buddy_user = users_map.get(buddy_id)
            if buddy_user is None and not users_res:
                try:
                    buddy_user = await users_col.find_one({"_id": ObjectId(buddy_id)})
                except Exception:
                    pass
            if not buddy_user:
                continue

            # Fetch user onboarding details (from map, with test mock fallback)
            details = details_map.get(buddy_id)
            if details is None and not details_res:
                try:
                    details = await user_details_col.find_one({"user_id": buddy_id})
                except Exception:
                    details = None

            items.append({
                "user_id": buddy_id,
                "email": buddy_user.get("email"),
                "full_name": details.get("full_name") if details else None,
                "username": details.get("username") if details else None,
                "profile_picture": details.get("profile_picture") if details else None,
                "city": details.get("city") if details else None,
                "state": details.get("state") if details else None,
                "experience_label": details.get("experience_label") if details else None,
                "favorite_fishing": details.get("favorite_fishing", []) if details else [],
                "is_identity_verified": buddy_user.get("is_identity_verified", False),
                "added_at": item.get("created_at"),
            })

        has_more = (skip + len(items)) < total

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def remove_buddy(self, db: AsyncIOMotorDatabase, user: dict, buddy_user_id: str) -> Dict[str, str]:
        """
        Removes a user from the current user's saved buddies list and unfollows them.
        """
        user_id_str = str(user["_id"])
        user_buddies_col = db["user_buddies"]
        follows_col = db["user_follows"]

        now = datetime.now(timezone.utc)

        # Pull from buddies document
        await user_buddies_col.update_one(
            {"user_id": user_id_str},
            {"$pull": {"buddies": {"buddy_user_id": buddy_user_id}}, "$set": {"updated_at": now}},
        )

        # Delete follow relationship
        await follows_col.delete_one({"follower_id": user_id_str, "following_id": buddy_user_id})

        return {"message": f"Buddy {buddy_user_id} removed successfully."}

    async def check_is_buddy(self, db: AsyncIOMotorDatabase, user: dict, target_user_id: str) -> Dict[str, Any]:
        """
        Checks whether target_user_id is in current user's saved buddies list.
        """
        user_id_str = str(user["_id"])
        user_buddies_col = db["user_buddies"]

        doc = await user_buddies_col.find_one({
            "user_id": user_id_str,
            "buddies.buddy_user_id": target_user_id,
        })

        return {
            "user_id": user_id_str,
            "target_user_id": target_user_id,
            "is_buddy": doc is not None,
        }


buddy_service = BuddyService()
