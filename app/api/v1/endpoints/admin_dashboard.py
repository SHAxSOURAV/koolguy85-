from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.admin_dashboard import (
    AdminUserDetailResponse,
    DashboardActivitiesResponse,
    DashboardSummaryCardsResponse,
    RecentUsersListResponse,
    UpdateUserHideStatusRequest,
    UpdateUserStatusRequest,
)
from app.services.admin_dashboard_service import admin_dashboard_service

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
