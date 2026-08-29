import random
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.advertisement import AdvertisementClickModel, AdvertisementModel
from app.schemas.advertisement import UpdateAdvertisementJsonRequest
from app.services.s3_service import s3_service


def compute_ad_status(doc: dict, now: Optional[datetime] = None) -> str:
    if not doc.get("is_active", True):
        return "Paused"
    if now is None:
        now = datetime.now(timezone.utc)

    start_date = doc.get("start_date")
    end_date = doc.get("end_date")

    if start_date and start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=timezone.utc)
    if end_date and end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=timezone.utc)

    if start_date and now < start_date:
        return "Scheduled"
    if end_date and now > end_date:
        return "Expired"
    return "Active"


def format_ad_schedule(start_date: datetime, end_date: datetime) -> str:
    if not start_date or not end_date:
        return "Not specified"
    start_str = start_date.strftime("%b %d, %Y")
    end_str = end_date.strftime("%b %d, %Y")
    if start_str == end_str:
        return start_str
    return f"{start_str} - {end_str}"


def format_advertisement_doc(doc: dict, index_offset: int = 1) -> dict:
    now = datetime.now(timezone.utc)
    ad_id = str(doc.get("_id", doc.get("id", "")))
    doc["id"] = ad_id
    doc["serial_no"] = f"{index_offset:02d}"

    start_date = doc.get("start_date") or now
    end_date = doc.get("end_date") or now

    if start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=timezone.utc)
    if end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=timezone.utc)

    doc["start_date"] = start_date
    doc["end_date"] = end_date
    doc["status"] = compute_ad_status(doc, now)
    doc["schedule"] = format_ad_schedule(start_date, end_date)
    doc["is_active"] = bool(doc.get("is_active", True))
    doc["impressions_count"] = max(0, doc.get("impressions_count", 0))
    doc["clicks_count"] = max(0, doc.get("clicks_count", 0))
    doc["created_at"] = doc.get("created_at") or now
    doc["updated_at"] = doc.get("updated_at") or now
    return doc


class AdvertisementService:
    async def create_advertisement(
        self,
        db: AsyncIOMotorDatabase,
        file: UploadFile,
        redirect_url: str,
        start_date: datetime,
        end_date: datetime,
        title: Optional[str] = None,
        current_admin: Optional[dict] = None,
    ) -> Dict[str, Any]:
        ads_col = db["advertisements"]

        if not file or not file.filename:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Banner image file is required.")

        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)

        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Campaign start date must be before or equal to end date.",
            )

        # Upload banner to S3
        file_bytes = await file.read()
        filename = file.filename or "ad_banner.jpg"
        object_name = f"advertisements/{uuid.uuid4().hex[:12]}_{filename}"
        content_type = file.content_type or "image/jpeg"

        try:
            banner_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload advertisement banner to S3: {str(e)}",
            )

        now = datetime.now(timezone.utc)
        admin_id = str(current_admin["_id"]) if current_admin else None

        ad_model = AdvertisementModel(
            title=title.strip() if title else None,
            banner_url=banner_url,
            redirect_url=redirect_url.strip(),
            start_date=start_date,
            end_date=end_date,
            is_active=True,
            is_deleted=False,
            created_by_admin_id=admin_id,
            created_at=now,
            updated_at=now,
        )

        res = await ads_col.insert_one(ad_model.model_dump(exclude={"id"}))
        count = await ads_col.count_documents({"is_deleted": {"$ne": True}})
        created_doc = await ads_col.find_one({"_id": res.inserted_id})
        return format_advertisement_doc(created_doc, index_offset=count)

    async def get_advertisements_admin(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        ads_col = db["advertisements"]
        now = datetime.now(timezone.utc)

        query: Dict[str, Any] = {"is_deleted": {"$ne": True}}

        if search and search.strip():
            s = search.strip()
            query["$or"] = [
                {"title": {"$regex": s, "$options": "i"}},
                {"redirect_url": {"$regex": s, "$options": "i"}},
            ]

        cursor = ads_col.find(query).sort("created_at", -1)
        all_docs = [doc async for doc in cursor]

        # Apply status filtering in memory based on dynamic date calculation
        filtered_docs = []
        for idx, doc in enumerate(all_docs, 1):
            doc_status = compute_ad_status(doc, now)
            if status_filter and status_filter.strip().lower() not in ["all", ""]:
                if doc_status.lower() != status_filter.strip().lower():
                    continue
            filtered_docs.append(doc)

        total = len(filtered_docs)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        paged_docs = filtered_docs[skip : skip + size]
        items = [format_advertisement_doc(doc, index_offset=skip + i + 1) for i, doc in enumerate(paged_docs)]
        has_more = (skip + len(items)) < total

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_advertisement_by_id(self, db: AsyncIOMotorDatabase, ad_id: str) -> Dict[str, Any]:
        ads_col = db["advertisements"]
        clicks_col = db["advertisement_clicks"]
        users_col = db["users"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(ad_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid advertisement ID format.")

        doc = await ads_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertisement not found.")

        # Format standard base fields
        formatted = format_advertisement_doc(doc, index_offset=1)

        # 1. Calculate CTR (Click-Through Rate)
        impressions = formatted["impressions_count"]
        clicks = formatted["clicks_count"]
        ctr_val = round((clicks / impressions) * 100, 2) if impressions > 0 else 0.0
        formatted["ctr"] = ctr_val
        formatted["ctr_display"] = f"{ctr_val:.2f}%"

        # 2. Unique Clicks Calculation
        unique_users = await clicks_col.distinct("user_id", {"advertisement_id": ad_id, "user_id": {"$ne": None}})
        unique_ips = await clicks_col.distinct("ip_address", {"advertisement_id": ad_id, "user_id": None})
        unique_clicks = len(set(unique_users)) + len(set(unique_ips))
        formatted["unique_clicks_count"] = max(unique_clicks, 1 if clicks > 0 else 0)

        # 3. Campaign Duration Metrics
        now = datetime.now(timezone.utc)
        s_date = formatted["start_date"]
        e_date = formatted["end_date"]

        days_total = max(1, (e_date - s_date).days + 1)
        days_elapsed = max(0, min(days_total, (now - s_date).days)) if now >= s_date else 0
        days_remaining = max(0, (e_date - now).days) if now <= e_date else 0

        formatted["days_total"] = days_total
        formatted["days_elapsed"] = days_elapsed
        formatted["days_remaining"] = days_remaining

        # 4. Admin Creator Summary
        admin_uid = doc.get("created_by_admin_id")
        created_by_admin = None
        if admin_uid and ObjectId.is_valid(admin_uid):
            admin_u = await users_col.find_one({"_id": ObjectId(admin_uid)})
            if admin_u:
                admin_ud = await user_details_col.find_one({"user_id": admin_uid})
                created_by_admin = {
                    "admin_id": admin_uid,
                    "email": admin_u.get("email"),
                    "full_name": admin_ud.get("full_name") if admin_ud else "Admin",
                }
        formatted["created_by_admin"] = created_by_admin

        # 5. Recent Click History (Top 20 latest clicks)
        recent_cursor = clicks_col.find({"advertisement_id": ad_id}).sort("clicked_at", -1).limit(20)
        recent_clicks = []
        async for c_doc in recent_cursor:
            c_uid = c_doc.get("user_id")
            u_name = None
            u_avatar = None
            if c_uid:
                ud = await user_details_col.find_one({"user_id": c_uid})
                if ud:
                    u_name = ud.get("full_name") or ud.get("username")
                    u_avatar = ud.get("profile_picture")
                else:
                    u_obj = await users_col.find_one({"_id": ObjectId(c_uid)}) if ObjectId.is_valid(c_uid) else None
                    if u_obj:
                        u_name = u_obj.get("email", "").split("@")[0]

            ip_raw = c_doc.get("ip_address")
            masked_ip = f"{ip_raw.split('.')[0]}.{ip_raw.split('.')[1]}.*.*" if ip_raw and "." in ip_raw else ip_raw

            recent_clicks.append({
                "id": str(c_doc["_id"]),
                "user_id": c_uid,
                "user_name": u_name or "Guest Visitor",
                "user_avatar": u_avatar,
                "ip_address": masked_ip,
                "clicked_at": c_doc.get("clicked_at", now),
            })

        formatted["recent_clicks"] = recent_clicks
        return formatted

    async def update_advertisement(
        self,
        db: AsyncIOMotorDatabase,
        ad_id: str,
        file: Optional[UploadFile] = None,
        redirect_url: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        title: Optional[str] = None,
        is_active: Optional[bool] = None,
        current_admin: Optional[dict] = None,
    ) -> Dict[str, Any]:
        ads_col = db["advertisements"]

        try:
            obj_id = ObjectId(ad_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid advertisement ID format.")

        existing = await ads_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertisement not found.")

        now = datetime.now(timezone.utc)
        updates: Dict[str, Any] = {"updated_at": now}

        if file and file.filename:
            file_bytes = await file.read()
            filename = file.filename or "ad_banner.jpg"
            object_name = f"advertisements/{uuid.uuid4().hex[:12]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            banner_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
            updates["banner_url"] = banner_url

        if redirect_url is not None:
            updates["redirect_url"] = redirect_url.strip()

        if title is not None:
            updates["title"] = title.strip() if title else None

        if is_active is not None:
            updates["is_active"] = is_active

        s_date = start_date or existing.get("start_date")
        e_date = end_date or existing.get("end_date")

        if s_date and s_date.tzinfo is None:
            s_date = s_date.replace(tzinfo=timezone.utc)
        if e_date and e_date.tzinfo is None:
            e_date = e_date.replace(tzinfo=timezone.utc)

        if s_date and e_date and s_date > e_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Start date must be before or equal to end date.",
            )

        if start_date is not None:
            updates["start_date"] = s_date
        if end_date is not None:
            updates["end_date"] = e_date

        await ads_col.update_one({"_id": obj_id}, {"$set": updates})
        updated = await ads_col.find_one({"_id": obj_id})
        return format_advertisement_doc(updated, index_offset=1)

    async def delete_advertisement(self, db: AsyncIOMotorDatabase, ad_id: str, current_admin: Optional[dict] = None) -> Dict[str, Any]:
        ads_col = db["advertisements"]

        try:
            obj_id = ObjectId(ad_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid advertisement ID format.")

        existing = await ads_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertisement not found.")

        now = datetime.now(timezone.utc)
        await ads_col.update_one({"_id": obj_id}, {"$set": {"is_deleted": True, "updated_at": now}})
        return {
            "message": "Advertisement deleted successfully.",
            "advertisement_id": ad_id,
        }

    async def get_active_advertisements(self, db: AsyncIOMotorDatabase) -> List[Dict[str, Any]]:
        ads_col = db["advertisements"]
        now = datetime.now(timezone.utc)

        cursor = ads_col.find({
            "is_deleted": {"$ne": True},
            "is_active": True,
            "start_date": {"$lte": now},
            "end_date": {"$gte": now},
        })
        active_list = []
        async for doc in cursor:
            active_list.append({
                "id": str(doc["_id"]),
                "title": doc.get("title"),
                "banner_url": doc.get("banner_url"),
                "redirect_url": doc.get("redirect_url"),
                "is_sponsored": True,
                "is_advertisement": True,
            })
        return active_list

    async def get_random_active_advertisement(self, db: AsyncIOMotorDatabase) -> Optional[Dict[str, Any]]:
        active_list = await self.get_active_advertisements(db)
        if not active_list:
            return None
        selected = random.choice(active_list)
        # Background increment impressions
        try:
            ads_col = db["advertisements"]
            await ads_col.update_one({"_id": ObjectId(selected["id"])}, {"$inc": {"impressions_count": 1}})
        except Exception:
            pass
        return selected

    async def track_click(
        self,
        db: AsyncIOMotorDatabase,
        ad_id: str,
        user: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        ads_col = db["advertisements"]
        clicks_col = db["advertisement_clicks"]

        try:
            obj_id = ObjectId(ad_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid advertisement ID.")

        # Increment clicks_count
        await ads_col.update_one({"_id": obj_id}, {"$inc": {"clicks_count": 1}})

        # Record detailed click event
        now = datetime.now(timezone.utc)
        user_id_str = str(user["_id"]) if user else None

        click_model = AdvertisementClickModel(
            advertisement_id=ad_id,
            user_id=user_id_str,
            ip_address=ip_address,
            user_agent=user_agent,
            clicked_at=now,
        )
        await clicks_col.insert_one(click_model.model_dump(exclude={"id"}))

        return {"message": "Click recorded successfully.", "advertisement_id": ad_id}


advertisement_service = AdvertisementService()
