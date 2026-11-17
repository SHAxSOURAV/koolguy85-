import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user_notification import UserNotificationModel
from app.services.onesignal_service import onesignal_service
from app.services.trip_datetime_service import localize_datetime

logger = logging.getLogger("user_notification_service")


class NotificationService:
    async def create_and_send_notification(
        self,
        db: AsyncIOMotorDatabase,
        recipient_user_id: str,
        notification_type: str,
        title: str,
        message: str,
        target_id: str,
        comment_id: Optional[str] = None,
        sender_id: Optional[str] = None,
        sender_name: Optional[str] = None,
        sender_avatar: Optional[str] = None,
    ) -> Optional[dict]:
        """Saves in-app bell notification document and sends OneSignal push notification if recipient has onesignal_id."""
        if not recipient_user_id or recipient_user_id == sender_id:
            return None

        notifications_col = db["user_notifications"]
        users_col = db["users"]

        # Deduplication guard for automated lifecycle notifications (avoid duplicate within 10 minutes)
        if notification_type in ("TRIP_REVIEW_PROMPT", "TRIP_REMINDER_24H", "TRIP_REMINDER_2H"):
            ten_mins_ago = datetime.now(timezone.utc) - timedelta(minutes=10)
            existing_notif = await notifications_col.find_one({
                "user_id": recipient_user_id,
                "type": notification_type,
                "target_id": target_id,
                "created_at": {"$gte": ten_mins_ago},
            }, {"_id": 1})
            if existing_notif:
                logger.warning(
                    f"Duplicate {notification_type} notification suppressed for user {recipient_user_id} and target {target_id}"
                )
                return None

        new_notif = UserNotificationModel(
            user_id=recipient_user_id,
            type=notification_type,
            title=title,
            message=message,
            target_id=target_id,
            comment_id=comment_id,
            sender_id=sender_id,
            sender_name=sender_name,
            sender_avatar=sender_avatar,
            is_read=False,
        )

        doc = new_notif.model_dump(exclude={"id"})
        result = await notifications_col.insert_one(doc)
        doc["_id"] = result.inserted_id
        doc["id"] = str(result.inserted_id)

        # Retrieve recipient user document for onesignal_id
        try:
            r_obj_id = ObjectId(recipient_user_id)
            recipient_user = await users_col.find_one({"_id": r_obj_id}, {"onesignal_id": 1})
        except Exception:
            recipient_user = None

        if recipient_user and recipient_user.get("onesignal_id"):
            player_id = recipient_user.get("onesignal_id")
            push_data = {
                "type": notification_type,
                "target_id": target_id,
                "comment_id": comment_id,
                "notification_id": doc["id"],
                "sender_id": sender_id,
                "sender_name": sender_name,
                "sender_avatar": sender_avatar,
            }
            asyncio.create_task(
                onesignal_service.send_notification(
                    player_ids=[player_id],
                    title=title,
                    message=message,
                    data=push_data,
                )
            )

        # Broadcast real-time notification over WebSocket if user is connected
        from app.core.websocket import ws_manager
        from app.services.unread_realtime_service import unread_realtime_service

        formatted_notif = {
            "id": doc["id"],
            "type": doc.get("type"),
            "title": doc.get("title"),
            "message": doc.get("message"),
            "target_id": doc.get("target_id"),
            "comment_id": doc.get("comment_id"),
            "sender_id": doc.get("sender_id"),
            "sender_name": doc.get("sender_name"),
            "sender_avatar": doc.get("sender_avatar"),
            "is_read": doc.get("is_read", False),
            "created_at": doc.get("created_at").isoformat() if doc.get("created_at") else None,
        }
        await ws_manager.send_personal_message(
            {
                "event": "new_notification",
                "notification": formatted_notif,
            },
            recipient_user_id,
        )
        await unread_realtime_service.push_unread_notifications_count(db, recipient_user_id)

        return doc


    async def get_user_notifications(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        notifications_col = db["user_notifications"]

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        unread_task = notifications_col.count_documents({"user_id": user_id_str, "is_read": False})
        total_task = notifications_col.count_documents({"user_id": user_id_str})
        docs_task = notifications_col.find({"user_id": user_id_str}).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)

        unread_count, total, docs = await asyncio.gather(unread_task, total_task, docs_task)

        items = []
        for doc in docs:
            items.append({
                "id": str(doc["_id"]),
                "user_id": doc.get("user_id"),
                "type": doc.get("type"),
                "title": doc.get("title"),
                "message": doc.get("message"),
                "target_id": doc.get("target_id"),
                "comment_id": doc.get("comment_id"),
                "sender_id": doc.get("sender_id"),
                "sender_name": doc.get("sender_name"),
                "sender_avatar": doc.get("sender_avatar"),
                "is_read": doc.get("is_read", False),
                "created_at": localize_datetime(doc.get("created_at"), viewer_tz),
            })

        has_more = (skip + len(items)) < total
        return {
            "unread_count": unread_count,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "items": items,
        }

    async def mark_as_read(self, db: AsyncIOMotorDatabase, user: dict, notification_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        notifications_col = db["user_notifications"]

        try:
            obj_id = ObjectId(notification_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid notification ID format.")

        notif = await notifications_col.find_one({"_id": obj_id, "user_id": user_id_str})
        if not notif:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")

        await notifications_col.update_one(
            {"_id": obj_id},
            {"$set": {"is_read": True, "updated_at": datetime.now(timezone.utc)}},
        )

        try:
            from app.core.websocket import ws_manager
            from app.services.unread_realtime_service import unread_realtime_service
            await ws_manager.send_personal_message(
                {
                    "event": "notification_read",
                    "notification_id": notification_id,
                },
                user_id_str,
            )
            await unread_realtime_service.push_unread_notifications_count(db, user_id_str)
        except Exception:
            pass

        return {"message": "Notification marked as read."}

    async def mark_all_as_read(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        notifications_col = db["user_notifications"]

        await notifications_col.update_many(
            {"user_id": user_id_str, "is_read": False},
            {"$set": {"is_read": True, "updated_at": datetime.now(timezone.utc)}},
        )

        try:
            from app.core.websocket import ws_manager
            from app.services.unread_realtime_service import unread_realtime_service
            await ws_manager.send_personal_message(
                {
                    "event": "all_notifications_read",
                },
                user_id_str,
            )
            await unread_realtime_service.push_unread_notifications_count(db, user_id_str)
        except Exception:
            pass

        return {"message": "All notifications marked as read."}

    async def delete_notification(self, db: AsyncIOMotorDatabase, user: dict, notification_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        notifications_col = db["user_notifications"]

        try:
            obj_id = ObjectId(notification_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid notification ID format.")

        notif = await notifications_col.find_one({"_id": obj_id, "user_id": user_id_str})
        if not notif:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")

        await notifications_col.delete_one({"_id": obj_id})

        try:
            from app.core.websocket import ws_manager
            from app.services.unread_realtime_service import unread_realtime_service
            await ws_manager.send_personal_message(
                {
                    "event": "notification_deleted",
                    "notification_id": notification_id,
                },
                user_id_str,
            )
            await unread_realtime_service.push_unread_notifications_count(db, user_id_str)
        except Exception:
            pass

        return {"message": "Notification deleted successfully."}


notification_service = NotificationService()
