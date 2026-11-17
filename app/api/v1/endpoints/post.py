from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user, get_optional_current_user
from app.schemas.auth import MessageResponse
from app.schemas.community import (
    CommentCreateRequest,
    CommentListResponse,
    CommentReactionResponse,
    CommentReactRequest,
    CommentReactionsDetailResponse,
    CommentResponse,
    PostLikeToggleResponse,
    PostReactionsDetailResponse,
    SavePostResponse,
)
from app.schemas.post import (
    HashtagListResponse,
    PostHideToggleResponse,
    PostListResponse,
    PostResponse,
    SharePostResponse,
)
from app.services.community_service import community_service
from app.services.post_hide_service import post_hide_service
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
    title: Optional[str] = Form(None, description="Optional post title/caption"),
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
    summary="Get Community Posts Feed (Smart & Chronological)",
    description=(
        "Retrieve paginated list of community posts with **Instagram/Facebook-grade Smart Ranking** "
        "and **Dashboard-Configurable Sponsored Advertisement Interleaving**.\n\n"
        "### 🧠 Smart Feed Ranking Algorithm (`algorithm='smart'`):\n"
        "Multi-factor engagement & social affinity scoring formula:\n"
        "- **Social Affinity**: Boosted for followed anglers (+45 pts) and confirmed fishing buddies (+70 pts).\n"
        "- **Engagement Weighting**: Likes (1.5x) + Comments (3.0x) + Shares (5.0x) + Log Views (0.75x).\n"
        "- **Exponential Time Decay**: $1 / (1 + (\\text{hours} / 24))^{1.35}$ prevents feed stagnation.\n"
        "- **Freshness Discovery Boost**: Brand-new catches (< 4 hrs) receive up to +35 pts to promote discovery.\n\n"
        "### 📢 Sponsored Advertisement Placement:\n"
        "- Sponsored ad cards are dynamically interleaved according to the **Admin Dashboard Configured Interval** "
        "(e.g., every 5 posts: after post #5, #10, #15).\n"
        "- Returned in `injected_advertisements` with exact milestone positions (`insert_after_post_index`), "
        "and in `advertisement` for single-banner backward compatibility."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_posts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number for pagination"),
    size: int = Query(10, ge=1, le=100, description="Items per page (1 to 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    algorithm: str = Query(
        "smart",
        description="Feed ranking algorithm mode: 'smart' (Instagram/Facebook hybrid engagement & affinity) or 'latest' (reverse chronological order)",
    ),
    feed_type: str = Query("community", description="Feed filter tab: 'community' (all public posts) or 'following' (posts from users you follow)"),
    hashtag: Optional[str] = Query(None, description="Filter by hashtag name (e.g. '#BassFishing' or 'Saltwater')"),
    hashtag_id: Optional[str] = Query(None, description="Filter by hashtag ID from trending list (e.g. 'b822d64a22b07e7ef8ad4f00')"),
    search: Optional[str] = Query(None, description="Search keyword for post titles, captions, angler names, or locations"),
    city: Optional[str] = Query(None, description="Filter by city / fishing location name"),
    user_id: Optional[str] = Query(None, description="Filter by specific post author user ID"),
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
        algorithm=algorithm,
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


@router.get(
    "/hidden",
    response_model=PostListResponse,
    summary="Get My Hidden Posts",
    tags=["User Community Operations"],
    description="Retrieve paginated list of posts hidden by the current user from their personal timeline.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_hidden_posts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_hide_service.get_hidden_posts(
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


@router.post(
    "/{post_id}/hide",
    response_model=PostHideToggleResponse,
    summary="Hide Community Post",
    tags=["User Community Operations"],
    description=(
        "Hide a community post from the authenticated user's personal timeline feed.\n\n"
        "### 📌 Notes:\n"
        "- **User-Specific Timeline**: The post will no longer appear in the caller's community or following feeds (`GET /api/v1/posts`).\n"
        "- **No Admin Impact**: Does NOT modify the post globally or send data to the admin section.\n"
        "- **Toggle Behavior**: If the post is already hidden by the user, calling this again will unhide it.\n"
        "- Returns `is_hidden: true` when newly hidden, or `is_hidden: false` when unhidden."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def hide_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_hide_service.toggle_hide_post(db=db, user=current_user, post_id=post_id)
    return PostHideToggleResponse(**result)


@router.delete(
    "/{post_id}/hide",
    response_model=PostHideToggleResponse,
    summary="Unhide Community Post",
    tags=["User Community Operations"],
    description="Explicitly unhide a previously hidden community post so it reappears on the authenticated user's feed.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def unhide_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_hide_service.unhide_post(db=db, user=current_user, post_id=post_id)
    return PostHideToggleResponse(**result)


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
    description="Track post share (1 unique share count per user per post) and return share_url for deep linking or social sharing.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def share_post(
    request: Request,
    post_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    base_url = str(request.base_url).rstrip("/")
    result = await post_service.share_post(db=db, user=current_user, post_id=post_id, base_url=base_url)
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
    description="Retrieve paginated top-level comments for a post. Each comment includes replies_count. Sorted with latest comments first by default.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_post_comments(
    request: Request,
    post_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    order: str = Query("desc", description="Sort order: 'desc' (latest comment first) or 'asc' (oldest comment first)"),
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_post_comments(
        db=db,
        post_id=post_id,
        current_user=current_user,
        page=page,
        size=size,
        offset=offset,
        order=order,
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
    order: str = Query("desc", description="Sort order: 'desc' (latest replies first) or 'asc' (oldest replies first)"),
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_child_comments(
        db=db,
        post_id=post_id,
        comment_id=comment_id,
        current_user=current_user,
        page=page,
        size=size,
        offset=offset,
        order=order,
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


@router.patch(
    "/comments/{comment_id}/react",
    response_model=CommentReactionResponse,
    summary="React or Unlike/Dislike Comment / Reply",
    description=(
        "Add, toggle, update, or remove emoji reaction on a post comment or child reply. "
        "Supported reactions: 'like', 'dislike' (or 'unlike'), 'love', 'fire', 'haha', or 'unreact'. "
        "Sending 'unlike' acts as 'dislike'. Re-reacting with the same active reaction toggles it off."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def react_to_comment(
    request: Request,
    comment_id: str,
    reaction_type: Optional[str] = Query(None, description="Reaction type: 'like', 'dislike', 'love', 'fire', 'haha', 'unlike', or 'unreact'"),
    body: Optional[CommentReactRequest] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    selected_reaction = (body.reaction_type if body and body.reaction_type else None) or reaction_type or "like"
    result = await community_service.toggle_comment_reaction(
        db=db,
        user=current_user,
        comment_id=comment_id,
        reaction_type=selected_reaction,
    )
    return CommentReactionResponse(**result)


@router.post(
    "/comments/{comment_id}/react",
    response_model=CommentReactionResponse,
    summary="React or Unlike/Dislike Comment / Reply (POST alias)",
    description="Alias for PATCH /comments/{comment_id}/react.",
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def react_to_comment_post(
    request: Request,
    comment_id: str,
    reaction_type: Optional[str] = Query(None, description="Reaction type: 'like', 'dislike', 'love', 'fire', 'haha', 'unlike', or 'unreact'"),
    body: Optional[CommentReactRequest] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    selected_reaction = (body.reaction_type if body and body.reaction_type else None) or reaction_type or "like"
    result = await community_service.toggle_comment_reaction(
        db=db,
        user=current_user,
        comment_id=comment_id,
        reaction_type=selected_reaction,
    )
    return CommentReactionResponse(**result)


@router.patch(
    "/{post_id}/comments/{comment_id}/react",
    response_model=CommentReactionResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def react_to_comment_nested(
    request: Request,
    post_id: str,
    comment_id: str,
    reaction_type: Optional[str] = Query(None),
    body: Optional[CommentReactRequest] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    selected_reaction = (body.reaction_type if body and body.reaction_type else None) or reaction_type or "like"
    result = await community_service.toggle_comment_reaction(
        db=db,
        user=current_user,
        comment_id=comment_id,
        reaction_type=selected_reaction,
    )
    return CommentReactionResponse(**result)


@router.get(
    "/comments/{comment_id}/reactions",
    response_model=CommentReactionsDetailResponse,
    summary="Get Comment Reactions Breakdown & Reactor Users",
    description="Retrieve full reaction counts breakdown and paginated list of users who reacted to this comment or reply.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_comment_reactions(
    request: Request,
    comment_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_comment_reactions(
        db=db,
        comment_id=comment_id,
        current_user=current_user,
        page=page,
        size=size,
    )
    return CommentReactionsDetailResponse(**result)


@router.get(
    "/{post_id}/comments/{comment_id}/reactions",
    response_model=CommentReactionsDetailResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_comment_reactions_nested(
    request: Request,
    post_id: str,
    comment_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await community_service.get_comment_reactions(
        db=db,
        comment_id=comment_id,
        current_user=current_user,
        page=page,
        size=size,
    )
    return CommentReactionsDetailResponse(**result)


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


@router.patch(
    "/{post_id}",
    response_model=PostResponse,
    summary="Partially Update Community Post",
    tags=["User Profile Flow"],
    description=(
        "Partially update an existing post caption/title, city, hashtags, image files (upload files), "
        "retained images, pinned status, or archived status (Author only). "
        "Accepts multipart/form-data with optional file uploads."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def patch_post(
    request: Request,
    post_id: str,
    title: Optional[str] = Form(None, description="Optional post title/caption"),
    city: Optional[str] = Form(None, description="Optional city name"),
    hashtags: Optional[str] = Form(None, description="Optional hashtags (e.g. '#travel, #reels' or comma-separated)"),
    files: Optional[List[UploadFile]] = File(None, description="Optional list of image files (Maximum 5 images)"),
    images: Optional[str] = Form(None, description="Optional JSON array or comma-separated list of existing image URLs to retain"),
    is_pinned: Optional[bool] = Form(None, description="Optional pin status (true to pin, false to unpin)"),
    is_archived: Optional[bool] = Form(None, description="Optional archive status (true to archive, false to unarchive)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await post_service.patch_post(
        db=db,
        user=current_user,
        post_id=post_id,
        title=title,
        city=city,
        hashtags=hashtags,
        images=images,
        files=files,
        is_pinned=is_pinned,
        is_archived=is_archived,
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


