from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_admin_user
from app.schemas.admin_notification import AdminNotificationListResponse, AdminNotificationResponse
from app.schemas.auth import MessageResponse
from app.services.admin_notification_service import admin_notification_service

router = APIRouter(prefix="/admin/notifications", tags=["Admin Notifications"])


@router.get(
    "",
    response_model=AdminNotificationListResponse,
    summary="Get Admin Notifications (Paginated)",
    description="Retrieve paginated list of admin notifications with total, page, size, offset, unread_count, and has_more. Admin access required.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_notifications(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    is_read: Optional[bool] = Query(None, description="Optional filter by read status (true/false)"),
    type: Optional[str] = Query(None, description="Optional filter by notification type"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await admin_notification_service.get_notifications(
        db=db,
        page=page,
        size=size,
        offset=offset,
        is_read=is_read,
        type=type,
    )
    return AdminNotificationListResponse(**result)


@router.patch(
    "/read-all",
    response_model=MessageResponse,
    summary="Mark All Notifications As Read",
    description="Mark all unread admin notifications as read. Admin access required.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_all_notifications_as_read(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await admin_notification_service.mark_all_as_read(db=db)
    return MessageResponse(message=result["message"])


@router.get(
    "/{notification_id}",
    response_model=AdminNotificationResponse,
    summary="Get Notification Details By ID",
    description="Get detailed notification info including embedded user details. Automatically marks the notification as read. Admin access required.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_notification_by_id(
    request: Request,
    notification_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await admin_notification_service.get_notification_by_id(
        db=db,
        notification_id=notification_id,
    )
    return AdminNotificationResponse(**result)


@router.patch(
    "/{notification_id}/read",
    response_model=AdminNotificationResponse,
    summary="Mark Notification As Read",
    description="Mark a specific admin notification as read by ID. Admin access required.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_notification_as_read(
    request: Request,
    notification_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await admin_notification_service.mark_as_read(
        db=db,
        notification_id=notification_id,
    )
    return AdminNotificationResponse(**result)


@router.delete(
    "/{notification_id}",
    response_model=MessageResponse,
    summary="Delete Admin Notification",
    description="Delete an admin notification by ID. Admin access required.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_notification(
    request: Request,
    notification_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await admin_notification_service.delete_notification(
        db=db,
        notification_id=notification_id,
    )
    return MessageResponse(message=result["message"])
