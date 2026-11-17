from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CreatePostReportRequest(BaseModel):
    reason: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Reason for reporting post. Supported values include: 'Inappropriate Content', 'Spam', 'Unsafe Content', 'False Information', 'Harassment or Bullying', 'Dangerous Location'",
    )
    description: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional additional context or details regarding the report",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reason": "Inappropriate Content",
                "description": "This post contains harmful or dangerous fishing content.",
            }
        }
    )


class AdminReportedPostItemResponse(BaseModel):
    id: str = Field(..., description="Unique report document ID")
    post_id: str = Field(..., description="Target reported post ID")
    post_title: Optional[str] = Field(None, description="Post text / title snippet preview")
    post_image_url: Optional[str] = Field(None, description="Thumbnail image URL of the post")
    post_owner_id: str = Field(..., description="Author User ID")
    post_owner_name: Optional[str] = Field(None, description="Author full name or display name")
    post_owner_username: Optional[str] = Field(None, description="Author username")
    post_owner_avatar: Optional[str] = Field(None, description="Author profile picture")
    is_owner_blocked: bool = Field(False, description="Whether the post author is currently banned/blocked")
    owner_blocked_reason: Optional[str] = Field(None, description="Reason if the post author is banned")
    owner_blocked_until: Optional[datetime] = Field(None, description="Expiration date of temporary ban if applicable")
    reporter_id: str = Field(..., description="Reporter User ID")
    reporter_name: Optional[str] = Field(None, description="Reporter full name or display name")
    reporter_username: Optional[str] = Field(None, description="Reporter username")
    reporter_avatar: Optional[str] = Field(None, description="Reporter profile picture")
    report_type: str = Field(..., description="Report reason category (e.g. Inappropriate Content, Spam, Unsafe Content, False Information, Harassment or Bullying)")
    description: Optional[str] = Field(None, description="Additional context provided by reporter")
    reported_on: str = Field(..., description="Formatted report date (e.g. 'Jul 15, 2025')")
    created_at: datetime = Field(..., description="Report creation timestamp")
    status: str = Field(..., description="Report status: 'Pending', 'Resolved', 'Dismissed'")
    action_taken: Optional[str] = Field(None, description="Moderation action notes taken by admin")
    is_post_hidden: bool = Field(False, description="Whether the post is hidden so only author can see it in their feed")
    is_post_deleted: bool = Field(False, description="Whether the post is deleted from all feeds")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6a8c0657f0d0c6f5e9839d18",
                "post_id": "6a8c064af0d0c6f5e9839d0e",
                "post_title": "It's a perfect day to spend time here! The sky is clear, the breeze is gentle...",
                "post_image_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/posts/thumb.jpg",
                "post_owner_id": "6a8c0643f0d0c6f5e9839d07",
                "post_owner_name": "Emily Carter",
                "post_owner_username": "@emilycarter",
                "post_owner_avatar": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile.jpg",
                "is_owner_blocked": False,
                "owner_blocked_reason": None,
                "owner_blocked_until": None,
                "reporter_id": "6a8c064af0d0c6f5e9839d0e",
                "reporter_name": "Aline Miller",
                "reporter_username": "@alinemiller",
                "reporter_avatar": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/avatar.jpg",
                "report_type": "Inappropriate Content",
                "description": "Contains inappropriate content on public feed.",
                "reported_on": "Jul 15, 2025",
                "created_at": "2025-07-15T10:00:00Z",
                "status": "Pending",
                "action_taken": None,
                "is_post_hidden": False,
                "is_post_deleted": False,
            }
        }
    )


class AdminReportedPostDetailResponse(BaseModel):
    report: AdminReportedPostItemResponse
    post_details: Optional[Dict[str, Any]] = None
    all_reports_on_post_count: int = 1


class AdminReportedPostListResponse(BaseModel):
    items: List[AdminReportedPostItemResponse] = Field(default_factory=list, description="Paginated reported posts list")
    total: int = Field(0, description="Total matching reported posts count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Items per page")
    offset: int = Field(0, description="Pagination skip offset")
    has_more: bool = Field(False, description="True if more records exist")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 1,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class AdminBanUserFromReportRequest(BaseModel):
    days: Optional[int] = Field(
        None,
        ge=1,
        le=3650,
        description="Number of days to ban the post author (e.g. 7, 14, 30, 90). Leave null or empty for permanent ban.",
    )
    reason: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="Reason for banning the post author (e.g. 'Posting inappropriate or unsafe content in violation of community guidelines')",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "days": 7,
                "reason": "Repeatedly posting inappropriate content violating community standards."
            }
        }
    )


class AdminDeletePostFromReportRequest(BaseModel):
    reason: Optional[str] = Field(
        None,
        max_length=300,
        description="Optional administrative reason for deleting/removing post from platform",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reason": "Post removed by admin due to community guidelines violation."
            }
        }
    )


class AdminHidePostFromReportRequest(BaseModel):
    is_hidden: bool = Field(
        default=True,
        description="True to hide post so ONLY the author can view it in their feed; False to unhide back to community feed.",
    )
    reason: Optional[str] = Field(
        None,
        max_length=300,
        description="Optional administrative reason for hiding post from public feed",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_hidden": True,
                "reason": "Hidden from general community feed during content review."
            }
        }
    )


class AdminResolveReportRequest(BaseModel):
    status: str = Field(
        ...,
        description="New report status: 'resolved' or 'dismissed'",
    )
    action_taken: Optional[str] = Field(
        None,
        max_length=300,
        description="Description of moderation action taken (e.g. 'Reviewed, no violation found' or 'Post warned')",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "resolved",
                "action_taken": "Reviewed by moderation team and resolved."
            }
        }
    )


# Backward Compatibility Schemas
class PostReportItemResponse(AdminReportedPostItemResponse):
    pass


class PostReportListResponse(AdminReportedPostListResponse):
    pass


class ResolvePostReportRequest(AdminResolveReportRequest):
    pass
