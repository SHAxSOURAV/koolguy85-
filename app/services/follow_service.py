import asyncio
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.community import UserFollowModel


class FollowService:
    async def is_blocked_between(self, db: AsyncIOMotorDatabase, user1_id: str, user2_id: str) -> bool:
        """Returns True if a block relationship exists between user1 and user2."""
        if not user1_id or not user2_id or user1_id == user2_id:
            return False
        blocks_col = db["user_blocks"]
        block_exists = await blocks_col.find_one({
            "$or": [
                {"blocker_id": user1_id, "blocked_id": user2_id},
                {"blocker_id": user2_id, "blocked_id": user1_id},
            ]
        }, {"_id": 1})
        return block_exists is not None

    async def get_blocked_user_ids(self, db: AsyncIOMotorDatabase, user_id: str) -> List[str]:
        """Gets list of all user IDs that either blocked user_id or were blocked by user_id."""
        if not user_id:
            return []
        blocks_col = db["user_blocks"]
        cursor = blocks_col.find({
            "$or": [
                {"blocker_id": user_id},
                {"blocked_id": user_id},
            ]
        }, {"blocker_id": 1, "blocked_id": 1}).limit(1000)
        blocked_ids = set()
        async for doc in cursor:
            if doc.get("blocker_id") == user_id:
                blocked_ids.add(doc.get("blocked_id"))
            else:
                blocked_ids.add(doc.get("blocker_id"))
        return list(blocked_ids)

    async def get_followers(
        self,
        db: AsyncIOMotorDatabase,
        current_user: dict,
        target_user_id: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves a paginated list of users who follow the target user (default: current logged-in user).
        Each user in the result includes their profile, followers count, total posts count,
        and whether the current user is following them back (mutual follow status).
        """
        current_user_id = str(current_user["_id"])
        users_col = db["users"]
        user_details_col = db["user_details"]
        follows_col = db["user_follows"]
        posts_col = db["posts"]

        # Resolve target user
        effective_target_id = current_user_id
        if target_user_id and target_user_id.strip().lower() != "me":
            effective_target_id = target_user_id.strip()
            try:
                target_obj_id = ObjectId(effective_target_id)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user ID format.",
                )

            target_user = await users_col.find_one({"_id": target_obj_id})
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found.",
                )

            if await self.is_blocked_between(db, current_user_id, effective_target_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You cannot view followers for this user because a user block is active.",
                )

        # Base query: who is following the effective target user
        query: Dict[str, Any] = {"following_id": effective_target_id}

        # Exclude blocked users
        blocked_ids = await self.get_blocked_user_ids(db, current_user_id)
        if blocked_ids:
            query["follower_id"] = {"$nin": blocked_ids}

        # Optional search filter across username or full_name
        if search and search.strip():
            s = search.strip().lstrip("@")
            regex = {"$regex": re.escape(s), "$options": "i"}

            matched_details = user_details_col.find({
                "$or": [
                    {"username": regex},
                    {"full_name": regex},
                ]
            }, {"user_id": 1}).limit(100)
            matched_uids = [doc["user_id"] async for doc in matched_details if "user_id" in doc]

            # Also check users email prefix fallback
            matched_users = users_col.find({"email": regex}, {"_id": 1}).limit(100)
            async for u_doc in matched_users:
                u_str = str(u_doc["_id"])
                if u_str not in matched_uids:
                    matched_uids.append(u_str)

            if "follower_id" in query and "$nin" in query["follower_id"]:
                query["$and"] = [
                    {"follower_id": {"$nin": blocked_ids}},
                    {"follower_id": {"$in": matched_uids}},
                ]
                del query["follower_id"]
            else:
                query["follower_id"] = {"$in": matched_uids}

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = follows_col.count_documents(query)
        docs_task = follows_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total_count, follow_docs = await asyncio.gather(total_task, docs_task)
        total = max(0, total_count)

        items = []
        if follow_docs:
            target_uids = [str(f["follower_id"]) for f in follow_docs if f.get("follower_id")]
            target_obj_ids = []
            for uid in target_uids:
                try:
                    target_obj_ids.append(ObjectId(uid))
                except Exception:
                    pass

            users_task = users_col.find(
                {"_id": {"$in": target_obj_ids}},
                {"email": 1},
            ).to_list(length=len(target_obj_ids))
            details_task = user_details_col.find(
                {"user_id": {"$in": target_uids}},
                {
                    "user_id": 1,
                    "username": 1,
                    "full_name": 1,
                    "profile_picture": 1,
                    "city": 1,
                    "state": 1,
                    "experience_label": 1,
                },
            ).to_list(length=len(target_uids))
            following_check_task = follows_col.find(
                {"follower_id": current_user_id, "following_id": {"$in": target_uids}},
                {"following_id": 1},
            ).to_list(length=len(target_uids))
            follower_check_task = follows_col.find(
                {"follower_id": {"$in": target_uids}, "following_id": current_user_id},
                {"follower_id": 1},
            ).to_list(length=len(target_uids))

            fc_pipeline = [
                {"$match": {"following_id": {"$in": target_uids}}},
                {"$group": {"_id": "$following_id", "count": {"$sum": 1}}}
            ]
            fc_task = follows_col.aggregate(fc_pipeline).to_list(length=len(target_uids))

            pc_pipeline = [
                {"$match": {"user_id": {"$in": target_uids}, "is_deleted": {"$ne": True}}},
                {"$group": {"_id": "$user_id", "count": {"$sum": 1}}}
            ]
            pc_task = posts_col.aggregate(pc_pipeline).to_list(length=len(target_uids))

            u_docs, d_docs, i_follow_docs, follow_me_docs, fc_docs, pc_docs = await asyncio.gather(
                users_task, details_task, following_check_task, follower_check_task, fc_task, pc_task
            )

            users_map = {str(u["_id"]): u for u in u_docs}
            details_map = {d["user_id"]: d for d in d_docs if "user_id" in d}
            i_follow_set = {f["following_id"] for f in i_follow_docs if "following_id" in f}
            follow_me_set = {f["follower_id"] for f in follow_me_docs if "follower_id" in f}
            fc_map = {c["_id"]: c["count"] for c in fc_docs if "_id" in c}
            pc_map = {c["_id"]: c["count"] for c in pc_docs if "_id" in c}

            for f_doc in follow_docs:
                follower_id = f_doc.get("follower_id")
                if not follower_id:
                    continue
                f_user = users_map.get(follower_id)
                if not f_user:
                    continue

                details = details_map.get(follower_id)
                username = details.get("username") if details and details.get("username") else f_user.get("email", "").split("@")[0]

                is_following = follower_id in i_follow_set if current_user_id != follower_id else False
                is_mutual = is_following if effective_target_id == current_user_id else (
                    is_following and (follower_id in follow_me_set)
                )

                follower_count = max(0, fc_map.get(follower_id, 0))
                posts_count = max(0, pc_map.get(follower_id, 0))

                items.append({
                    "user_id": follower_id,
                    "username": username,
                    "full_name": details.get("full_name") if details else None,
                    "profile_picture": details.get("profile_picture") if details else None,
                    "city": details.get("city") if details else None,
                    "state": details.get("state") if details else None,
                    "experience_label": details.get("experience_label") if details else None,
                    "is_following": is_following,
                    "is_mutual": is_mutual,
                    "followers_count": follower_count,
                    "total_posts_count": posts_count,
                    "followed_at": f_doc.get("created_at"),
                })

        has_more = (skip + len(items)) < total
        return {
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }

    async def get_following(
        self,
        db: AsyncIOMotorDatabase,
        current_user: dict,
        target_user_id: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves a paginated list of users that the target user follows (default: current logged-in user).
        """
        current_user_id = str(current_user["_id"])
        users_col = db["users"]
        user_details_col = db["user_details"]
        follows_col = db["user_follows"]
        posts_col = db["posts"]

        effective_target_id = current_user_id
        if target_user_id and target_user_id.strip().lower() != "me":
            effective_target_id = target_user_id.strip()
            try:
                target_obj_id = ObjectId(effective_target_id)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user ID format.",
                )

            target_user = await users_col.find_one({"_id": target_obj_id})
            if not target_user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found.",
                )

            if await self.is_blocked_between(db, current_user_id, effective_target_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You cannot view following list for this user because a user block is active.",
                )

        query: Dict[str, Any] = {"follower_id": effective_target_id}

        blocked_ids = await self.get_blocked_user_ids(db, current_user_id)
        if blocked_ids:
            query["following_id"] = {"$nin": blocked_ids}

        if search and search.strip():
            s = search.strip().lstrip("@")
            regex = {"$regex": re.escape(s), "$options": "i"}

            matched_details = user_details_col.find(
                {
                    "$or": [
                        {"username": regex},
                        {"full_name": regex},
                    ]
                },
                {"user_id": 1},
            ).limit(100)
            matched_uids = [doc["user_id"] async for doc in matched_details if "user_id" in doc]

            matched_users = users_col.find({"email": regex}, {"_id": 1}).limit(100)
            async for u_doc in matched_users:
                u_str = str(u_doc["_id"])
                if u_str not in matched_uids:
                    matched_uids.append(u_str)

            if "following_id" in query and "$nin" in query["following_id"]:
                query["$and"] = [
                    {"following_id": {"$nin": blocked_ids}},
                    {"following_id": {"$in": matched_uids}},
                ]
                del query["following_id"]
            else:
                query["following_id"] = {"$in": matched_uids}

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = follows_col.count_documents(query)
        docs_task = follows_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total_count, follow_docs = await asyncio.gather(total_task, docs_task)
        total = max(0, total_count)

        items = []
        if follow_docs:
            target_uids = [str(f["following_id"]) for f in follow_docs if f.get("following_id")]
            target_obj_ids = []
            for uid in target_uids:
                try:
                    target_obj_ids.append(ObjectId(uid))
                except Exception:
                    pass

            users_task = users_col.find(
                {"_id": {"$in": target_obj_ids}},
                {"email": 1},
            ).to_list(length=len(target_obj_ids))
            details_task = user_details_col.find(
                {"user_id": {"$in": target_uids}},
                {
                    "user_id": 1,
                    "username": 1,
                    "full_name": 1,
                    "profile_picture": 1,
                    "city": 1,
                    "state": 1,
                    "experience_label": 1,
                },
            ).to_list(length=len(target_uids))
            following_check_task = follows_col.find(
                {"follower_id": current_user_id, "following_id": {"$in": target_uids}},
                {"following_id": 1},
            ).to_list(length=len(target_uids))
            follower_check_task = follows_col.find(
                {"follower_id": {"$in": target_uids}, "following_id": current_user_id},
                {"follower_id": 1},
            ).to_list(length=len(target_uids))

            fc_pipeline = [
                {"$match": {"following_id": {"$in": target_uids}}},
                {"$group": {"_id": "$following_id", "count": {"$sum": 1}}}
            ]
            fc_task = follows_col.aggregate(fc_pipeline).to_list(length=len(target_uids))

            pc_pipeline = [
                {"$match": {"user_id": {"$in": target_uids}, "is_deleted": {"$ne": True}}},
                {"$group": {"_id": "$user_id", "count": {"$sum": 1}}}
            ]
            pc_task = posts_col.aggregate(pc_pipeline).to_list(length=len(target_uids))

            u_docs, d_docs, i_follow_docs, follow_me_docs, fc_docs, pc_docs = await asyncio.gather(
                users_task, details_task, following_check_task, follower_check_task, fc_task, pc_task
            )

            users_map = {str(u["_id"]): u for u in u_docs}
            details_map = {d["user_id"]: d for d in d_docs if "user_id" in d}
            i_follow_set = {f["following_id"] for f in i_follow_docs if "following_id" in f}
            follow_me_set = {f["follower_id"] for f in follow_me_docs if "follower_id" in f}
            fc_map = {c["_id"]: c["count"] for c in fc_docs if "_id" in c}
            pc_map = {c["_id"]: c["count"] for c in pc_docs if "_id" in c}

            for f_doc in follow_docs:
                following_id = f_doc.get("following_id")
                if not following_id:
                    continue
                f_user = users_map.get(following_id)
                if not f_user:
                    continue

                details = details_map.get(following_id)
                username = details.get("username") if details and details.get("username") else f_user.get("email", "").split("@")[0]

                is_following = True if effective_target_id == current_user_id else (following_id in i_follow_set)
                is_mutual = (following_id in follow_me_set)

                follower_count = max(0, fc_map.get(following_id, 0))
                posts_count = max(0, pc_map.get(following_id, 0))

                items.append({
                    "user_id": following_id,
                    "username": username,
                    "full_name": details.get("full_name") if details else None,
                    "profile_picture": details.get("profile_picture") if details else None,
                    "city": details.get("city") if details else None,
                    "state": details.get("state") if details else None,
                    "experience_label": details.get("experience_label") if details else None,
                    "is_following": is_following,
                    "is_mutual": is_mutual,
                    "followers_count": follower_count,
                    "total_posts_count": posts_count,
                    "followed_at": f_doc.get("created_at"),
                })

        has_more = (skip + len(items)) < total
        return {
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }


follow_service = FollowService()
