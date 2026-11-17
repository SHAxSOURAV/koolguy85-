import asyncio
import io
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from PIL import Image

from app.models.user_message import UserMessageModel
from app.services.s3_service import s3_service
from app.services.notification_service import notification_service
from app.services.trip_datetime_service import localize_datetime

logger = logging.getLogger("user_message_service")


def process_and_resize_image(file_bytes: bytes, max_dim: int = 1080) -> bytes:
    """Converts and resizes uploaded image to maximum 1080px dimension maintaining aspect ratio."""
    try:
        img = Image.open(io.BytesIO(file_bytes))
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        w, h = img.size
        if w > max_dim or h > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        out_buf = io.BytesIO()
        img.save(out_buf, format="JPEG", quality=85)
        return out_buf.getvalue()
    except Exception as e:
        logger.error(f"Image processing failed: {e}")
        return file_bytes


class MessageService:
    async def is_blocked_between(self, db: AsyncIOMotorDatabase, user_id_a: str, user_id_b: str) -> bool:
        blocks_col = db["user_blocks"]
        count = await blocks_col.count_documents({
            "$or": [
                {"blocker_id": user_id_a, "blocked_id": user_id_b},
                {"blocker_id": user_id_b, "blocked_id": user_id_a},
            ]
        })
        return count > 0

    async def get_user_summary(
        self,
        db: AsyncIOMotorDatabase,
        target_user_id: str,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        users_col = db["users"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(target_user_id)
            user_doc = await users_col.find_one({"_id": obj_id})
        except Exception:
            user_doc = None

        if not user_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        details = await user_details_col.find_one({"user_id": target_user_id})
        username = details.get("username") if details and details.get("username") else user_doc.get("email", "").split("@")[0]

        last_active = user_doc.get("last_active_at")
        is_online = False
        if last_active:
            if last_active.tzinfo is None:
                last_active = last_active.replace(tzinfo=timezone.utc)
            is_online = (datetime.now(timezone.utc) - last_active) <= timedelta(minutes=2)

        return {
            "user_id": target_user_id,
            "full_name": details.get("full_name") if details else None,
            "username": username,
            "profile_picture": details.get("profile_picture") if details else None,
            "city": details.get("city") if details else None,
            "state": details.get("state") if details else None,
            "is_online": is_online,
            "last_seen": localize_datetime(last_active, viewer_tz),
        }

    async def ping_presence(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        users_col = db["users"]
        now = datetime.now(timezone.utc)
        await users_col.update_one({"_id": user["_id"]}, {"$set": {"last_active_at": now}})
        return {"is_online": True, "last_seen": now, "message": "Presence updated."}

    async def search_users(
        self,
        db: AsyncIOMotorDatabase,
        current_user: dict,
        query: str,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        current_user_id = str(current_user["_id"])
        user_details_col = db["user_details"]
        users_col = db["users"]

        # Find blocked user IDs
        blocks_col = db["user_blocks"]
        block_cursor = blocks_col.find(
            {"$or": [{"blocker_id": current_user_id}, {"blocked_id": current_user_id}]},
            {"blocker_id": 1, "blocked_id": 1},
        ).limit(1000)
        blocked_ids = set()
        async for b_doc in block_cursor:
            blocked_ids.add(b_doc.get("blocked_id") if b_doc.get("blocker_id") == current_user_id else b_doc.get("blocker_id"))

        q = (query or "").strip().lstrip("@")

        ud_filter: Dict[str, Any] = {"user_id": {"$ne": current_user_id}}
        if blocked_ids:
            ud_filter["user_id"]["$nin"] = list(blocked_ids)
        if q:
            ud_filter["$or"] = [
                {"full_name": {"$regex": q, "$options": "i"}},
                {"username": {"$regex": q, "$options": "i"}},
            ]

        cursor = user_details_col.find(ud_filter, {"user_id": 1}).limit(100)
        matched_uids = []
        async for ud in cursor:
            matched_uids.append(ud.get("user_id"))

        # Also search email prefix in users collection
        if q:
            u_cursor = users_col.find(
                {
                    "email": {"$regex": q, "$options": "i"},
                    "_id": {"$ne": current_user["_id"]},
                },
                {"_id": 1},
            ).limit(100)
            async for udoc in u_cursor:
                uid_str = str(udoc["_id"])
                if uid_str not in blocked_ids and uid_str not in matched_uids:
                    matched_uids.append(uid_str)

        # If no query provided, return non-blocked users (capped at 100)
        if not q and not matched_uids:
            all_u_cursor = users_col.find(
                {"_id": {"$ne": current_user["_id"]}},
                {"_id": 1},
            ).limit(100)
            async for udoc in all_u_cursor:
                uid_str = str(udoc["_id"])
                if uid_str not in blocked_ids and uid_str not in matched_uids:
                    matched_uids.append(uid_str)

        total = len(matched_uids)
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        page_uids = matched_uids[skip : skip + size]

        items = []
        for uid in page_uids:
            try:
                summary = await self.get_user_summary(db, uid, viewer_tz=viewer_tz)
                items.append(summary)
            except Exception:
                pass

        has_more = (skip + len(items)) < total
        return {"items": items, "total": total, "page": page, "size": size, "offset": skip, "has_more": has_more}

    async def send_message(
        self,
        db: AsyncIOMotorDatabase,
        sender: dict,
        recipient_id: str,
        content: Optional[str] = None,
        file: Optional[UploadFile] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        sender_id = str(sender["_id"])

        if sender_id == recipient_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot send a message to yourself.")

        # Check blocking
        if await self.is_blocked_between(db, sender_id, recipient_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot message this user because a block is active.")

        # Verify recipient exists
        try:
            r_obj_id = ObjectId(recipient_id)
            recipient_doc = await db["users"].find_one({"_id": r_obj_id})
        except Exception:
            recipient_doc = None

        if not recipient_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipient user not found.")

        if not content and not file:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message must contain either text content or an image file.")

        image_url = None
        if file:
            file_bytes = await file.read()
            processed_bytes = process_and_resize_image(file_bytes, max_dim=1080)

            ext = "jpg"
            if file.filename and "." in file.filename:
                ext = file.filename.split(".")[-1].lower()
            filename = f"chat_{sender_id}_{int(datetime.now(timezone.utc).timestamp())}.{ext}"

            image_url = s3_service.upload_file(
                file_bytes=processed_bytes,
                object_name=f"chat_images/{filename}",
                content_type="image/jpeg",
            )

        new_msg = UserMessageModel(
            sender_id=sender_id,
            recipient_id=recipient_id,
            content=content.strip() if content else None,
            image_url=image_url,
            status="sent",
        )

        messages_col = db["user_messages"]
        msg_dict = new_msg.model_dump(exclude={"id"})
        res = await messages_col.insert_one(msg_dict)
        msg_id = str(res.inserted_id)

        # Update sender presence (online and last_active_at)
        now_utc = datetime.now(timezone.utc)
        await db["users"].update_one({"_id": sender["_id"]}, {"$set": {"last_active_at": now_utc}})

        # Check if recipient is actively inside the chat with sender
        from app.core.websocket import ws_manager
        is_recipient_in_chat = ws_manager.is_user_in_chat(user_id=recipient_id, other_user_id=sender_id)

        # Trigger notification to recipient only if recipient is NOT actively in this chat
        if not is_recipient_in_chat:
            sender_details = await db["user_details"].find_one({"user_id": sender_id})
            sender_name = sender_details.get("full_name") or sender_details.get("username") if sender_details else sender.get("email", "").split("@")[0]
            sender_avatar = sender_details.get("profile_picture") if sender_details else None

            msg_preview = content.strip() if content else "[Photo]"
            if len(msg_preview) > 50:
                msg_preview = msg_preview[:47] + "..."

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=recipient_id,
                notification_type="MESSAGE",
                title=f"New Message from {sender_name}",
                message=msg_preview,
                target_id=sender_id,
                sender_id=sender_id,
                sender_name=sender_name,
                sender_avatar=sender_avatar,
            )
        else:
            logger.info(
                f"Suppressed push and in-app notification for recipient {recipient_id} - user is actively in chat with {sender_id}"
            )

        created_at_dt = localize_datetime(msg_dict.get("created_at"), viewer_tz)
        updated_at_dt = localize_datetime(msg_dict.get("updated_at"), viewer_tz)

        # Real-time WebSocket delivery to recipient
        msg_response = {
            "id": msg_id,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "content": content.strip() if content else None,
            "image_url": image_url,
            "status": "sent",
            "is_unread": True,
            "created_at": created_at_dt,
            "updated_at": updated_at_dt,
        }

        try:
            from app.core.websocket import ws_manager
            from app.services.unread_realtime_service import unread_realtime_service
            await ws_manager.send_personal_message(
                {
                    "event": "new_message",
                    "message": {
                        "id": msg_id,
                        "sender_id": sender_id,
                        "recipient_id": recipient_id,
                        "content": content.strip() if content else None,
                        "image_url": image_url,
                        "status": "sent",
                        "is_unread": True,
                        "created_at": msg_dict["created_at"].isoformat() if msg_dict.get("created_at") else None,
                        "updated_at": msg_dict["updated_at"].isoformat() if msg_dict.get("updated_at") else None,
                    }
                },
                recipient_id,
            )
            await unread_realtime_service.push_unread_messages_count(db, recipient_id)
        except Exception:
            pass

        return msg_response

    async def get_conversations(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id = str(user["_id"])
        messages_col = db["user_messages"]

        pipeline = [
            {
                "$match": {
                    "$or": [{"sender_id": user_id}, {"recipient_id": user_id}],
                    "deleted_for": {"$ne": user_id},
                }
            },
            {
                "$project": {
                    "other_user_id": {
                        "$cond": [{"$eq": ["$sender_id", user_id]}, "$recipient_id", "$sender_id"]
                    },
                    "created_at": 1,
                }
            },
            {"$group": {"_id": "$other_user_id", "last_message_time": {"$max": "$created_at"}}},
            {"$sort": {"last_message_time": -1}},
        ]

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        facet_pipeline = pipeline + [
            {
                "$facet": {
                    "metadata": [{"$count": "total"}],
                    "data": [{"$skip": skip}, {"$limit": size}],
                }
            }
        ]

        agg_res = await messages_col.aggregate(facet_pipeline).to_list(length=1)
        if agg_res and isinstance(agg_res[0], dict):
            if "data" in agg_res[0]:
                total = agg_res[0]["metadata"][0]["total"] if agg_res[0].get("metadata") else 0
                page_convs = agg_res[0].get("data", [])
            else:
                total = len(agg_res)
                page_convs = agg_res[skip : skip + size]
        else:
            total = 0
            page_convs = []
        other_uids = [c["_id"] for c in page_convs]

        total_unread_conversations = 0
        items = []

        if other_uids:
            other_obj_ids = []
            for uid in other_uids:
                try:
                    other_obj_ids.append(ObjectId(uid))
                except Exception:
                    pass

            users_col = db["users"]
            user_details_col = db["user_details"]

            users_task = users_col.find({"_id": {"$in": other_obj_ids}}).to_list(length=len(other_obj_ids))
            details_task = user_details_col.find({"user_id": {"$in": other_uids}}).to_list(length=len(other_uids))

            unread_pipeline = [
                {
                    "$match": {
                        "sender_id": {"$in": other_uids},
                        "recipient_id": user_id,
                        "status": {"$ne": "seen"},
                        "deleted_for": {"$ne": user_id},
                    }
                },
                {"$group": {"_id": "$sender_id", "unread": {"$sum": 1}}}
            ]
            unread_task = messages_col.aggregate(unread_pipeline).to_list(length=len(other_uids))

            last_msg_tasks = [
                messages_col.find_one(
                    {
                        "$or": [
                            {"sender_id": user_id, "recipient_id": ouid},
                            {"sender_id": ouid, "recipient_id": user_id},
                        ],
                        "deleted_for": {"$ne": user_id},
                    },
                    sort=[("created_at", -1)],
                )
                for ouid in other_uids
            ]

            all_results = await asyncio.gather(users_task, details_task, unread_task, *last_msg_tasks)
            users_docs = all_results[0]
            details_docs = all_results[1]
            unread_docs = all_results[2]
            last_msg_docs = all_results[3:]

            users_map = {str(u["_id"]): u for u in users_docs}
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}
            unread_map = {u["_id"]: u["unread"] for u in unread_docs if "_id" in u}

            now = datetime.now(timezone.utc)
            for i, c in enumerate(page_convs):
                ouid = c["_id"]
                u_doc = users_map.get(ouid, {})
                d_doc = details_map.get(ouid, {})

                unread_cnt = unread_map.get(ouid, 0)
                if unread_cnt > 0:
                    total_unread_conversations += 1

                uname = d_doc.get("username") if d_doc and d_doc.get("username") else (u_doc.get("email", "").split("@")[0] if u_doc.get("email") else f"user_{ouid[:6]}")

                last_active = u_doc.get("last_active_at")
                is_online = False
                if last_active:
                    if last_active.tzinfo is None:
                        last_active = last_active.replace(tzinfo=timezone.utc)
                    is_online = (now - last_active) <= timedelta(minutes=2)

                other_summary = {
                    "user_id": ouid,
                    "full_name": d_doc.get("full_name") if d_doc else None,
                    "username": uname,
                    "profile_picture": d_doc.get("profile_picture") if d_doc else None,
                    "city": d_doc.get("city") if d_doc else None,
                    "state": d_doc.get("state") if d_doc else None,
                    "is_online": is_online,
                    "last_seen": localize_datetime(last_active, viewer_tz),
                }

                last_m_doc = last_msg_docs[i]
                last_msg = None
                if last_m_doc:
                    last_status = last_m_doc.get("status", "sent")
                    last_msg = {
                        "id": str(last_m_doc["_id"]),
                        "sender_id": last_m_doc["sender_id"],
                        "recipient_id": last_m_doc["recipient_id"],
                        "content": last_m_doc.get("content"),
                        "image_url": last_m_doc.get("image_url"),
                        "status": last_status,
                        "is_unread": last_status != "seen",
                        "created_at": localize_datetime(last_m_doc.get("created_at"), viewer_tz),
                        "updated_at": localize_datetime(last_m_doc.get("updated_at"), viewer_tz),
                    }

                items.append({
                    "other_user": other_summary,
                    "last_message": last_msg,
                    "unread_count": unread_cnt,
                    "is_unread": unread_cnt > 0,
                    "updated_at": localize_datetime(c.get("last_message_time"), viewer_tz),
                })

        has_more = (skip + len(items)) < total
        return {
            "total_unread_conversations": total_unread_conversations,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }

    async def get_messages(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        other_user_id: str,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id = str(user["_id"])
        messages_col = db["user_messages"]

        if await self.is_blocked_between(db, user_id, other_user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot view messages with this user because a block is active.")

        # Mark incoming messages as seen
        await messages_col.update_many(
            {"sender_id": other_user_id, "recipient_id": user_id, "status": {"$ne": "seen"}},
            {"$set": {"status": "seen", "updated_at": datetime.now(timezone.utc)}},
        )

        try:
            from app.core.websocket import ws_manager
            ws_manager.set_user_rest_active_chat(user_id, other_user_id)
        except Exception:
            pass

        query = {
            "$or": [
                {"sender_id": user_id, "recipient_id": other_user_id},
                {"sender_id": other_user_id, "recipient_id": user_id},
            ],
            "deleted_for": {"$ne": user_id},
        }

        total = await messages_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = messages_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            msg_st = doc.get("status", "sent")
            items.append({
                "id": str(doc["_id"]),
                "sender_id": doc["sender_id"],
                "recipient_id": doc["recipient_id"],
                "content": doc.get("content"),
                "image_url": doc.get("image_url"),
                "status": msg_st,
                "is_unread": msg_st != "seen",
                "created_at": localize_datetime(doc.get("created_at"), viewer_tz),
                "updated_at": localize_datetime(doc.get("updated_at"), viewer_tz),
            })

        items.reverse()

        unread_count = await messages_col.count_documents({
            "sender_id": other_user_id,
            "recipient_id": user_id,
            "status": {"$ne": "seen"},
            "deleted_for": {"$ne": user_id},
        })

        other_user_summary = await self.get_user_summary(db, other_user_id, viewer_tz=viewer_tz)
        has_more = (skip + len(items)) < total

        return {
            "other_user": other_user_summary,
            "unread_count": unread_count,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }

    async def mark_conversation_seen(self, db: AsyncIOMotorDatabase, user: dict, other_user_id: str) -> Dict[str, str]:
        user_id = str(user["_id"])
        messages_col = db["user_messages"]

        now_utc = datetime.now(timezone.utc)
        await messages_col.update_many(
            {"sender_id": other_user_id, "recipient_id": user_id, "status": {"$ne": "seen"}},
            {"$set": {"status": "seen", "updated_at": now_utc}},
        )
        await db["users"].update_one({"_id": user["_id"]}, {"$set": {"last_active_at": now_utc}})

        try:
            from app.core.websocket import ws_manager
            from app.services.unread_realtime_service import unread_realtime_service
            await ws_manager.send_personal_message(
                {
                    "event": "conversation_read",
                    "read_by_user_id": user_id,
                },
                other_user_id,
            )
            await unread_realtime_service.push_unread_messages_count(db, user_id)
            ws_manager.set_user_rest_active_chat(user_id, other_user_id)
        except Exception:
            pass

        return {"message": "Conversation marked as read."}

    async def delete_conversation(self, db: AsyncIOMotorDatabase, user: dict, other_user_id: str) -> Dict[str, str]:
        user_id = str(user["_id"])
        messages_col = db["user_messages"]

        query = {
            "$or": [
                {"sender_id": user_id, "recipient_id": other_user_id},
                {"sender_id": other_user_id, "recipient_id": user_id},
            ]
        }
        await messages_col.update_many(query, {"$addToSet": {"deleted_for": user_id}})
        try:
            from app.services.unread_realtime_service import unread_realtime_service
            await unread_realtime_service.push_unread_messages_count(db, user_id)
        except Exception:
            pass
        return {"message": "Conversation deleted successfully."}

    async def delete_message(self, db: AsyncIOMotorDatabase, user: dict, message_id: str) -> Dict[str, str]:
        user_id = str(user["_id"])
        messages_col = db["user_messages"]

        try:
            obj_id = ObjectId(message_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid message ID format.")

        msg = await messages_col.find_one({"_id": obj_id})
        if not msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")

        if msg.get("sender_id") != user_id and msg.get("recipient_id") != user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to delete this message.")

        await messages_col.update_one({"_id": obj_id}, {"$addToSet": {"deleted_for": user_id}})
        try:
            from app.services.unread_realtime_service import unread_realtime_service
            await unread_realtime_service.push_unread_messages_count(db, user_id)
        except Exception:
            pass
        return {"message": "Message deleted successfully."}

    async def get_blocked_users(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        user_id = str(user["_id"])
        blocks_col = db["user_blocks"]

        total = await blocks_col.count_documents({"blocker_id": user_id})

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = blocks_col.find({"blocker_id": user_id}).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            blocked_id = doc.get("blocked_id")
            if blocked_id:
                try:
                    summary = await self.get_user_summary(db, blocked_id)
                    items.append({
                        "user_id": blocked_id,
                        "full_name": summary.get("full_name"),
                        "username": summary.get("username"),
                        "profile_picture": summary.get("profile_picture"),
                        "blocked_at": doc.get("created_at"),
                    })
                except Exception:
                    pass

        has_more = (skip + len(items)) < total
        return {
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }


message_service = MessageService()
