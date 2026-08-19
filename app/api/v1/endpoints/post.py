from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.community import (
    CommentCreateRequest,
    CommentListResponse,
    CommentResponse,
    PostLikeToggleResponse,
    PostReactionsDetailResponse,
    SavePostResponse,
)
from app.schemas.post import HashtagListResponse, PostListResponse, PostResponse, SharePostResponse
from app.services.community_service import community_service
from app.services.post_service import post_service

router = APIRouter(prefix="/posts", tags=["User Community Operations"])


@router.get(
    "/{post_id}/reactions",
    response_model=PostReactionsDetailResponse,
    summary="Get All Post Reactions & Users",
    description="Retrieve paginated list of users who reacted to a post, along with overall reaction counts.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_post_reactions(
    request: Request,
    post_id: str,
    reaction_type: Optional[str] = Query(None, description="Optional filter by reaction type ('like', 'love', 'fire', 'haha')"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_post_reactions(
        db=db,
        post_id=post_id,
        reaction_type=reaction_type,
        page=page,
        size=size,
        offset=offset,
    )
    return PostReactionsDetailResponse(**result)


@router.get(
    "/hashtags/trending",
    response_model=HashtagListResponse,
    summary="Get Top 10 Most Used Hashtags",
    description=(
        "Retrieves the top 10 most used hashtags across all community posts. "
        "Each hashtag includes a unique ID, tag name, post usage count, and creator profiles."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trending_hashtags(
    request: Request,
    limit: int = Query(10, ge=1, le=50, description="Top N hashtags to fetch (default 10)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.get_trending_hashtags(db=db, limit=limit)
    return HashtagListResponse(**result)


@router.post(
    "",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Community Post",
    tags=["User Community Operations", "User Profile Flow"],
    description=(
        "Create a new community post. Accepts title, optional city, optional hashtags, "
        "and up to 5 optional images. Images are automatically resized to 1080px width while "
        "maintaining their original aspect ratio."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_post(
    request: Request,
    title: str = Form(..., description="Post title/caption"),
    city: Optional[str] = Form(None, description="Optional city name"),
    hashtags: Optional[str] = Form(None, description="Optional hashtags (e.g. '#travel, #reels' or comma-separated)"),
    files: Optional[List[UploadFile]] = File(None, description="Optional list of image files (Maximum 5 images)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.create_post(
        db=db,
        user=current_user,
        title=title,
        files=files,
        city=city,
        hashtags=hashtags,
    )
    return PostResponse(**result)


@router.get(
    "",
    response_model=PostListResponse,
    summary="Get Community Posts Feed",
    description=(
        "Retrieve paginated list of community posts. "
        "Supports feed_type ('community' or 'following'), hashtag filtering, keyword search, "
        "and automatically excludes posts from blocked users."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_posts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    feed_type: str = Query("community", description="Feed tab filter: 'community' (all posts) or 'following' (posts from users you follow)"),
    hashtag: Optional[str] = Query(None, description="Filter by hashtag tag name (e.g. '#Saltwater')"),
    hashtag_id: Optional[str] = Query(None, description="Filter by hashtag ID from trending list (e.g. 'b822d64a22b07e7ef8ad4f00')"),
    search: Optional[str] = Query(None, description="Search keyword for posts, anglers/authors, or locations"),
    city: Optional[str] = Query(None, description="Filter by city/location name"),
    user_id: Optional[str] = Query(None, description="Filter by specific post author user_id"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.get_posts(
        db=db,
        current_user=current_user,
        page=page,
        size=size,
        offset=offset,
        feed_type=feed_type,
        city=city,
        hashtag=hashtag,
        hashtag_id=hashtag_id,
        user_id=user_id,
        search=search,
    )
    return PostListResponse(**result)


@router.get(
    "/saved",
    response_model=PostListResponse,
    summary="Get My Saved Posts",
    tags=["User Community Operations", "User Profile Flow"],
    description="Retrieve paginated list of posts saved by the current user on their profile.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_saved_posts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_saved_posts(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return PostListResponse(**result)


@router.post(
    "/{post_id}/save",
    response_model=SavePostResponse,
    summary="Save Post to Profile",
    tags=["User Community Operations", "User Profile Flow"],
    description="Save/bookmark a post to the current user's profile.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def save_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.save_post(db=db, user=current_user, post_id=post_id)
    return SavePostResponse(**result)


@router.delete(
    "/{post_id}/save",
    response_model=SavePostResponse,
    summary="Unsave Post from Profile",
    tags=["User Community Operations", "User Profile Flow"],
    description="Remove a saved/bookmarked post from the current user's profile.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def unsave_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.unsave_post(db=db, user=current_user, post_id=post_id)
    return SavePostResponse(**result)


@router.get(
    "/{post_id}",
    response_model=PostResponse,
    summary="Get Post By ID",
    description="Fetch single community post by post_id. Automatically increments views count.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_post_by_id(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.get_post_by_id(db=db, post_id=post_id, current_user=current_user)
    return PostResponse(**result)


@router.post(
    "/{post_id}/share",
    response_model=SharePostResponse,
    summary="Share Community Post",
    description="Track post share, increment shares_count, and return share_url for deep linking or social sharing.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def share_post(
    request: Request,
    post_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    base_url = str(request.base_url).rstrip("/")
    result = await post_service.share_post(db=db, post_id=post_id, base_url=base_url)
    return SharePostResponse(**result)


@router.post(
    "/{post_id}/react",
    response_model=PostLikeToggleResponse,
    summary="React to Post (Emoji Reaction)",
    description=(
        "Toggle or update emoji reaction on a post. "
        "Supported reactions: 'like', 'love', 'fire', 'haha' (default: 'like'). "
        "If same reaction is clicked again, it unreacts. If a different reaction is clicked, it updates the reaction."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def react_to_post(
    request: Request,
    post_id: str,
    reaction_type: str = Query("like", description="Reaction emoji type: 'like', 'love', 'fire', or 'haha'"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.toggle_like_post(
        db=db,
        user=current_user,
        post_id=post_id,
        reaction_type=reaction_type,
    )
    return PostLikeToggleResponse(**result)


@router.post(
    "/{post_id}/like",
    response_model=PostLikeToggleResponse,
    summary="Toggle Like / Reaction on Post",
    description="Toggle like or emoji reaction on a post (Alias for /react).",
    include_in_schema=False
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def toggle_like_post(
    request: Request,
    post_id: str,
    reaction_type: str = Query("like", description="Reaction emoji type: 'like', 'love', 'fire', or 'haha'"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.toggle_like_post(
        db=db,
        user=current_user,
        post_id=post_id,
        reaction_type=reaction_type,
    )
    return PostLikeToggleResponse(**result)


@router.post(
    "/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Comment or Reply to Post",
    description="Add a comment or reply to a post. User is displayed by username.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def add_comment(
    request: Request,
    post_id: str,
    body: CommentCreateRequest,
    parent_comment_id: Optional[str] = Query(None, description="Optional parent comment ID for replies"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    parent_id = parent_comment_id or body.parent_comment_id
    result = await community_service.create_comment(
        db=db,
        user=current_user,
        post_id=post_id,
        content=body.content,
        parent_comment_id=parent_id,
    )
    return CommentResponse(**result)


@router.get(
    "/{post_id}/comments",
    response_model=CommentListResponse,
    summary="Get Post Top-Level Comments",
    description="Retrieve paginated top-level comments for a post. Each comment includes replies_count.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_post_comments(
    request: Request,
    post_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_post_comments(
        db=db,
        post_id=post_id,
        page=page,
        size=size,
        offset=offset,
    )
    return CommentListResponse(**result)


@router.get(
    "/{post_id}/comments/{comment_id}/replies",
    response_model=CommentListResponse,
    summary="Get Child Comments (Replies)",
    description="Retrieve paginated list of child replies for a specific parent comment.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_child_comments(
    request: Request,
    post_id: str,
    comment_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_child_comments(
        db=db,
        post_id=post_id,
        comment_id=comment_id,
        page=page,
        size=size,
        offset=offset,
    )
    return CommentListResponse(**result)


@router.delete(
    "/comments/{comment_id}",
    response_model=MessageResponse,
    summary="Delete Post Comment",
    description="Delete a comment by comment_id. Allowed for Comment Author, Post Owner, or Admin.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_comment_by_id(
    request: Request,
    comment_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.delete_comment(db=db, user=current_user, comment_id=comment_id)
    return MessageResponse(message=result["message"])


@router.delete(
    "/{post_id}/comments/{comment_id}",
    response_model=MessageResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_comment(
    request: Request,
    post_id: str,
    comment_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.delete_comment(db=db, user=current_user, comment_id=comment_id)
    return MessageResponse(message=result["message"])


@router.put(
    "/{post_id}",
    response_model=PostResponse,
    summary="Update Community Post",
    tags=["User Community Operations", "User Profile Flow"],
    description="Update an existing post title, city, hashtags, or images (Author only).",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_post(
    request: Request,
    post_id: str,
    title: Optional[str] = Form(None, description="Optional updated post title"),
    city: Optional[str] = Form(None, description="Optional updated city name"),
    hashtags: Optional[str] = Form(None, description="Optional updated hashtags"),
    files: Optional[List[UploadFile]] = File(None, description="Optional new image files (Maximum 5 images)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.update_post(
        db=db,
        user=current_user,
        post_id=post_id,
        title=title,
        city=city,
        hashtags=hashtags,
        files=files,
    )
    return PostResponse(**result)


@router.delete(
    "/{post_id}",
    response_model=MessageResponse,
    summary="Delete Community Post",
    tags=["User Community Operations", "User Profile Flow"],
    description="Delete a community post by post_id (Author or Admin only).",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.delete_post(
        db=db,
        user=current_user,
        post_id=post_id,
    )
    return MessageResponse(message=result["message"])


