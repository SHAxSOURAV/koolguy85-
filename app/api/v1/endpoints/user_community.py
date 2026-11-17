from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.community import (
    BlockToggleResponse,
    FollowerListResponse,
    FollowingListResponse,
    FollowToggleResponse,
    UserProfileResponse,
)
from app.schemas.message import BlockedUserListResponse
from app.schemas.post import PostListResponse
from app.services.community_service import community_service
from app.services.follow_service import follow_service
from app.services.message_service import message_service

router = APIRouter(prefix="/users", tags=["User Community Operations"])


@router.get(
    "/blocked",
    response_model=BlockedUserListResponse,
    summary="Get Blocked Users List",
    description="Retrieve paginated list of users blocked by the current user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_blocked_users(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await message_service.get_blocked_users(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return BlockedUserListResponse(**result)


@router.get(
    "/followers",
    response_model=FollowerListResponse,
    summary="Get My Followers (Users Who Follow Me)",
    description=(
        "Retrieve a paginated list of users who are following the authenticated user.\n\n"
        "### 📋 Features & Fields:\n"
        "- **Mutual Follow Status**: `is_following` indicates if you follow this user back. `is_mutual` indicates mutual friendship.\n"
        "- **Profile Information**: Returns `username`, `full_name`, `profile_picture`, `city`, `state`, and `experience_label`.\n"
        "- **Counters**: Returns each follower's total `followers_count` and `total_posts_count`.\n"
        "- **Search**: Supports optional search filter across username or full name.\n"
        "- **Safety & Privacy**: Automatically excludes users involved in active block relationships.\n\n"
        "### 🔍 Supported Query Parameters:\n"
        "- `page` *(int, default: 1, min: 1)*: Page number for pagination.\n"
        "- `size` *(int, default: 20, min: 1, max: 100)*: Items per page.\n"
        "- `offset` *(int, optional, min: 0)*: Zero-based item offset (alternative to page).\n"
        "- `search` *(string, optional)*: Keyword to filter followers by username or full name."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_followers(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    size: int = Query(20, ge=1, le=100, description="Items per page (default: 20, max: 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    search: Optional[str] = Query(None, description="Optional keyword to search followers by username or full name"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await follow_service.get_followers(
        db=db,
        current_user=current_user,
        target_user_id="me",
        page=page,
        size=size,
        offset=offset,
        search=search,
    )
    return FollowerListResponse(**result)


@router.get(
    "/following",
    response_model=FollowingListResponse,
    summary="Get My Following List (Users I Follow)",
    description=(
        "Retrieve a paginated list of users that the authenticated user is currently following.\n\n"
        "### 📋 Features & Fields:\n"
        "- **Mutual Status**: `is_mutual` indicates if the followed user also follows you back.\n"
        "- **Profile Information**: Returns `username`, `full_name`, `profile_picture`, `city`, `state`, and `experience_label`.\n"
        "- **Counters**: Returns each user's total `followers_count` and `total_posts_count`.\n"
        "- **Search**: Supports optional search filter across username or full name.\n"
        "- **Safety & Privacy**: Automatically excludes users involved in active block relationships.\n\n"
        "### 🔍 Supported Query Parameters:\n"
        "- `page` *(int, default: 1, min: 1)*: Page number for pagination.\n"
        "- `size` *(int, default: 20, min: 1, max: 100)*: Items per page.\n"
        "- `offset` *(int, optional, min: 0)*: Zero-based item offset (alternative to page).\n"
        "- `search` *(string, optional)*: Keyword to filter following by username or full name."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_following(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    size: int = Query(20, ge=1, le=100, description="Items per page (default: 20, max: 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    search: Optional[str] = Query(None, description="Optional keyword to search followed users by username or full name"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await follow_service.get_following(
        db=db,
        current_user=current_user,
        target_user_id="me",
        page=page,
        size=size,
        offset=offset,
        search=search,
    )
    return FollowingListResponse(**result)


@router.get(
    "/{user_id}/profile",
    response_model=UserProfileResponse,
    summary="Get User Public Profile",
    description=(
        "Fetch public profile of any user. Returns full_name, username, profile_picture, "
        "city, state, experience_label, favorite_fishing (array of fishing styles), followers_count, "
        "following_count, total_posts_count, total_reactions_count, hosted_trips_count, joined_trip_count, "
        "host_rating, buddy_rating, is_following status, have_unread_messages flag, and unread_message_count. "
        "Fails with 403 if user is blocked."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_profile(
    request: Request,
    user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_user_profile(
        db=db,
        current_user=current_user,
        target_user_id=user_id,
    )
    return UserProfileResponse(**result)


@router.get(
    "/{user_id}/posts",
    response_model=PostListResponse,
    summary="Get User Posts (Paginated)",
    description=(
        "Fetch all posts of a specific user in a proper paginated way with like count, "
        "comment count, and is_liked status. Fails with 403 if user is blocked."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_posts(
    request: Request,
    user_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_user_posts(
        db=db,
        current_user=current_user,
        target_user_id=user_id,
        page=page,
        size=size,
        offset=offset,
    )
    return PostListResponse(**result)


@router.get(
    "/{user_id}/followers",
    response_model=FollowerListResponse,
    summary="Get User Followers (Paginated)",
    description=(
        "Retrieve a paginated list of users who are following a specific target user.\n\n"
        "### 📌 Notes:\n"
        "- `{user_id}`: Valid 24-character hexadecimal MongoDB user ID, or `'me'` for current authenticated user.\n"
        "- `is_following`: Indicates whether YOU (the caller) follow each listed user.\n"
        "- Fails with `403 Forbidden` if a user block is active between you and the target user.\n"
        "- Fails with `404 Not Found` if the target user does not exist."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_followers(
    request: Request,
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    size: int = Query(20, ge=1, le=100, description="Items per page (default: 20, max: 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    search: Optional[str] = Query(None, description="Optional keyword to search followers by username or full name"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await follow_service.get_followers(
        db=db,
        current_user=current_user,
        target_user_id=user_id,
        page=page,
        size=size,
        offset=offset,
        search=search,
    )
    return FollowerListResponse(**result)


@router.get(
    "/{user_id}/following",
    response_model=FollowingListResponse,
    summary="Get User Following List (Paginated)",
    description=(
        "Retrieve a paginated list of users that a specific target user is following.\n\n"
        "### 📌 Notes:\n"
        "- `{user_id}`: Valid 24-character hexadecimal MongoDB user ID, or `'me'` for current authenticated user.\n"
        "- `is_following`: Indicates whether YOU (the caller) follow each listed user.\n"
        "- Fails with `403 Forbidden` if a user block is active between you and the target user.\n"
        "- Fails with `404 Not Found` if the target user does not exist."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_following(
    request: Request,
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (default: 1)"),
    size: int = Query(20, ge=1, le=100, description="Items per page (default: 20, max: 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    search: Optional[str] = Query(None, description="Optional keyword to search followed users by username or full name"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await follow_service.get_following(
        db=db,
        current_user=current_user,
        target_user_id=user_id,
        page=page,
        size=size,
        offset=offset,
        search=search,
    )
    return FollowingListResponse(**result)


@router.post(
    "/{user_id}/follow",
    response_model=FollowToggleResponse,
    summary="Follow / Unfollow User",
    description="Toggle follow or unfollow status for a target user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def toggle_follow_user(
    request: Request,
    user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.toggle_follow_user(
        db=db,
        user=current_user,
        target_user_id=user_id,
    )
    return FollowToggleResponse(**result)


@router.post(
    "/{user_id}/block",
    response_model=BlockToggleResponse,
    summary="Block / Unblock User",
    description="Toggle block or unblock status for a target user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def toggle_block_user(
    request: Request,
    user_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.toggle_block_user(
        db=db,
        user=current_user,
        target_user_id=user_id,
    )
    return BlockToggleResponse(**result)


from app.schemas.review import UserProfileReviewsResponse
from app.services.review_service import review_service


@router.get(
    "/{user_id}/reviews",
    response_model=UserProfileReviewsResponse,
    summary="Get User Profile Reviews (Separated Host vs Buddy Reviews)",
    description=(
        "Retrieve reviews received by an angler with separate metrics for their role as **Trip Host** vs **Fishing Buddy**.\n\n"
        "### 🏷️ Two Separate Review Sections:\n"
        "- `host_summary`: Total reviews & average rating when this user **hosted trips**.\n"
        "- `buddy_summary`: Total reviews & average rating when this user **joined trips as a participant**.\n\n"
        "**Filter Options**:\n"
        "- `review_type`: `all` (default), `host` (only reviews as host), or `buddy` (only reviews as buddy)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_profile_reviews(
    request: Request,
    user_id: str,
    review_type: Optional[str] = Query("all", description="Review type filter: 'all', 'host' (reviews as trip host), or 'buddy' (reviews as fishing buddy)"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await review_service.get_user_profile_reviews(
        db=db,
        target_user_id=user_id,
        page=page,
        size=size,
        offset=offset,
        review_type=review_type,
    )
    return UserProfileReviewsResponse(**result)

