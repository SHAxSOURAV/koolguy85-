import asyncio
import logging
from typing import Any, Dict, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.websocket import ws_manager

logger = logging.getLogger("unread_realtime_service")


class UnreadRealtimeService:
    """
    Dedicated modular service for computing and streaming real-time unread
    counters (bell notifications, direct chat messages, and active conversations)
    across WebSocket channels.
    """

    async def calculate_unread_notifications(
        self, db: AsyncIOMotorDatabase, user_id: str
    ) -> Dict[str, Any]:
        """
        Computes current unread bell notifications for a given user.
        Queries the 'user_notifications' collection.
        """
        user_id_str = str(user_id or "").strip()
        if not user_id_str:
            return {
                "have_unread_notifications": False,
                "unread_notification_count": 0,
            }

        try:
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
        except Exception as e:
            logger.error(f"Error calculating unread notifications for {user_id_str}: {e}")
            return {
                "have_unread_notifications": False,
                "unread_notification_count": 0,
            }

    async def calculate_unread_messages(
        self, db: AsyncIOMotorDatabase, user_id: str
    ) -> Dict[str, Any]:
        """
        Computes current unread private messages and distinct unread conversations.
        Queries the 'user_messages' collection.
        """
        user_id_str = str(user_id or "").strip()
        if not user_id_str:
            return {
                "have_unread_messages": False,
                "unread_message_count": 0,
                "unread_conversations_count": 0,
            }

        try:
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

            unread_msg_count, unread_conv_res = await asyncio.gather(
                unread_msg_task, unread_conv_task
            )
            unread_conversations_count = (
                unread_conv_res[0]["total_unread"] if unread_conv_res else 0
            )

            msg_count = max(0, int(unread_msg_count))
            conv_count = max(0, int(unread_conversations_count))

            return {
                "have_unread_messages": msg_count > 0,
                "unread_message_count": msg_count,
                "unread_conversations_count": conv_count,
            }
        except Exception as e:
            logger.error(f"Error calculating unread messages for {user_id_str}: {e}")
            return {
                "have_unread_messages": False,
                "unread_message_count": 0,
                "unread_conversations_count": 0,
            }

    async def push_unread_notifications_count(
        self, db: AsyncIOMotorDatabase, user_id: str
    ) -> Dict[str, Any]:
        """
        Calculates and emits real-time unread notifications count to all active sockets of user_id.
        Event name: 'unread_notifications_count'
        """
        user_id_str = str(user_id or "").strip()
        if not user_id_str:
            return {
                "event": "unread_notifications_count",
                "have_unread_notifications": False,
                "unread_notification_count": 0,
                "data": {
                    "have_unread_notifications": False,
                    "unread_notification_count": 0,
                },
            }

        counts = await self.calculate_unread_notifications(db, user_id_str)
        payload = {
            "event": "unread_notifications_count",
            "have_unread_notifications": counts["have_unread_notifications"],
            "unread_notification_count": counts["unread_notification_count"],
            "data": counts,
        }

        try:
            await ws_manager.send_personal_message(payload, user_id_str)
        except Exception as e:
            logger.warning(f"Failed to push unread notifications count to {user_id_str}: {e}")

        return payload

    async def push_unread_messages_count(
        self, db: AsyncIOMotorDatabase, user_id: str
    ) -> Dict[str, Any]:
        """
        Calculates and emits real-time unread messages count to all active sockets of user_id.
        Event name: 'unread_messages_count'
        """
        user_id_str = str(user_id or "").strip()
        if not user_id_str:
            return {
                "event": "unread_messages_count",
                "have_unread_messages": False,
                "unread_message_count": 0,
                "unread_conversations_count": 0,
                "data": {
                    "have_unread_messages": False,
                    "unread_message_count": 0,
                    "unread_conversations_count": 0,
                },
            }

        counts = await self.calculate_unread_messages(db, user_id_str)
        payload = {
            "event": "unread_messages_count",
            "have_unread_messages": counts["have_unread_messages"],
            "unread_message_count": counts["unread_message_count"],
            "unread_conversations_count": counts["unread_conversations_count"],
            "data": counts,
        }

        try:
            await ws_manager.send_personal_message(payload, user_id_str)
        except Exception as e:
            logger.warning(f"Failed to push unread messages count to {user_id_str}: {e}")

        return payload

    async def push_all_unread_counts(
        self, db: AsyncIOMotorDatabase, user_id: str
    ) -> Dict[str, Any]:
        """
        Concurrently pushes both unread notifications and unread messages counters to user_id.
        """
        user_id_str = str(user_id or "").strip()
        if not user_id_str:
            return {}

        notif_task = self.push_unread_notifications_count(db, user_id_str)
        msg_task = self.push_unread_messages_count(db, user_id_str)
        notif_payload, msg_payload = await asyncio.gather(notif_task, msg_task)

        # Also emit a consolidated event for clients that prefer a single event handler
        combined_payload = {
            "event": "unread_counts",
            "notifications": notif_payload.get("data"),
            "messages": msg_payload.get("data"),
            "data": {
                "notifications": notif_payload.get("data"),
                "messages": msg_payload.get("data"),
            },
        }

        try:
            await ws_manager.send_personal_message(combined_payload, user_id_str)
        except Exception as e:
            logger.warning(f"Failed to push combined unread counts to {user_id_str}: {e}")

        return combined_payload


unread_realtime_service = UnreadRealtimeService()
