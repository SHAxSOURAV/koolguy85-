from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.buddy import BuddyCheckResponse, BuddyListResponse
from app.services.buddy_service import buddy_service

router = APIRouter(prefix="/buddies", tags=["User Buddy Operation Flow"])


@router.get(
    "/me",
    response_model=BuddyListResponse,
    summary="Get My Buddies List",
    description="Retrieve paginated list of saved buddies for current user. Buddy records are automatically synced when users follow each other.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_buddies(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await buddy_service.get_my_buddies(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return BuddyListResponse(**result)


@router.delete(
    "/{buddy_user_id}",
    response_model=MessageResponse,
    summary="Remove Buddy",
    description="Remove a target user from current user's saved buddies list and unfollow them.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def remove_buddy(
    request: Request,
    buddy_user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await buddy_service.remove_buddy(db=db, user=current_user, buddy_user_id=buddy_user_id)
    return MessageResponse(message=result["message"])


@router.get(
    "/check/{target_user_id}",
    response_model=BuddyCheckResponse,
    summary="Check Is Buddy",
    description="Check if target user is in current user's saved buddies list.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def check_is_buddy(
    request: Request,
    target_user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await buddy_service.check_is_buddy(db=db, user=current_user, target_user_id=target_user_id)
    return BuddyCheckResponse(**result)
