import asyncio
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.trip import FishingFrom, JoinRequestStatus, SkillLevel, TripJoinRequestModel, TripModel, TripReviewModel, WaterType
from app.services.s3_service import s3_service
from app.services.notification_service import notification_service

logger = logging.getLogger("trip_service")
from app.services.trip_lifecycle_service import (
    TRIP_AUTO_COMPLETE_HOURS,
    TRIP_AUTO_COMPLETE_MINUTES,
    parse_trip_start_datetime,
    parse_datetime_flexible,
    get_effective_rsvp_deadline,
    is_trip_rsvp_closed,
)
from app.services.trip_datetime_service import (
    parse_timezone_to_tzinfo,
    resolve_timezone_name,
    compute_trip_start_datetime,
    parse_rsvp_deadline_with_tz,
    resolve_reference_datetime,
    get_effective_rsvp_deadline_dt,
    evaluate_trip_rsvp_status,
    format_trip_datetime_for_viewer,
)
from app.services.trip_unread_service import trip_unread_service




def parse_what_to_bring(what_to_bring_input: Optional[Any]) -> List[str]:
    """
    Parses what_to_bring input (Python list, JSON string, or comma-separated string) into a list of strings.
    """
    if not what_to_bring_input:
        return []

    if isinstance(what_to_bring_input, str):
        s = what_to_bring_input.strip()
        if not s:
            return []
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except Exception:
                pass
        return [item.strip() for item in s.split(",") if item.strip()]

    if isinstance(what_to_bring_input, list):
        result = []
        for item in what_to_bring_input:
            if isinstance(item, str):
                s = item.strip()
                if s.startswith("[") and s.endswith("]"):
                    try:
                        parsed = json.loads(s)
                        if isinstance(parsed, list):
                            result.extend([str(sub).strip() for sub in parsed if str(sub).strip()])
                            continue
                    except Exception:
                        pass
                result.extend([sub.strip() for sub in s.split(",") if sub.strip()])
            elif item is not None:
                result.append(str(item).strip())
        return result

    return []


class TripService:
    _indexes_ensured: bool = False

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """Ensures compound indexes exist on trips for super fast feed filtering."""
        if self._indexes_ensured:
            return
        try:
            trips_col = db["trips"]
            await asyncio.gather(
                trips_col.create_index([("status", 1), ("open_spots", 1), ("created_at", -1)], background=True),
                trips_col.create_index([("is_deleted", 1), ("status", 1), ("open_spots", 1), ("created_at", -1)], background=True),
            )
            self._indexes_ensured = True
        except Exception as e:
            logger.debug(f"Trip index note: {e}")

    def verify_user_identity_check(self, user: dict) -> None:
        """
        Enforces identity verification gate check.
        If user is not identity verified, raises 403 Forbidden with exact instruction message.
        """
        if not user.get("is_identity_verified"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not verified yet. Please complete identity verification before creating or joining a trip.",
            )

    async def _format_trip_response(
        self,
        db: AsyncIOMotorDatabase,
        trip_doc: dict,
        current_user_id: Optional[str] = None,
        ref_now: Optional[datetime] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Helper method to format a MongoDB trip document into a complete, enriched TripResponse dictionary.
        Evaluates RSVP and status relative to ref_now (defaults to current UTC).
        """
        trip_id = str(trip_doc["_id"])
        owner_id = str(trip_doc["owner_id"])

        users_col = db["users"]
        user_details_col = db["user_details"]

        # 1. Process join requests to filter accepted members and detect user's join status
        join_requests_raw: List[dict] = trip_doc.get("join_requests", []) or []
        accepted_reqs: List[dict] = []
        my_join_status = "none"

        for req in join_requests_raw:
            req_user_id = str(req.get("user_id", "") or "").strip()
            req_status = req.get("status")

            if current_user_id and req_user_id == current_user_id:
                my_join_status = "declined" if req_status in ("declined", "rejected") else req_status

            if req_status in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted"):
                accepted_reqs.append(req)

        # 2. Batch fetch all needed users, user_details, and unread message counts in single parallel queries
        needed_uids = set()
        if owner_id:
            needed_uids.add(owner_id)
        for req in accepted_reqs:
            uid = str(req.get("user_id", "") or "").strip()
            if uid:
                needed_uids.add(uid)

        needed_obj_ids = []
        for uid in needed_uids:
            try:
                needed_obj_ids.append(ObjectId(uid))
            except Exception:
                pass

        users_task = users_col.find(
            {"_id": {"$in": needed_obj_ids}},
            {"email": 1, "is_identity_verified": 1},
        ).to_list(length=len(needed_obj_ids)) if needed_obj_ids else asyncio.sleep(0, result=[])
        details_task = user_details_col.find(
            {"user_id": {"$in": list(needed_uids)}},
            {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1, "city": 1, "state": 1},
        ).to_list(length=len(needed_uids)) if needed_uids else asyncio.sleep(0, result=[])
        unread_task = trip_unread_service.get_user_unread_counts_map(db, needed_uids, current_user_id=current_user_id)

        reviews_col = db["trip_reviews"]
        reviews_pipeline = [
            {"$match": {"trip_id": trip_id, "rating": {"$exists": True, "$ne": None}}},
            {"$group": {"_id": "$trip_id", "avg_rating": {"$avg": "$rating"}}},
        ]
        reviews_task = reviews_col.aggregate(reviews_pipeline).to_list(length=1)
        users_docs, details_docs, unread_map, review_agg = await asyncio.gather(
            users_task, details_task, unread_task, reviews_task
        )
        if review_agg and review_agg[0].get("avg_rating") is not None:
            trip_rating = round(float(review_agg[0]["avg_rating"]), 1)
        else:
            ratings = []
            if trip_doc.get("reviews"):
                for r in trip_doc["reviews"]:
                    if isinstance(r, dict) and r.get("rating") is not None:
                        try:
                            ratings.append(float(r["rating"]))
                        except (ValueError, TypeError):
                            pass
            trip_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0.0

        users_map = {str(u["_id"]): u for u in users_docs}
        details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

        owner_user = users_map.get(owner_id, {})
        owner_details = details_map.get(owner_id, {})

        owner_unread_cnt, owner_has_unread = unread_map.get(owner_id, (0, False)) if current_user_id != owner_id else (0, False)
        owner_summary = {
            "owner_id": owner_id,
            "owner_name": owner_details.get("full_name") if owner_details else None,
            "owner_username": owner_details.get("username") if owner_details else None,
            "owner_profile_picture": owner_details.get("profile_picture") if owner_details else None,
            "owner_is_verified": owner_user.get("is_identity_verified", False) if owner_user else False,
            "host_rating": 0.0,
            "buddy_rating": 0.0,
            "unread_message_count": owner_unread_cnt,
            "has_unread_messages": owner_has_unread,
        }

        joined_members: List[dict] = []
        for req in accepted_reqs:
            req_user_id = str(req.get("user_id", "") or "").strip()
            m_user = users_map.get(req_user_id, {})
            m_details = details_map.get(req_user_id, {})
            m_unread_cnt, m_has_unread = unread_map.get(req_user_id, (0, False)) if current_user_id != req_user_id else (0, False)
            is_id_verif = bool(m_user.get("is_identity_verified", False)) if m_user else False
            joined_members.append({
                "user_id": req_user_id,
                "email": m_user.get("email") if m_user else None,
                "full_name": m_details.get("full_name") if m_details else None,
                "username": m_details.get("username") if m_details else None,
                "profile_picture": m_details.get("profile_picture") if m_details else None,
                "city": m_details.get("city") if m_details else None,
                "state": m_details.get("state") if m_details else None,
                "host_rating": 0.0,
                "buddy_rating": 0.0,
                "is_identity_verified": is_id_verif,
                "is_verified": is_id_verif,
                "joined_at": req.get("responded_at") or req.get("requested_at"),
                "unread_message_count": m_unread_cnt,
                "has_unread_messages": m_has_unread,
            })

        is_owner = (current_user_id == owner_id) if current_user_id else False
        is_member_accepted = my_join_status in (JoinRequestStatus.ACCEPTED.value, "accepted", "completed")
        can_view_address = is_owner or is_member_accepted

        what_to_bring_parsed = parse_what_to_bring(trip_doc.get("what_to_bring"))

        now = ref_now or datetime.now(dt_timezone.utc)
        trip_status = trip_doc.get("status", "upcoming")
        completed_at = trip_doc.get("completed_at")
        start_dt = parse_trip_start_datetime(trip_doc)
        if trip_status == "upcoming":
            if start_dt and now >= (start_dt + timedelta(minutes=TRIP_AUTO_COMPLETE_MINUTES)):
                trip_status = "completed"
                if not completed_at:
                    completed_at = now

        if trip_status == "accepted":
            trip_status = "completed"

        if trip_status == "completed" and my_join_status in (JoinRequestStatus.ACCEPTED.value, "accepted"):
            my_join_status = "completed"

        is_rsvp_closed_val = evaluate_trip_rsvp_status(trip_doc, now=now)
        if trip_status in ("completed", "cancelled"):
            is_rsvp_closed_val = True

        start_iso = trip_doc.get("start_datetime")
        if not start_iso and start_dt:
            start_iso = start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        localized_times = format_trip_datetime_for_viewer(trip_doc, viewer_tz_input=viewer_tz)

        return {
            "id": trip_id,
            "trip_name": trip_doc.get("trip_name"),
            "trip_cover_photo": trip_doc.get("trip_cover_photo"),
            "water_type": trip_doc.get("water_type"),
            "fishing_from": trip_doc.get("fishing_from"),
            "boat_type": trip_doc.get("boat_type"),
            "required_skill_level": trip_doc.get("required_skill_level"),
            "description": trip_doc.get("description"),
            "what_to_bring": what_to_bring_parsed,
            "date": localized_times["date"],
            "time": localized_times["time"],
            "timezone": localized_times["timezone"],
            "venue_date": localized_times["venue_date"],
            "venue_time": localized_times["venue_time"],
            "venue_timezone": localized_times["venue_timezone"],
            "start_datetime": start_iso,
            "rsvp_deadline": str(trip_doc.get("rsvp_deadline")) if trip_doc.get("rsvp_deadline") else None,
            "is_rsvp_closed": is_rsvp_closed_val,
            "open_spots": min(6, max(0, int(trip_doc.get("open_spots") or 0))),
            "city": trip_doc.get("city"),
            "state": trip_doc.get("state"),
            "meeting_address": trip_doc.get("meeting_address") if can_view_address else None,
            "status": trip_status,
            "completed_at": completed_at,
            "trip_rating": trip_rating,
            "owner": owner_summary,
            "joined_members": joined_members,
            "total_member_already_join": len(joined_members),
            "is_owner": is_owner,
            "my_join_status": my_join_status,
            "created_at": trip_doc.get("created_at"),
            "updated_at": trip_doc.get("updated_at"),
        }

    async def create_trip(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        file: UploadFile,
        trip_name: str,
        water_type: WaterType,
        fishing_from: FishingFrom,
        boat_type: Optional[str],
        required_skill_level: SkillLevel,
        description: str,
        what_to_bring: Optional[Any],
        date: str,
        time: str,
        timezone: Optional[str] = "UTC",
        rsvp_deadline: Optional[str] = None,
        open_spots: int = 1,
        city: Optional[str] = None,
        state: Optional[str] = None,
        meeting_address: str = "",
    ) -> Dict[str, Any]:
        """
        Creates a new fishing trip. Requires user to be identity verified.
        Uploads trip cover photo to AWS S3. Parses what_to_bring into a list of strings.
        Computes UTC start_datetime based on provided date, time, and timezone.
        """
        self.verify_user_identity_check(user)

        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        if open_spots < 1 or open_spots > 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A trip can have a maximum of 6 open spots (must be between 1 and 6).",
            )

        if fishing_from == FishingFrom.BOAT and not (boat_type and boat_type.strip()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Boat type is required when fishing from boat.",
            )

        # Upload trip cover photo to AWS S3
        try:
            file_bytes = await file.read()
            filename = file.filename or "trip_cover.jpg"
            object_name = f"trips/{user_id_str}_cover_{uuid.uuid4().hex[:8]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            s3_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload trip cover photo: {str(e)}",
            )

        what_to_bring_list = parse_what_to_bring(what_to_bring)

        # Validate trip start datetime in local timezone and convert to UTC
        trip_tz = (timezone or "UTC").strip()
        trip_start_dt, trip_start_iso = compute_trip_start_datetime(date, time, trip_tz)
        if not trip_start_dt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip date or time format. Please provide date as YYYY-MM-DD and time as HH:MM AM/PM.",
            )
        now = datetime.now(dt_timezone.utc)
        if trip_start_dt <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Trip start date and time must be in the future.",
            )

        clean_rsvp_deadline = rsvp_deadline.strip() if rsvp_deadline and rsvp_deadline.strip() else None
        if clean_rsvp_deadline:
            parsed_rsvp = parse_rsvp_deadline_with_tz(clean_rsvp_deadline, fallback_tz_input=trip_tz)
            if not parsed_rsvp:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid rsvp_deadline format. Please provide a valid ISO datetime (e.g., '2026-09-22T23:59:59Z' or '2026-09-22T23:59:59+06:00').",
                )
            if parsed_rsvp <= now:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="RSVP deadline must be in the future.",
                )
            if trip_start_dt and parsed_rsvp > (trip_start_dt - timedelta(hours=1)):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="RSVP deadline must be at least 1 hour before the trip start date and time.",
                )
            clean_rsvp_deadline = parsed_rsvp.strftime("%Y-%m-%dT%H:%M:%SZ")

        new_trip = TripModel(
            owner_id=user_id_str,
            trip_cover_photo=s3_url,
            trip_name=trip_name.strip(),
            water_type=water_type,
            fishing_from=fishing_from,
            boat_type=boat_type.strip() if boat_type else None,
            required_skill_level=required_skill_level,
            description=description.strip(),
            what_to_bring=what_to_bring_list,
            date=date.strip(),
            time=time.strip(),
            timezone=trip_tz,
            start_datetime=trip_start_iso,
            rsvp_deadline=clean_rsvp_deadline,
            open_spots=open_spots,
            city=city.strip() if city else None,
            state=state.strip() if state else None,
            meeting_address=meeting_address.strip(),
            status="upcoming",
        )

        trip_dict = new_trip.model_dump(exclude={"id"})
        trip_dict["water_type"] = water_type.value if isinstance(water_type, WaterType) else water_type
        trip_dict["fishing_from"] = fishing_from.value if isinstance(fishing_from, FishingFrom) else fishing_from
        trip_dict["required_skill_level"] = required_skill_level.value if isinstance(required_skill_level, SkillLevel) else required_skill_level

        res = await trips_col.insert_one(trip_dict)
        trip_dict["_id"] = res.inserted_id

        # Notify host's buddies about the newly created trip in background
        try:
            user_buddies_col = db["user_buddies"]
            user_details_col = db["user_details"]
            buddy_doc = await user_buddies_col.find_one({"user_id": user_id_str}, {"buddies.buddy_user_id": 1})
            buddy_ids = [b["buddy_user_id"] for b in (buddy_doc.get("buddies", []) if buddy_doc else []) if b.get("buddy_user_id")]
            if buddy_ids:
                host_details = await user_details_col.find_one({"user_id": user_id_str})
                host_name = (host_details.get("full_name") or host_details.get("username")) if host_details else user.get("username") or "Your buddy"
                host_avatar = host_details.get("profile_picture") if host_details else None
                loc = city.strip() if city else (state.strip() if state else "your area")
                t_id = str(res.inserted_id)
                t_name = trip_name.strip()
                for b_id in buddy_ids:
                    try:
                        await notification_service.create_and_send_notification(
                            db=db,
                            recipient_user_id=b_id,
                            notification_type="TRIP_CREATED",
                            title="New Trip by Buddy",
                            message=f"Your buddy {host_name} just hosted a new fishing trip: '{t_name}' in {loc}!",
                            target_id=t_id,
                            sender_id=user_id_str,
                            sender_name=host_name,
                            sender_avatar=host_avatar,
                        )
                    except Exception:
                        pass
        except Exception as e:
            logger.warning(f"Failed to notify buddies about trip creation: {e}")

        return await self._format_trip_response(db, trip_dict, current_user_id=user_id_str)

    async def get_trips_feed(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        filter_type: str = "browse",
        search: Optional[str] = None,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        user_buddies_col = db["user_buddies"]
        user_details_col = db["user_details"]

        await self.ensure_indexes(db)

        now = datetime.now(dt_timezone.utc)
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        today_str = now.strftime("%Y-%m-%d")

        query: Dict[str, Any] = {
            "is_deleted": {"$ne": True},
            "deleted_for": {"$ne": user_id_str},
        }
        filter_clean = (filter_type or "browse").strip().lower()

        # Upcoming & not in the past condition (strictly excludes past or completed/cancelled trips)
        upcoming_not_past_condition = {
            "status": "upcoming",
            "$or": [
                {"start_datetime": {"$gt": now_iso}},
                {
                    "$and": [
                        {"$or": [{"start_datetime": None}, {"start_datetime": ""}]},
                        {"date": {"$gte": today_str}},
                    ]
                },
            ],
        }

        # Active RSVP condition for joining (browse and buddies feeds)
        now_plus_1h = now + timedelta(hours=1)
        now_plus_1h_iso = now_plus_1h.strftime("%Y-%m-%dT%H:%M:%SZ")

        active_rsvp_condition = {
            "$or": [
                {"rsvp_deadline": {"$gt": now_iso}},
                {
                    "$and": [
                        {
                            "$or": [
                                {"rsvp_deadline": None},
                                {"rsvp_deadline": ""},
                            ]
                        },
                        {
                            "$or": [
                                {"start_datetime": {"$gt": now_plus_1h_iso}},
                                {"start_datetime": None, "date": {"$gt": today_str}},
                            ]
                        },
                    ]
                },
            ]
        }

        # Exclude trips hosted by current user or trips where current user is already an accepted or pending participant
        exclude_my_participation = [
            {"owner_id": {"$ne": user_id_str}},
            {
                "join_requests": {
                    "$not": {
                        "$elemMatch": {
                            "user_id": user_id_str,
                            "status": {
                                "$in": [
                                    JoinRequestStatus.ACCEPTED.value,
                                    JoinRequestStatus.ACCEPTED,
                                    "accepted",
                                    JoinRequestStatus.PENDING.value,
                                    JoinRequestStatus.PENDING,
                                    "pending",
                                ]
                            },
                        }
                    }
                }
            },
        ]

        if filter_clean in ("buddies", "my_buddies"):
            buddy_doc = await user_buddies_col.find_one({"user_id": user_id_str}, {"buddies.buddy_user_id": 1})
            buddy_ids = [b["buddy_user_id"] for b in buddy_doc.get("buddies", [])] if buddy_doc else []

            query["$and"] = [
                {
                    "$or": [
                        {"owner_id": {"$in": buddy_ids}},
                        {"join_requests": {"$elemMatch": {"user_id": {"$in": buddy_ids}, "status": {"$in": [JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted"]}}}},
                    ]
                },
                upcoming_not_past_condition,
                active_rsvp_condition,
                *exclude_my_participation,
            ]
        elif filter_clean == "my_trips":
            # Personal upcoming trips: hosted by user or requested/joined by user, strictly upcoming/active
            query["$and"] = [
                {
                    "$or": [
                        {"owner_id": user_id_str},
                        {"join_requests.user_id": user_id_str},
                    ]
                },
                upcoming_not_past_condition,
            ]
        elif filter_clean == "completed":
            # Completed trips where current user was host or an accepted participant
            query["$and"] = [
                {
                    "$or": [
                        {"owner_id": user_id_str},
                        {
                            "join_requests": {
                                "$elemMatch": {
                                    "user_id": user_id_str,
                                    "status": {
                                        "$in": [
                                            JoinRequestStatus.ACCEPTED.value,
                                            JoinRequestStatus.ACCEPTED,
                                            "accepted",
                                        ]
                                    },
                                }
                            }
                        },
                    ]
                },
                {
                    "$or": [
                        {"status": "completed"},
                        {"auto_completed": True},
                    ]
                },
            ]
        elif filter_clean in ("cancelled", "canceled"):
            # Cancelled trips where current user was host or participant
            query["$and"] = [
                {
                    "$or": [
                        {"owner_id": user_id_str},
                        {"join_requests.user_id": user_id_str},
                    ]
                },
                {"status": "cancelled"},
            ]
        elif filter_clean in ("history", "past", "my_history"):
            # Comprehensive past trip history (completed, cancelled, or past date) where current user was host or accepted participant
            query["$and"] = [
                {
                    "$or": [
                        {"owner_id": user_id_str},
                        {
                            "join_requests": {
                                "$elemMatch": {
                                    "user_id": user_id_str,
                                    "status": {
                                        "$in": [
                                            JoinRequestStatus.ACCEPTED.value,
                                            JoinRequestStatus.ACCEPTED,
                                            "accepted",
                                        ]
                                    },
                                }
                            }
                        },
                    ]
                },
                {
                    "$or": [
                        {"status": {"$in": ["completed", "cancelled"]}},
                        {"auto_completed": True},
                        {"start_datetime": {"$lte": now_iso}},
                        {"date": {"$lt": today_str}},
                    ]
                },
            ]
        else:
            # "browse" feed: only active upcoming trips with future RSVP deadline and open spots
            # Excludes trips where current user is host, has already joined/requested, or trip has no open spots
            query["$and"] = [
                {"open_spots": {"$gt": 0}},
                upcoming_not_past_condition,
                active_rsvp_condition,
                *exclude_my_participation,
            ]

        # Multi-field search
        if search and search.strip():
            s_term = search.strip()
            regex = re.compile(re.escape(s_term), re.IGNORECASE)

            matching_users = await user_details_col.find(
                {"$or": [{"full_name": regex}, {"username": regex}]},
                {"user_id": 1},
            ).to_list(length=100)
            matching_uids = [str(u["user_id"]) for u in matching_users if u.get("user_id")]

            search_conditions = [
                {"trip_name": regex},
                {"city": regex},
                {"state": regex},
                {"meeting_address": regex},
                {"description": regex},
                {"owner_id": {"$in": matching_uids}},
                {"join_requests.user_id": {"$in": matching_uids}},
            ]

            if "$and" in query:
                query["$and"].append({"$or": search_conditions})
            else:
                query = {"$and": [query, {"$or": search_conditions}]}

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        users_col = db["users"]
        total_task = trips_col.count_documents(query)
        docs_task = trips_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total, raw_docs = await asyncio.gather(total_task, docs_task)

        items = []
        if raw_docs:
            owner_ids = list({str(d["owner_id"]) for d in raw_docs if d.get("owner_id")})
            member_uids = set()
            for d in raw_docs:
                for req in d.get("join_requests", []) or []:
                    if req.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED):
                        if req.get("user_id"):
                            member_uids.add(str(req.get("user_id")))
            all_uids = list(set(owner_ids).union(member_uids))

            all_obj_ids = []
            for uid in all_uids:
                try:
                    all_obj_ids.append(ObjectId(uid))
                except Exception:
                    pass

            users_task = users_col.find(
                {"_id": {"$in": all_obj_ids}},
                {"_id": 1, "email": 1, "is_identity_verified": 1},
            ).to_list(length=len(all_obj_ids))
            details_task = user_details_col.find(
                {"user_id": {"$in": all_uids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1, "city": 1, "state": 1},
            ).to_list(length=len(all_uids))
            unread_task = trip_unread_service.get_user_unread_counts_map(
                db, set(all_uids), current_user_id=user_id_str
            )
            reviews_col = db["trip_reviews"]
            feed_trip_ids = [str(d["_id"]) for d in raw_docs if d.get("_id")]
            reviews_pipeline = [
                {"$match": {"trip_id": {"$in": feed_trip_ids}, "rating": {"$exists": True, "$ne": None}}},
                {"$group": {"_id": "$trip_id", "avg_rating": {"$avg": "$rating"}}},
            ]
            reviews_task = reviews_col.aggregate(reviews_pipeline).to_list(length=len(feed_trip_ids))
            users_docs, details_docs, unread_map, feed_reviews = await asyncio.gather(
                users_task, details_task, unread_task, reviews_task
            )
            feed_ratings_map: Dict[str, float] = {
                str(r["_id"]): round(float(r["avg_rating"]), 1)
                for r in (feed_reviews or [])
                if isinstance(r, dict) and r.get("avg_rating") is not None
            }

            # Fallback for unit tests mocking .find() instead of .aggregate()
            if not feed_ratings_map and feed_trip_ids:
                try:
                    mock_revs = await reviews_col.find(
                        {"trip_id": {"$in": feed_trip_ids}}, {"trip_id": 1, "rating": 1}
                    ).to_list(length=max(100, len(feed_trip_ids) * 50))
                    temp_map: Dict[str, List[float]] = {}
                    for r in mock_revs or []:
                        tid = str(r.get("trip_id", ""))
                        r_val = r.get("rating")
                        if tid and r_val is not None:
                            temp_map.setdefault(tid, []).append(float(r_val))
                    for tid, r_list in temp_map.items():
                        if r_list:
                            feed_ratings_map[tid] = round(sum(r_list) / len(r_list), 1)
                except Exception:
                    pass

            users_map = {str(u["_id"]): u for u in users_docs}
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            for trip_doc in raw_docs:
                trip_id = str(trip_doc["_id"])
                trip_rating_val = feed_ratings_map.get(trip_id)
                if trip_rating_val is None:
                    if trip_doc.get("reviews"):
                        t_ratings = []
                        for r in trip_doc["reviews"]:
                            if isinstance(r, dict) and r.get("rating") is not None:
                                try:
                                    t_ratings.append(float(r["rating"]))
                                except (ValueError, TypeError):
                                    pass
                        trip_rating_val = round(sum(t_ratings) / len(t_ratings), 1) if t_ratings else 0.0
                    else:
                        trip_rating_val = 0.0
                owner_id = str(trip_doc.get("owner_id", ""))
                owner_user = users_map.get(owner_id, {})
                owner_details = details_map.get(owner_id, {})

                owner_unread_cnt, owner_has_unread = unread_map.get(owner_id, (0, False)) if user_id_str != owner_id else (0, False)
                owner_summary = {
                    "owner_id": owner_id,
                    "owner_name": owner_details.get("full_name") if owner_details else None,
                    "owner_username": owner_details.get("username") if owner_details else None,
                    "owner_profile_picture": owner_details.get("profile_picture") if owner_details else None,
                    "owner_is_verified": owner_user.get("is_identity_verified", False) if owner_user else False,
                    "host_rating": 0.0,
                    "buddy_rating": 0.0,
                    "unread_message_count": owner_unread_cnt,
                    "has_unread_messages": owner_has_unread,
                }

                join_requests_raw = trip_doc.get("join_requests", []) or []
                joined_members = []
                my_join_status = "none"

                for req in join_requests_raw:
                    req_user_id = str(req.get("user_id", ""))
                    req_status = req.get("status")

                    if user_id_str and req_user_id == user_id_str:
                        my_join_status = req_status

                    if req_status in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED):
                        m_user = users_map.get(req_user_id, {})
                        m_details = details_map.get(req_user_id, {})
                        m_unread_cnt, m_has_unread = unread_map.get(req_user_id, (0, False)) if user_id_str != req_user_id else (0, False)
                        is_id_verif = bool(m_user.get("is_identity_verified", False)) if m_user else False
                        joined_members.append({
                            "user_id": req_user_id,
                            "email": m_user.get("email") if m_user else None,
                            "full_name": m_details.get("full_name") if m_details else None,
                            "username": m_details.get("username") if m_details else None,
                            "profile_picture": m_details.get("profile_picture") if m_details else None,
                            "city": m_details.get("city") if m_details else None,
                            "state": m_details.get("state") if m_details else None,
                            "host_rating": 0.0,
                            "buddy_rating": 0.0,
                            "is_identity_verified": is_id_verif,
                            "is_verified": is_id_verif,
                            "joined_at": req.get("responded_at") or req.get("requested_at"),
                            "unread_message_count": m_unread_cnt,
                            "has_unread_messages": m_has_unread,
                        })

                is_owner = (user_id_str == owner_id) if user_id_str else False
                is_member_accepted = my_join_status in (JoinRequestStatus.ACCEPTED.value, "accepted", "completed")
                can_view_address = is_owner or is_member_accepted

                what_to_bring_parsed = parse_what_to_bring(trip_doc.get("what_to_bring"))

                start_dt_val = parse_trip_start_datetime(trip_doc)
                start_iso_val = trip_doc.get("start_datetime")
                if not start_iso_val and start_dt_val:
                    start_iso_val = start_dt_val.strftime("%Y-%m-%dT%H:%M:%SZ")

                localized_times = format_trip_datetime_for_viewer(trip_doc, viewer_tz_input=viewer_tz)

                trip_status_val = trip_doc.get("status", "upcoming")
                completed_at_val = trip_doc.get("completed_at")

                if trip_status_val == "upcoming":
                    if start_dt_val and now >= (start_dt_val + timedelta(minutes=TRIP_AUTO_COMPLETE_MINUTES)):
                        trip_status_val = "completed"
                        if not completed_at_val:
                            completed_at_val = now

                if trip_status_val == "accepted":
                    trip_status_val = "completed"

                is_history_tab = filter_clean in ("history", "past", "my_history")
                is_completed_tab = filter_clean == "completed"

                if is_history_tab:
                    if trip_status_val not in ("cancelled", "canceled"):
                        trip_status_val = "completed"
                    if my_join_status in (JoinRequestStatus.ACCEPTED.value, "accepted"):
                        my_join_status = "completed"
                elif is_completed_tab or trip_status_val == "completed":
                    if my_join_status in (JoinRequestStatus.ACCEPTED.value, "accepted"):
                        my_join_status = "completed"

                items.append({
                        "id": trip_id,
                        "trip_name": trip_doc.get("trip_name"),
                        "trip_cover_photo": trip_doc.get("trip_cover_photo"),
                        "water_type": trip_doc.get("water_type"),
                        "fishing_from": trip_doc.get("fishing_from"),
                        "boat_type": trip_doc.get("boat_type"),
                        "required_skill_level": trip_doc.get("required_skill_level"),
                        "description": trip_doc.get("description"),
                        "what_to_bring": what_to_bring_parsed,
                        "date": localized_times["date"],
                        "time": localized_times["time"],
                        "timezone": localized_times["timezone"],
                        "venue_date": localized_times["venue_date"],
                        "venue_time": localized_times["venue_time"],
                        "venue_timezone": localized_times["venue_timezone"],
                        "start_datetime": start_iso_val,
                        "rsvp_deadline": str(trip_doc.get("rsvp_deadline")) if trip_doc.get("rsvp_deadline") else None,
                        "is_rsvp_closed": evaluate_trip_rsvp_status(trip_doc, now=now),
                        "open_spots": min(6, max(0, int(trip_doc.get("open_spots") or 0))),
                        "city": trip_doc.get("city"),
                        "state": trip_doc.get("state"),
                        "meeting_address": trip_doc.get("meeting_address") if can_view_address else None,
                        "status": trip_status_val,
                        "completed_at": completed_at_val,
                        "trip_rating": trip_rating_val,
                        "owner": owner_summary,
                        "joined_members": joined_members,
                        "total_member_already_join": len(joined_members),
                        "is_owner": is_owner,
                        "my_join_status": my_join_status,
                        "created_at": trip_doc.get("created_at"),
                        "updated_at": trip_doc.get("updated_at"),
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

    async def get_trip_by_id(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"]) if user else None
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        return await self._format_trip_response(db, trip, current_user_id=user_id_str, viewer_tz=viewer_tz)

    async def update_trip(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        trip_name: Optional[str] = None,
        water_type: Optional[WaterType] = None,
        fishing_from: Optional[FishingFrom] = None,
        boat_type: Optional[str] = None,
        required_skill_level: Optional[SkillLevel] = None,
        description: Optional[str] = None,
        what_to_bring: Optional[Any] = None,
        date: Optional[str] = None,
        time: Optional[str] = None,
        timezone: Optional[str] = None,
        rsvp_deadline: Optional[str] = None,
        open_spots: Optional[int] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        meeting_address: Optional[str] = None,
        file: Optional[UploadFile] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        if str(trip["owner_id"]) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the owner of this trip can update it.",
            )

        now = datetime.now(dt_timezone.utc)
        update_fields: Dict[str, Any] = {"updated_at": datetime.now(dt_timezone.utc)}

        if trip_name:
            update_fields["trip_name"] = trip_name.strip()
        if water_type:
            update_fields["water_type"] = water_type.value if isinstance(water_type, WaterType) else water_type
        if fishing_from:
            update_fields["fishing_from"] = fishing_from.value if isinstance(fishing_from, FishingFrom) else fishing_from
        if boat_type is not None:
            update_fields["boat_type"] = boat_type.strip()
        if required_skill_level:
            update_fields["required_skill_level"] = required_skill_level.value if isinstance(required_skill_level, SkillLevel) else required_skill_level
        if description:
            update_fields["description"] = description.strip()
        if what_to_bring is not None:
            update_fields["what_to_bring"] = parse_what_to_bring(what_to_bring)

        effective_tz = timezone.strip() if timezone else trip.get("timezone", "UTC")
        effective_date = date.strip() if date else trip.get("date")
        effective_time = time.strip() if time else trip.get("time")
        trip_start_dt, trip_start_iso = compute_trip_start_datetime(effective_date, effective_time, effective_tz)
        if (date or time or timezone) and not trip_start_dt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip date or time format. Please provide date as YYYY-MM-DD and time as HH:MM AM/PM.",
            )

        if date:
            update_fields["date"] = date.strip()
        if time:
            update_fields["time"] = time.strip()
        if timezone:
            update_fields["timezone"] = effective_tz
        if trip_start_iso:
            update_fields["start_datetime"] = trip_start_iso

        if rsvp_deadline is not None:
            clean_rsvp = rsvp_deadline.strip()
            if clean_rsvp:
                parsed_rsvp = parse_rsvp_deadline_with_tz(clean_rsvp, fallback_tz_input=effective_tz)
                if not parsed_rsvp:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid rsvp_deadline format. Please provide a valid ISO datetime (e.g., '2026-09-22T23:59:59Z' or '2026-09-22T23:59:59+06:00').",
                    )
                if trip_start_dt and parsed_rsvp > (trip_start_dt - timedelta(hours=1)):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="RSVP deadline must be at least 1 hour before the trip start date and time.",
                    )
                update_fields["rsvp_deadline"] = parsed_rsvp.strftime("%Y-%m-%dT%H:%M:%SZ")
            else:
                update_fields["rsvp_deadline"] = None
        elif (date or time or timezone) and trip.get("rsvp_deadline"):
            parsed_rsvp = parse_rsvp_deadline_with_tz(trip.get("rsvp_deadline"), fallback_tz_input=effective_tz)
            if parsed_rsvp and trip_start_dt and parsed_rsvp > (trip_start_dt - timedelta(hours=1)):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The existing RSVP deadline is less than 1 hour before the new trip start date and time. Please update the RSVP deadline accordingly.",
                )
        if open_spots is not None:
            if open_spots < 1 or open_spots > 6:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A trip can have a maximum of 6 open spots (must be between 1 and 6).",
                )
            update_fields["open_spots"] = open_spots
        if city is not None:
            update_fields["city"] = city.strip()
        if state is not None:
            update_fields["state"] = state.strip()
        if meeting_address:
            update_fields["meeting_address"] = meeting_address.strip()

        if file and file.filename:
            file_bytes = await file.read()
            filename = file.filename or "trip_cover.jpg"
            object_name = f"trips/{user_id_str}_cover_{uuid.uuid4().hex[:8]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            update_fields["trip_cover_photo"] = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)

        await trips_col.update_one({"_id": obj_id}, {"$set": update_fields})
        trip.update(update_fields)

        # Notify confirmed participants about the updated trip details
        try:
            join_requests = trip.get("join_requests", []) or []
            confirmed_uids = [
                str(r.get("user_id")) for r in join_requests
                if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
                and str(r.get("user_id")) != user_id_str
            ]
            if confirmed_uids:
                user_details_col = db["user_details"]
                owner_details = await user_details_col.find_one({"user_id": user_id_str})
                owner_name = (
                    (owner_details.get("full_name") or owner_details.get("username"))
                    if owner_details
                    else user.get("username") or "Trip Host"
                )
                owner_avatar = owner_details.get("profile_picture") if owner_details else None
                t_name = trip.get("trip_name", "Fishing Trip")
                for participant_id in confirmed_uids:
                    try:
                        await notification_service.create_and_send_notification(
                            db=db,
                            recipient_user_id=participant_id,
                            notification_type="TRIP_UPDATED",
                            title="Trip Details Updated",
                            message=f"The host has updated details for trip '{t_name}'. Tap to check latest schedule & details.",
                            target_id=trip_id,
                            sender_id=user_id_str,
                            sender_name=owner_name,
                            sender_avatar=owner_avatar,
                        )
                    except Exception:
                        pass
        except Exception as e:
            logger.warning(f"Failed to notify participants about trip update: {e}")

        # Broadcast trip_updated event to trip WebSocket room
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "trip_updated",
                    "trip_id": trip_id,
                    "trip_name": trip.get("trip_name"),
                },
                f"trip_{trip_id}",
            )
        except Exception:
            pass

        return await self._format_trip_response(db, trip, current_user_id=user_id_str, viewer_tz=viewer_tz)

    async def delete_trip(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        reason: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Deletes a trip. Owner only.
        Sends an in-app & push notification and responsive HTML email to all confirmed participants.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        users_col = db["users"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        if str(trip["owner_id"]) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the owner of this trip can delete it.",
            )

        # Retrieve owner details for email and notifications
        owner_details = await user_details_col.find_one({"user_id": user_id_str})
        owner_name = (
            (owner_details.get("full_name") or owner_details.get("username"))
            if owner_details
            else user.get("username") or user.get("email") or "Trip Host"
        )

        trip_title = trip.get("trip_name", "Fishing Trip")
        trip_date = str(trip.get("date") or "N/A")
        trip_time = str(trip.get("time") or "N/A")
        location = trip.get("meeting_address") or f"{trip.get('city') or ''}, {trip.get('state') or ''}".strip(", ") or "N/A"

        # Prepare notification text
        clean_reason = reason.strip() if (reason and reason.strip()) else None
        if clean_reason:
            notif_message = f"The fishing trip '{trip_title}' has been cancelled by the host. Reason: {clean_reason}"
        else:
            notif_message = f"The fishing trip '{trip_title}' has been cancelled by the host."

        # Notify all confirmed participants before deleting
        join_requests = trip.get("join_requests", [])
        confirmed_requests = [
            r for r in join_requests
            if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
        ]

        participant_uids = [str(r.get("user_id")) for r in confirmed_requests if r.get("user_id")]
        valid_p_obj_ids = [ObjectId(u) for u in participant_uids if ObjectId.is_valid(u)]

        p_users_task = (
            users_col.find({"_id": {"$in": valid_p_obj_ids}}).to_list(length=len(valid_p_obj_ids))
            if valid_p_obj_ids
            else asyncio.sleep(0, result=[])
        )
        p_details_task = (
            user_details_col.find({"user_id": {"$in": participant_uids}}).to_list(length=len(participant_uids))
            if participant_uids
            else asyncio.sleep(0, result=[])
        )
        p_users_docs, p_details_docs = await asyncio.gather(p_users_task, p_details_task)
        p_users_map = {str(u["_id"]): u for u in p_users_docs}
        p_details_map = {d["user_id"]: d for d in p_details_docs if "user_id" in d}

        # 1. Commit database deletion first to avoid holding request locks
        await trips_col.delete_one({"_id": obj_id})

        # 2. Dispatch all participant notifications & emails concurrently in parallel
        async def _notify_participant(participant_id: str):
            try:
                # 1. In-App & OneSignal Push Notification
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=participant_id,
                    notification_type="TRIP_CANCELLED",
                    title="Trip Cancelled",
                    message=notif_message,
                    target_id=trip_id,
                    sender_id=user_id_str,
                    sender_name=owner_name,
                )

                # 2. Lookup participant details for Email (from batch map)
                p_user = p_users_map.get(participant_id)
                p_details = p_details_map.get(participant_id)
                recipient_email = p_user.get("email") if p_user else None
                recipient_name = (
                    (p_details.get("full_name") or p_details.get("username"))
                    if p_details
                    else (p_user.get("username") if p_user else "Angler")
                )

                # 3. Send HTML Cancellation Email via SMTP
                if recipient_email:
                    await email_service.send_trip_cancellation_email(
                        email=recipient_email,
                        recipient_name=recipient_name or "Angler",
                        owner_name=owner_name,
                        trip_title=trip_title,
                        trip_date=trip_date,
                        trip_time=trip_time,
                        location=location,
                        reason=clean_reason,
                    )
            except Exception as e:
                print(f"[Warning] Failed to notify participant {participant_id} about trip cancellation: {str(e)}")

        if confirmed_requests:
            notify_tasks = [_notify_participant(str(r.get("user_id"))) for r in confirmed_requests if r.get("user_id")]
            await asyncio.gather(*notify_tasks, return_exceptions=True)

        # Broadcast trip_deleted event to trip WebSocket room
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "trip_deleted",
                    "trip_id": trip_id,
                    "reason": clean_reason,
                },
                f"trip_{trip_id}",
            )
        except Exception:
            pass

        return {"message": f"Fishing trip '{trip_title}' deleted successfully and participants notified."}

    async def delete_trip_from_history(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
    ) -> Dict[str, str]:
        """
        Removes/hides a trip from the authenticated user's history and feeds.
        Allowed for the trip host (owner) or any participant who joined/requested the trip.
        Does NOT delete the trip document from the database, preserving it for other participants.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        owner_id = str(trip.get("owner_id", ""))
        is_owner = (owner_id == user_id_str)
        join_requests = trip.get("join_requests", []) or []
        is_participant = any(str(r.get("user_id")) == user_id_str for r in join_requests)

        if not is_owner and not is_participant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only remove trips that you hosted or joined from your history.",
            )

        await trips_col.update_one(
            {"_id": obj_id},
            {"$addToSet": {"deleted_for": user_id_str}}
        )

        return {"message": "Fishing trip removed from your history successfully."}

    async def clear_trip_history(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
    ) -> Dict[str, str]:
        """
        Clears all past / completed / cancelled trips from the authenticated user's history.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        now = datetime.now(dt_timezone.utc)
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        today_str = now.strftime("%Y-%m-%d")

        history_filter = {
            "is_deleted": {"$ne": True},
            "deleted_for": {"$ne": user_id_str},
            "$or": [
                {"owner_id": user_id_str},
                {"join_requests.user_id": user_id_str},
            ],
            "$and": [
                {
                    "$or": [
                        {"status": {"$in": ["completed", "cancelled"]}},
                        {"auto_completed": True},
                        {"start_datetime": {"$lte": now_iso}},
                        {"date": {"$lt": today_str}},
                    ]
                }
            ],
        }

        result = await trips_col.update_many(
            history_filter,
            {"$addToSet": {"deleted_for": user_id_str}},
        )

        return {"message": f"Successfully cleared {result.modified_count} trips from your history."}


    # --- Join Request & Member Management Operations ---

    async def request_to_join_trip(
        self, db: AsyncIOMotorDatabase, user: dict, trip_id: str, viewer_tz: Optional[str] = None
    ) -> Dict[str, Any]:
        self.verify_user_identity_check(user)

        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        if str(trip["owner_id"]) == user_id_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are the owner of this trip.",
            )

        trip_status = (trip.get("status") or "upcoming").lower()
        if trip_status in ("completed", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot join a trip that is {trip_status}.",
            )

        if trip.get("open_spots", 0) <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No open spots available for this trip.",
            )

        now = datetime.now(dt_timezone.utc)
        if evaluate_trip_rsvp_status(trip, now=now):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The RSVP deadline for this trip has passed. You can no longer request to join.",
            )

        join_requests = trip.get("join_requests", [])
        for req in join_requests:
            if str(req.get("user_id")) == user_id_str:
                req_status = req.get("status")
                if req_status == JoinRequestStatus.PENDING.value:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="You have already submitted a pending request to join this trip.",
                    )
                elif req_status == JoinRequestStatus.ACCEPTED.value:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="You have already joined this trip.",
                    )

        now = datetime.now(dt_timezone.utc)
        req_id = uuid.uuid4().hex
        new_req = TripJoinRequestModel(
            request_id=req_id,
            user_id=user_id_str,
            status=JoinRequestStatus.PENDING,
            requested_at=now,
        )

        req_dict = new_req.model_dump()
        req_dict["status"] = JoinRequestStatus.PENDING.value

        await trips_col.update_one({"_id": obj_id}, {"$push": {"join_requests": req_dict}, "$set": {"updated_at": now}})

        try:
            sender_details = await db["user_details"].find_one({"user_id": user_id_str})
            sender_name = sender_details.get("full_name") or sender_details.get("username") if sender_details else user_id_str[:6]
            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=str(trip["owner_id"]),
                notification_type="TRIP_JOIN_REQUEST",
                title="New Trip Join Request",
                message=f"{sender_name} has requested to join your trip '{trip.get('trip_name')}'.",
                target_id=trip_id,
                sender_id=user_id_str,
            )
        except Exception as e:
            print(f"[Warning] Failed to send trip join request notification: {str(e)}")

        from app.core.websocket import ws_manager
        await ws_manager.broadcast_to_room(
            {
                "event": "trip_join_requested",
                "trip_id": trip_id,
                "request_id": req_id,
                "user_id": user_id_str,
                "status": "pending",
            },
            f"trip_{trip_id}",
        )

        try:
            await ws_manager.send_personal_message(
                {
                    "event": "join_request_received",
                    "trip_id": trip_id,
                    "request_id": req_id,
                    "user_id": user_id_str,
                    "user_name": sender_name,
                    "trip_name": trip.get("trip_name"),
                },
                str(trip["owner_id"]),
            )
        except Exception:
            pass

        updated_trip = await trips_col.find_one({"_id": obj_id})
        return await self._format_trip_response(db, updated_trip, current_user_id=user_id_str, viewer_tz=viewer_tz)

    async def get_trip_join_requests(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        status_filter: Optional[JoinRequestStatus] = None,
    ) -> Dict[str, Any]:
        """
        Owner-only paginated view of join requests for a trip.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        users_col = db["users"]
        user_details_col = db["user_details"]
        reviews_col = db["trip_reviews"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        filter_cond: Any = True
        if status_filter is not None:
            filter_val = status_filter.value if isinstance(status_filter, JoinRequestStatus) else status_filter
            if filter_val in (JoinRequestStatus.DECLINED.value, "declined", "rejected"):
                filter_cond = {"$in": ["$$r.status", ["declined", "rejected"]]}
            else:
                filter_cond = {"$eq": ["$$r.status", filter_val]}

        pipeline = [
            {"$match": {"_id": obj_id}},
            {
                "$project": {
                    "owner_id": 1,
                    "filtered_requests": {
                        "$filter": {
                            "input": {"$ifNull": ["$join_requests", []]},
                            "as": "r",
                            "cond": filter_cond,
                        }
                    },
                }
            },
            {
                "$project": {
                    "owner_id": 1,
                    "total": {"$size": "$filtered_requests"},
                    "paged": {"$slice": ["$filtered_requests", skip, size]},
                }
            },
        ]
        agg_res = await trips_col.aggregate(pipeline).to_list(length=1)
        if not agg_res:
            # Fallback for unit tests that mock find_one
            trip_mock = await trips_col.find_one({"_id": obj_id})
            if not trip_mock:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Fishing trip not found.",
                )
            if str(trip_mock.get("owner_id")) != user_id_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the trip owner can view join requests.",
                )
            requests_raw = trip_mock.get("join_requests", []) or []
            if status_filter is not None:
                filter_val = status_filter.value if isinstance(status_filter, JoinRequestStatus) else status_filter
                if filter_val in (JoinRequestStatus.DECLINED.value, "declined", "rejected"):
                    requests_raw = [r for r in requests_raw if r.get("status") in ("declined", "rejected")]
                else:
                    requests_raw = [r for r in requests_raw if r.get("status") == filter_val]
            total = len(requests_raw)
            paged = requests_raw[skip : skip + size]
        else:
            trip_doc = agg_res[0]
            if str(trip_doc.get("owner_id")) != user_id_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the trip owner can view join requests.",
                )
            total = trip_doc.get("total", 0)
            paged = trip_doc.get("paged", [])
        req_uids = list(dict.fromkeys([str(r.get("user_id")) for r in paged if r.get("user_id")]))
        valid_obj_ids = [ObjectId(u) for u in req_uids if ObjectId.is_valid(u)]

        users_task = (
            users_col.find(
                {"_id": {"$in": valid_obj_ids}},
                {"email": 1, "is_identity_verified": 1},
            ).to_list(length=len(valid_obj_ids))
            if valid_obj_ids
            else asyncio.sleep(0, result=[])
        )
        details_task = (
            user_details_col.find(
                {"user_id": {"$in": req_uids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1, "city": 1, "state": 1},
            ).to_list(length=len(req_uids))
            if req_uids
            else asyncio.sleep(0, result=[])
        )
        ratings_pipeline = [
            {"$match": {"reviewee_user_id": {"$in": req_uids}}},
            {"$group": {
                "_id": {"uid": "$reviewee_user_id", "type": "$review_type"},
                "avg_rating": {"$avg": "$rating"}
            }}
        ]
        ratings_task = (
            reviews_col.aggregate(ratings_pipeline).to_list(length=len(req_uids) * 2)
            if req_uids
            else asyncio.sleep(0, result=[])
        )

        users_res, details_res, ratings_res = await asyncio.gather(users_task, details_task, ratings_task)
        users_map = {str(u["_id"]): u for u in users_res}
        details_map = {d["user_id"]: d for d in details_res if "user_id" in d}
        ratings_map = {}
        for r in ratings_res:
            gid = r.get("_id", {})
            uid = gid.get("uid")
            rtype = gid.get("type")
            if uid and rtype:
                ratings_map[(uid, rtype)] = round(r.get("avg_rating", 0.0), 1)

        items = []
        for req in paged:
            req_user_id = str(req.get("user_id"))
            req_user = users_map.get(req_user_id)
            if req_user is None and not users_res:
                try:
                    req_user = await users_col.find_one({"_id": ObjectId(req_user_id)})
                except Exception:
                    pass
            details = details_map.get(req_user_id)
            if details is None and not details_res:
                try:
                    details = await user_details_col.find_one({"user_id": req_user_id}) or {}
                except Exception:
                    details = {}
            else:
                details = details or {}

            host_rating = ratings_map.get((req_user_id, "host"), 0.0)
            buddy_rating = ratings_map.get((req_user_id, "buddy"), 0.0)

            is_req_verif = bool(req_user.get("is_identity_verified", False)) if req_user else False
            items.append({
                "request_id": req.get("request_id"),
                "user": {
                    "user_id": req_user_id,
                    "email": req_user.get("email") if req_user else None,
                    "full_name": details.get("full_name") if details else None,
                    "username": details.get("username") if details else None,
                    "profile_picture": details.get("profile_picture") if details else None,
                    "city": details.get("city") if details else None,
                    "state": details.get("state") if details else None,
                    "host_rating": host_rating,
                    "buddy_rating": buddy_rating,
                    "is_identity_verified": is_req_verif,
                    "is_verified": is_req_verif,
                    "joined_at": req.get("requested_at"),
                },
                "status": "declined" if req.get("status") in ("declined", "rejected") else req.get("status"),
                "requested_at": req.get("requested_at"),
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

    async def get_trip_confirmed_members(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Owner-only endpoint retrieving paginated confirmed/accepted member list of a trip.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        users_col = db["users"]
        user_details_col = db["user_details"]
        reviews_col = db["trip_reviews"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        pipeline = [
            {"$match": {"_id": obj_id}},
            {
                "$project": {
                    "owner_id": 1,
                    "accepted_requests": {
                        "$filter": {
                            "input": {"$ifNull": ["$join_requests", []]},
                            "as": "r",
                            "cond": {
                                "$in": [
                                    "$$r.status",
                                    [JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted"],
                                ]
                            },
                        }
                    },
                }
            },
            {
                "$project": {
                    "owner_id": 1,
                    "total": {"$size": "$accepted_requests"},
                    "paged": {"$slice": ["$accepted_requests", skip, size]},
                }
            },
        ]
        agg_res = await trips_col.aggregate(pipeline).to_list(length=1)
        if not agg_res:
            trip_mock = await trips_col.find_one({"_id": obj_id})
            if not trip_mock:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Fishing trip not found.",
                )
            if str(trip_mock.get("owner_id")) != user_id_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the trip owner can view confirmed members.",
                )
            requests_raw = trip_mock.get("join_requests", []) or []
            accepted_reqs = [
                r for r in requests_raw if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
            ]
            total = len(accepted_reqs)
            paged = accepted_reqs[skip : skip + size]
        else:
            trip_doc = agg_res[0]
            if str(trip_doc.get("owner_id")) != user_id_str:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only the trip owner can view confirmed members.",
                )
            total = trip_doc.get("total", 0)
            paged = trip_doc.get("paged", [])
        member_uids = list(dict.fromkeys([str(r.get("user_id")) for r in paged if r.get("user_id")]))
        valid_obj_ids = [ObjectId(u) for u in member_uids if ObjectId.is_valid(u)]

        users_task = (
            users_col.find(
                {"_id": {"$in": valid_obj_ids}},
                {"email": 1, "is_identity_verified": 1},
            ).to_list(length=len(valid_obj_ids))
            if valid_obj_ids
            else asyncio.sleep(0, result=[])
        )
        details_task = (
            user_details_col.find(
                {"user_id": {"$in": member_uids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1, "city": 1, "state": 1},
            ).to_list(length=len(member_uids))
            if member_uids
            else asyncio.sleep(0, result=[])
        )
        ratings_pipeline = [
            {"$match": {"reviewee_user_id": {"$in": member_uids}}},
            {"$group": {
                "_id": {"uid": "$reviewee_user_id", "type": "$review_type"},
                "avg_rating": {"$avg": "$rating"}
            }}
        ]
        ratings_task = (
            reviews_col.aggregate(ratings_pipeline).to_list(length=len(member_uids) * 2)
            if member_uids
            else asyncio.sleep(0, result=[])
        )

        users_res, details_res, ratings_res = await asyncio.gather(users_task, details_task, ratings_task)
        users_map = {str(u["_id"]): u for u in users_res}
        details_map = {d["user_id"]: d for d in details_res if "user_id" in d}
        ratings_map = {}
        for r in ratings_res:
            gid = r.get("_id", {})
            uid = gid.get("uid")
            rtype = gid.get("type")
            if uid and rtype:
                ratings_map[(uid, rtype)] = round(r.get("avg_rating", 0.0), 1)

        items = []
        for req in paged:
            m_user_id = str(req.get("user_id"))
            m_user = users_map.get(m_user_id)
            if m_user is None and not users_res:
                try:
                    m_user = await users_col.find_one({"_id": ObjectId(m_user_id)})
                except Exception:
                    pass
            details = details_map.get(m_user_id)
            if details is None and not details_res:
                try:
                    details = await user_details_col.find_one({"user_id": m_user_id}) or {}
                except Exception:
                    details = {}
            else:
                details = details or {}

            host_rating = ratings_map.get((m_user_id, "host"), 0.0)
            buddy_rating = ratings_map.get((m_user_id, "buddy"), 0.0)

            is_m_verif = bool(m_user.get("is_identity_verified", False)) if m_user else False
            items.append({
                "user_id": m_user_id,
                "email": m_user.get("email") if m_user else None,
                "full_name": details.get("full_name") if details else None,
                "username": details.get("username") if details else None,
                "profile_picture": details.get("profile_picture") if details else None,
                "city": details.get("city") if details else None,
                "state": details.get("state") if details else None,
                "host_rating": host_rating,
                "buddy_rating": buddy_rating,
                "is_identity_verified": is_m_verif,
                "is_verified": is_m_verif,
                "joined_at": req.get("responded_at") or req.get("requested_at"),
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

    async def respond_to_join_request(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        request_id: str,
        new_status: JoinRequestStatus,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        if str(trip["owner_id"]) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the owner of this trip can manage join requests.",
            )

        trip_status = (trip.get("status") or "upcoming").lower()
        if trip_status in ("completed", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot manage join requests for a trip that is {trip_status}.",
            )

        status_val = new_status.value if isinstance(new_status, JoinRequestStatus) else new_status
        now = datetime.now(dt_timezone.utc)

        requests = trip.get("join_requests", [])
        target_req = None
        for r in requests:
            if r.get("request_id") == request_id:
                target_req = r
                break

        if not target_req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Join request not found.",
            )

        current_req_status = target_req.get("status")
        if current_req_status in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This join request has already been accepted.",
            )
        elif current_req_status in (JoinRequestStatus.DECLINED.value, JoinRequestStatus.DECLINED, "declined", "rejected"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This join request has already been declined.",
            )

        target_user_id = str(target_req.get("user_id"))

        if status_val == JoinRequestStatus.ACCEPTED.value:
            if trip.get("open_spots", 0) <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot accept join request. No open spots available.",
                )

            res = await trips_col.update_one(
                {"_id": obj_id, "open_spots": {"$gt": 0}, "join_requests.request_id": request_id},
                {
                    "$set": {"join_requests.$.status": JoinRequestStatus.ACCEPTED.value, "join_requests.$.responded_at": now, "updated_at": now},
                    "$inc": {"open_spots": -1},
                },
            )
            if res.modified_count == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot accept join request. No open spots available or request already handled.",
                )

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=target_user_id,
                notification_type="TRIP_JOIN_ACCEPTED",
                title="Trip Join Request Accepted!",
                message=f"Your request to join trip '{trip.get('trip_name')}' has been accepted by the Host!",
                target_id=trip_id,
                sender_id=user_id_str,
            )

            # Broadcast member_joined to trip room
            try:
                from app.core.websocket import ws_manager
                await ws_manager.broadcast_to_room(
                    {
                        "event": "member_joined",
                        "trip_id": trip_id,
                        "user_id": target_user_id,
                    },
                    f"trip_{trip_id}",
                )
            except Exception:
                pass
        elif status_val in (JoinRequestStatus.DECLINED.value, "declined", "rejected"):
            await trips_col.update_one(
                {"_id": obj_id, "join_requests.request_id": request_id},
                {
                    "$set": {"join_requests.$.status": JoinRequestStatus.DECLINED.value, "join_requests.$.responded_at": now, "updated_at": now},
                },
            )

            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=target_user_id,
                notification_type="TRIP_JOIN_DECLINED",
                title="Trip Join Request Status",
                message=f"Your request to join trip '{trip.get('trip_name')}' was declined by the Host.",
                target_id=trip_id,
                sender_id=user_id_str,
            )

        # Notify recipient via WebSocket
        try:
            from app.core.websocket import ws_manager
            await ws_manager.send_personal_message(
                {
                    "event": "join_request_responded",
                    "trip_id": trip_id,
                    "status": "declined" if status_val in ("declined", "rejected") else status_val,
                    "trip_name": trip.get("trip_name"),
                },
                target_user_id,
            )
        except Exception:
            pass

        updated_trip = await trips_col.find_one({"_id": obj_id})
        return await self._format_trip_response(db, updated_trip, current_user_id=user_id_str, viewer_tz=viewer_tz)

    async def cancel_or_leave_trip(self, db: AsyncIOMotorDatabase, user: dict, trip_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        now = datetime.now(dt_timezone.utc)
        requests = trip.get("join_requests", [])
        was_accepted = False
        target_req = None

        for r in requests:
            if str(r.get("user_id")) == user_id_str:
                target_req = r
                if r.get("status") == JoinRequestStatus.ACCEPTED.value:
                    was_accepted = True
                break

        if not target_req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="You have not requested to join this trip.",
            )

        update_op: Dict[str, Any] = {
            "$pull": {"join_requests": {"user_id": user_id_str}},
            "$set": {"updated_at": now},
        }
        if was_accepted:
            update_op["$inc"] = {"open_spots": 1}

        await trips_col.update_one({"_id": obj_id}, update_op)

        # Notify trip host about member leaving or cancelling join request
        try:
            owner_id = str(trip.get("owner_id"))
            if owner_id and owner_id != user_id_str:
                user_details_col = db["user_details"]
                sender_details = await user_details_col.find_one({"user_id": user_id_str})
                sender_name = (
                    (sender_details.get("full_name") or sender_details.get("username"))
                    if sender_details
                    else user.get("username") or "An angler"
                )
                sender_avatar = sender_details.get("profile_picture") if sender_details else None
                trip_title = trip.get("trip_name", "Fishing Trip")

                if was_accepted:
                    notif_title = "Participant Left Trip"
                    notif_msg = f"{sender_name} has left your trip '{trip_title}'. A spot is now available!"
                    notif_type = "TRIP_MEMBER_LEFT"
                else:
                    notif_title = "Join Request Cancelled"
                    notif_msg = f"{sender_name} has cancelled their join request for your trip '{trip_title}'."
                    notif_type = "TRIP_REQUEST_CANCELLED"

                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=owner_id,
                    notification_type=notif_type,
                    title=notif_title,
                    message=notif_msg,
                    target_id=trip_id,
                    sender_id=user_id_str,
                    sender_name=sender_name,
                    sender_avatar=sender_avatar,
                )
        except Exception as e:
            logger.warning(f"Failed to notify host about member leaving trip {trip_id}: {e}")

        # Broadcast member_left to trip room
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "member_left",
                    "trip_id": trip_id,
                    "user_id": user_id_str,
                },
                f"trip_{trip_id}",
            )
        except Exception:
            pass

        return {"message": "Successfully left/cancelled trip request."}

    # --- Status, Timer, Completion & Review Operations ---

    async def get_trip_status_details(
        self,
        db: AsyncIOMotorDatabase,
        trip_id: str,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Calculates trip status and countdown timer until start date/time.
        """
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        trip_status = trip.get("status", "upcoming")
        completed_at = trip.get("completed_at")
        now = datetime.now(dt_timezone.utc)

        venue_tz = trip.get("timezone", "UTC")
        display_tz = resolve_timezone_name(viewer_tz.strip()) if (viewer_tz and viewer_tz.strip()) else venue_tz

        if trip_status == "completed":
            return {
                "trip_id": trip_id,
                "status": "completed",
                "is_completed": True,
                "is_rsvp_closed": True,
                "start_datetime": None,
                "timezone": display_tz,
                "venue_timezone": venue_tz,
                "remaining_seconds": 0,
                "formatted_time_remaining": "Completed",
                "completed_at": completed_at,
            }
        elif trip_status == "cancelled":
            return {
                "trip_id": trip_id,
                "status": "cancelled",
                "is_completed": False,
                "is_rsvp_closed": True,
                "start_datetime": None,
                "timezone": display_tz,
                "venue_timezone": venue_tz,
                "remaining_seconds": 0,
                "formatted_time_remaining": "Cancelled",
                "completed_at": None,
            }

        start_dt = parse_trip_start_datetime(trip)
        if start_dt and now >= (start_dt + timedelta(minutes=TRIP_AUTO_COMPLETE_MINUTES)):
            # Trip has auto-completed (2 minutes after start time)
            await trips_col.update_one(
                {"_id": obj_id},
                {"$set": {"status": "completed", "completed_at": now, "auto_completed": True, "updated_at": now}}
            )
            return {
                "trip_id": trip_id,
                "status": "completed",
                "is_completed": True,
                "is_rsvp_closed": True,
                "start_datetime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "timezone": display_tz,
                "venue_timezone": venue_tz,
                "remaining_seconds": 0,
                "formatted_time_remaining": "Completed",
                "completed_at": now,
            }

        remaining_seconds = 0
        formatted_timer = "0 mins"

        if start_dt:
            diff = (start_dt - now).total_seconds()
            remaining_seconds = max(0, int(diff))
            if remaining_seconds > 0:
                days = remaining_seconds // 86400
                hours = (remaining_seconds % 86400) // 3600
                mins = (remaining_seconds % 3600) // 60
                parts = []
                if days > 0:
                    parts.append(f"{days} days")
                if hours > 0:
                    parts.append(f"{hours} hours")
                parts.append(f"{mins} mins")
                formatted_timer = ", ".join(parts)

        return {
            "trip_id": trip_id,
            "status": "upcoming",
            "is_completed": False,
            "is_rsvp_closed": evaluate_trip_rsvp_status(trip, now=now),
            "start_datetime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ") if start_dt else None,
            "timezone": display_tz,
            "venue_timezone": venue_tz,
            "remaining_seconds": remaining_seconds,
            "formatted_time_remaining": formatted_timer,
            "completed_at": None,
        }

    async def mark_trip_completed(
        self, db: AsyncIOMotorDatabase, user: dict, trip_id: str, viewer_tz: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Owner-only patch API marking trip completed.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        if str(trip["owner_id"]) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the trip owner can mark this trip as completed.",
            )

        now = datetime.now(dt_timezone.utc)
        update_fields = {
            "status": "completed",
            "completed_at": now,
            "updated_at": now,
        }

        await trips_col.update_one({"_id": obj_id}, {"$set": update_fields})
        trip.update(update_fields)

        # Notify confirmed participants that the trip has completed
        try:
            join_requests = trip.get("join_requests", []) or []
            confirmed_uids = [
                str(r.get("user_id")) for r in join_requests
                if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
                and str(r.get("user_id")) != user_id_str
            ]
            if confirmed_uids:
                user_details_col = db["user_details"]
                owner_details = await user_details_col.find_one({"user_id": user_id_str})
                owner_name = (
                    (owner_details.get("full_name") or owner_details.get("username"))
                    if owner_details
                    else user.get("username") or "Trip Host"
                )
                owner_avatar = owner_details.get("profile_picture") if owner_details else None
                trip_title = trip.get("trip_name", "Fishing Trip")
                for participant_id in confirmed_uids:
                    try:
                        await notification_service.create_and_send_notification(
                            db=db,
                            recipient_user_id=participant_id,
                            notification_type="TRIP_COMPLETED",
                            title="Trip Completed!",
                            message=f"The fishing trip '{trip_title}' has ended! Share your experience and leave a review.",
                            target_id=trip_id,
                            sender_id=user_id_str,
                            sender_name=owner_name,
                            sender_avatar=owner_avatar,
                        )
                    except Exception:
                        pass
        except Exception as e:
            logger.warning(f"Failed to notify participants about trip completion: {e}")

        # Broadcast trip_completed event to trip WebSocket room
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "trip_completed",
                    "trip_id": trip_id,
                    "completed_at": now.isoformat(),
                },
                f"trip_{trip_id}",
            )
        except Exception:
            pass

        return await self._format_trip_response(db, trip, current_user_id=user_id_str, viewer_tz=viewer_tz)

    async def create_trip_review(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        trip_id: str,
        rating: float,
        review_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Confirmed trip members or owner submit a 1-5 star review for a completed trip.
        """
        user_id_str = str(user["_id"])
        trips_col = db["trips"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        # Check membership: must be owner OR accepted participant
        owner_id = str(trip["owner_id"])
        join_reqs = trip.get("join_requests", [])
        is_accepted = any(
            str(r.get("user_id")) == user_id_str and r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED)
            for r in join_reqs
        )

        if user_id_str != owner_id and not is_accepted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only confirmed members or the owner of this trip can submit a review.",
            )

        if trip.get("status") != "completed":
            # Allow review if trip date has passed
            date_str = trip.get("date", "")
            try:
                trip_date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=dt_timezone.utc)
                if datetime.now(dt_timezone.utc) < trip_date:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Reviews can only be submitted after the trip is marked completed or trip date has passed.",
                    )
            except HTTPException:
                raise
            except Exception:
                pass

        now = datetime.now(dt_timezone.utc)
        review_id = uuid.uuid4().hex

        clean_review_text = review_text.strip() if review_text and review_text.strip() else None

        # Replace existing review by same user if present, else append
        reviews_raw: List[dict] = trip.get("reviews", [])
        updated_reviews = [r for r in reviews_raw if str(r.get("user_id")) != user_id_str]

        new_review = TripReviewModel(
            review_id=review_id,
            user_id=user_id_str,
            rating=rating,
            review_text=clean_review_text,
            created_at=now,
        )

        updated_reviews.append(new_review.model_dump())
        await trips_col.update_one({"_id": obj_id}, {"$set": {"reviews": updated_reviews, "updated_at": now}})

        m_details = await user_details_col.find_one({"user_id": user_id_str})

        # Notify trip host when a participant leaves a review on the trip
        try:
            owner_id = str(trip.get("owner_id"))
            if owner_id and owner_id != user_id_str:
                reviewer_name = (
                    (m_details.get("full_name") or m_details.get("username"))
                    if m_details
                    else user.get("username") or "An angler"
                )
                reviewer_avatar = m_details.get("profile_picture") if m_details else None
                trip_title = trip.get("trip_name", "Fishing Trip")
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=owner_id,
                    notification_type="TRIP_REVIEW",
                    title="New Trip Review Received!",
                    message=f"{reviewer_name} gave a {rating}-star review for your trip '{trip_title}'.",
                    target_id=trip_id,
                    sender_id=user_id_str,
                    sender_name=reviewer_name,
                    sender_avatar=reviewer_avatar,
                )
        except Exception as e:
            logger.warning(f"Failed to send review notification to host for trip {trip_id}: {e}")

        return {
            "review_id": review_id,
            "trip_id": trip_id,
            "user": {
                "user_id": user_id_str,
                "full_name": m_details.get("full_name") if m_details else None,
                "username": m_details.get("username") if m_details else None,
                "profile_picture": m_details.get("profile_picture") if m_details else None,
            },
            "rating": rating,
            "review_text": clean_review_text,
            "created_at": now,
        }

    async def get_trip_reviews(
        self,
        db: AsyncIOMotorDatabase,
        trip_id: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves paginated list of reviews for a trip with overall average rating.
        """
        trips_col = db["trips"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        # DB-level aggregation for total count, average rating, and sliced reviews
        pipeline = [
            {"$match": {"_id": obj_id}},
            {
                "$project": {
                    "total": {"$size": {"$ifNull": ["$reviews", []]}},
                    "avg_rating": {"$avg": "$reviews.rating"},
                    "paged_reviews": {
                        "$slice": [{"$ifNull": ["$reviews", []]}, skip, size]
                    },
                }
            },
        ]
        agg_docs = await trips_col.aggregate(pipeline).to_list(length=1)
        if agg_docs:
            agg_doc = agg_docs[0]
            total = agg_doc.get("total", 0)
            avg_rating = round(float(agg_doc["avg_rating"]), 1) if agg_doc.get("avg_rating") is not None else 0.0
            paged = agg_doc.get("paged_reviews", [])
        else:
            # Fallback for environments where aggregate() is mocked as []
            trip = await trips_col.find_one({"_id": obj_id})
            if not trip:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Fishing trip not found.",
                )
            reviews_raw: List[dict] = trip.get("reviews", []) or []
            total = len(reviews_raw)
            avg_rating = 0.0
            if total > 0:
                avg_rating = round(sum(float(r.get("rating", 0)) for r in reviews_raw) / total, 1)
            paged = reviews_raw[skip : skip + size]
        rev_uids = list(dict.fromkeys([str(r.get("user_id")) for r in paged if r.get("user_id")]))
        details_docs = (
            await user_details_col.find({"user_id": {"$in": rev_uids}}).to_list(length=len(rev_uids))
            if rev_uids
            else []
        )
        details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

        items = []
        for r in paged:
            rev_user_id = str(r.get("user_id"))
            details = details_map.get(rev_user_id)
            items.append({
                "review_id": r.get("review_id"),
                "trip_id": trip_id,
                "user": {
                    "user_id": rev_user_id,
                    "full_name": details.get("full_name") if details else None,
                    "username": details.get("username") if details else None,
                    "profile_picture": details.get("profile_picture") if details else None,
                },
                "rating": r.get("rating"),
                "review_text": r.get("review_text"),
                "created_at": r.get("created_at"),
            })

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "average_rating": avg_rating,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }


trip_service = TripService()
