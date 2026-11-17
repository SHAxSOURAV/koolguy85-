import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.admin_notification import AdminNotificationModel
from app.services.onesignal_service import onesignal_service


def format_notification_doc(doc: dict) -> dict:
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

    # Compute deep_link if not explicitly stored
    if not doc.get("deep_link"):
        ntype = doc.get("type")
        uid = doc.get("user_id")
        if ntype == "USER_ONBOARDED" and uid:
            doc["deep_link"] = f"/users/{uid}"
        elif ntype == "VERIFICATION_SUBMITTED":
            data = doc.get("data") or {}
            verif_id = data.get("verification_id")
            doc["deep_link"] = f"/verification/{verif_id}" if verif_id else (f"/users/{uid}?tab=verification" if uid else "/verification")
        elif ntype == "POST_REPORTED":
            data = doc.get("data") or {}
            rep_id = data.get("report_id")
            doc["deep_link"] = f"/reported-posts/{rep_id}" if rep_id else "/reported-posts"
        elif uid:
            doc["deep_link"] = f"/users/{uid}"

    return doc


class AdminNotificationService:
    async def cleanup_seen_notifications_after_72h(self, db: AsyncIOMotorDatabase) -> int:
        """
        Deletes seen (read) admin notifications that were read over 72 hours ago.
        Ensures notifications marked read more than 72 hours ago are cleaned up if not manually deleted.
        """
        try:
            notifications_col = db["admin_notifications"]
            cutoff = datetime.now(timezone.utc) - timedelta(hours=72)
            result = await notifications_col.delete_many({
                "is_read": True,
                "$or": [
                    {"read_at": {"$lte": cutoff}},
                    {"read_at": {"$in": [None, False]}, "updated_at": {"$lte": cutoff}},
                ],
            })
            return result.deleted_count
        except Exception as e:
            print(f"[Warning] Failed to cleanup 72h seen admin notifications: {str(e)}")
            return 0

    async def create_user_onboarded_notification(
        self,
        db: AsyncIOMotorDatabase,
        user_id_str: str,
        full_name: str,
        username: str,
    ) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]

        title = "New User Onboarded"
        message = f"User '{full_name}' ({username}) has successfully completed onboarding."
        deep_link = f"/users/{user_id_str}"
        data = {
            "user_id": user_id_str,
            "full_name": full_name,
            "username": username,
        }

        new_notification = AdminNotificationModel(
            type="USER_ONBOARDED",
            title=title,
            message=message,
            user_id=user_id_str,
            data=data,
            deep_link=deep_link,
            is_read=False,
            read_at=None,
        )

        notif_dict = new_notification.model_dump(exclude={"id"})
        result = await notifications_col.insert_one(notif_dict)
        notif_dict["_id"] = result.inserted_id

        # Trigger OneSignal push notification to admin users if onesignal_id registered
        try:
            users_col = db["users"]
            admin_users = await users_col.find(
                {"role": "Admin", "onesignal_id": {"$exists": True, "$ne": None}},
                {"onesignal_id": 1},
            ).to_list(length=100)
            admin_player_ids = [u["onesignal_id"] for u in admin_users if u.get("onesignal_id")]
            if admin_player_ids:
                asyncio.create_task(
                    onesignal_service.send_notification(
                        player_ids=admin_player_ids,
                        title=title,
                        message=message,
                    )
                )
        except Exception as e:
            print(f"[Warning] Failed to send OneSignal admin push notification: {str(e)}")

        formatted = format_notification_doc(notif_dict)
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "new_admin_notification",
                    "notification": {
                        "id": formatted["id"],
                        "type": formatted.get("type"),
                        "title": formatted.get("title"),
                        "message": formatted.get("message"),
                        "user_id": formatted.get("user_id"),
                        "deep_link": formatted.get("deep_link"),
                        "is_read": formatted.get("is_read", False),
                        "created_at": formatted.get("created_at").isoformat() if formatted.get("created_at") else None,
                    }
                },
                "admin_notifications",
            )
        except Exception:
            pass

        return formatted

    async def create_verification_submitted_notification(
        self,
        db: AsyncIOMotorDatabase,
        user_id_str: str,
        full_name: Optional[str] = None,
        username: Optional[str] = None,
        verification_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]

        display_name = full_name or username or user_id_str[:6]
        title = "New Verification Request"
        message = f"User '{display_name}' has submitted an identity verification request for review."
        deep_link = f"/verification/{verification_id}" if verification_id else f"/users/{user_id_str}?tab=verification"
        data = {
            "user_id": user_id_str,
            "verification_id": verification_id,
            "full_name": full_name,
            "username": username,
        }

        new_notification = AdminNotificationModel(
            type="VERIFICATION_SUBMITTED",
            title=title,
            message=message,
            user_id=user_id_str,
            data=data,
            deep_link=deep_link,
            is_read=False,
            read_at=None,
        )

        notif_dict = new_notification.model_dump(exclude={"id"})
        result = await notifications_col.insert_one(notif_dict)
        notif_dict["_id"] = result.inserted_id

        try:
            users_col = db["users"]
            admin_users = await users_col.find(
                {"role": "Admin", "onesignal_id": {"$exists": True, "$ne": None}},
                {"onesignal_id": 1},
            ).to_list(length=100)
            admin_player_ids = [u["onesignal_id"] for u in admin_users if u.get("onesignal_id")]
            if admin_player_ids:
                await onesignal_service.send_notification(
                    player_ids=admin_player_ids,
                    title=title,
                    message=message,
                )
        except Exception as e:
            print(f"[Warning] Failed to send OneSignal admin push notification: {str(e)}")

        formatted = format_notification_doc(notif_dict)
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "new_admin_notification",
                    "notification": {
                        "id": formatted["id"],
                        "type": formatted.get("type"),
                        "title": formatted.get("title"),
                        "message": formatted.get("message"),
                        "user_id": formatted.get("user_id"),
                        "deep_link": formatted.get("deep_link"),
                        "is_read": formatted.get("is_read", False),
                        "created_at": formatted.get("created_at").isoformat() if formatted.get("created_at") else None,
                    }
                },
                "admin_notifications",
            )
        except Exception:
            pass

        return formatted

    async def create_user_reported_notification(
        self,
        db: AsyncIOMotorDatabase,
        reporter_name: str,
        reported_user_id: str,
        reason: str,
        report_id: Optional[str] = None,
        post_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]
        title = "Post Reported"
        message = f"User '{reporter_name}' reported a post. Reason: {reason}"
        deep_link = f"/reported-posts/{report_id}" if report_id else "/reported-posts"
        data = {
            "reported_user_id": reported_user_id,
            "report_id": report_id,
            "post_id": post_id,
            "reporter_name": reporter_name,
            "reason": reason,
        }

        new_notification = AdminNotificationModel(
            type="POST_REPORTED",
            title=title,
            message=message,
            user_id=reported_user_id,
            data=data,
            deep_link=deep_link,
            is_read=False,
            read_at=None,
        )

        notif_dict = new_notification.model_dump(exclude={"id"})
        result = await notifications_col.insert_one(notif_dict)
        notif_dict["_id"] = result.inserted_id

        formatted = format_notification_doc(notif_dict)
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "new_admin_notification",
                    "notification": {
                        "id": formatted["id"],
                        "type": formatted.get("type"),
                        "title": formatted.get("title"),
                        "message": formatted.get("message"),
                        "user_id": formatted.get("user_id"),
                        "deep_link": formatted.get("deep_link"),
                        "is_read": formatted.get("is_read", False),
                        "created_at": formatted.get("created_at").isoformat() if formatted.get("created_at") else None,
                    }
                },
                "admin_notifications",
            )
        except Exception:
            pass

        return formatted

    async def get_notifications(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        is_read: Optional[bool] = None,
        type: Optional[str] = None,
    ) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]
        query: Dict[str, Any] = {}

        if type and type != "all":
            query["type"] = type

        # Cutoff timestamp for 72 hours ago
        cutoff_72h = datetime.now(timezone.utc) - timedelta(hours=72)

        # Exclude read notifications that are older than 72 hours
        expired_seen_clause = {
            "$and": [
                {"is_read": True},
                {
                    "$or": [
                        {"read_at": {"$lte": cutoff_72h}},
                        {"read_at": {"$in": [None, False]}, "updated_at": {"$lte": cutoff_72h}},
                    ]
                },
            ]
        }

        if is_read is not None:
            query["is_read"] = is_read
            if is_read is True:
                # Only return read notifications that are NOT older than 72 hours
                query["$or"] = [
                    {"read_at": {"$gt": cutoff_72h}},
                    {"read_at": {"$in": [None, False]}, "updated_at": {"$gt": cutoff_72h}},
                ]
        else:
            query["$nor"] = [expired_seen_clause]

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        user_details_col = db["user_details"]
        total_task = notifications_col.count_documents(query)
        unread_task = notifications_col.count_documents({"is_read": False})
        docs_task = notifications_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)

        total, unread_count, raw_docs = await asyncio.gather(total_task, unread_task, docs_task)

        items = []
        if raw_docs:
            formatted_docs = [format_notification_doc(d) for d in raw_docs]
            uids = list({f.get("user_id") for f in formatted_docs if f and f.get("user_id")})

            details_docs = await user_details_col.find(
                {"user_id": {"$in": uids}},
                {
                    "user_id": 1,
                    "full_name": 1,
                    "username": 1,
                    "profile_picture": 1,
                    "city": 1,
                    "state": 1,
                    "experience_label": 1,
                },
            ).to_list(length=len(uids)) if uids else []
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            for formatted in formatted_docs:
                user_id_str = formatted.get("user_id")
                details = details_map.get(user_id_str) if user_id_str else None
                if details:
                    formatted["user_details"] = {
                        "user_id": user_id_str,
                        "full_name": details.get("full_name"),
                        "username": details.get("username"),
                        "profile_picture": details.get("profile_picture"),
                        "city": details.get("city"),
                        "state": details.get("state"),
                        "experience_label": details.get("experience_label"),
                    }
                else:
                    formatted["user_details"] = None
                items.append(formatted)

        # Trigger non-blocking background cleanup of expired seen notifications
        asyncio.create_task(self.cleanup_seen_notifications_after_72h(db))

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "unread_count": unread_count,
            "has_more": has_more,
        }

    async def get_notification_by_id(self, db: AsyncIOMotorDatabase, notification_id: str) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(notification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid notification ID format.",
            )

        notification = await notifications_col.find_one({"_id": obj_id})
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Admin notification not found.",
            )

        # Mark notification as read when clicked/viewed
        if not notification.get("is_read"):
            now = datetime.now(timezone.utc)
            await notifications_col.update_one(
                {"_id": obj_id},
                {"$set": {"is_read": True, "read_at": now, "updated_at": now}}
            )
            notification["is_read"] = True
            notification["read_at"] = now
            notification["updated_at"] = now

        # Fetch associated user details
        user_id_str = notification.get("user_id")
        user_details = await user_details_col.find_one({"user_id": user_id_str})
        if user_details:
            if "_id" in user_details and isinstance(user_details["_id"], ObjectId):
                user_details["_id"] = str(user_details["_id"])
            notification["user_details"] = {
                "user_id": user_id_str,
                "full_name": user_details.get("full_name"),
                "username": user_details.get("username"),
                "profile_picture": user_details.get("profile_picture"),
                "city": user_details.get("city"),
                "state": user_details.get("state"),
                "experience_label": user_details.get("experience_label"),
            }
        else:
            notification["user_details"] = None

        return format_notification_doc(notification)

    async def mark_as_read(self, db: AsyncIOMotorDatabase, notification_id: str) -> Dict[str, Any]:
        notifications_col = db["admin_notifications"]
        try:
            obj_id = ObjectId(notification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid notification ID format.",
            )

        notification = await notifications_col.find_one({"_id": obj_id})
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Admin notification not found.",
            )

        now = datetime.now(timezone.utc)
        await notifications_col.update_one(
            {"_id": obj_id},
            {"$set": {"is_read": True, "read_at": now, "updated_at": now}}
        )
        notification["is_read"] = True
        notification["read_at"] = now
        notification["updated_at"] = now

        return format_notification_doc(notification)

    async def mark_all_as_read(self, db: AsyncIOMotorDatabase) -> Dict[str, str]:
        notifications_col = db["admin_notifications"]
        now = datetime.now(timezone.utc)
        result = await notifications_col.update_many(
            {"is_read": False},
            {"$set": {"is_read": True, "read_at": now, "updated_at": now}}
        )
        return {"message": f"Successfully marked {result.modified_count} notifications as read."}

    async def delete_notification(self, db: AsyncIOMotorDatabase, notification_id: str) -> Dict[str, str]:
        notifications_col = db["admin_notifications"]
        try:
            obj_id = ObjectId(notification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid notification ID format.",
            )

        notification = await notifications_col.find_one({"_id": obj_id})
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Admin notification not found.",
            )

        await notifications_col.delete_one({"_id": obj_id})
        return {"message": "Admin notification deleted successfully."}


async def run_seen_notifications_cleanup_worker(check_interval_seconds: int = 3600) -> None:
    """
    Background worker loop that runs every hour to purge read notifications
    older than 72 hours from the database.
    """
    while True:
        try:
            await asyncio.sleep(check_interval_seconds)
            from app.core.database import get_db
            db = get_db()
            if db is not None:
                await admin_notification_service.cleanup_seen_notifications_after_72h(db)
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[Warning] Seen notifications cleanup worker error: {str(e)}")


admin_notification_service = AdminNotificationService()
