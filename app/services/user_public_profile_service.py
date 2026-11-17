import asyncio
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.trip import JoinRequestStatus
from app.services.user_details_service import parse_favorite_fishing


class UserPublicProfileService:
    """
    Dedicated modular service for public user profile retrieval.
    Optimized for ultra-low latency response times by executing all
    database aggregations, counts, and lookups concurrently via asyncio.gather.
    """

    async def get_user_public_profile(
        self,
        db: AsyncIOMotorDatabase,
        current_user: Optional[dict],
        target_user_id: str,
    ) -> Dict[str, Any]:
        users_col = db["users"]
        user_details_col = db["user_details"]
        posts_col = db["posts"]
        follows_col = db["user_follows"]
        blocks_col = db["user_blocks"]
        reviews_col = db["trip_reviews"]
        trips_col = db["trips"]
        messages_col = db["user_messages"]

        # 1. Validate ID format
        try:
            obj_id = ObjectId(target_user_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format.",
            )

        # 2. Verify target user existence
        target_user = await users_col.find_one({"_id": obj_id}, {"email": 1})
        if not target_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        current_user_id = str(current_user["_id"]) if current_user else None

        # 3. Check mutual block status
        is_blocked = False
        follow_task = None
        unread_task = None

        if current_user_id and current_user_id != target_user_id:
            block_exists = await blocks_col.find_one({
                "$or": [
                    {"blocker_id": current_user_id, "blocked_id": target_user_id},
                    {"blocker_id": target_user_id, "blocked_id": current_user_id},
                ]
            }, {"_id": 1})
            if block_exists:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You cannot view this profile because a user block is active.",
                )
            follow_task = follows_col.find_one({
                "follower_id": current_user_id,
                "following_id": target_user_id,
            }, {"_id": 1})
            unread_task = messages_col.count_documents({
                "sender_id": target_user_id,
                "recipient_id": current_user_id,
                "status": {"$ne": "seen"},
                "deleted_for": {"$ne": current_user_id},
            })

        # 4. Prepare parallel queries for statistics and details
        pipeline_likes = [
            {"$match": {"user_id": target_user_id, "is_deleted": {"$ne": True}}},
            {"$group": {"_id": None, "total_likes": {"$sum": "$likes_count"}}},
        ]

        reviews_pipeline = [
            {"$match": {"reviewee_user_id": target_user_id, "review_type": {"$in": ["host", "buddy"]}}},
            {"$group": {"_id": "$review_type", "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]

        hosted_query = {
            "$or": [
                {"owner_id": target_user_id},
                {"owner_id": obj_id},
                {"creator_id": target_user_id},
            ],
            "status": {"$ne": "cancelled"},
            "is_deleted": {"$ne": True},
        }

        joined_query = {
            "join_requests": {
                "$elemMatch": {
                    "user_id": {"$in": [target_user_id, obj_id]},
                    "status": {"$in": ["accepted", "ACCEPTED", JoinRequestStatus.ACCEPTED.value]},
                }
            },
            "status": {"$ne": "cancelled"},
            "is_deleted": {"$ne": True},
        }

        # 5. Dispatch all lookups concurrently in a single asyncio.gather round
        details_task = user_details_col.find_one({"user_id": target_user_id})
        followers_task = follows_col.count_documents({"following_id": target_user_id})
        following_task = follows_col.count_documents({"follower_id": target_user_id})
        posts_task = posts_col.count_documents({"user_id": target_user_id, "is_deleted": {"$ne": True}})
        likes_task = posts_col.aggregate(pipeline_likes).to_list(length=1)
        reviews_agg_task = reviews_col.aggregate(reviews_pipeline).to_list(length=2)
        hosted_trips_task = trips_col.count_documents(hosted_query)
        joined_trips_task = trips_col.count_documents(joined_query)

        gather_tasks = [
            details_task,
            followers_task,
            following_task,
            posts_task,
            likes_task,
            reviews_agg_task,
            hosted_trips_task,
            joined_trips_task,
        ]
        if follow_task is not None:
            gather_tasks.append(follow_task)
        if unread_task is not None:
            gather_tasks.append(unread_task)

        results = await asyncio.gather(*gather_tasks)

        details = results[0]
        followers_count = results[1]
        following_count = results[2]
        total_posts_count = results[3]
        agg_res = results[4]
        rev_agg = results[5]
        hosted_trips_count = results[6]
        joined_trips_count = results[7]

        idx = 8
        is_following = False
        if follow_task is not None:
            is_following = bool(results[idx])
            idx += 1

        unread_message_count = 0
        if unread_task is not None:
            unread_message_count = max(0, int(results[idx] or 0))
            idx += 1
        have_unread_messages = unread_message_count > 0

        total_reactions_count = (
            max(0, int(agg_res[0]["total_likes"]))
            if agg_res and "total_likes" in agg_res[0]
            else 0
        )
        rev_map = {r["_id"]: r for r in (rev_agg or []) if isinstance(r, dict) and "_id" in r}
        host_doc = rev_map.get("host")
        buddy_doc = rev_map.get("buddy")
        host_reviews_count = host_doc["total"] if host_doc else 0
        host_rating = round(float(host_doc["avg_rating"]), 1) if host_doc and host_doc.get("avg_rating") is not None else 0.0
        buddy_reviews_count = buddy_doc["total"] if buddy_doc else 0
        buddy_rating = round(float(buddy_doc["avg_rating"]), 1) if buddy_doc and buddy_doc.get("avg_rating") is not None else 0.0

        # Username with safe fallback to email prefix
        username = (
            details.get("username")
            if details and details.get("username")
            else target_user.get("email", "").split("@")[0]
        )

        # Parse favorite_fishing list safely
        favorite_fishing = (
            parse_favorite_fishing(details.get("favorite_fishing"))
            if details
            else []
        )

        return {
            "user_id": target_user_id,
            "full_name": details.get("full_name") if details else None,
            "username": username,
            "profile_picture": details.get("profile_picture") if details else None,
            "city": details.get("city") if details else None,
            "state": details.get("state") if details else None,
            "experience_label": details.get("experience_label") if details else None,
            "favorite_fishing": favorite_fishing,
            "followers_count": max(0, followers_count),
            "following_count": max(0, following_count),
            "total_posts_count": max(0, total_posts_count),
            "total_reactions_count": total_reactions_count,
            "hosted_trips_count": max(0, hosted_trips_count),
            "joined_trip_count": max(0, joined_trips_count),
            "host_rating": host_rating,
            "host_reviews_count": host_reviews_count,
            "buddy_rating": buddy_rating,
            "buddy_reviews_count": buddy_reviews_count,
            "is_following": is_following,
            "is_blocked": is_blocked,
            "have_unread_messages": have_unread_messages,
            "unread_message_count": unread_message_count,
        }


user_public_profile_service = UserPublicProfileService()
