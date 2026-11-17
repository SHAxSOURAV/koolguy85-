import asyncio
from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.subscription import (
    AdminGrantSubscriptionRequest,
    AdminRevokeSubscriptionRequest,
    AdminSubscriptionListResponse,
    AdminSubscriptionStatsResponse,
    AdminSubscriptionUserItem,
)
from app.services.revenuecat_service import revenuecat_service

admin_router = APIRouter(prefix="/admin/subscriptions", tags=["Admin Subscription Management"])


@admin_router.get(
    "/stats",
    response_model=AdminSubscriptionStatsResponse,
    summary="Get Subscription Analytics & Statistics",
    description="""
    Returns high-level subscription metrics for the admin dashboard:
    - Total registered users
    - Active paid subscriptions
    - Users currently in 14-day free trial
    - Expired subscriptions
    - Unsubscribed users
    - Conversion rate percentage
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_subscription_stats(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    users_col = db["users"]

    # Execute database-level aggregation to compute all 6 stats in a single pass
    stats_pipeline = [
        {"$match": {"role": "User"}},
        {
            "$group": {
                "_id": None,
                "total_users": {"$sum": 1},
                "active_subscriptions": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$eq": ["$is_subscription_active", True]},
                                    {"$in": ["$subscription_status", ["active", "lifetime", "cancelled"]]},
                                ]
                            },
                            1,
                            0,
                        ]
                    }
                },
                "active_trials": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$eq": ["$is_subscription_active", True]},
                                    {"$eq": ["$subscription_status", "trial"]},
                                ]
                            },
                            1,
                            0,
                        ]
                    }
                },
                "expired_subscriptions": {
                    "$sum": {"$cond": [{"$eq": ["$subscription_status", "expired"]}, 1, 0]}
                },
                "refunded_subscriptions": {
                    "$sum": {"$cond": [{"$eq": ["$subscription_status", "refunded"]}, 1, 0]}
                },
                "unsubscribed": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$ne": ["$is_subscription_active", True]},
                                    {
                                        "$or": [
                                            {"$in": ["$subscription_status", ["none", None]]},
                                            {"$not": ["$subscription_status"]},
                                        ]
                                    },
                                ]
                            },
                            1,
                            0,
                        ]
                    }
                },
            }
        },
    ]
    agg_res = await users_col.aggregate(stats_pipeline).to_list(length=1)
    if agg_res and isinstance(agg_res[0], dict) and "total_users" in agg_res[0]:
        stats_doc = agg_res[0]
        total_users = stats_doc.get("total_users", 0)
        active_subscriptions = stats_doc.get("active_subscriptions", 0)
        active_trials = stats_doc.get("active_trials", 0)
        expired_subscriptions = stats_doc.get("expired_subscriptions", 0)
        refunded_subscriptions = stats_doc.get("refunded_subscriptions", 0)
        unsubscribed = stats_doc.get("unsubscribed", 0)
    else:
        # Fallback for mock environments where count_documents was mocked
        (
            total_users,
            active_subscriptions,
            active_trials,
            expired_subscriptions,
            refunded_subscriptions,
            unsubscribed,
        ) = await asyncio.gather(
            users_col.count_documents({"role": "User"}),
            users_col.count_documents({
                "role": "User",
                "is_subscription_active": True,
                "subscription_status": {"$in": ["active", "lifetime", "cancelled"]},
            }),
            users_col.count_documents({
                "role": "User",
                "is_subscription_active": True,
                "subscription_status": "trial",
            }),
            users_col.count_documents({
                "role": "User",
                "subscription_status": "expired",
            }),
            users_col.count_documents({
                "role": "User",
                "subscription_status": "refunded",
            }),
            users_col.count_documents({
                "role": "User",
                "subscription_status": {"$in": ["none", None]},
                "is_subscription_active": {"$ne": True},
            }),
        )

    # Calculate conversion percentage
    total_evaluated = active_subscriptions + expired_subscriptions + refunded_subscriptions
    conversion_rate = 0.0
    if total_evaluated > 0:
        conversion_rate = round((active_subscriptions / total_evaluated) * 100.0, 2)

    return AdminSubscriptionStatsResponse(
        total_users=total_users,
        active_subscriptions=active_subscriptions,
        active_trials=active_trials,
        expired_subscriptions=expired_subscriptions,
        refunded_subscriptions=refunded_subscriptions,
        unsubscribed_users=unsubscribed,
        conversion_rate_percentage=conversion_rate,
    )


@admin_router.get(
    "/users",
    response_model=AdminSubscriptionListResponse,
    summary="List Users and Subscription Statuses",
    description="""
    Returns paginated list of users with their subscription details.
    
    **Query Parameters:**
    - `page`: Page number (1-indexed, default: 1)
    - `page_size`: Number of records per page (default: 20, max: 100)
    - `status`: Filter by status: 'all', 'trial', 'active', 'expired', 'none', 'lifetime'
    - `search`: Case-insensitive email search term
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def list_admin_subscription_users(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query("all", description="Status filter: all, trial, active, expired, none, lifetime"),
    search: Optional[str] = Query(None, description="Search by email"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    users_col = db["users"]
    user_details_col = db["user_details"]
    query: Dict[str, Any] = {"role": {"$ne": "Admin"}}

    if status and status.lower() != "all":
        s = status.lower()
        if s == "active":
            query["is_subscription_active"] = True
            query["subscription_status"] = {"$in": ["active", "cancelled"]}
        elif s == "trial":
            query["is_subscription_active"] = True
            query["subscription_status"] = "trial"
        elif s == "expired":
            query["subscription_status"] = "expired"
        elif s == "refunded":
            query["subscription_status"] = "refunded"
        elif s == "none":
            query["subscription_status"] = {"$in": ["none", None]}
        elif s == "lifetime":
            query["subscription_status"] = "lifetime"

    if search and search.strip():
        term = search.strip()
        # Find matching user IDs from user_details (stores full_name, username, etc.)
        matching_uds = await user_details_col.find(
            {
                "$or": [
                    {"full_name": {"$regex": term, "$options": "i"}},
                    {"username": {"$regex": term, "$options": "i"}},
                    {"first_name": {"$regex": term, "$options": "i"}},
                    {"last_name": {"$regex": term, "$options": "i"}},
                ]
            },
            {"user_id": 1},
        ).to_list(length=200)

        matched_uids = [str(ud["user_id"]) for ud in matching_uds if ud.get("user_id")]

        regex_pattern = {"$regex": term, "$options": "i"}
        search_conds: List[Dict[str, Any]] = [
            {"email": regex_pattern},
            {"full_name": regex_pattern},
            {"username": regex_pattern},
        ]
        if matched_uids:
            matched_obj_ids = [ObjectId(uid) for uid in matched_uids if ObjectId.is_valid(uid)]
            if matched_obj_ids:
                search_conds.append({"_id": {"$in": matched_obj_ids}})
            search_conds.append({"_id": {"$in": matched_uids}})

        query["$or"] = search_conds

    skip = (page - 1) * page_size

    total_task = users_col.count_documents(query)
    docs_task = users_col.find(
        query,
        {
            "password_hash": 0,
            "otp_code": 0,
            "reset_otp_code": 0,
            "otp_created_at": 0,
            "reset_otp_created_at": 0,
        },
    ).sort("created_at", -1).skip(skip).limit(page_size).to_list(length=page_size)
    total, user_docs = await asyncio.gather(total_task, docs_task)

    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    # Fetch corresponding user_details for real full_name, username, and profile_picture
    details_map = {}
    if user_docs:
        uids = [str(u["_id"]) for u in user_docs]
        details_docs = await user_details_col.find(
            {"user_id": {"$in": uids}},
            {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1},
        ).to_list(length=len(uids))
        details_map = {str(d["user_id"]): d for d in details_docs if "user_id" in d}

    users_list = []
    now = datetime.now(timezone.utc)
    for doc in user_docs:
        uid_str = str(doc["_id"])
        details = details_map.get(uid_str) or {}

        exp = doc.get("subscription_expires_at")
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)

        reg_at = doc.get("created_at") or now
        if reg_at and reg_at.tzinfo is None:
            reg_at = reg_at.replace(tzinfo=timezone.utc)

        up_at = doc.get("updated_at") or now
        if up_at and up_at.tzinfo is None:
            up_at = up_at.replace(tzinfo=timezone.utc)

        full_name = details.get("full_name") or doc.get("full_name")
        if not full_name and (doc.get("first_name") or doc.get("last_name")):
            full_name = f"{doc.get('first_name', '')} {doc.get('last_name', '')}".strip()

        username = details.get("username") or doc.get("username")
        profile_picture = details.get("profile_picture") or doc.get("profile_picture")

        users_list.append(
            AdminSubscriptionUserItem(
                user_id=uid_str,
                email=doc.get("email", ""),
                full_name=full_name or None,
                username=username or None,
                profile_picture=profile_picture or None,
                role=str(doc.get("role", "User")),
                is_subscription_active=bool(doc.get("is_subscription_active", False)),
                subscription_status=str(doc.get("subscription_status", "none")),
                subscription_tier=doc.get("subscription_tier"),
                subscription_period_type=doc.get("subscription_period_type"),
                subscription_product_id=doc.get("subscription_product_id"),
                subscription_expires_at=exp,
                is_sandbox=bool(doc.get("subscription_is_sandbox", False)),
                registered_at=reg_at,
                updated_at=up_at,
            )
        )

    return AdminSubscriptionListResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        users=users_list,
    )


@admin_router.post(
    "/grant",
    summary="Admin Manual Grant Subscription",
    description="""
    Manually grants or extends subscription access to a user without requiring App Store / Google Play payment.
    Useful for VIPs, beta testers, contest winners, or resolving billing disputes.
    
    Can grant a fixed duration (in days) or permanent lifetime access.
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_grant_subscription(
    request: Request,
    body: AdminGrantSubscriptionRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await revenuecat_service.admin_grant_subscription(db, current_admin, body)


@admin_router.post(
    "/revoke",
    summary="Admin Manual Revoke Subscription",
    description="""
    Manually revokes active subscription access from a user.
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def admin_revoke_subscription(
    request: Request,
    body: AdminRevokeSubscriptionRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await revenuecat_service.admin_revoke_subscription(db, current_admin, body)


@admin_router.get(
    "/users/{user_id}/history",
    summary="Get User Subscription Audit History",
    description="""
    Retrieves chronological audit log of all subscription transitions for a user
    (webhook events, trial conversions, renewals, cancellations, refunds, manual grants).
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_subscription_history(
    request: Request,
    user_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=100, description="Items per page"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    skip = (page - 1) * size
    cursor = db["subscription_audit_logs"].find({"user_id": user_id}).sort("created_at", -1).skip(skip).limit(size)
    history = []
    now = datetime.now(timezone.utc)
    async for doc in cursor:
        exp = doc.get("expires_at")
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        cat = doc.get("created_at") or now
        if cat and cat.tzinfo is None:
            cat = cat.replace(tzinfo=timezone.utc)
        history.append({
            "id": str(doc.get("_id", "")),
            "user_id": doc.get("user_id", user_id),
            "source": doc.get("source", "system"),
            "previous_status": doc.get("previous_status"),
            "new_status": doc.get("new_status", "none"),
            "is_active": bool(doc.get("is_active", False)),
            "tier": doc.get("tier"),
            "period_type": doc.get("period_type"),
            "expires_at": exp,
            "reason": doc.get("reason"),
            "created_at": cat,
        })
    return history

