from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.post import PostModel
from app.services.post_service import parse_hashtags, post_service


class UserProfileFlowService:
    async def get_user_profile_view_count(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]
        posts_col = db["posts"]
        follows_col = db["user_follows"]
        likes_col = db["post_likes"]

        details = await user_details_col.find_one({"user_id": user_id_str})
        if details:
            full_name = details.get("full_name")
            username = details.get("username", "")
            if username and not username.startswith("@"):
                username = f"@{username}"
            profile_picture = details.get("profile_picture")
        else:
            full_name = None
            email_name = user.get("email", "").split("@")[0] if user.get("email") else user_id_str[:6]
            username = f"@{email_name}"
            profile_picture = None

        followers_count = await follows_col.count_documents({"following_id": user_id_str})
        total_post_count = await posts_col.count_documents({"user_id": user_id_str})

        # Calculate total reactions across all posts of this user
        pipeline = [
            {"$match": {"user_id": user_id_str}},
            {"$group": {"_id": None, "total_likes": {"$sum": "$likes_count"}}}
        ]
        agg_result = await posts_col.aggregate(pipeline).to_list(length=1)
        total_reaction_count = agg_result[0]["total_likes"] if agg_result and "total_likes" in agg_result[0] else 0

        return {
            "username": username,
            "full_name": full_name,
            "profile_picture": profile_picture,
            "followers_count": followers_count,
            "total_post_count": total_post_count,
            "total_reaction_count": max(0, total_reaction_count),
        }

    async def get_user_posts(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        comments_col = db["post_comments"]

        total = await posts_col.count_documents({"user_id": user_id_str})

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = posts_col.find({"user_id": user_id_str}).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            post_id = str(doc["_id"])
            doc["id"] = post_id
            doc["_id"] = post_id

            # Calculate live reaction counts for accuracy
            like_count = await likes_col.count_documents({"post_id": post_id, "$or": [{"reaction_type": "like"}, {"reaction_type": {"$exists": False}}]})
            love_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "love"})
            fire_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "fire"})
            haha_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "haha"})

            counts_map = {
                "like": like_count,
                "love": love_count,
                "fire": fire_count,
                "haha": haha_count,
            }
            reaction_count = sum(counts_map.values())

            # Top 3 reactions sorted by count descending (only if count > 0)
            active_reactions = [r for r, count in counts_map.items() if count > 0]
            sorted_reactions = sorted(active_reactions, key=lambda r: counts_map[r], reverse=True)
            top_3_reactions = sorted_reactions[:3]

            comment_count = await comments_col.count_documents({"post_id": post_id})
            share_count = max(0, doc.get("shares_count", 0))
            views_count = max(0, doc.get("views_count", 0))

            author_summary = await post_service.get_author_summary(db, user_id_str)

            items.append({
                "id": post_id,
                "user_id": user_id_str,
                "author": author_summary,
                "title": doc.get("title", ""),
                "images": doc.get("images", []),
                "city": doc.get("city"),
                "hashtags": doc.get("hashtags", []),
                "reaction_count": reaction_count,
                "top_3_reactions": top_3_reactions,
                "reaction_counts": counts_map,
                "comment_count": comment_count,
                "share_count": share_count,
                "views_count": views_count,
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at"),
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

    async def create_user_post(self, db: AsyncIOMotorDatabase, user: dict, payload: Any) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]

        author_summary = await post_service.get_author_summary(db, user_id_str)
        cleaned_hashtags = parse_hashtags(payload.hashtags)

        new_post = PostModel(
            user_id=user_id_str,
            author=author_summary,
            title=payload.title,
            images=payload.images or [],
            city=payload.city.strip() if payload.city else None,
            hashtags=cleaned_hashtags,
        )

        doc_to_insert = new_post.model_dump(exclude={"id"})
        result = await posts_col.insert_one(doc_to_insert)
        post_id = str(result.inserted_id)

        return {
            "id": post_id,
            "user_id": user_id_str,
            "author": author_summary,
            "title": payload.title,
            "images": payload.images or [],
            "city": payload.city.strip() if payload.city else None,
            "hashtags": cleaned_hashtags,
            "reaction_count": 0,
            "top_3_reactions": [],
            "reaction_counts": {"like": 0, "love": 0, "fire": 0, "haha": 0},
            "comment_count": 0,
            "share_count": 0,
            "views_count": 0,
            "created_at": doc_to_insert["created_at"],
            "updated_at": doc_to_insert["updated_at"],
        }

    async def update_user_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str, payload: Any) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        comments_col = db["post_comments"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        existing = await posts_col.find_one({"_id": obj_id})
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        if existing.get("user_id") != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only edit your own posts.",
            )

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}

        if payload.title is not None:
            update_fields["title"] = payload.title
        if payload.images is not None:
            update_fields["images"] = payload.images
        if payload.city is not None:
            update_fields["city"] = payload.city.strip() if payload.city else None
        if payload.hashtags is not None:
            update_fields["hashtags"] = parse_hashtags(payload.hashtags)

        await posts_col.update_one({"_id": obj_id}, {"$set": update_fields})
        updated = await posts_col.find_one({"_id": obj_id})

        # Calculate reaction stats
        like_count = await likes_col.count_documents({"post_id": post_id, "$or": [{"reaction_type": "like"}, {"reaction_type": {"$exists": False}}]})
        love_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "love"})
        fire_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "fire"})
        haha_count = await likes_col.count_documents({"post_id": post_id, "reaction_type": "haha"})

        counts_map = {
            "like": like_count,
            "love": love_count,
            "fire": fire_count,
            "haha": haha_count,
        }
        reaction_count = sum(counts_map.values())
        active_reactions = [r for r, count in counts_map.items() if count > 0]
        sorted_reactions = sorted(active_reactions, key=lambda r: counts_map[r], reverse=True)
        top_3_reactions = sorted_reactions[:3]

        comment_count = await comments_col.count_documents({"post_id": post_id})
        author_summary = await post_service.get_author_summary(db, user_id_str)

        return {
            "id": post_id,
            "user_id": user_id_str,
            "author": author_summary,
            "title": updated.get("title"),
            "images": updated.get("images", []),
            "city": updated.get("city"),
            "hashtags": updated.get("hashtags", []),
            "reaction_count": reaction_count,
            "top_3_reactions": top_3_reactions,
            "reaction_counts": counts_map,
            "comment_count": comment_count,
            "share_count": max(0, updated.get("shares_count", 0)),
            "views_count": max(0, updated.get("views_count", 0)),
            "created_at": updated.get("created_at"),
            "updated_at": updated.get("updated_at"),
        }

    async def delete_user_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        is_admin = user.get("role") == "admin"
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        comments_col = db["post_comments"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        existing = await posts_col.find_one({"_id": obj_id})
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        if not is_admin and existing.get("user_id") != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete your own posts.",
            )

        await posts_col.delete_one({"_id": obj_id})
        await likes_col.delete_many({"post_id": post_id})
        await comments_col.delete_many({"post_id": post_id})
        await db["saved_posts"].delete_many({"post_id": post_id})
        await db["post_shares"].delete_many({"post_id": post_id})
        await db["user_hidden_posts"].delete_many({"post_id": post_id})
        await db["post_reports"].delete_many({"post_id": post_id})

        return {"message": "Post deleted successfully."}


user_profile_flow_service = UserProfileFlowService()
