from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.admin_dashboard import (
    AdminEntityDetailResponse,
    AdminUserContentListResponse,
    AdminUserDetailResponse,
    DashboardActivitiesResponse,
    DashboardSummaryCardsResponse,
    RecentUsersListResponse,
    UpdateUserHideStatusRequest,
    UpdateUserStatusRequest,
)
from app.schemas.verification import UserVerificationDetailResponse
from app.services.admin_dashboard_service import admin_dashboard_service
from app.services.trip_datetime_service import resolve_timezone_name
from app.services.verification_service import verification_service

router = APIRouter(prefix="/admin", tags=["Admin Dashboard Sidebar"])


@router.get(
    "/dashboard/stats",
    response_model=DashboardSummaryCardsResponse,
    summary="Get Dashboard Summary Cards Stats",
    description="Retrieve live aggregate metrics for the 5 dashboard cards: Total Users, Verified Anglers, Pending Verify, Reported Posts, Help & Support.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_dashboard_stats(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_summary_stats(db)


@router.get(
    "/dashboard/activities",
    response_model=DashboardActivitiesResponse,
    summary="Get Dashboard Activity Analytics",
    description="Retrieve activity metrics (Users Joined, New Verifications, New Help & Support) with percentage change comparison against previous period. Supported periods: today, yesterday, last_7_days, last_30_days, this_month.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_dashboard_activities(
    request: Request,
    period: str = Query("today", description="Time period: today, yesterday, last_7_days, last_30_days, this_month"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_activities(db, period=period)


@router.get(
    "/dashboard/recent-users",
    response_model=RecentUsersListResponse,
    summary="Get Recently Joined Users (Dashboard Widget)",
    description="Retrieve recently registered users (excluding hidden accounts) with formatted join date, status badges (Active, Blocked, Unverified), profile picture, and pagination.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_recent_users(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Offset skip position"),
    search: Optional[str] = Query(None, description="Search by name, username, or email"),
    status_filter: Optional[str] = Query(None, description="Filter by status: active, blocked, hidden, unverified"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_recent_users(
        db=db,
        page=page,
        size=size,
        offset=offset,
        search=search,
        status_filter=status_filter,
    )


@router.get(
    "/users",
    response_model=RecentUsersListResponse,
    summary="List All Users (Admin User Management / View All)",
    description="Full paginated list of all users with search and status filtering for admin user management view.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_all_users_admin(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Offset skip position"),
    search: Optional[str] = Query(None, description="Search by name, username, or email"),
    status_filter: Optional[str] = Query(None, description="Filter by status: active, blocked, hidden, unverified"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_recent_users(
        db=db,
        page=page,
        size=size,
        offset=offset,
        search=search,
        status_filter=status_filter,
        include_hidden=True,
    )


@router.get(
    "/users/{user_id}/content",
    response_model=AdminUserContentListResponse,
    summary="Get User Posts or Trips (Admin View)",
    description=(
        "Retrieve a paginated view of a user's activities: all posts created by the user or all fishing trips "
        "they hosted or joined. Requires user_id in path and 'type' ('post' or 'trip') in query."
    ),
)
@router.get(
    "/users/{user_id}/activities",
    response_model=AdminUserContentListResponse,
    summary="Get User Posts or Trips (Alias: Activities)",
    include_in_schema=False,
)
@router.get(
    "/users/{user_id}/posts-or-trips",
    response_model=AdminUserContentListResponse,
    summary="Get User Posts or Trips (Alias: Posts-or-Trips)",
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_content_admin(
    request: Request,
    user_id: str,
    type: str = Query(..., description="Content type to retrieve: 'post' or 'trip'"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Offset skip position (alternative to page)"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    raw_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    admin_tz = resolve_timezone_name(raw_tz) if raw_tz else getattr(request.state, "timezone", None)

    return await admin_dashboard_service.get_user_content(
        db=db,
        user_id=user_id,
        content_type=type,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=admin_tz,
    )


@router.get(
    "/content/{item_id}",
    response_model=AdminEntityDetailResponse,
    summary="Get Post or Trip Full Details (Auto-Detected)",
    description=(
        "Retrieve full details of a specific item by passing its ID. "
        "The backend automatically detects whether the ID belongs to a community post or a fishing trip "
        "using concurrent indexed lookups for optimal performance."
    ),
)
@router.get(
    "/items/{item_id}",
    response_model=AdminEntityDetailResponse,
    summary="Get Post or Trip Full Details (Alias: Items)",
    include_in_schema=False,
)
@router.get(
    "/posts-or-trips/{item_id}",
    response_model=AdminEntityDetailResponse,
    summary="Get Post or Trip Full Details (Alias: Posts-or-Trips)",
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_content_entity_detail_admin(
    request: Request,
    item_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    raw_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    admin_tz = resolve_timezone_name(raw_tz) if raw_tz else getattr(request.state, "timezone", None)

    return await admin_dashboard_service.get_entity_detail_by_id(
        db=db,
        item_id=item_id,
        viewer_tz=admin_tz,
    )


@router.get(
    "/users/hidden",
    response_model=RecentUsersListResponse,
    summary="List Hidden Users",
    description="Retrieve paginated list of users hidden from the main dashboard.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_hidden_users_admin(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Offset skip position"),
    search: Optional[str] = Query(None, description="Search by name, username, or email"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_hidden_users(
        db=db,
        page=page,
        size=size,
        offset=offset,
        search=search,
    )


@router.get(
    "/users/blocked",
    response_model=RecentUsersListResponse,
    summary="List Blocked Users",
    description="Retrieve paginated list of all blocked user accounts with their blocked reason.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_blocked_users_admin(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Offset skip position"),
    search: Optional[str] = Query(None, description="Search by name, username, or email"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_blocked_users(
        db=db,
        page=page,
        size=size,
        offset=offset,
        search=search,
    )


@router.get(
    "/users/{user_id}",
    response_model=AdminUserDetailResponse,
    summary="Get Single User Details (Admin View)",
    description="Retrieve comprehensive user details, identity verification info, and platform statistics for viewing a user from the dashboard table.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_details_admin(
    request: Request,
    user_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.get_admin_user_detail(db, user_id)


@router.patch(
    "/users/{user_id}/status",
    summary="Update User Account Status (Block / Unblock)",
    description="Block or unblock a user account from the dashboard actions table.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_user_status_admin(
    request: Request,
    user_id: str,
    body: UpdateUserStatusRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.update_user_status(
        db=db,
        user_id=user_id,
        is_blocked=body.is_blocked,
        reason=body.reason,
    )


@router.patch(
    "/users/{user_id}/hide",
    summary="Hide / Unhide User from Dashboard",
    description="Hide user account from displaying on the main dashboard widget, or unhide back to dashboard.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_user_hide_admin(
    request: Request,
    user_id: str,
    body: UpdateUserHideStatusRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_dashboard_service.update_user_hide_status(
        db=db,
        user_id=user_id,
        is_hidden=body.is_hidden,
        reason=body.reason,
    )


@router.get(
    "/users/{user_id}/verification",
    response_model=UserVerificationDetailResponse,
    summary="Get User Identity Verification Details (Admin User Tab)",
    description=(
        "Ultra-fast endpoint to retrieve the complete identity verification data and uploaded document images "
        "for a specific user ID. Designed specifically for the Verification tab on the Admin User Details screen.\n\n"
        "**Supported Status Values**:\n"
        "- `draft`: Step 1 submitted without selfie\n"
        "- `pending_admin_approval`: Awaiting administrator review\n"
        "- `approved`: Approved identity verification\n"
        "- `rejected`: Rejected identity verification with reason\n\n"
        "**Supported Document ID Types**:\n"
        "- `nid`: National ID card\n"
        "- `passport`: Passport\n"
        "- `driving_license`: Driving License\n\n"
        "**Behavior & Edge Cases**:\n"
        "- If user has submitted verification: Returns `has_verification: true` with full verification document.\n"
        "- If user has NOT submitted verification: Returns `has_verification: false` and `verification: null`.\n"
        "- If user ID does not exist: Returns 404 User not found."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_verification_admin(
    request: Request,
    user_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await verification_service.get_user_verification(db=db, user_id=user_id)

