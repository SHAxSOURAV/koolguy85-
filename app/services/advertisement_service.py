import asyncio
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
    _active_ads_cache: Optional[List[Dict[str, Any]]] = None
    _active_ads_cache_time: Optional[datetime] = None
    _CACHE_TTL_SECONDS: int = 60

    def invalidate_cache(self) -> None:
        """Invalidates in-memory active advertisements cache."""
        self._active_ads_cache = None
        self._active_ads_cache_time = None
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
        self.invalidate_cache()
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
        filter_conditions = []

        if search and search.strip():
            s = search.strip()
            filter_conditions.append({
                "$or": [
                    {"title": {"$regex": s, "$options": "i"}},
                    {"redirect_url": {"$regex": s, "$options": "i"}},
                ]
            })

        if status_filter and status_filter.strip().lower() not in ["all", ""]:
            sf = status_filter.strip().lower()
            if sf == "paused":
                filter_conditions.append({"is_active": False})
            elif sf == "scheduled":
                filter_conditions.append({"is_active": {"$ne": False}, "start_date": {"$gt": now}})
            elif sf == "expired":
                filter_conditions.append({"is_active": {"$ne": False}, "end_date": {"$lt": now}})
            elif sf == "active":
                filter_conditions.append({
                    "is_active": {"$ne": False},
                    "$and": [
                        {"$or": [{"start_date": None}, {"start_date": {"$lte": now}}]},
                        {"$or": [{"end_date": None}, {"end_date": {"$gte": now}}]},
                    ]
                })

        if filter_conditions:
            query["$and"] = filter_conditions

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        if skip == 0:
            raw_docs = await ads_col.find(query).sort("created_at", -1).limit(size + 1).to_list(length=size + 1)
            if len(raw_docs) <= size:
                paged_docs = raw_docs
                total = len(paged_docs)
                has_more = False
            else:
                paged_docs = raw_docs[:size]
                has_more = True
                total = await ads_col.count_documents(query)
        else:
            total_task = ads_col.count_documents(query)
            docs_task = ads_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
            total, paged_docs = await asyncio.gather(total_task, docs_task)
            if total == 0 and paged_docs:
                total = len(paged_docs)
            has_more = (skip + len(paged_docs)) < total

        items = [format_advertisement_doc(doc, index_offset=skip + i + 1) for i, doc in enumerate(paged_docs)]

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

        # 2. Unique Clicks Calculation & Admin Lookup (Concurrent)
        u_users_task = clicks_col.distinct("user_id", {"advertisement_id": ad_id, "user_id": {"$ne": None}})
        u_ips_task = clicks_col.distinct("ip_address", {"advertisement_id": ad_id, "user_id": None})
        admin_uid = doc.get("created_by_admin_id")
        admin_u_task = users_col.find_one({"_id": ObjectId(admin_uid)}) if admin_uid and ObjectId.is_valid(admin_uid) else asyncio.sleep(0, result=None)
        admin_ud_task = user_details_col.find_one({"user_id": admin_uid}) if admin_uid else asyncio.sleep(0, result=None)
        recent_clicks_task = clicks_col.find({"advertisement_id": ad_id}).sort("clicked_at", -1).limit(20).to_list(length=20)

        unique_users, unique_ips, admin_u, admin_ud, raw_clicks = await asyncio.gather(
            u_users_task, u_ips_task, admin_u_task, admin_ud_task, recent_clicks_task
        )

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
        created_by_admin = None
        if admin_u:
            created_by_admin = {
                "admin_id": admin_uid,
                "email": admin_u.get("email"),
                "full_name": admin_ud.get("full_name") if admin_ud else "Admin",
            }
        formatted["created_by_admin"] = created_by_admin

        # 5. Recent Click History (Batched)
        recent_clicks = []
        if raw_clicks:
            click_uids = [c.get("user_id") for c in raw_clicks if c.get("user_id")]
            click_obj_uids = [ObjectId(u) for u in click_uids if ObjectId.is_valid(u)]

            c_ud_task = user_details_col.find({"user_id": {"$in": click_uids}}).to_list(length=len(click_uids)) if click_uids else asyncio.sleep(0, result=[])
            c_u_task = users_col.find({"_id": {"$in": click_obj_uids}}).to_list(length=len(click_obj_uids)) if click_obj_uids else asyncio.sleep(0, result=[])

            c_uds, c_us = await asyncio.gather(c_ud_task, c_u_task)
            c_ud_map = {d["user_id"]: d for d in c_uds if "user_id" in d}
            c_u_map = {str(u["_id"]): u for u in c_us}

            for c_doc in raw_clicks:
                c_uid = c_doc.get("user_id")
                u_name = None
                u_avatar = None
                if c_uid:
                    ud = c_ud_map.get(c_uid)
                    if ud:
                        u_name = ud.get("full_name") or ud.get("username")
                        u_avatar = ud.get("profile_picture")
                    else:
                        u_obj = c_u_map.get(c_uid)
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
                    "clicked_at": c_doc.get("clicked_at"),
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
        self.invalidate_cache()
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
        self.invalidate_cache()
        return {
            "message": "Advertisement deleted successfully.",
            "advertisement_id": ad_id,
        }

    async def get_active_advertisements(self, db: AsyncIOMotorDatabase) -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc)
        if (
            self._active_ads_cache is not None
            and self._active_ads_cache_time is not None
            and (now - self._active_ads_cache_time).total_seconds() < self._CACHE_TTL_SECONDS
        ):
            return [ad.copy() for ad in self._active_ads_cache]

        ads_col = db["advertisements"]
        cursor = ads_col.find({
            "is_deleted": {"$ne": True},
            "is_active": True,
            "start_date": {"$lte": now},
            "end_date": {"$gte": now},
        }).limit(100)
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
        self._active_ads_cache = active_list
        self._active_ads_cache_time = now
        return [ad.copy() for ad in active_list]

    async def get_random_active_advertisement(self, db: AsyncIOMotorDatabase) -> Optional[Dict[str, Any]]:
        from app.services.feed_ranking_service import feed_ranking_service
        settings = await feed_ranking_service.get_ad_settings(db)
        if not settings.get("is_ad_enabled", True):
            return None
        active_list = await self.get_active_advertisements(db)
        if not active_list:
            return None
        selected = random.choice(active_list)
        # Non-blocking background increment impressions
        async def _record_ad_impression(ad_oid: ObjectId):
            try:
                await db["advertisements"].update_one({"_id": ad_oid}, {"$inc": {"impressions_count": 1}})
            except Exception:
                pass

        try:
            asyncio.create_task(_record_ad_impression(ObjectId(selected["id"])))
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
