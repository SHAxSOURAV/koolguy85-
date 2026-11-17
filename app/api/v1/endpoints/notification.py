from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.notification import NotificationListResponse, UserNotificationResponse
from app.services.notification_service import notification_service
from app.services.trip_datetime_service import resolve_timezone_name

router = APIRouter(prefix="/notifications", tags=["User In-App Notifications"])


@router.get(
    "",
    response_model=NotificationListResponse,
    summary="Get My Bell Notifications",
    description="Retrieve paginated list of in-app bell notifications for the current user including unread_count, offset, and deep-link payload details.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_notifications(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    timezone: Optional[str] = Query(None, description="Client IANA timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'UTC')"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    raw_tz = (
        timezone
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        or getattr(request.state, "timezone", None)
        or current_user.get("timezone", "UTC")
    )
    viewer_tz = resolve_timezone_name(raw_tz)

    result = await notification_service.get_user_notifications(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=viewer_tz,
    )
    return NotificationListResponse(**result)



@router.put(
    "/{notification_id}/read",
    response_model=MessageResponse,
    summary="Mark Notification as Read",
    description="Mark a specific notification as read by notification_id.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_notification_read(
    request: Request,
    notification_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await notification_service.mark_as_read(db=db, user=current_user, notification_id=notification_id)
    return MessageResponse(message=result["message"])


@router.put(
    "/read-all",
    response_model=MessageResponse,
    summary="Mark All Notifications as Read",
    description="Mark all in-app notifications for the current user as read.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_all_notifications_read(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await notification_service.mark_all_as_read(db=db, user=current_user)
    return MessageResponse(message=result["message"])


@router.delete(
    "/{notification_id}",
    response_model=MessageResponse,
    summary="Delete Notification",
    description="Delete a specific notification from bell list.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_notification(
    request: Request,
    notification_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await notification_service.delete_notification(db=db, user=current_user, notification_id=notification_id)
    return MessageResponse(message=result["message"])
