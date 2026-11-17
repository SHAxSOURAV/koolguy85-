from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.post_report import (
    AdminBanUserFromReportRequest,
    AdminDeletePostFromReportRequest,
    AdminHidePostFromReportRequest,
    AdminReportedPostDetailResponse,
    AdminReportedPostListResponse,
    AdminResolveReportRequest,
    CreatePostReportRequest,
)
from app.services.post_report_service import post_report_service

user_router = APIRouter(tags=["User Community Operations"])
admin_router = APIRouter(tags=["Admin Post Moderation"])
router = APIRouter()


# =====================================================================
# 1. User Post Report Submission
# =====================================================================
@user_router.post(
    "/posts/{post_id}/report",
    status_code=status.HTTP_201_CREATED,
    summary="Report Inappropriate Community Post",
    description=(
        "Submit a user report against an inappropriate or guideline-violating community post.\n\n"
        "**Supported Reasons / Report Types**:\n"
        "- `Inappropriate Content`\n"
        "- `Spam`\n"
        "- `Unsafe Content`\n"
        "- `False Information`\n"
        "- `Harassment or Bullying`\n"
        "- `Dangerous Location`"
    ),
)
@router.post(
    "/posts/{post_id}/report",
    status_code=status.HTTP_201_CREATED,
    tags=["User Community Operations"],
    summary="Report Inappropriate Community Post",
    description="Submit a user report against an inappropriate or guideline-violating community post.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def report_post(
    request: Request,
    post_id: str,
    body: CreatePostReportRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.report_post(
        db=db,
        current_user=current_user,
        post_id=post_id,
        payload=body,
    )


# =====================================================================
# 2. Admin Post Moderation Endpoints
# =====================================================================
@admin_router.get(
    "/admin/posts/reported",
    response_model=AdminReportedPostListResponse,
    summary="Get Paginated Reported Posts List (Admin Moderation)",
    description=(
        "Retrieve a paginated list of reported community posts matching the Reported Posts screen.\n\n"
        "**Features**:\n"
        "- **Status Filtering**: `pending`, `resolved`, `dismissed`, `all` (default: all)\n"
        "- **Search**: Search across post title, reporter full name / username, or author name.\n"
        "- **Populated Fields**: Post image thumbnail, text preview, reporter profile with avatar, report type, formatted date (`Jul 15, 2025`), author ban status, and post visibility flags."
    ),
)
@router.get(
    "/admin/posts/reported",
    response_model=AdminReportedPostListResponse,
    tags=["Admin Post Moderation"],
    summary="Get Paginated Reported Posts List (Admin Moderation)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_reported_posts_admin(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    size: int = Query(10, ge=1, le=100, description="Items per page (default: 10)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination skip offset"),
    status: Optional[str] = Query(None, description="Status filter: pending, resolved, dismissed, all"),
    search: Optional[str] = Query(None, description="Search by post text, reporter name, or author name"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.get_reported_posts(
        db=db,
        page=page,
        size=size,
        offset=offset,
        status_filter=status,
        search=search,
    )


@admin_router.get(
    "/admin/posts/reported/{report_id}",
    response_model=AdminReportedPostDetailResponse,
    summary="Get Single Reported Post Details (Eye Button Action)",
    description="Retrieve full details for a reported post including complete post content, images, comments count, likes count, author profile, and reporter profile.",
)
@router.get(
    "/admin/posts/reported/{report_id}",
    response_model=AdminReportedPostDetailResponse,
    tags=["Admin Post Moderation"],
    summary="Get Single Reported Post Details (Eye Button Action)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_reported_post_detail_admin(
    request: Request,
    report_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.get_reported_post_detail(db=db, report_id=report_id)


@admin_router.patch(
    "/admin/posts/reported/{report_id}/ban-user",
    summary="Ban Post Author (Temporary or Permanent)",
    description=(
        "Immediately ban/block the author of the reported post.\n\n"
        "**Parameters**:\n"
        "- `days`: Number of days for temporary suspension (e.g. `7`, `30`). If null or omitted, bans permanently.\n"
        "- `reason`: Reason for the ban (e.g. `Posting inappropriate content violating guidelines`).\n\n"
        "**Behavior**:\n"
        "- Post author's `is_blocked` flag is set to `True`.\n"
        "- Author is immediately prevented from signing in (`HTTP 403 Forbidden` with the ban reason & expiration date).\n"
        "- For temporary bans, signin access automatically restores after the specified number of days.\n"
        "- Report status is updated to `Resolved` with action audit trail."
    ),
)
@router.patch(
    "/admin/posts/reported/{report_id}/ban-user",
    tags=["Admin Post Moderation"],
    summary="Ban Post Author (Temporary or Permanent)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def ban_author_from_report_admin(
    request: Request,
    report_id: str,
    body: AdminBanUserFromReportRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.ban_user_from_report(
        db=db,
        report_id=report_id,
        payload=body,
        current_admin=current_admin,
    )


@admin_router.patch(
    "/admin/posts/reported/{report_id}/delete-post",
    summary="Delete Reported Post (Platform Removal)",
    description=(
        "Mark the reported post as deleted.\n\n"
        "**Behavior**:\n"
        "- Sets `is_deleted: True` on the post in MongoDB.\n"
        "- Completely removes the post from all public feeds and user profile feeds.\n"
        "- Marks the report as `Resolved` with action audit trail."
    ),
)
@router.patch(
    "/admin/posts/reported/{report_id}/delete-post",
    tags=["Admin Post Moderation"],
    summary="Delete Reported Post (Platform Removal)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_post_from_report_admin(
    request: Request,
    report_id: str,
    body: AdminDeletePostFromReportRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.delete_post_from_report(
        db=db,
        report_id=report_id,
        payload=body,
        current_admin=current_admin,
    )


@admin_router.patch(
    "/admin/posts/reported/{report_id}/hide-post",
    summary="Hide Reported Post (Author-Only Visibility)",
    description=(
        "Hide the reported post from the general community feed.\n\n"
        "**Behavior**:\n"
        "- Sets `is_hidden: True` on the post.\n"
        "- **Visibility rule**: Only the original author who created the post can see it in their feed. No other user can see it in the community or following feeds.\n"
        "- Pass `{\"is_hidden\": false}` to unhide the post back to the public feed.\n"
        "- Marks the report as `Resolved`."
    ),
)
@router.patch(
    "/admin/posts/reported/{report_id}/hide-post",
    tags=["Admin Post Moderation"],
    summary="Hide Reported Post (Author-Only Visibility)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def hide_post_from_report_admin(
    request: Request,
    report_id: str,
    body: AdminHidePostFromReportRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.hide_post_from_report(
        db=db,
        report_id=report_id,
        payload=body,
        current_admin=current_admin,
    )


@admin_router.patch(
    "/admin/posts/reported/{report_id}/status",
    summary="Resolve or Dismiss Report Directly",
    description="Update report status directly to 'resolved' or 'dismissed' with moderation action notes.",
)
@router.patch(
    "/admin/posts/reported/{report_id}/status",
    tags=["Admin Post Moderation"],
    summary="Resolve or Dismiss Report Directly",
)
@admin_router.patch(
    "/admin/posts/reported/{report_id}/resolve",
    summary="Resolve Report Directly",
    include_in_schema=False,
)
@router.patch(
    "/admin/posts/reported/{report_id}/resolve",
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def resolve_post_report_admin(
    request: Request,
    report_id: str,
    body: AdminResolveReportRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await post_report_service.resolve_report(
        db=db,
        report_id=report_id,
        payload=body,
        current_admin=current_admin,
    )
