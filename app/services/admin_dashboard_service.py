import asyncio
from datetime import datetime, time, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.admin_dashboard import ActivityItem, DashboardActivitiesResponse, DashboardSummaryCardsResponse


class AdminDashboardService:
    async def get_summary_stats(self, db: AsyncIOMotorDatabase) -> DashboardSummaryCardsResponse:
        users_col = db["users"]
        verifications_col = db["user_verifications"]
        post_reports_col = db["post_reports"]
        support_tickets_col = db["support_tickets"]

        # 1. Total non-admin users
        total_users_task = users_col.count_documents({"role": {"$ne": "Admin"}})

        # 2. Verified Anglers (Users with is_identity_verified=True)
        verified_anglers_task = users_col.count_documents({
            "role": {"$ne": "Admin"},
            "is_identity_verified": True,
        })

        # 3. Pending Verify (Verifications awaiting admin approval)
        pending_verify_task = verifications_col.count_documents({
            "status": "pending_admin_approval",
        })

        # 4. Reported Posts (Pending or active reported posts)
        reported_posts_task = post_reports_col.count_documents({
            "status": {"$ne": "dismissed"},
        })

        # 5. Help & Support tickets
        help_and_support_task = support_tickets_col.count_documents({})

        total_users, verified_anglers, pending_verify, reported_posts, help_and_support = await asyncio.gather(
            total_users_task,
            verified_anglers_task,
            pending_verify_task,
            reported_posts_task,
            help_and_support_task,
        )

        # Fallback check for identity_verifications if user_verifications had 0
        if pending_verify == 0:
            legacy_pending = await db["identity_verifications"].count_documents({"status": "pending_admin_approval"})
            pending_verify = max(pending_verify, legacy_pending)

        return DashboardSummaryCardsResponse(
            total_users=total_users,
            verified_anglers=verified_anglers,
            pending_verify=pending_verify,
            reported_posts=reported_posts,
            help_and_support=help_and_support,
        )

    def _get_time_windows(self, period: str) -> Tuple[Tuple[datetime, datetime], Tuple[datetime, datetime], str]:
        now = datetime.now(timezone.utc)
        period = (period or "today").strip().lower()

        if period == "yesterday":
            start_yesterday = datetime.combine(now.date() - timedelta(days=1), time.min, tzinfo=timezone.utc)
            end_yesterday = datetime.combine(now.date() - timedelta(days=1), time.max, tzinfo=timezone.utc)
            start_prev = datetime.combine(now.date() - timedelta(days=2), time.min, tzinfo=timezone.utc)
            end_prev = datetime.combine(now.date() - timedelta(days=2), time.max, tzinfo=timezone.utc)
            return (start_yesterday, end_yesterday), (start_prev, end_prev), "Day Before Yesterday"

        elif period in ["last_7_days", "7days", "week"]:
            curr_start = now - timedelta(days=7)
            prev_start = now - timedelta(days=14)
            return (curr_start, now), (prev_start, curr_start), "Previous 7 Days"

        elif period in ["last_30_days", "30days", "month"]:
            curr_start = now - timedelta(days=30)
            prev_start = now - timedelta(days=60)
            return (curr_start, now), (prev_start, curr_start), "Previous 30 Days"

        elif period == "this_month":
            curr_start = datetime(now.year, now.month, 1, 0, 0, 0, tzinfo=timezone.utc)
            prev_month = 12 if now.month == 1 else now.month - 1
            prev_year = now.year - 1 if now.month == 1 else now.year
            prev_start = datetime(prev_year, prev_month, 1, 0, 0, 0, tzinfo=timezone.utc)
            days_in = (now - curr_start).total_seconds()
            prev_end = prev_start + timedelta(seconds=days_in)
            return (curr_start, now), (prev_start, prev_end), "Last Month"

        else:  # Default "today"
            start_today = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
            start_yesterday = datetime.combine(now.date() - timedelta(days=1), time.min, tzinfo=timezone.utc)
            end_yesterday = datetime.combine(now.date() - timedelta(days=1), time.max, tzinfo=timezone.utc)
            return (start_today, now), (start_yesterday, end_yesterday), "Yesterday"

    def _calculate_trend(self, curr: int, prev: int, comp_unit: str) -> ActivityItem:
        if curr == prev:
            return ActivityItem(
                count=curr,
                previous_count=prev,
                percentage_change=0.0,
                trend="equal",
                comparison_text=f"Equal To {comp_unit}",
            )
        if prev == 0 and curr > 0:
            return ActivityItem(
                count=curr,
                previous_count=prev,
                percentage_change=100.0,
                trend="higher",
                comparison_text=f"100% Higher Than {comp_unit}",
            )
        if prev > 0 and curr == 0:
            return ActivityItem(
                count=curr,
                previous_count=prev,
                percentage_change=-100.0,
                trend="lower",
                comparison_text=f"100% Lower Than {comp_unit}",
            )

        pct = round(((curr - prev) / prev) * 100.0, 1)
        formatted_pct = f"{abs(pct):.0f}%" if pct.is_integer() else f"{abs(pct)}%"
        trend_str = "higher" if pct > 0 else "lower"
        comparison_text = f"{formatted_pct} {'Higher' if pct > 0 else 'Lower'} Than {comp_unit}"

        return ActivityItem(
            count=curr,
            previous_count=prev,
            percentage_change=pct,
            trend=trend_str,
            comparison_text=comparison_text,
        )

    async def get_activities(self, db: AsyncIOMotorDatabase, period: str = "today") -> DashboardActivitiesResponse:
        (curr_start, curr_end), (prev_start, prev_end), comp_unit = self._get_time_windows(period)

        users_col = db["users"]
        verifications_col = db["user_verifications"]
        support_tickets_col = db["support_tickets"]

        # Tasks for concurrent execution
        curr_users_task = users_col.count_documents({
            "role": {"$ne": "Admin"},
            "created_at": {"$gte": curr_start, "$lte": curr_end},
        })
        prev_users_task = users_col.count_documents({
            "role": {"$ne": "Admin"},
            "created_at": {"$gte": prev_start, "$lte": prev_end},
        })
        curr_ver_task = verifications_col.count_documents({
            "created_at": {"$gte": curr_start, "$lte": curr_end},
        })
        prev_ver_task = verifications_col.count_documents({
            "created_at": {"$gte": prev_start, "$lte": prev_end},
        })
        curr_tickets_task = support_tickets_col.count_documents({
            "created_at": {"$gte": curr_start, "$lte": curr_end},
        })
        prev_tickets_task = support_tickets_col.count_documents({
            "created_at": {"$gte": prev_start, "$lte": prev_end},
        })

        curr_users, prev_users, curr_ver, prev_ver, curr_tickets, prev_tickets = await asyncio.gather(
            curr_users_task,
            prev_users_task,
            curr_ver_task,
            prev_ver_task,
            curr_tickets_task,
            prev_tickets_task,
        )

        if curr_ver == 0 and prev_ver == 0:
            legacy_col = db["identity_verifications"]
            curr_ver = await legacy_col.count_documents({"created_at": {"$gte": curr_start, "$lte": curr_end}})
            prev_ver = await legacy_col.count_documents({"created_at": {"$gte": prev_start, "$lte": prev_end}})

        users_joined_item = self._calculate_trend(curr_users, prev_users, comp_unit)
        new_verifications_item = self._calculate_trend(curr_ver, prev_ver, comp_unit)
        new_support_item = self._calculate_trend(curr_tickets, prev_tickets, comp_unit)

        return DashboardActivitiesResponse(
            period=period,
            users_joined=users_joined_item,
            new_verifications=new_verifications_item,
            new_help_and_support=new_support_item,
        )

    async def get_recent_users(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        include_hidden: bool = False,
    ) -> Dict[str, Any]:
        users_col = db["users"]
        user_details_col = db["user_details"]

        query: Dict[str, Any] = {"role": {"$ne": "Admin"}}

        if status_filter:
            sf = status_filter.strip().lower()
            if sf == "active":
                query["is_blocked"] = False
                query["is_verified"] = True
                query["is_hidden"] = {"$ne": True}
            elif sf == "blocked":
                query["is_blocked"] = True
            elif sf == "hidden":
                query["is_hidden"] = True
            elif sf == "unverified":
                query["is_verified"] = False
        else:
            if not include_hidden:
                query["is_hidden"] = {"$ne": True}

        if search:
            s = search.strip()
            matching_uds = user_details_col.find(
                {
                    "$or": [
                        {"full_name": {"$regex": s, "$options": "i"}},
                        {"username": {"$regex": s, "$options": "i"}},
                    ]
                },
                {"user_id": 1},
            ).limit(200)
            matched_uids = []
            async for ud in matching_uds:
                matched_uids.append(ud.get("user_id"))

            search_conds: List[Dict[str, Any]] = [
                {"email": {"$regex": s, "$options": "i"}},
            ]
            if matched_uids:
                matched_obj_ids = [ObjectId(uid) for uid in matched_uids if ObjectId.is_valid(uid)]
                if matched_obj_ids:
                    search_conds.append({"_id": {"$in": matched_obj_ids}})

            if "$or" in query:
                query["$and"] = [{"$or": search_conds}, {"$or": query.pop("$or")}]
            else:
                query["$or"] = search_conds

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = users_col.count_documents(query)
        docs_task = users_col.find(
            query,
            {
                "email": 1,
                "created_at": 1,
                "is_blocked": 1,
                "blocked_reason": 1,
                "is_hidden": 1,
                "hidden_reason": 1,
                "is_identity_verified": 1,
                "is_verified": 1,
                "is_onboarding_complete": 1,
            },
        ).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total, user_docs = await asyncio.gather(total_task, docs_task)

        items: List[Dict[str, Any]] = []
        if user_docs:
            uids = [str(u["_id"]) for u in user_docs]
            details_docs = await user_details_col.find(
                {"user_id": {"$in": uids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1},
            ).to_list(length=len(uids))
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            for user_doc in user_docs:
                uid_str = str(user_doc["_id"])
                details = details_map.get(uid_str)

                full_name = details.get("full_name") if details else None
                username = details.get("username") if details else None
                profile_pic = details.get("profile_picture") if details else None

                created_dt = user_doc.get("created_at") or datetime.now(timezone.utc)
                joined_on_str = created_dt.strftime("%b %d, %Y")

                is_blocked = bool(user_doc.get("is_blocked", False))
                is_hidden = bool(user_doc.get("is_hidden", False))
                is_verified = bool(user_doc.get("is_verified", False))

                if is_hidden:
                    status_badge = "Hidden"
                elif is_blocked:
                    status_badge = "Blocked"
                elif is_verified:
                    status_badge = "Active"
                else:
                    status_badge = "Unverified"

                items.append({
                    "id": uid_str,
                    "full_name": full_name,
                    "username": username,
                    "email": user_doc.get("email", ""),
                    "profile_picture": profile_pic,
                    "joined_on": joined_on_str,
                    "created_at": created_dt,
                    "status": status_badge,
                    "is_blocked": is_blocked,
                    "blocked_reason": user_doc.get("blocked_reason"),
                    "is_hidden": is_hidden,
                    "hidden_reason": user_doc.get("hidden_reason"),
                    "is_identity_verified": bool(user_doc.get("is_identity_verified", False)),
                    "is_verified": is_verified,
                    "is_onboarding_complete": bool(user_doc.get("is_onboarding_complete", False)),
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

    async def get_hidden_users(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        return await self.get_recent_users(
            db=db,
            page=page,
            size=size,
            offset=offset,
            search=search,
            status_filter="hidden",
            include_hidden=True,
        )

    async def get_blocked_users(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        return await self.get_recent_users(
            db=db,
            page=page,
            size=size,
            offset=offset,
            search=search,
            status_filter="blocked",
            include_hidden=True,
        )

    async def get_admin_user_detail(self, db: AsyncIOMotorDatabase, user_id: str) -> Dict[str, Any]:
        users_col = db["users"]
        user_details_col = db["user_details"]
        verifications_col = db["user_verifications"]
        posts_col = db["posts"]
        trips_col = db["trips"]
        buddies_col = db["user_buddies"]
        post_reports_col = db["post_reports"]

        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID format.")

        user_doc = await users_col.find_one({"_id": obj_id})
        if not user_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        # Run subsequent detail and stats queries concurrently
        details_task = user_details_col.find_one({"user_id": user_id})
        ver_task = verifications_col.find_one({"user_id": user_id}, sort=[("created_at", -1)])
        posts_task = posts_col.count_documents({"user_id": user_id})
        trips_task = trips_col.count_documents({"$or": [{"owner_id": user_id}, {"creator_id": user_id}]})
        buddies_task = buddies_col.count_documents({"user_id": user_id})
        reports_task = post_reports_col.count_documents({"post_owner_id": user_id})

        details_doc, ver_doc, total_posts, total_trips, total_buddies, total_reports = await asyncio.gather(
            details_task, ver_task, posts_task, trips_task, buddies_task, reports_task
        )

        if not ver_doc:
            ver_doc = await db["identity_verifications"].find_one({"user_id": user_id}, sort=[("created_at", -1)])

        return {
            "user_id": user_id,
            "email": user_doc.get("email", ""),
            "role": str(user_doc.get("role", "User")),
            "is_verified": bool(user_doc.get("is_verified", False)),
            "is_identity_verified": bool(user_doc.get("is_identity_verified", False)),
            "is_onboarding_complete": bool(user_doc.get("is_onboarding_complete", False)),
            "is_blocked": bool(user_doc.get("is_blocked", False)),
            "blocked_reason": user_doc.get("blocked_reason"),
            "is_hidden": bool(user_doc.get("is_hidden", False)),
            "hidden_reason": user_doc.get("hidden_reason"),
            "created_at": user_doc.get("created_at"),
            "last_active_at": user_doc.get("last_active_at"),
            "user_details": {
                "full_name": details_doc.get("full_name"),
                "username": details_doc.get("username"),
                "profile_picture": details_doc.get("profile_picture"),
                "city": details_doc.get("city"),
                "state": details_doc.get("state"),
                "address": details_doc.get("address") or (
                    f"{details_doc.get('city')}, {details_doc.get('state')}"
                    if details_doc.get("city") and details_doc.get("state")
                    else details_doc.get("city") or details_doc.get("state")
                ),
                "experience_label": details_doc.get("experience_label"),
                "experience_level": (
                    details_doc.get("experience_level")
                    or (details_doc.get("experience_label").capitalize() if details_doc.get("experience_label") else None)
                ),
                "favorite_fishing": details_doc.get("favorite_fishing", []),
                "phone_number": details_doc.get("phone_number") or details_doc.get("phone"),
                "bio": details_doc.get("bio"),
            } if details_doc else None,
            "verification_info": {
                "id": str(ver_doc["_id"]),
                "status": ver_doc.get("status"),
                "id_type": ver_doc.get("id_type"),
                "id_front_url": ver_doc.get("id_front_url"),
                "id_back_url": ver_doc.get("id_back_url"),
                "selfie_url": ver_doc.get("selfie_url"),
                "submitted_at": ver_doc.get("created_at"),
                "files_purged": bool(ver_doc.get("files_purged", False)),
                "files_purged_at": ver_doc.get("files_purged_at"),
                "rejected_at": ver_doc.get("rejected_at"),
            } if ver_doc else None,
            "stats": {
                "total_posts": total_posts,
                "total_trips": total_trips,
                "total_buddies": total_buddies,
                "total_reports_against": total_reports,
                "total_verifications": 1 if ver_doc else 0,
            },
        }

    async def update_user_status(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        is_blocked: bool,
        reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        users_col = db["users"]

        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID format.")

        user_doc = await users_col.find_one({"_id": obj_id})
        if not user_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        if str(user_doc.get("role", "")).lower() == "admin":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin accounts cannot be blocked.")

        now = datetime.now(timezone.utc)
        update_fields: Dict[str, Any] = {
            "is_blocked": is_blocked,
            "updated_at": now,
        }
        if is_blocked:
            update_fields["blocked_reason"] = reason.strip() if reason else "Administrative action"
        else:
            update_fields["blocked_reason"] = None

        await users_col.update_one({"_id": obj_id}, {"$set": update_fields})

        action_word = "blocked" if is_blocked else "unblocked"
        return {
            "message": f"User account has been {action_word} successfully.",
            "user_id": user_id,
            "is_blocked": is_blocked,
            "blocked_reason": update_fields.get("blocked_reason"),
            "status": "Blocked" if is_blocked else ("Active" if user_doc.get("is_verified") else "Unverified"),
        }

    async def update_user_hide_status(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        is_hidden: bool,
        reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        users_col = db["users"]

        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID format.")

        user_doc = await users_col.find_one({"_id": obj_id})
        if not user_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        if str(user_doc.get("role", "")).lower() == "admin":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin accounts cannot be hidden.")

        now = datetime.now(timezone.utc)
        update_fields: Dict[str, Any] = {
            "is_hidden": is_hidden,
            "updated_at": now,
        }
        if is_hidden:
            update_fields["hidden_reason"] = reason.strip() if reason else "Administrative action"
        else:
            update_fields["hidden_reason"] = None

        await users_col.update_one({"_id": obj_id}, {"$set": update_fields})

        action_word = "hidden from dashboard" if is_hidden else "unhidden on dashboard"
        return {
            "message": f"User account has been {action_word} successfully.",
            "user_id": user_id,
            "is_hidden": is_hidden,
            "hidden_reason": update_fields.get("hidden_reason"),
            "status": "Hidden" if is_hidden else ("Blocked" if user_doc.get("is_blocked") else ("Active" if user_doc.get("is_verified") else "Unverified")),
        }

    async def get_user_content(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        content_type: str,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves a paginated list of either 'post' or 'trip' entities for a given user.
        - For 'post': returns all posts created by user with images, reaction counts, comment counts, and creation dates.
        - For 'trip': returns all trips the user hosted or joined (accepted participant) with title, image, date,
          participant count, status, and host details.
        Optimized with concurrent count/query fetching and batch user hydration to prevent N+1 query overhead.
        """
        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ID format.")

        user_doc = await db["users"].find_one({"_id": obj_id})
        if not user_doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        clean_type = (content_type or "").strip().lower()
        if clean_type not in ("post", "trip"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid content type. Parameter 'type' must be either 'post' or 'trip'.",
            )

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        if clean_type == "post":
            posts_col = db["posts"]
            post_filter: Dict[str, Any] = {
                "user_id": user_id,
                "is_deleted": {"$ne": True},
            }

            total_task = posts_col.count_documents(post_filter)
            docs_task = posts_col.find(post_filter).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
            total, raw_posts = await asyncio.gather(total_task, docs_task)

            items = []
            for p in raw_posts:
                pid = str(p["_id"])
                raw_rc = p.get("reaction_counts", {}) or {}
                rc_map = {
                    "like": max(0, int(raw_rc.get("like") or 0)),
                    "love": max(0, int(raw_rc.get("love") or 0)),
                    "fire": max(0, int(raw_rc.get("fire") or 0)),
                    "haha": max(0, int(raw_rc.get("haha") or 0)),
                }
                reaction_count = sum(rc_map.values()) or max(0, int(p.get("likes_count") or 0))
                comment_count = max(0, int(p.get("comments_count") or 0))
                created_at = p.get("created_at") or datetime.now(timezone.utc)
                formatted_date = created_at.strftime("%b %d, %Y") if hasattr(created_at, "strftime") else str(created_at)

                items.append({
                    "post_id": pid,
                    "id": pid,
                    "title": p.get("title"),
                    "post_images": p.get("images", []) or [],
                    "post_reaction_count": reaction_count,
                    "post_comment_count": comment_count,
                    "posted_on": created_at,
                    "posted_on_formatted": formatted_date,
                    "city": p.get("city"),
                    "views_count": max(0, int(p.get("views_count") or 0)),
                    "is_pinned": bool(p.get("is_pinned", False)),
                    "is_hidden": bool(p.get("is_hidden", False)),
                    "is_deleted": bool(p.get("is_deleted", False)),
                })

            return {
                "user_id": user_id,
                "type": "post",
                "items": items,
                "total": total,
                "page": page,
                "size": size,
                "offset": skip,
                "has_more": (skip + len(items)) < total,
            }

        else:  # trip
            from app.models.trip import JoinRequestStatus

            trips_col = db["trips"]
            trip_filter: Dict[str, Any] = {
                "$or": [
                    {"owner_id": user_id},
                    {"owner_id": obj_id},
                    {"creator_id": user_id},
                    {"join_requests": {"$elemMatch": {"user_id": user_id, "status": {"$in": ["accepted", "ACCEPTED", JoinRequestStatus.ACCEPTED.value]}}}},
                    {"join_requests": {"$elemMatch": {"user_id": obj_id, "status": {"$in": ["accepted", "ACCEPTED", JoinRequestStatus.ACCEPTED.value]}}}},
                ]
            }

            total_task = trips_col.count_documents(trip_filter)
            docs_task = trips_col.find(trip_filter).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
            total, raw_trips = await asyncio.gather(total_task, docs_task)

            items = []
            if raw_trips:
                host_uids = list({str(t.get("owner_id") or t.get("creator_id") or "") for t in raw_trips if (t.get("owner_id") or t.get("creator_id"))})
                host_obj_ids = [ObjectId(uid) for uid in host_uids if ObjectId.is_valid(uid)]

                users_task = db["users"].find({"_id": {"$in": host_obj_ids}}).to_list(length=len(host_obj_ids))
                details_task = db["user_details"].find({"user_id": {"$in": host_uids}}).to_list(length=len(host_uids))
                users_docs, details_docs = await asyncio.gather(users_task, details_task)

                users_map = {str(u["_id"]): u for u in users_docs}
                details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

                for t in raw_trips:
                    tid = str(t["_id"])
                    h_id = str(t.get("owner_id") or t.get("creator_id") or "")
                    h_user = users_map.get(h_id, {})
                    h_details = details_map.get(h_id, {})

                    host_name = h_details.get("full_name") or h_details.get("username") or h_user.get("email", "").split("@")[0] or "Unknown Host"
                    host_pic = h_details.get("profile_picture")

                    join_reqs = t.get("join_requests", []) or []
                    accepted_participants = [
                        r for r in join_reqs
                        if r.get("status") in ("accepted", "ACCEPTED", JoinRequestStatus.ACCEPTED.value)
                    ]
                    participant_count = len(accepted_participants)

                    user_role = "host" if h_id == user_id else "participant"

                    from app.services.trip_datetime_service import format_trip_datetime_for_viewer
                    times_info = format_trip_datetime_for_viewer(t, viewer_tz)

                    title = t.get("trip_name") or "Untitled Trip"
                    cover_photo = t.get("trip_cover_photo") or ""
                    trip_status = str(t.get("status") or "upcoming")

                    items.append({
                        "trip_id": tid,
                        "id": tid,
                        "trip_title": title,
                        "trip_tittle": title,
                        "trip_image": cover_photo,
                        "date": times_info["date"],
                        "time": times_info["time"],
                        "timezone": times_info["timezone"],
                        "venue_date": times_info["venue_date"],
                        "venue_time": times_info["venue_time"],
                        "venue_timezone": times_info["venue_timezone"],
                        "participant_count": participant_count,
                        "participent_count": participant_count,
                        "open_spots": max(0, int(t.get("open_spots") or 0)),
                        "status": trip_status,
                        "host_id": h_id,
                        "host_name": host_name,
                        "host_profile_picture": host_pic,
                        "user_role": user_role,
                    })

            return {
                "user_id": user_id,
                "type": "trip",
                "items": items,
                "total": total,
                "page": page,
                "size": size,
                "offset": skip,
                "has_more": (skip + len(items)) < total,
            }

    async def get_entity_detail_by_id(
        self,
        db: AsyncIOMotorDatabase,
        item_id: str,
        viewer_tz: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves complete details for an entity by ID, automatically detecting whether it is a post or a fishing trip.
        Executes parallel lookups across indexed _id fields for ultra-fast response times.
        """
        if not ObjectId.is_valid(item_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid ID '{item_id}'. Must be a valid 24-character hexadecimal ObjectId.",
            )

        obj_id = ObjectId(item_id)

        # Ultra-fast parallel lookup over clustered primary key _id indexes
        post_task = db["posts"].find_one({"_id": obj_id})
        trip_task = db["trips"].find_one({"_id": obj_id})
        post_doc, trip_doc = await asyncio.gather(post_task, trip_task)

        if not post_doc and not trip_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity with ID '{item_id}' was not found in posts or trips.",
            )

        if post_doc:
            from app.services.post_service import format_post_doc, post_service

            author_summary = await post_service.get_author_summary(db, post_doc.get("user_id"))
            post_doc["author"] = author_summary
            formatted_post = format_post_doc(post_doc)

            return {
                "id": item_id,
                "entity_type": "post",
                "data": formatted_post,
                "post_details": formatted_post,
                "trip_details": None,
            }

        else:  # trip_doc
            from app.services.trip_service import trip_service

            formatted_trip = await trip_service._format_trip_response(db, trip_doc, viewer_tz=viewer_tz)

            return {
                "id": item_id,
                "entity_type": "trip",
                "data": formatted_trip,
                "post_details": None,
                "trip_details": formatted_trip,
            }


admin_dashboard_service = AdminDashboardService()

