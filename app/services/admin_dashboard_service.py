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
            matching_uds = user_details_col.find({
                "$or": [
                    {"full_name": {"$regex": s, "$options": "i"}},
                    {"username": {"$regex": s, "$options": "i"}},
                ]
            })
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
        docs_task = users_col.find(query).sort("created_at", -1).skip(skip).limit(size).to_list(length=size)
        total, user_docs = await asyncio.gather(total_task, docs_task)

        items: List[Dict[str, Any]] = []
        if user_docs:
            uids = [str(u["_id"]) for u in user_docs]
            details_docs = await user_details_col.find({"user_id": {"$in": uids}}).to_list(length=len(uids))
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            for user_doc in user_docs:
                uid_str = str(user_doc["_id"])
                details = details_map.get(uid_str)

                full_name = details.get("full_name") if details else None
                username = details.get("username") if details else None
                user_name = full_name or username or user_doc.get("email", "").split("@")[0]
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
                    "user_name": user_name,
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
                "experience_label": details_doc.get("experience_label"),
                "favorite_fishing": details_doc.get("favorite_fishing", []),
            } if details_doc else None,
            "verification_info": {
                "id": str(ver_doc["_id"]),
                "status": ver_doc.get("status"),
                "id_type": ver_doc.get("id_type"),
                "id_front_url": ver_doc.get("id_front_url"),
                "id_back_url": ver_doc.get("id_back_url"),
                "selfie_url": ver_doc.get("selfie_url"),
                "submitted_at": ver_doc.get("created_at"),
            } if ver_doc else None,
            "stats": {
                "total_posts": total_posts,
                "total_trips": total_trips,
                "total_buddies": total_buddies,
                "total_reports_against": total_reports,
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


admin_dashboard_service = AdminDashboardService()
