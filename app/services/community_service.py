import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.community import (
    CommentModel,
    CommentReactionModel,
    PostLikeModel,
    SavedPostModel,
    UserBlockModel,
    UserFollowModel,
)
from app.services.notification_service import notification_service


def format_doc(doc: dict) -> dict:
    if not doc:
        return None
    doc["id"] = str(doc.get("_id"))
    if "_id" in doc and isinstance(doc["_id"], ObjectId):
        doc["_id"] = str(doc["_id"])
    now = datetime.now(timezone.utc)
    if not doc.get("created_at"):
        doc["created_at"] = now
    if not doc.get("updated_at"):
        doc["updated_at"] = now
    raw_rc = doc.get("reaction_counts", {}) or {}
    doc["reaction_counts"] = {
        "like": max(0, int(raw_rc.get("like") or 0)),
        "dislike": max(0, int(raw_rc.get("dislike") or 0)),
        "love": max(0, int(raw_rc.get("love") or 0)),
        "fire": max(0, int(raw_rc.get("fire") or 0)),
        "haha": max(0, int(raw_rc.get("haha") or 0)),
    }
    doc["likes_count"] = max(0, int(doc.get("likes_count") or 0))
    doc["dislikes_count"] = max(0, int(doc.get("dislikes_count") or 0))
    doc["comments_count"] = max(0, int(doc.get("comments_count") or 0))
    doc["shares_count"] = max(0, int(doc.get("shares_count") or 0))
    doc["views_count"] = max(0, int(doc.get("views_count") or 0))
    return doc


class CommunityService:
    async def is_blocked_between(self, db: AsyncIOMotorDatabase, user1_id: str, user2_id: str) -> bool:
        """
        Returns True if user1 has blocked user2 or user2 has blocked user1.
        """
        if not user1_id or not user2_id or user1_id == user2_id:
            return False
        blocks_col = db["user_blocks"]
        block_exists = await blocks_col.find_one({
            "$or": [
                {"blocker_id": user1_id, "blocked_id": user2_id},
                {"blocker_id": user2_id, "blocked_id": user1_id},
            ]
        })
        return block_exists is not None

    async def get_blocked_user_ids(self, db: AsyncIOMotorDatabase, user_id: str) -> List[str]:
        """
        Gets list of user IDs that either blocked user_id or were blocked by user_id.
        """
        if not user_id:
            return []
        blocks_col = db["user_blocks"]
        cursor = blocks_col.find(
            {
                "$or": [
                    {"blocker_id": user_id},
                    {"blocked_id": user_id},
                ]
            },
            {"blocker_id": 1, "blocked_id": 1},
        ).limit(1000)
        blocked_ids = set()
        async for doc in cursor:
            if doc.get("blocker_id") == user_id:
                blocked_ids.add(doc.get("blocked_id"))
            else:
                blocked_ids.add(doc.get("blocker_id"))
        return list(blocked_ids)

    async def toggle_like_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str, reaction_type: str = "like") -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        likes_col = db["post_likes"]

        allowed_reactions = {"like", "love", "fire", "haha"}
        r_type = (reaction_type or "like").strip().lower()
        if r_type not in allowed_reactions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid reaction_type. Allowed reactions: {', '.join(sorted(allowed_reactions))}",
            )

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Check blocking status
        post_author_id = post.get("user_id")
        if await self.is_blocked_between(db, user_id_str, post_author_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot interact with this post because a user block is active.",
            )

        existing_like = await likes_col.find_one({"post_id": post_id, "user_id": user_id_str})

        if existing_like:
            old_reaction = existing_like.get("reaction_type", "like")
            if old_reaction == r_type:
                # Same reaction clicked again -> Unreact
                await likes_col.delete_one({"_id": existing_like["_id"]})
                is_liked = False
                user_reaction = None
            else:
                # Different reaction -> Update reaction type
                await likes_col.update_one({"_id": existing_like["_id"]}, {"$set": {"reaction_type": r_type}})
                is_liked = True
                user_reaction = r_type
        else:
            # New reaction
            new_like = PostLikeModel(post_id=post_id, user_id=user_id_str, reaction_type=r_type)
            await likes_col.insert_one(new_like.model_dump(exclude={"id"}))
            is_liked = True
            user_reaction = r_type

        # Recompute exact reaction counts directly from post_likes collection at database level
        c_map = {}
        try:
            agg = await likes_col.aggregate([
                {"$match": {"post_id": post_id}},
                {"$group": {"_id": {"$ifNull": ["$reaction_type", "like"]}, "count": {"$sum": 1}}}
            ]).to_list(length=10)
            c_map = {doc["_id"]: doc["count"] for doc in (agg or []) if isinstance(doc, dict) and "_id" in doc}
        except Exception:
            # Fallback for mock environments where aggregate() was not mocked
            try:
                c_map = {
                    "like": await likes_col.count_documents({"post_id": post_id, "$or": [{"reaction_type": "like"}, {"reaction_type": {"$exists": False}}]}),
                    "love": await likes_col.count_documents({"post_id": post_id, "reaction_type": "love"}),
                    "fire": await likes_col.count_documents({"post_id": post_id, "reaction_type": "fire"}),
                    "haha": await likes_col.count_documents({"post_id": post_id, "reaction_type": "haha"}),
                }
            except Exception:
                pass
        like_count = c_map.get("like", 0)
        love_count = c_map.get("love", 0)
        fire_count = c_map.get("fire", 0)
        haha_count = c_map.get("haha", 0)
        total_likes = like_count + love_count + fire_count + haha_count
        reaction_counts = {
            "like": like_count,
            "love": love_count,
            "fire": fire_count,
            "haha": haha_count,
        }

        # Persist synchronized counts to MongoDB post document
        await posts_col.update_one(
            {"_id": obj_id},
            {"$set": {"likes_count": total_likes, "reaction_counts": reaction_counts, "updated_at": datetime.now(timezone.utc)}}
        )
        likes_count = total_likes

        # Trigger REACTION notification to post author
        if is_liked and post_author_id and post_author_id != user_id_str:
            sender_details = await db["user_details"].find_one({"user_id": user_id_str})
            sender_name = sender_details.get("full_name") or sender_details.get("username") if sender_details else user.get("email", "").split("@")[0]
            sender_avatar = sender_details.get("profile_picture") if sender_details else None

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=post_author_id,
                notification_type="REACTION",
                title="New Post Reaction",
                message=f"{sender_name} reacted ({user_reaction}) to your post.",
                target_id=post_id,
                sender_id=user_id_str,
                sender_name=sender_name,
                sender_avatar=sender_avatar,
            )

        return {
            "is_liked": is_liked,
            "user_reaction": user_reaction,
            "likes_count": likes_count,
            "reaction_counts": reaction_counts,
        }

    async def create_comment(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        post_id: str,
        content: str,
        parent_comment_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        comments_col = db["post_comments"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Check block status
        if await self.is_blocked_between(db, user_id_str, post.get("user_id")):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot comment on this post because a user block is active.",
            )

        if parent_comment_id:
            try:
                parent_obj_id = ObjectId(parent_comment_id)
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid parent comment ID format.",
                )
            parent_comment = await comments_col.find_one({"_id": parent_obj_id, "post_id": post_id})
            if not parent_comment:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent comment not found.",
                )
            # Increment replies_count on parent comment
            await comments_col.update_one({"_id": parent_obj_id}, {"$inc": {"replies_count": 1}})

        # Fetch author user_details to get username (and profile_picture)
        details = await user_details_col.find_one({"user_id": user_id_str})
        username = details.get("username") if details and details.get("username") else user.get("email", "").split("@")[0]
        profile_picture = details.get("profile_picture") if details else None

        new_comment = CommentModel(
            post_id=post_id,
            user_id=user_id_str,
            username=username,
            profile_picture=profile_picture,
            content=content.strip(),
            parent_comment_id=parent_comment_id,
            replies_count=0,
            likes_count=0,
            dislikes_count=0,
            reaction_counts={"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0},
        )

        comment_dict = new_comment.model_dump(exclude={"id"})
        res = await comments_col.insert_one(comment_dict)
        comment_dict["_id"] = res.inserted_id

        # Accurately recount comments_count on post (always non-negative)
        total_comments = await comments_col.count_documents({"post_id": post_id})
        await posts_col.update_one({"_id": obj_id}, {"$set": {"comments_count": total_comments}})

        # If this is a reply, recount replies_count on parent comment
        if parent_comment_id:
            try:
                parent_replies = await comments_col.count_documents({"parent_comment_id": parent_comment_id})
                await comments_col.update_one({"_id": ObjectId(parent_comment_id)}, {"$set": {"replies_count": parent_replies}})
            except Exception:
                pass

        # Trigger COMMENT notification to post author
        post_author_id = post.get("user_id")
        if post_author_id and post_author_id != user_id_str:
            sender_name = details.get("full_name") or username if details else username
            snippet = content.strip()
            if len(snippet) > 50:
                snippet = snippet[:47] + "..."

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=post_author_id,
                notification_type="COMMENT",
                title="New Comment",
                message=f"{sender_name} commented on your post: \"{snippet}\"",
                target_id=post_id,
                comment_id=str(res.inserted_id),
                sender_id=user_id_str,
                sender_name=sender_name,
                sender_avatar=profile_picture,
            )

        comment_dict["is_liked"] = False
        comment_dict["is_disliked"] = False
        comment_dict["user_reaction"] = None
        comment_dict["dislikes_count"] = 0
        return format_doc(comment_dict)

    async def get_post_comments(
        self,
        db: AsyncIOMotorDatabase,
        post_id: str,
        current_user: Optional[dict] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        order: str = "desc",
    ) -> Dict[str, Any]:
        comments_col = db["post_comments"]
        query: Dict[str, Any] = {"post_id": post_id, "parent_comment_id": {"$in": [None, ""]}}

        blocked_all: List[Any] = []
        if current_user:
            current_user_id = str(current_user["_id"])
            blocked_ids = await self.get_blocked_user_ids(db, current_user_id)
            if blocked_ids:
                blocked_all = blocked_ids + [ObjectId(b) for b in blocked_ids if ObjectId.is_valid(b)]
                query["user_id"] = {"$nin": blocked_all}

        total = await comments_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        # Ensure latest comment comes first by default (descending created_at and _id)
        sort_dir = -1 if (order or "desc").strip().lower() != "asc" else 1
        cursor = comments_col.find(query).sort([("created_at", sort_dir), ("_id", sort_dir)]).skip(skip).limit(size)
        raw_comments = [doc async for doc in cursor]

        replies_map: Dict[str, int] = {}
        if raw_comments:
            c_ids = [str(c["_id"]) for c in raw_comments if c.get("_id")]
            reply_match: Dict[str, Any] = {"parent_comment_id": {"$in": c_ids}}
            if blocked_all:
                reply_match["user_id"] = {"$nin": blocked_all}
            agg_pipeline = [
                {"$match": reply_match},
                {"$group": {"_id": "$parent_comment_id", "count": {"$sum": 1}}}
            ]
            try:
                agg_res = await comments_col.aggregate(agg_pipeline).to_list(length=len(c_ids))
                replies_map = {r["_id"]: r["count"] for r in (agg_res or []) if isinstance(r, dict) and "_id" in r}
            except Exception:
                # Fallback only for unmocked test environments where aggregate() raises an Exception
                for cid in c_ids:
                    try:
                        rq: Dict[str, Any] = {"parent_comment_id": cid}
                        if blocked_all:
                            rq["user_id"] = {"$nin": blocked_all}
                        replies_map[cid] = await comments_col.count_documents(rq)
                    except Exception:
                        replies_map[cid] = 0

        items = []
        for doc in raw_comments:
            formatted = format_doc(doc)
            comment_id_str = formatted["id"]
            formatted["replies_count"] = replies_map.get(comment_id_str, 0)
            items.append(formatted)

        has_more = (skip + len(items)) < total

        # Batch load current user reactions and format reaction fields
        user_reaction_map = {}
        if current_user and items:
            comment_ids = [it["id"] for it in items]
            current_user_id = str(current_user["_id"])
            reactions_col = db["comment_reactions"]
            async for r_doc in reactions_col.find(
                {"comment_id": {"$in": comment_ids}, "user_id": current_user_id},
                {"comment_id": 1, "reaction_type": 1},
            ):
                user_reaction_map[r_doc["comment_id"]] = r_doc.get("reaction_type", "like")

        for it in items:
            c_id = it["id"]
            user_r = user_reaction_map.get(c_id)
            it["user_reaction"] = user_r
            it["is_liked"] = user_r in {"like", "love", "fire", "haha"}
            it["is_disliked"] = (user_r == "dislike")
            it["likes_count"] = max(0, int(it.get("likes_count") or 0))
            it["dislikes_count"] = max(0, int(it.get("dislikes_count") or 0))
            raw_rc = it.get("reaction_counts") or {}
            it["reaction_counts"] = {
                "like": max(0, int(raw_rc.get("like") or 0)),
                "dislike": max(0, int(raw_rc.get("dislike") or 0)),
                "love": max(0, int(raw_rc.get("love") or 0)),
                "fire": max(0, int(raw_rc.get("fire") or 0)),
                "haha": max(0, int(raw_rc.get("haha") or 0)),
            }

        # Batch populate fresh profile_picture and username for comment authors
        if items:
            c_uids = list({it.get("user_id") for it in items if it.get("user_id")})
            if c_uids:
                u_details = await db["user_details"].find({"user_id": {"$in": c_uids}}).to_list(length=len(c_uids))
                u_map = {d["user_id"]: d for d in u_details}
                for it in items:
                    uid = it.get("user_id")
                    if uid in u_map:
                        it["profile_picture"] = u_map[uid].get("profile_picture")
                        if u_map[uid].get("username"):
                            it["username"] = u_map[uid]["username"]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_child_comments(
        self,
        db: AsyncIOMotorDatabase,
        post_id: str,
        comment_id: str,
        current_user: Optional[dict] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        order: str = "desc",
    ) -> Dict[str, Any]:
        comments_col = db["post_comments"]

        try:
            parent_obj_id = ObjectId(comment_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid parent comment ID format.",
            )

        parent_comment = await comments_col.find_one({"_id": parent_obj_id, "post_id": post_id})
        if not parent_comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent comment not found.",
            )

        query: Dict[str, Any] = {"post_id": post_id, "parent_comment_id": comment_id}

        blocked_all: List[Any] = []
        if current_user:
            current_user_id = str(current_user["_id"])
            blocked_ids = await self.get_blocked_user_ids(db, current_user_id)
            if blocked_ids:
                blocked_all = blocked_ids + [ObjectId(b) for b in blocked_ids if ObjectId.is_valid(b)]
                query["user_id"] = {"$nin": blocked_all}

        total = await comments_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        sort_dir = -1 if (order or "desc").strip().lower() != "asc" else 1
        cursor = comments_col.find(query).sort([("created_at", sort_dir), ("_id", sort_dir)]).skip(skip).limit(size)
        raw_comments = [doc async for doc in cursor]

        replies_map: Dict[str, int] = {}
        if raw_comments:
            c_ids = [str(c["_id"]) for c in raw_comments if c.get("_id")]
            sub_reply_match: Dict[str, Any] = {"parent_comment_id": {"$in": c_ids}}
            if blocked_all:
                sub_reply_match["user_id"] = {"$nin": blocked_all}
            agg_pipeline = [
                {"$match": sub_reply_match},
                {"$group": {"_id": "$parent_comment_id", "count": {"$sum": 1}}}
            ]
            try:
                agg_res = await comments_col.aggregate(agg_pipeline).to_list(length=len(c_ids))
                replies_map = {r["_id"]: r["count"] for r in (agg_res or []) if isinstance(r, dict) and "_id" in r}
            except Exception:
                # Fallback only for unmocked test environments where aggregate() raises an Exception
                for cid in c_ids:
                    try:
                        sub_rq: Dict[str, Any] = {"parent_comment_id": cid}
                        if blocked_all:
                            sub_rq["user_id"] = {"$nin": blocked_all}
                        replies_map[cid] = await comments_col.count_documents(sub_rq)
                    except Exception:
                        replies_map[cid] = 0

        items = []
        for doc in raw_comments:
            formatted = format_doc(doc)
            child_id_str = formatted["id"]
            formatted["replies_count"] = replies_map.get(child_id_str, 0)
            items.append(formatted)

        has_more = (skip + len(items)) < total

        # Batch load current user reactions and format reaction fields
        user_reaction_map = {}
        if current_user and items:
            comment_ids = [it["id"] for it in items]
            current_user_id = str(current_user["_id"])
            reactions_col = db["comment_reactions"]
            async for r_doc in reactions_col.find({"comment_id": {"$in": comment_ids}, "user_id": current_user_id}):
                user_reaction_map[r_doc["comment_id"]] = r_doc.get("reaction_type", "like")

        for it in items:
            c_id = it["id"]
            user_r = user_reaction_map.get(c_id)
            it["user_reaction"] = user_r
            it["is_liked"] = user_r in {"like", "love", "fire", "haha"}
            it["is_disliked"] = (user_r == "dislike")
            it["likes_count"] = max(0, int(it.get("likes_count") or 0))
            it["dislikes_count"] = max(0, int(it.get("dislikes_count") or 0))
            raw_rc = it.get("reaction_counts") or {}
            it["reaction_counts"] = {
                "like": max(0, int(raw_rc.get("like") or 0)),
                "dislike": max(0, int(raw_rc.get("dislike") or 0)),
                "love": max(0, int(raw_rc.get("love") or 0)),
                "fire": max(0, int(raw_rc.get("fire") or 0)),
                "haha": max(0, int(raw_rc.get("haha") or 0)),
            }

        # Batch populate fresh profile_picture and username for comment authors
        if items:
            c_uids = list({it.get("user_id") for it in items if it.get("user_id")})
            if c_uids:
                u_details = await db["user_details"].find({"user_id": {"$in": c_uids}}).to_list(length=len(c_uids))
                u_map = {d["user_id"]: d for d in u_details}
                for it in items:
                    uid = it.get("user_id")
                    if uid in u_map:
                        it["profile_picture"] = u_map[uid].get("profile_picture")
                        if u_map[uid].get("username"):
                            it["username"] = u_map[uid]["username"]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def delete_comment(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        comment_id: str,
    ) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        comments_col = db["post_comments"]
        posts_col = db["posts"]

        try:
            obj_id = ObjectId(comment_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid comment ID format.",
            )

        comment = await comments_col.find_one({"_id": obj_id})
        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        post_id = comment.get("post_id")
        post = None
        post_author_id = None
        if post_id:
            try:
                post = await posts_col.find_one({"_id": ObjectId(post_id)})
                post_author_id = post.get("user_id") if post else None
            except Exception:
                pass

        # Allow comment author, post owner, or admin to delete comment
        is_comment_author = comment.get("user_id") == user_id_str
        is_post_owner = post_author_id == user_id_str
        is_admin = user.get("role") == "Admin"

        if not (is_comment_author or is_post_owner or is_admin):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to delete this comment.",
            )

        parent_c_id = comment.get("parent_comment_id")

        # Recursively collect all child and descendant comment IDs
        all_comment_ids_to_delete = [comment_id]
        frontier = [comment_id]
        while frontier:
            children_cursor = comments_col.find({"parent_comment_id": {"$in": frontier}}, {"_id": 1}).limit(500)
            child_ids = [str(c["_id"]) async for c in children_cursor]
            frontier = child_ids
            all_comment_ids_to_delete.extend(child_ids)

        all_obj_ids = [ObjectId(cid) for cid in all_comment_ids_to_delete if ObjectId.is_valid(cid)]
        await comments_col.delete_many({"_id": {"$in": all_obj_ids}})
        await comments_col.delete_many({"parent_comment_id": {"$in": all_comment_ids_to_delete}})

        # Clean up notifications and reactions associated with deleted comment(s)
        try:
            await db["user_notifications"].delete_many({
                "$or": [
                    {"comment_id": {"$in": all_comment_ids_to_delete}},
                    {"target_id": {"$in": all_comment_ids_to_delete}},
                ]
            })
        except Exception:
            pass

        try:
            await db["comment_reactions"].delete_many({"comment_id": {"$in": all_comment_ids_to_delete}})
        except Exception:
            pass

        # If deleted comment was a reply, accurately recount parent comment's replies_count
        if parent_c_id and parent_c_id not in all_comment_ids_to_delete:
            try:
                total_replies = await comments_col.count_documents({"parent_comment_id": parent_c_id})
                await comments_col.update_one({"_id": ObjectId(parent_c_id)}, {"$set": {"replies_count": total_replies}})
            except Exception:
                pass

        # Accurately recount total comments on the post
        if post_id:
            try:
                total_comments = await comments_col.count_documents({"post_id": post_id})
                await posts_col.update_one({"_id": ObjectId(post_id)}, {"$set": {"comments_count": total_comments}})
            except Exception:
                pass

        return {"message": "Comment deleted successfully."}

    async def toggle_comment_reaction(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        comment_id: str,
        reaction_type: str = "like",
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        comments_col = db["post_comments"]
        reactions_col = db["comment_reactions"]

        allowed_reactions = {"like", "dislike", "unlike", "love", "fire", "haha", "unreact", "remove"}
        raw_r_type = (reaction_type or "like").strip().lower()
        if raw_r_type not in allowed_reactions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid reaction_type. Allowed reactions: {', '.join(sorted(allowed_reactions))}",
            )

        # 'unlike' acts as an alias for 'dislike'
        r_type = "dislike" if raw_r_type == "unlike" else raw_r_type

        try:
            obj_id = ObjectId(comment_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid comment ID format.",
            )

        comment = await comments_col.find_one({"_id": obj_id})
        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        comment_author_id = comment.get("user_id")
        post_id = comment.get("post_id")

        # Check blocking status between reacting user and comment author
        if await self.is_blocked_between(db, user_id_str, comment_author_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot interact with this comment because a user block is active.",
            )

        existing_reaction = await reactions_col.find_one({"comment_id": comment_id, "user_id": user_id_str})

        if r_type in {"unreact", "remove"}:
            if existing_reaction:
                await reactions_col.delete_one({"_id": existing_reaction["_id"]})
            is_liked = False
            is_disliked = False
            user_reaction = None
            message = "Reaction removed"
        elif existing_reaction:
            old_reaction = existing_reaction.get("reaction_type", "like")
            if old_reaction == r_type:
                # Same reaction clicked again -> Unreact (toggle off)
                await reactions_col.delete_one({"_id": existing_reaction["_id"]})
                is_liked = False
                is_disliked = False
                user_reaction = None
                message = "Reaction removed"
            else:
                # Different reaction -> Update reaction type
                await reactions_col.update_one(
                    {"_id": existing_reaction["_id"]},
                    {"$set": {"reaction_type": r_type, "updated_at": datetime.now(timezone.utc)}}
                )
                is_liked = (r_type in {"like", "love", "fire", "haha"})
                is_disliked = (r_type == "dislike")
                user_reaction = r_type
                message = f"Reaction updated to {r_type}"
        else:
            # New reaction
            new_reaction = CommentReactionModel(
                comment_id=comment_id,
                post_id=str(post_id or ""),
                user_id=user_id_str,
                reaction_type=r_type,
            )
            await reactions_col.insert_one(new_reaction.model_dump(exclude={"id"}))
            is_liked = (r_type in {"like", "love", "fire", "haha"})
            is_disliked = (r_type == "dislike")
            user_reaction = r_type
            message = f"Reaction added: {r_type}"

        # Recompute exact reaction counts directly from comment_reactions collection at database level
        c_map = {}
        try:
            agg = await reactions_col.aggregate([
                {"$match": {"comment_id": comment_id}},
                {"$group": {"_id": {"$ifNull": ["$reaction_type", "like"]}, "count": {"$sum": 1}}}
            ]).to_list(length=10)
            c_map = {doc["_id"]: doc["count"] for doc in (agg or []) if isinstance(doc, dict) and "_id" in doc}
        except Exception:
            # Fallback for mock environments where aggregate() was not mocked
            try:
                c_map = {
                    "like": await reactions_col.count_documents({"comment_id": comment_id, "$or": [{"reaction_type": "like"}, {"reaction_type": {"$exists": False}}]}),
                    "dislike": await reactions_col.count_documents({"comment_id": comment_id, "reaction_type": "dislike"}),
                    "love": await reactions_col.count_documents({"comment_id": comment_id, "reaction_type": "love"}),
                    "fire": await reactions_col.count_documents({"comment_id": comment_id, "reaction_type": "fire"}),
                    "haha": await reactions_col.count_documents({"comment_id": comment_id, "reaction_type": "haha"}),
                }
            except Exception:
                pass
        like_count = c_map.get("like", 0)
        dislike_count = c_map.get("dislike", 0)
        love_count = c_map.get("love", 0)
        fire_count = c_map.get("fire", 0)
        haha_count = c_map.get("haha", 0)
        total_likes = like_count + love_count + fire_count + haha_count
        reaction_counts = {
            "like": like_count,
            "dislike": dislike_count,
            "love": love_count,
            "fire": fire_count,
            "haha": haha_count,
        }

        # Persist synchronized counts to MongoDB comment document
        await comments_col.update_one(
            {"_id": obj_id},
            {"$set": {
                "likes_count": total_likes,
                "dislikes_count": dislike_count,
                "reaction_counts": reaction_counts,
                "updated_at": datetime.now(timezone.utc)
            }}
        )

        # Trigger notification to comment author if reacted and not self-react
        if (is_liked or is_disliked) and comment_author_id and comment_author_id != user_id_str:
            sender_details = await db["user_details"].find_one({"user_id": user_id_str})
            sender_name = sender_details.get("full_name") or sender_details.get("username") if sender_details else user.get("email", "").split("@")[0]
            sender_avatar = sender_details.get("profile_picture") if sender_details else None

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=comment_author_id,
                notification_type="REACTION",
                title="New Comment Reaction",
                message=f"{sender_name} reacted ({user_reaction}) to your comment.",
                target_id=str(post_id or comment_id),
                comment_id=comment_id,
                sender_id=user_id_str,
                sender_name=sender_name,
                sender_avatar=sender_avatar,
            )

        return {
            "comment_id": comment_id,
            "is_liked": is_liked,
            "is_disliked": is_disliked,
            "user_reaction": user_reaction,
            "likes_count": total_likes,
            "dislikes_count": dislike_count,
            "reaction_counts": reaction_counts,
            "message": message,
        }

    async def get_comment_reactions(
        self,
        db: AsyncIOMotorDatabase,
        comment_id: str,
        current_user: Optional[dict] = None,
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        comments_col = db["post_comments"]
        reactions_col = db["comment_reactions"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(comment_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid comment ID format.",
            )

        comment = await comments_col.find_one({"_id": obj_id})
        if not comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        total = await reactions_col.count_documents({"comment_id": comment_id})
        skip = (page - 1) * size

        cursor = reactions_col.find({"comment_id": comment_id}).sort("created_at", -1).skip(skip).limit(size)
        reactions = [r async for r in cursor]

        user_ids = [r["user_id"] for r in reactions]
        details_map = {}
        if user_ids:
            async for d in user_details_col.find({"user_id": {"$in": user_ids}}):
                details_map[d["user_id"]] = d

        reactors = []
        for r in reactions:
            uid = r["user_id"]
            ud = details_map.get(uid, {})
            uname = ud.get("username") or "user"
            reactors.append({
                "user_id": uid,
                "full_name": ud.get("full_name"),
                "username": uname,
                "profile_picture": ud.get("profile_picture"),
                "reaction_type": r.get("reaction_type", "like"),
                "created_at": r.get("created_at"),
            })

        user_reaction = None
        is_liked = False
        is_disliked = False
        if current_user:
            cur_uid = str(current_user["_id"])
            my_react = await reactions_col.find_one({"comment_id": comment_id, "user_id": cur_uid})
            if my_react:
                user_reaction = my_react.get("reaction_type", "like")
                is_liked = user_reaction in {"like", "love", "fire", "haha"}
                is_disliked = (user_reaction == "dislike")

        raw_rc = comment.get("reaction_counts") or {}
        reaction_counts = {
            "like": max(0, int(raw_rc.get("like") or 0)),
            "dislike": max(0, int(raw_rc.get("dislike") or 0)),
            "love": max(0, int(raw_rc.get("love") or 0)),
            "fire": max(0, int(raw_rc.get("fire") or 0)),
            "haha": max(0, int(raw_rc.get("haha") or 0)),
        }
        likes_count = max(0, int(comment.get("likes_count") or 0))
        dislikes_count = max(0, int(comment.get("dislikes_count") or 0))

        has_more = (skip + len(reactors)) < total

        return {
            "comment_id": comment_id,
            "likes_count": likes_count,
            "dislikes_count": dislikes_count,
            "reaction_counts": reaction_counts,
            "is_liked": is_liked,
            "is_disliked": is_disliked,
            "user_reaction": user_reaction,
            "reactors": reactors,
            "total": total,
            "page": page,
            "size": size,
            "has_more": has_more,
        }

    async def get_user_profile(
        self,
        db: AsyncIOMotorDatabase,
        current_user: Optional[dict],
        target_user_id: str,
    ) -> Dict[str, Any]:
        from app.services.user_public_profile_service import user_public_profile_service
        return await user_public_profile_service.get_user_public_profile(
            db=db,
            current_user=current_user,
            target_user_id=target_user_id,
        )


    async def get_user_posts(
        self,
        db: AsyncIOMotorDatabase,
        current_user: Optional[dict],
        target_user_id: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        posts_col = db["posts"]
        likes_col = db["post_likes"]

        current_user_id = str(current_user["_id"]) if current_user else None

        # Check block status
        if current_user_id and await self.is_blocked_between(db, current_user_id, target_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view posts of this user because a user block is active.",
            )

        query = {"user_id": target_user_id, "is_deleted": {"$ne": True}}
        total = await posts_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        from app.services.post_service import post_service

        # Parallel Phase 1: count, fetch posts, and author summary concurrently
        total_task = posts_col.count_documents(query)
        docs_task = posts_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        author_task = post_service.get_author_summary(db, target_user_id)

        total, docs, author_summary = await asyncio.gather(total_task, docs_task, author_task)

        # Parallel Phase 2: batch load likes, saved, and shares for current user in one parallel roundtrip
        post_ids = [str(doc["_id"]) for doc in docs]
        liked_map = {}
        saved_set = set()
        shared_set = set()

        if current_user_id and post_ids:
            likes_task = likes_col.find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id}
            ).to_list(length=len(post_ids))

            saved_task = db["saved_posts"].find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1}
            ).to_list(length=len(post_ids))

            shares_task = db["post_shares"].find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1}
            ).to_list(length=len(post_ids))

            likes_docs, saved_docs, shared_docs = await asyncio.gather(
                likes_task, saved_task, shares_task
            )

            liked_map = {d["post_id"]: d.get("reaction_type", "like") for d in likes_docs if "post_id" in d}
            saved_set = {str(d["post_id"]) for d in saved_docs if "post_id" in d}
            shared_set = {str(d["post_id"]) for d in shared_docs if "post_id" in d}

        items = []
        for doc in docs:
            formatted = format_doc(doc)
            if author_summary:
                formatted["author"] = author_summary
            post_id = formatted["id"]
            if current_user_id:
                formatted["is_liked"] = post_id in liked_map
                formatted["user_reaction"] = liked_map.get(post_id)
                formatted["is_saved"] = post_id in saved_set
                formatted["is_shared"] = post_id in shared_set
            else:
                formatted["is_liked"] = False
                formatted["is_saved"] = False
                formatted["is_shared"] = False
                formatted["user_reaction"] = None
            items.append(formatted)

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def toggle_follow_user(self, db: AsyncIOMotorDatabase, user: dict, target_user_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        follows_col = db["user_follows"]
        users_col = db["users"]

        if user_id_str == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot follow yourself.",
            )

        target = await users_col.find_one({"_id": ObjectId(target_user_id)})
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target user not found.",
            )

        if await self.is_blocked_between(db, user_id_str, target_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot follow this user because a user block is active.",
            )

        existing = await follows_col.find_one({"follower_id": user_id_str, "following_id": target_user_id})
        user_buddies_col = db["user_buddies"]
        now = datetime.now(timezone.utc)

        if existing:
            # Unfollow
            await follows_col.delete_one({"_id": existing["_id"]})
            is_following = False
            message = "Unfollowed user successfully."

            # Automatically remove buddy relationships from user_buddies document for both users
            await user_buddies_col.update_one(
                {"user_id": user_id_str},
                {"$pull": {"buddies": {"buddy_user_id": target_user_id}}, "$set": {"updated_at": now}}
            )
            await user_buddies_col.update_one(
                {"user_id": target_user_id},
                {"$pull": {"buddies": {"buddy_user_id": user_id_str}}, "$set": {"updated_at": now}}
            )
        else:
            # Follow
            new_follow = UserFollowModel(follower_id=user_id_str, following_id=target_user_id)
            await follows_col.insert_one(new_follow.model_dump(exclude={"id"}))
            is_following = True
            message = "Followed user successfully."

            # Check if mutual follow exists (target follows current_user) -> Sync Buddies
            is_mutual = await follows_col.find_one({"follower_id": target_user_id, "following_id": user_id_str})
            if is_mutual:
                # Add target to current user's buddies if not present
                await user_buddies_col.update_one(
                    {"user_id": user_id_str, "buddies.buddy_user_id": {"$ne": target_user_id}},
                    {
                        "$push": {"buddies": {"buddy_user_id": target_user_id, "created_at": now}},
                        "$set": {"updated_at": now},
                        "$setOnInsert": {"created_at": now},
                    },
                    upsert=True
                )
                # Add current user to target user's buddies if not present
                await user_buddies_col.update_one(
                    {"user_id": target_user_id, "buddies.buddy_user_id": {"$ne": user_id_str}},
                    {
                        "$push": {"buddies": {"buddy_user_id": user_id_str, "created_at": now}},
                        "$set": {"updated_at": now},
                        "$setOnInsert": {"created_at": now},
                    },
                    upsert=True
                )

            # Trigger FOLLOW notification to target user
            sender_details = await db["user_details"].find_one({"user_id": user_id_str})
            sender_name = sender_details.get("full_name") or sender_details.get("username") if sender_details else user.get("email", "").split("@")[0]
            sender_avatar = sender_details.get("profile_picture") if sender_details else None

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=target_user_id,
                notification_type="FOLLOW",
                title="New Follower",
                message=f"{sender_name} started following you.",
                target_id=user_id_str,
                sender_id=user_id_str,
                sender_name=sender_name,
                sender_avatar=sender_avatar,
            )

        followers_count = await follows_col.count_documents({"following_id": target_user_id})
        return {
            "is_following": is_following,
            "followers_count": followers_count,
            "message": message,
        }

    async def toggle_block_user(self, db: AsyncIOMotorDatabase, user: dict, target_user_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        blocks_col = db["user_blocks"]
        follows_col = db["user_follows"]
        users_col = db["users"]

        if user_id_str == target_user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot block yourself.",
            )

        target = await users_col.find_one({"_id": ObjectId(target_user_id)})
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target user not found.",
            )

        existing = await blocks_col.find_one({"blocker_id": user_id_str, "blocked_id": target_user_id})

        if existing:
            await blocks_col.delete_one({"_id": existing["_id"]})
            return {"is_blocked": False, "message": "User unblocked successfully."}
        else:
            new_block = UserBlockModel(blocker_id=user_id_str, blocked_id=target_user_id)
            await blocks_col.insert_one(new_block.model_dump(exclude={"id"}))

            # Automatically remove any follow relationships between the two users
            await follows_col.delete_many({
                "$or": [
                    {"follower_id": user_id_str, "following_id": target_user_id},
                    {"follower_id": target_user_id, "following_id": user_id_str},
                ]
            })

            # Automatically remove buddy relationships from user_buddies document for both users
            now = datetime.now(timezone.utc)
            await db["user_buddies"].update_one(
                {"user_id": user_id_str},
                {"$pull": {"buddies": {"buddy_user_id": target_user_id}}, "$set": {"updated_at": now}}
            )
            await db["user_buddies"].update_one(
                {"user_id": target_user_id},
                {"$pull": {"buddies": {"buddy_user_id": user_id_str}}, "$set": {"updated_at": now}}
            )

            return {"is_blocked": True, "message": "User blocked successfully."}

    async def get_post_reactions(
        self,
        db: AsyncIOMotorDatabase,
        post_id: str,
        reaction_type: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        user_details_col = db["user_details"]
        users_col = db["users"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Dynamically compute exact reaction_counts from post_likes collection at database level
        c_map = {}
        try:
            agg = await likes_col.aggregate([
                {"$match": {"post_id": post_id}},
                {"$group": {"_id": {"$ifNull": ["$reaction_type", "like"]}, "count": {"$sum": 1}}}
            ]).to_list(length=10)
            c_map = {doc["_id"]: doc["count"] for doc in (agg or []) if isinstance(doc, dict) and "_id" in doc}
        except Exception:
            # Fallback for mock environments where aggregate() was not mocked
            try:
                c_map = {
                    "like": await likes_col.count_documents({"post_id": post_id, "$or": [{"reaction_type": "like"}, {"reaction_type": {"$exists": False}}]}),
                    "love": await likes_col.count_documents({"post_id": post_id, "reaction_type": "love"}),
                    "fire": await likes_col.count_documents({"post_id": post_id, "reaction_type": "fire"}),
                    "haha": await likes_col.count_documents({"post_id": post_id, "reaction_type": "haha"}),
                }
            except Exception:
                pass
        like_count = c_map.get("like", 0)
        love_count = c_map.get("love", 0)
        fire_count = c_map.get("fire", 0)
        haha_count = c_map.get("haha", 0)

        reaction_counts = {
            "like": like_count,
            "love": love_count,
            "fire": fire_count,
            "haha": haha_count,
        }
        total_reactions = like_count + love_count + fire_count + haha_count

        query: Dict[str, Any] = {"post_id": post_id}
        if reaction_type and reaction_type.strip():
            r_type = reaction_type.strip().lower()
            allowed = {"like", "love", "fire", "haha"}
            if r_type in allowed:
                query["reaction_type"] = r_type

        total = await likes_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = likes_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        raw_likes = [doc async for doc in cursor]
        user_ids = [doc.get("user_id") for doc in raw_likes if doc.get("user_id")]

        details_map = {}
        users_map = {}
        if user_ids:
            details_docs = await user_details_col.find(
                {"user_id": {"$in": user_ids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1}
            ).to_list(length=len(user_ids))
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            missing_uids = [uid for uid in user_ids if uid not in details_map]
            if missing_uids:
                obj_ids = [ObjectId(uid) for uid in missing_uids if ObjectId.is_valid(uid)]
                if obj_ids:
                    u_docs = await users_col.find({"_id": {"$in": obj_ids}}, {"_id": 1, "email": 1}).to_list(length=len(obj_ids))
                    users_map = {str(u["_id"]): u for u in u_docs}

        items = []
        for doc in raw_likes:
            user_id = doc.get("user_id")
            r_type = doc.get("reaction_type", "like")
            created_at = doc.get("created_at")

            details = details_map.get(user_id)
            if details:
                full_name = details.get("full_name")
                username = details.get("username", "")
                profile_picture = details.get("profile_picture")
            else:
                full_name = None
                profile_picture = None
                u_doc = users_map.get(user_id)
                email_name = u_doc.get("email", "").split("@")[0] if u_doc and u_doc.get("email") else (user_id[:6] if user_id else "user")
                username = email_name

            items.append({
                "user_id": user_id,
                "username": username,
                "full_name": full_name,
                "profile_picture": profile_picture,
                "reaction_type": r_type,
                "created_at": created_at,
            })

        has_more = (skip + len(items)) < total
        return {
            "reaction_counts": reaction_counts,
            "total_reactions": total_reactions,
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def save_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        saved_col = db["saved_posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        post_author_id = post.get("user_id")
        if await self.is_blocked_between(db, user_id_str, post_author_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot save this post because a user block is active.",
            )

        existing = await saved_col.find_one({"user_id": user_id_str, "post_id": post_id})
        if existing:
            return {"is_saved": True, "message": "Post is already saved on your profile."}

        new_saved = SavedPostModel(user_id=user_id_str, post_id=post_id)
        await saved_col.insert_one(new_saved.model_dump(exclude={"id"}))
        return {"is_saved": True, "message": "Post saved to your profile successfully."}

    async def unsave_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        saved_col = db["saved_posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        await saved_col.delete_one({"user_id": user_id_str, "post_id": post_id})
        return {"is_saved": False, "message": "Post removed from your saved posts successfully."}

    async def get_saved_posts(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        saved_col = db["saved_posts"]
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        from app.services.post_service import format_post_doc

        blocked_ids = await self.get_blocked_user_ids(db, user_id_str)

        total_saved_docs = await saved_col.count_documents({"user_id": user_id_str})

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = saved_col.find({"user_id": user_id_str}).sort("created_at", -1).skip(skip).limit(size)
        saved_items = [doc async for doc in cursor]

        post_ids = [doc["post_id"] for doc in saved_items if "post_id" in doc]

        items = []
        valid_obj_ids = []
        for pid in post_ids:
            try:
                valid_obj_ids.append(ObjectId(pid))
            except Exception:
                pass

        if valid_obj_ids:
            post_docs_task = posts_col.find({"_id": {"$in": valid_obj_ids}}).to_list(length=len(valid_obj_ids))
            likes_task = likes_col.find({"post_id": {"$in": post_ids}, "user_id": user_id_str}).to_list(length=len(post_ids))
            shares_task = db["post_shares"].find({"post_id": {"$in": post_ids}, "user_id": user_id_str}, {"post_id": 1}).to_list(length=len(post_ids))

            post_docs, likes_docs, shares_docs = await asyncio.gather(post_docs_task, likes_task, shares_task)

            post_map = {str(d["_id"]): d for d in post_docs if not d.get("is_deleted")}
            liked_map = {d["post_id"]: d.get("reaction_type", "like") for d in likes_docs if "post_id" in d}
            shared_set = {str(d["post_id"]) for d in shares_docs if "post_id" in d}

            for pid in post_ids:
                post_doc = post_map.get(pid)
                if not post_doc:
                    continue
                if post_doc.get("user_id") in blocked_ids:
                    continue

                formatted = format_post_doc(post_doc)
                formatted["is_saved"] = True
                formatted["is_liked"] = pid in liked_map
                formatted["user_reaction"] = liked_map.get(pid)
                formatted["is_shared"] = pid in shared_set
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

        has_more = (skip + len(items)) < total_saved_docs
        return {
            "items": items,
            "total": len(items),
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }


community_service = CommunityService()
