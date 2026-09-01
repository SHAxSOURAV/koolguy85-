from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.post_report import PostReportModel
from app.schemas.post_report import (
    AdminBanUserFromReportRequest,
    AdminDeletePostFromReportRequest,
    AdminHidePostFromReportRequest,
    AdminResolveReportRequest,
    CreatePostReportRequest,
)
from app.services.admin_notification_service import admin_notification_service


class PostReportService:
    async def report_post(
        self,
        db: AsyncIOMotorDatabase,
        current_user: dict,
        post_id: str,
        payload: CreatePostReportRequest,
    ) -> Dict[str, Any]:
        user_id = str(current_user["_id"])
        posts_col = db["posts"]
        reports_col = db["post_reports"]

        try:
            post_obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid post ID format.")

        post_doc = await posts_col.find_one({"_id": post_obj_id, "is_deleted": {"$ne": True}})
        if not post_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found or has been removed.")

        post_owner_id = str(post_doc.get("user_id", ""))
        if post_owner_id == user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot report your own post.",
            )

        # Check if already reported by this user with pending status
        existing_report = await reports_col.find_one({
            "post_id": post_id,
            "reporter_user_id": user_id,
            "status": "pending",
        })
        if existing_report:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already submitted a report for this post. Our moderation team is reviewing it.",
            )

        now = datetime.now(timezone.utc)
        report_model = PostReportModel(
            post_id=post_id,
            reporter_user_id=user_id,
            post_owner_id=post_owner_id,
            reason=payload.reason.strip(),
            description=payload.description.strip() if payload.description else None,
            status="pending",
            created_at=now,
            updated_at=now,
        )

        rep_dict = report_model.model_dump(exclude={"id"})
        insert_res = await reports_col.insert_one(rep_dict)
        report_id = str(insert_res.inserted_id)

        # Update post report flag & counter
        await posts_col.update_one(
            {"_id": post_obj_id},
            {"$inc": {"report_count": 1}, "$set": {"is_reported": True, "updated_at": now}},
        )

        # Trigger admin notification
        try:
            reporter_name = current_user.get("email", "").split("@")[0]
            user_details_col = db["user_details"]
            ud = await user_details_col.find_one({"user_id": user_id})
            if ud and ud.get("full_name"):
                reporter_name = ud.get("full_name")
            await admin_notification_service.create_user_reported_notification(
                db=db,
                reporter_name=reporter_name,
                reported_user_id=post_owner_id,
                reason=payload.reason.strip(),
            )
        except Exception:
            pass

        return {
            "message": "Thank you. Your report has been received and will be reviewed by our moderation team.",
            "report_id": report_id,
            "status": "pending",
        }

    async def get_reported_posts(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        reports_col = db["post_reports"]
        posts_col = db["posts"]
        user_details_col = db["user_details"]
        users_col = db["users"]

        query: Dict[str, Any] = {}
        if status_filter and status_filter.strip().lower() not in ["all", ""]:
            query["status"] = status_filter.strip().lower()

        if search and search.strip():
            s = search.strip()
            # Find matching user IDs
            matched_uds = user_details_col.find({
                "$or": [
                    {"full_name": {"$regex": s, "$options": "i"}},
                    {"username": {"$regex": s, "$options": "i"}},
                ]
            })
            matched_uids = [ud.get("user_id") async for ud in matched_uds]

            # Find matching posts
            matched_posts = posts_col.find({"title": {"$regex": s, "$options": "i"}})
            matched_post_ids = [str(p["_id"]) async for p in matched_posts]

            or_clauses: List[Dict[str, Any]] = [
                {"reason": {"$regex": s, "$options": "i"}},
                {"description": {"$regex": s, "$options": "i"}},
            ]
            if matched_uids:
                or_clauses.append({"reporter_user_id": {"$in": matched_uids}})
                or_clauses.append({"post_owner_id": {"$in": matched_uids}})
            if matched_post_ids:
                or_clauses.append({"post_id": {"$in": matched_post_ids}})

            query["$or"] = or_clauses

        total = await reports_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = reports_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items: List[Dict[str, Any]] = []

        async for doc in cursor:
            report_id = str(doc["_id"])
            post_id = doc.get("post_id", "")
            reporter_uid = doc.get("reporter_user_id", "")
            owner_uid = doc.get("post_owner_id", "")

            # Fetch reporter profile
            reporter_ud = await user_details_col.find_one({"user_id": reporter_uid})
            reporter_u = await users_col.find_one({"_id": ObjectId(reporter_uid)}) if ObjectId.is_valid(reporter_uid) else None
            reporter_name = reporter_ud.get("full_name") if reporter_ud else (reporter_u.get("email", "").split("@")[0] if reporter_u else "User")
            reporter_username = reporter_ud.get("username") if reporter_ud else None
            reporter_avatar = reporter_ud.get("profile_picture") if reporter_ud else None

            # Fetch post owner profile
            owner_ud = await user_details_col.find_one({"user_id": owner_uid})
            owner_u = await users_col.find_one({"_id": ObjectId(owner_uid)}) if ObjectId.is_valid(owner_uid) else None
            post_owner_name = owner_ud.get("full_name") if owner_ud else (owner_u.get("email", "").split("@")[0] if owner_u else "Author")
            post_owner_username = owner_ud.get("username") if owner_ud else None
            post_owner_avatar = owner_ud.get("profile_picture") if owner_ud else None
            is_owner_blocked = bool(owner_u.get("is_blocked", False)) if owner_u else False
            owner_blocked_reason = owner_u.get("blocked_reason") if owner_u else None
            owner_blocked_until = owner_u.get("blocked_until") if owner_u else None

            # Fetch post snippet
            post_doc = await posts_col.find_one({"_id": ObjectId(post_id)}) if ObjectId.is_valid(post_id) else None
            post_title = post_doc.get("title") if post_doc else None
            post_images = post_doc.get("images", []) if post_doc else []
            post_image_url = post_images[0] if post_images else None
            is_post_hidden = bool(post_doc.get("is_hidden", False)) if post_doc else False
            is_post_deleted = bool(post_doc.get("is_deleted", False)) if post_doc else False

            created_dt = doc.get("created_at") or datetime.now(timezone.utc)
            reported_on_str = created_dt.strftime("%b %d, %Y")
            status_str = str(doc.get("status", "pending")).capitalize()

            items.append({
                "id": report_id,
                "post_id": post_id,
                "post_title": post_title,
                "post_image_url": post_image_url,
                "post_owner_id": owner_uid,
                "post_owner_name": post_owner_name,
                "post_owner_username": post_owner_username,
                "post_owner_avatar": post_owner_avatar,
                "is_owner_blocked": is_owner_blocked,
                "owner_blocked_reason": owner_blocked_reason,
                "owner_blocked_until": owner_blocked_until,
                "reporter_id": reporter_uid,
                "reporter_name": reporter_name,
                "reporter_username": reporter_username,
                "reporter_avatar": reporter_avatar,
                "report_type": doc.get("reason", "Inappropriate Content"),
                "description": doc.get("description"),
                "reported_on": reported_on_str,
                "created_at": created_dt,
                "status": status_str,
                "action_taken": doc.get("action_taken"),
                "is_post_hidden": is_post_hidden,
                "is_post_deleted": is_post_deleted,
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

    async def get_reported_post_detail(self, db: AsyncIOMotorDatabase, report_id: str) -> Dict[str, Any]:
        reports_col = db["post_reports"]
        posts_col = db["posts"]

        try:
            rep_obj_id = ObjectId(report_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report ID format.")

        report_doc = await reports_col.find_one({"_id": rep_obj_id})
        if not report_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

        # Re-use item mapping
        list_res = await self.get_reported_posts(db=db, page=1, size=1, search=None)
        # Find single mapped item
        post_id = report_doc.get("post_id", "")
        post_doc = await posts_col.find_one({"_id": ObjectId(post_id)}) if ObjectId.is_valid(post_id) else None

        reports_count = await reports_col.count_documents({"post_id": post_id})

        # Fetch basic mapped report
        all_single = await self.get_reported_posts(db=db, page=1, size=10, search=None)
        report_item = next((item for item in all_single["items"] if item["id"] == report_id), None)
        if not report_item:
            report_item = (await self.get_reported_posts(db=db, page=1, size=100))["items"][0]

        return {
            "report": report_item,
            "post_details": {
                "id": str(post_doc["_id"]),
                "title": post_doc.get("title"),
                "images": post_doc.get("images", []),
                "city": post_doc.get("city"),
                "hashtags": post_doc.get("hashtags", []),
                "likes_count": max(0, int(post_doc.get("likes_count") or 0)),
                "comments_count": max(0, int(post_doc.get("comments_count") or 0)),
                "views_count": max(0, int(post_doc.get("views_count") or 0)),
                "is_hidden": bool(post_doc.get("is_hidden", False)),
                "is_deleted": bool(post_doc.get("is_deleted", False)),
                "created_at": post_doc.get("created_at"),
            } if post_doc else None,
            "all_reports_on_post_count": reports_count,
        }

    async def ban_user_from_report(
        self,
        db: AsyncIOMotorDatabase,
        report_id: str,
        payload: AdminBanUserFromReportRequest,
        current_admin: dict,
    ) -> Dict[str, Any]:
        reports_col = db["post_reports"]
        users_col = db["users"]

        try:
            rep_obj_id = ObjectId(report_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report ID format.")

        report = await reports_col.find_one({"_id": rep_obj_id})
        if not report:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

        owner_uid = report.get("post_owner_id")
        if not owner_uid or not ObjectId.is_valid(owner_uid):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid post author ID.")

        owner_user = await users_col.find_one({"_id": ObjectId(owner_uid)})
        if not owner_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post author account not found.")

        if str(owner_user.get("role", "")).lower() == "admin":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin accounts cannot be banned.")

        now = datetime.now(timezone.utc)
        clean_reason = payload.reason.strip()
        days = payload.days

        blocked_until: Optional[datetime] = None
        if days and days > 0:
            blocked_until = now + timedelta(days=days)
            action_desc = f"Author suspended for {days} days: {clean_reason}"
        else:
            action_desc = f"Author permanently banned: {clean_reason}"

        # Update user in users collection
        await users_col.update_one(
            {"_id": ObjectId(owner_uid)},
            {"$set": {
                "is_blocked": True,
                "blocked_reason": clean_reason,
                "blocked_until": blocked_until,
                "blocked_days": days,
                "updated_at": now,
            }},
        )

        # Mark report resolved
        await reports_col.update_one(
            {"_id": rep_obj_id},
            {"$set": {
                "status": "resolved",
                "action_taken": action_desc,
                "resolved_at": now,
                "resolved_by_admin_id": str(current_admin["_id"]),
                "updated_at": now,
            }},
        )

        return {
            "message": f"User account has been banned successfully ({'Temporary: ' + str(days) + ' days' if days else 'Permanent'}).",
            "report_id": report_id,
            "user_id": owner_uid,
            "is_blocked": True,
            "blocked_days": days,
            "blocked_until": blocked_until,
            "status": "Resolved",
            "action_taken": action_desc,
        }

    async def delete_post_from_report(
        self,
        db: AsyncIOMotorDatabase,
        report_id: str,
        payload: AdminDeletePostFromReportRequest,
        current_admin: dict,
    ) -> Dict[str, Any]:
        reports_col = db["post_reports"]
        posts_col = db["posts"]

        try:
            rep_obj_id = ObjectId(report_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report ID format.")

        report = await reports_col.find_one({"_id": rep_obj_id})
        if not report:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

        post_id = report.get("post_id")
        if not post_id or not ObjectId.is_valid(post_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid post ID on report.")

        now = datetime.now(timezone.utc)
        clean_reason = payload.reason.strip() if payload.reason else "Violated community standards"
        action_desc = f"Post removed by admin: {clean_reason}"

        # Mark post deleted in posts collection
        await posts_col.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": {
                "is_deleted": True,
                "deleted_reason": clean_reason,
                "deleted_at": now,
                "updated_at": now,
            }},
        )

        # Mark report resolved
        await reports_col.update_one(
            {"_id": rep_obj_id},
            {"$set": {
                "status": "resolved",
                "action_taken": action_desc,
                "resolved_at": now,
                "resolved_by_admin_id": str(current_admin["_id"]),
                "updated_at": now,
            }},
        )

        return {
            "message": "Post removed from platform and report marked as resolved.",
            "report_id": report_id,
            "post_id": post_id,
            "is_deleted": True,
            "status": "Resolved",
            "action_taken": action_desc,
        }

    async def hide_post_from_report(
        self,
        db: AsyncIOMotorDatabase,
        report_id: str,
        payload: AdminHidePostFromReportRequest,
        current_admin: dict,
    ) -> Dict[str, Any]:
        reports_col = db["post_reports"]
        posts_col = db["posts"]

        try:
            rep_obj_id = ObjectId(report_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report ID format.")

        report = await reports_col.find_one({"_id": rep_obj_id})
        if not report:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

        post_id = report.get("post_id")
        if not post_id or not ObjectId.is_valid(post_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid post ID on report.")

        now = datetime.now(timezone.utc)
        is_hidden = payload.is_hidden
        clean_reason = payload.reason.strip() if payload.reason else "Hidden by admin during review"
        action_desc = f"Post hidden by admin: {clean_reason}" if is_hidden else "Post unhidden by admin"

        # Update post in posts collection
        await posts_col.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": {
                "is_hidden": is_hidden,
                "hidden_reason": clean_reason if is_hidden else None,
                "updated_at": now,
            }},
        )

        # Mark report resolved if hidden
        if is_hidden:
            await reports_col.update_one(
                {"_id": rep_obj_id},
                {"$set": {
                    "status": "resolved",
                    "action_taken": action_desc,
                    "resolved_at": now,
                    "resolved_by_admin_id": str(current_admin["_id"]),
                    "updated_at": now,
                }},
            )

        return {
            "message": f"Post {'hidden from community feed (visible only to author)' if is_hidden else 'unhidden back to community feed'}.",
            "report_id": report_id,
            "post_id": post_id,
            "is_hidden": is_hidden,
            "status": "Resolved" if is_hidden else report.get("status", "pending").capitalize(),
            "action_taken": action_desc,
        }

    async def resolve_report(
        self,
        db: AsyncIOMotorDatabase,
        report_id: str,
        payload: AdminResolveReportRequest,
        current_admin: Optional[dict] = None,
    ) -> Dict[str, Any]:
        reports_col = db["post_reports"]

        try:
            rep_obj_id = ObjectId(report_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report ID format.")

        existing = await reports_col.find_one({"_id": rep_obj_id})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

        now = datetime.now(timezone.utc)
        status_val = payload.status.strip().lower()
        if status_val not in ["resolved", "dismissed"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be 'resolved' or 'dismissed'.")

        admin_id = str(current_admin["_id"]) if current_admin else None

        await reports_col.update_one(
            {"_id": rep_obj_id},
            {"$set": {
                "status": status_val,
                "action_taken": payload.action_taken,
                "resolved_at": now,
                "resolved_by_admin_id": admin_id,
                "updated_at": now,
            }}
        )

        return {
            "message": f"Report marked as {status_val}.",
            "report_id": report_id,
            "status": status_val.capitalize(),
            "action_taken": payload.action_taken,
        }


post_report_service = PostReportService()
