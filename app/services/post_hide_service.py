import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.community import UserHiddenPostModel


class PostHideService:
    async def get_user_hidden_post_ids(self, db: AsyncIOMotorDatabase, user_id: str) -> List[str]:
        """
        Retrieves list of all post IDs that the specified user has hidden from their feed.
        """
        if not user_id:
            return []
        hidden_col = db["user_hidden_posts"]
        cursor = hidden_col.find({"user_id": user_id}, {"post_id": 1}).limit(1000)
        return [doc["post_id"] async for doc in cursor if "post_id" in doc]

    async def toggle_hide_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, Any]:
        """
        Toggles hide status of a post for the authenticated user's timeline.
        Does NOT alter the global post or send data to the admin section.
        """
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        hidden_col = db["user_hidden_posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found or has been removed.",
            )

        existing = await hidden_col.find_one({"user_id": user_id_str, "post_id": post_id})
        if existing:
            # Unhide post
            await hidden_col.delete_one({"_id": existing["_id"]})
            return {
                "post_id": post_id,
                "is_hidden": False,
                "message": "Post unhidden from your feed.",
            }
        else:
            # Hide post
            new_hidden = UserHiddenPostModel(user_id=user_id_str, post_id=post_id)
            await hidden_col.insert_one(new_hidden.model_dump(exclude={"id"}))
            return {
                "post_id": post_id,
                "is_hidden": True,
                "message": "Post hidden from your feed successfully.",
            }

    async def unhide_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, Any]:
        """
        Explicitly unhides a post so it reappears in the user's feed.
        """
        user_id_str = str(user["_id"])
        hidden_col = db["user_hidden_posts"]

        try:
            ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        await hidden_col.delete_one({"user_id": user_id_str, "post_id": post_id})
        return {
            "post_id": post_id,
            "is_hidden": False,
            "message": "Post unhidden from your feed.",
        }

    async def get_hidden_posts(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves paginated list of posts hidden by the authenticated user.
        """
        from app.services.post_service import format_post_doc

        user_id_str = str(user["_id"])
        hidden_col = db["user_hidden_posts"]
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        saved_col = db["saved_posts"]
        shares_col = db["post_shares"]

        total = await hidden_col.count_documents({"user_id": user_id_str})

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = hidden_col.find({"user_id": user_id_str}).sort("created_at", -1).skip(skip).limit(size)
        hidden_items = [doc async for doc in cursor]

        items = []
        if hidden_items:
            pids = [h_doc.get("post_id") for h_doc in hidden_items if h_doc.get("post_id")]
            p_obj_ids = [ObjectId(pid) for pid in pids if ObjectId.is_valid(pid)]

            posts_task = (
                posts_col.find({"_id": {"$in": p_obj_ids}, "is_deleted": {"$ne": True}}).to_list(length=len(p_obj_ids))
                if p_obj_ids
                else asyncio.sleep(0, result=[])
            )
            likes_task = (
                likes_col.find(
                    {"post_id": {"$in": pids}, "user_id": user_id_str},
                    {"post_id": 1, "reaction_type": 1},
                ).to_list(length=len(pids))
                if pids
                else asyncio.sleep(0, result=[])
            )
            saved_task = (
                saved_col.find(
                    {"post_id": {"$in": pids}, "user_id": user_id_str},
                    {"post_id": 1},
                ).to_list(length=len(pids))
                if pids
                else asyncio.sleep(0, result=[])
            )
            shares_task = (
                shares_col.find(
                    {"post_id": {"$in": pids}, "user_id": user_id_str},
                    {"post_id": 1},
                ).to_list(length=len(pids))
                if pids
                else asyncio.sleep(0, result=[])
            )

            posts_docs, likes_docs, saved_docs, shares_docs = await asyncio.gather(
                posts_task, likes_task, saved_task, shares_task
            )

            posts_map = {str(p["_id"]): p for p in posts_docs}
            likes_map = {l["post_id"]: l for l in likes_docs if "post_id" in l}
            saved_set = {s["post_id"] for s in saved_docs if "post_id" in s}
            shares_set = {sh["post_id"] for sh in shares_docs if "post_id" in sh}

            for h_doc in hidden_items:
                pid = h_doc.get("post_id")
                if not pid:
                    continue
                try:
                    p_obj_id = ObjectId(pid)
                except Exception:
                    continue

                post_doc = posts_map.get(str(p_obj_id))
                if not post_doc and not posts_docs:
                    try:
                        post_doc = await posts_col.find_one({"_id": p_obj_id, "is_deleted": {"$ne": True}})
                    except Exception:
                        pass
                if not post_doc:
                    continue

                formatted = format_post_doc(post_doc)
                formatted["is_hidden_by_me"] = True

                liked = likes_map.get(pid)
                if liked is None and not likes_docs:
                    try:
                        liked = await likes_col.find_one({"post_id": pid, "user_id": user_id_str})
                    except Exception:
                        pass
                if liked:
                    formatted["is_liked"] = True
                    formatted["user_reaction"] = liked.get("reaction_type", "like")
                else:
                    formatted["is_liked"] = False
                    formatted["user_reaction"] = None

                is_saved = pid in saved_set
                if not is_saved and not saved_docs:
                    try:
                        s_doc = await saved_col.find_one({"post_id": pid, "user_id": user_id_str})
                        is_saved = s_doc is not None
                    except Exception:
                        pass
                formatted["is_saved"] = is_saved

                is_shared = pid in shares_set
                if not is_shared and not shares_docs:
                    try:
                        sh_doc = await shares_col.find_one({"post_id": pid, "user_id": user_id_str})
                        is_shared = sh_doc is not None
                    except Exception:
                        pass
                formatted["is_shared"] = is_shared

                items.append(formatted)

        if items:
            author_uids = list({it.get("user_id") for it in items if it.get("user_id")})
            if author_uids:
                details_docs = await db["user_details"].find({"user_id": {"$in": author_uids}}).to_list(length=len(author_uids))
                author_map = {}
                for ud in details_docs:
                    u_id = ud.get("user_id")
                    username = ud.get("username", "")
                    author_map[u_id] = {
                        "user_id": u_id,
                        "full_name": ud.get("full_name"),
                        "username": username or None,
                        "profile_picture": ud.get("profile_picture"),
                    }
                for it in items:
                    u_id = it.get("user_id")
                    if u_id in author_map:
                        it["author"] = author_map[u_id]

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }


post_hide_service = PostHideService()
