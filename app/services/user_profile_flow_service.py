import asyncio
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

        details = await user_details_col.find_one({"user_id": user_id_str})
        if details:
            full_name = details.get("full_name")
            username = details.get("username", "")
            profile_picture = details.get("profile_picture")
        else:
            full_name = None
            email_name = user.get("email", "").split("@")[0] if user.get("email") else user_id_str[:6]
            username = email_name
            profile_picture = None

        followers_task = follows_col.count_documents({"following_id": user_id_str})
        total_post_task = posts_col.count_documents({"user_id": user_id_str})
        pipeline = [
            {"$match": {"user_id": user_id_str}},
            {"$group": {"_id": None, "total_likes": {"$sum": "$likes_count"}}}
        ]
        agg_task = posts_col.aggregate(pipeline).to_list(length=1)

        reviews_col = db["trip_reviews"]
        host_rev_pipeline = [
            {"$match": {"reviewee_user_id": user_id_str, "review_type": "host"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        buddy_rev_pipeline = [
            {"$match": {"reviewee_user_id": user_id_str, "review_type": "buddy"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        host_task = reviews_col.aggregate(host_rev_pipeline).to_list(length=1)
        buddy_task = reviews_col.aggregate(buddy_rev_pipeline).to_list(length=1)

        followers_count, total_post_count, agg_result, host_res, buddy_res = await asyncio.gather(
            followers_task, total_post_task, agg_task, host_task, buddy_task
        )
        total_reaction_count = agg_result[0]["total_likes"] if agg_result and "total_likes" in agg_result[0] else 0

        host_reviews_count = host_res[0]["total"] if host_res else 0
        host_rating = round(host_res[0]["avg_rating"], 1) if host_res else 0.0
        buddy_reviews_count = buddy_res[0]["total"] if buddy_res else 0
        buddy_rating = round(buddy_res[0]["avg_rating"], 1) if buddy_res else 0.0

        return {
            "username": username,
            "full_name": full_name,
            "profile_picture": profile_picture,
            "followers_count": followers_count,
            "total_post_count": total_post_count,
            "total_reaction_count": max(0, total_reaction_count),
            "host_rating": host_rating,
            "host_reviews_count": host_reviews_count,
            "buddy_rating": buddy_rating,
            "buddy_reviews_count": buddy_reviews_count,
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

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = posts_col.count_documents({"user_id": user_id_str})
        docs_task = posts_col.find({"user_id": user_id_str}).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        author_task = post_service.get_author_summary(db, user_id_str)

        total, docs, author_summary = await asyncio.gather(total_task, docs_task, author_task)

        items = []
        for doc in docs:
            post_id = str(doc["_id"])

            raw_rc = doc.get("reaction_counts", {}) or {}
            counts_map = {
                "like": max(0, int(raw_rc.get("like") or 0)),
                "love": max(0, int(raw_rc.get("love") or 0)),
                "fire": max(0, int(raw_rc.get("fire") or 0)),
                "haha": max(0, int(raw_rc.get("haha") or 0)),
            }
            reaction_count = sum(counts_map.values()) or max(0, int(doc.get("likes_count") or 0))

            active_reactions = [r for r, count in counts_map.items() if count > 0]
            sorted_reactions = sorted(active_reactions, key=lambda r: counts_map[r], reverse=True)
            top_3_reactions = sorted_reactions[:3]

            comment_count = max(0, int(doc.get("comments_count") or 0))
            share_count = max(0, int(doc.get("shares_count") or 0))
            views_count = max(0, int(doc.get("views_count") or 0))

            items.append({
                "id": post_id,
                "user_id": user_id_str,
                "author": author_summary,
                "title": doc.get("title"),
                "images": doc.get("images") or [],
                "city": doc.get("city"),
                "hashtags": doc.get("hashtags") or [],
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
            "images": updated.get("images") or [],
            "city": updated.get("city"),
            "hashtags": updated.get("hashtags") or [],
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
        return await post_service.delete_post(db=db, user=user, post_id=post_id)

    async def get_unread_messages_count(
        self, db: AsyncIOMotorDatabase, user: dict
    ) -> Dict[str, Any]:
        """
        Calculates total count of unread incoming private messages and distinct unread conversations.
        Queries 'user_messages' collection where recipient_id matches, status != 'seen', and message is not deleted.
        """
        user_id_str = str(user.get("_id") or user.get("id") or "").strip()
        if not user_id_str:
            return {
                "have_unread_messages": False,
                "unread_message_count": 0,
                "unread_conversations_count": 0,
            }

        messages_col = db["user_messages"]

        unread_msg_task = messages_col.count_documents({
            "recipient_id": user_id_str,
            "status": {"$ne": "seen"},
            "deleted_for": {"$ne": user_id_str},
        })

        unread_conv_pipeline = [
            {
                "$match": {
                    "recipient_id": user_id_str,
                    "status": {"$ne": "seen"},
                    "deleted_for": {"$ne": user_id_str},
                }
            },
            {"$group": {"_id": "$sender_id"}},
            {"$count": "total_unread"},
        ]
        unread_conv_task = messages_col.aggregate(unread_conv_pipeline).to_list(length=1)

        unread_msg_count, unread_conv_res = await asyncio.gather(unread_msg_task, unread_conv_task)
        unread_conversations_count = unread_conv_res[0]["total_unread"] if unread_conv_res else 0

        msg_count = max(0, int(unread_msg_count))
        conv_count = max(0, int(unread_conversations_count))

        return {
            "have_unread_messages": msg_count > 0,
            "unread_message_count": msg_count,
            "unread_conversations_count": conv_count,
        }

    async def get_unread_notifications_count(
        self, db: AsyncIOMotorDatabase, user: dict
    ) -> Dict[str, Any]:
        """
        Calculates total count of unread in-app bell notifications for the authenticated user.
        Queries 'user_notifications' collection where user_id matches and is_read is False.
        """
        user_id_str = str(user.get("_id") or user.get("id") or "").strip()
        if not user_id_str:
            return {
                "have_unread_notifications": False,
                "unread_notification_count": 0,
            }

        notifications_col = db["user_notifications"]

        unread_count = await notifications_col.count_documents({
            "user_id": user_id_str,
            "is_read": False,
        })

        count = max(0, int(unread_count))
        return {
            "have_unread_notifications": count > 0,
            "unread_notification_count": count,
        }


user_profile_flow_service = UserProfileFlowService()
