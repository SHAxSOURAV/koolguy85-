import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.review import ReviewModel, ReviewType
from app.models.trip import JoinRequestStatus
from app.schemas.review import (
    TripReviewListResponse,
    TripReviewRequest,
    TripReviewResponse,
    UserProfileReviewsResponse,
    UserReviewsSummary,
)


class ReviewService:
    """
    Modular Two-Way Review Service for Fishing Trips & Angler Profiles:
    1. Buddy -> Host Reviews (Feedback on trip organizer)
    2. Host -> Buddy Reviews (Feedback on participating angler)
    3. Separate Host Profile Rating vs Buddy Profile Rating
    """

    async def _format_user_summary(self, db: AsyncIOMotorDatabase, user_id: str) -> dict:
        user_details_col = db["user_details"]
        users_col = db["users"]
        reviews_col = db["trip_reviews"]

        details = await user_details_col.find_one({"user_id": user_id})
        is_verified = False
        if ObjectId.is_valid(user_id):
            u_doc = await users_col.find_one({"_id": ObjectId(user_id)})
            if u_doc:
                is_verified = bool(u_doc.get("is_identity_verified") or u_doc.get("is_verified"))

        username = details.get("username") if details and details.get("username") else f"angler_{user_id[:6]}"

        host_pipeline = [
            {"$match": {"reviewee_user_id": user_id, "review_type": "host"}},
            {"$group": {"_id": None, "avg_rating": {"$avg": "$rating"}}},
        ]
        host_res = await reviews_col.aggregate(host_pipeline).to_list(length=1)
        host_rating = round(host_res[0]["avg_rating"], 1) if host_res else 0.0

        buddy_pipeline = [
            {"$match": {"reviewee_user_id": user_id, "review_type": "buddy"}},
            {"$group": {"_id": None, "avg_rating": {"$avg": "$rating"}}},
        ]
        buddy_res = await reviews_col.aggregate(buddy_pipeline).to_list(length=1)
        buddy_rating = round(buddy_res[0]["avg_rating"], 1) if buddy_res else 0.0

        return {
            "user_id": user_id,
            "full_name": details.get("full_name") if details else None,
            "username": username,
            "profile_picture": details.get("profile_picture") if details else None,
            "host_rating": host_rating,
            "buddy_rating": buddy_rating,
            "is_verified": is_verified,
        }

    async def create_trip_review(
        self,
        db: AsyncIOMotorDatabase,
        trip_id: str,
        current_user: dict,
        payload: TripReviewRequest,
    ) -> Dict[str, Any]:
        trips_col = db["trips"]
        reviews_col = db["trip_reviews"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip or trip.get("is_deleted"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found or has been removed.",
            )

        current_user_id = str(current_user["_id"])
        owner_id = str(trip["owner_id"])
        join_reqs = trip.get("join_requests", [])

        # List of confirmed accepted buddy user IDs
        accepted_buddy_ids = [
            str(r.get("user_id"))
            for r in join_reqs
            if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
        ]

        is_owner = (current_user_id == owner_id)
        is_accepted_buddy = (current_user_id in accepted_buddy_ids)

        if not is_owner and not is_accepted_buddy:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only confirmed members or the host of this trip can submit a review.",
            )

        # Ensure trip has concluded
        if trip.get("status") != "completed":
            date_str = trip.get("date", "")
            try:
                trip_date = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) < trip_date:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Reviews can only be submitted after the trip is completed or the trip date has passed.",
                    )
            except HTTPException:
                raise
            except Exception:
                pass

        # Determine review direction
        if is_owner:
            # Host reviewing a Buddy
            target_buddy_id = (payload.reviewee_user_id or "").strip()
            if not target_buddy_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="As the trip host, you must specify 'reviewee_user_id' for the buddy you are reviewing.",
                )
            if target_buddy_id == current_user_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="You cannot review yourself.",
                )
            if target_buddy_id not in accepted_buddy_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The specified user was not a confirmed participant in this trip.",
                )
            reviewee_id = target_buddy_id
            review_type = ReviewType.BUDDY
        else:
            # Buddy reviewing the Host or a fellow Buddy
            target_user_id = (payload.reviewee_user_id or "").strip()
            if not target_user_id or target_user_id == owner_id:
                reviewee_id = owner_id
                review_type = ReviewType.HOST
            else:
                if target_user_id == current_user_id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="You cannot review yourself.",
                    )
                if target_user_id not in accepted_buddy_ids:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="The specified user was not a confirmed participant in this trip.",
                    )
                reviewee_id = target_user_id
                review_type = ReviewType.BUDDY

        now = datetime.now(timezone.utc)
        rating_val = max(1.0, min(5.0, round(float(payload.rating), 1)))

        # Upsert in dedicated trip_reviews collection
        existing = await reviews_col.find_one({
            "trip_id": trip_id,
            "reviewer_user_id": current_user_id,
            "reviewee_user_id": reviewee_id,
        })

        clean_review_text = payload.review_text.strip() if payload.review_text and payload.review_text.strip() else None

        if existing:
            review_id = existing["review_id"]
            await reviews_col.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "rating": rating_val,
                        "review_text": clean_review_text,
                        "review_type": review_type.value,
                        "updated_at": now,
                    }
                }
            )
        else:
            review_id = uuid.uuid4().hex
            new_review = ReviewModel(
                review_id=review_id,
                trip_id=trip_id,
                reviewer_user_id=current_user_id,
                reviewee_user_id=reviewee_id,
                review_type=review_type,
                rating=rating_val,
                review_text=clean_review_text,
                created_at=now,
                updated_at=now,
            )
            await reviews_col.insert_one(new_review.model_dump(exclude={"id"}))

        reviewer_summary = await self._format_user_summary(db, current_user_id)
        reviewee_summary = await self._format_user_summary(db, reviewee_id)

        # Send in-app & push notification to reviewee
        try:
            from app.services.notification_service import notification_service
            trip_title = trip.get("trip_name", "Fishing Trip")
            rev_name = reviewer_summary.get("full_name") or reviewer_summary.get("username") or "An angler"
            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=reviewee_id,
                notification_type="TRIP_REVIEW",
                title="New Review Received!",
                message=f"{rev_name} gave you a {rating_val}-star review for trip '{trip_title}'.",
                target_id=trip_id,
                sender_id=current_user_id,
                sender_name=rev_name,
                sender_avatar=reviewer_summary.get("profile_picture"),
            )
        except Exception:
            pass

        return {
            "review_id": review_id,
            "trip_id": trip_id,
            "review_type": review_type.value,
            "reviewer": reviewer_summary,
            "reviewee": reviewee_summary,
            "rating": rating_val,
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
        review_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        trips_col = db["trips"]
        reviews_col = db["trip_reviews"]

        try:
            obj_id = ObjectId(trip_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid trip ID format.",
            )

        trip = await trips_col.find_one({"_id": obj_id})
        if not trip or trip.get("is_deleted"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fishing trip not found.",
            )

        query: Dict[str, Any] = {"trip_id": trip_id}
        if review_type and review_type.strip().lower() in ["host", "buddy"]:
            query["review_type"] = review_type.strip().lower()

        # Aggregate overall, host, and buddy ratings
        all_reviews = [doc async for doc in reviews_col.find({"trip_id": trip_id})]
        total_all = len(all_reviews)
        avg_rating = round(sum(r.get("rating", 0) for r in all_reviews) / total_all, 1) if total_all > 0 else 0.0

        host_revs = [r for r in all_reviews if r.get("review_type") == "host"]
        host_avg = round(sum(r.get("rating", 0) for r in host_revs) / len(host_revs), 1) if host_revs else 0.0

        buddy_revs = [r for r in all_reviews if r.get("review_type") == "buddy"]
        buddy_avg = round(sum(r.get("rating", 0) for r in buddy_revs) / len(buddy_revs), 1) if buddy_revs else 0.0

        total_matching = await reviews_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = reviews_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for r in cursor:
            rev_summary = await self._format_user_summary(db, r["reviewer_user_id"])
            ree_summary = await self._format_user_summary(db, r["reviewee_user_id"])
            items.append({
                "review_id": r.get("review_id"),
                "trip_id": trip_id,
                "review_type": r.get("review_type", "host"),
                "reviewer": rev_summary,
                "reviewee": ree_summary,
                "rating": float(r.get("rating", 5.0)),
                "review_text": r.get("review_text"),
                "created_at": r.get("created_at"),
            })

        has_more = (skip + len(items)) < total_matching
        return {
            "items": items,
            "total": total_matching,
            "average_rating": avg_rating,
            "host_average_rating": host_avg,
            "buddy_average_rating": buddy_avg,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_user_profile_reviews(
        self,
        db: AsyncIOMotorDatabase,
        target_user_id: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        review_type: Optional[str] = "all",
    ) -> Dict[str, Any]:
        reviews_col = db["trip_reviews"]
        users_col = db["users"]

        if ObjectId.is_valid(target_user_id):
            u_check = await users_col.find_one({"_id": ObjectId(target_user_id)})
            if not u_check:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found.")

        # 1. Host Reviews Summary (reviews received when user hosted a trip)
        host_pipeline = [
            {"$match": {"reviewee_user_id": target_user_id, "review_type": "host"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        host_res = await reviews_col.aggregate(host_pipeline).to_list(length=1)
        host_summary = {
            "total_reviews": host_res[0]["total"] if host_res else 0,
            "average_rating": round(host_res[0]["avg_rating"], 1) if host_res else 0.0,
        }

        # 2. Buddy Reviews Summary (reviews received when user joined as a participant)
        buddy_pipeline = [
            {"$match": {"reviewee_user_id": target_user_id, "review_type": "buddy"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        buddy_res = await reviews_col.aggregate(buddy_pipeline).to_list(length=1)
        buddy_summary = {
            "total_reviews": buddy_res[0]["total"] if buddy_res else 0,
            "average_rating": round(buddy_res[0]["avg_rating"], 1) if buddy_res else 0.0,
        }

        # Query items based on review_type filter
        query: Dict[str, Any] = {"reviewee_user_id": target_user_id}
        clean_type = (review_type or "all").strip().lower()
        if clean_type in ["host", "buddy"]:
            query["review_type"] = clean_type

        total_matching = await reviews_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = reviews_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for r in cursor:
            rev_summary = await self._format_user_summary(db, r["reviewer_user_id"])
            ree_summary = await self._format_user_summary(db, r["reviewee_user_id"])
            items.append({
                "review_id": r.get("review_id"),
                "trip_id": r.get("trip_id"),
                "review_type": r.get("review_type", "host"),
                "reviewer": rev_summary,
                "reviewee": ree_summary,
                "rating": float(r.get("rating", 5.0)),
                "review_text": r.get("review_text"),
                "created_at": r.get("created_at"),
            })

        has_more = (skip + len(items)) < total_matching
        return {
            "user_id": target_user_id,
            "host_summary": host_summary,
            "buddy_summary": buddy_summary,
            "filter_applied": clean_type if clean_type in ["host", "buddy"] else "all",
            "items": items,
            "total": total_matching,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }


review_service = ReviewService()
