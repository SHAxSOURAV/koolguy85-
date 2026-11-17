from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DashboardSummaryCardsResponse(BaseModel):
    total_users: int = Field(..., description="Total registered non-admin users")
    verified_anglers: int = Field(..., description="Total verified anglers (identity verified)")
    pending_verify: int = Field(..., description="Total pending identity verification requests")
    reported_posts: int = Field(..., description="Total reported posts awaiting review")
    help_and_support: int = Field(..., description="Total support and inquiry tickets")


class ActivityItem(BaseModel):
    count: int = Field(..., description="Current count in selected period")
    previous_count: int = Field(..., description="Count in previous matching period")
    percentage_change: float = Field(..., description="Percentage change (+/-)")
    trend: str = Field(..., description="'higher', 'lower', or 'equal'")
    comparison_text: str = Field(..., description="Formatted comparison string (e.g. '5% Higher Than Yesterday')")


class DashboardActivitiesResponse(BaseModel):
    period: str = Field(..., description="Selected time period (today, yesterday, last_7_days, last_30_days, this_month)")
    users_joined: ActivityItem
    new_verifications: ActivityItem
    new_help_and_support: ActivityItem


class RecentUserItem(BaseModel):
    id: str = Field(..., description="User unique identifier")
    user_name: Optional[str] = Field(None, description="Display name / Full name of user")
    full_name: Optional[str] = Field(None, description="User full name")
    username: Optional[str] = Field(None, description="Username with @ prefix")
    email: str = Field(..., description="User email address")
    profile_picture: Optional[str] = Field(None, description="User profile picture URL")
    joined_on: str = Field(..., description="Formatted join date string (e.g. 'Jul 12, 2025')")
    created_at: datetime = Field(..., description="User creation timestamp")
    status: str = Field(..., description="Status badge: 'Active', 'Blocked', 'Hidden', 'Unverified'")
    is_blocked: bool = Field(..., description="Whether user is blocked")
    blocked_reason: Optional[str] = Field(None, description="Reason if user is blocked")
    is_hidden: bool = Field(False, description="Whether user is hidden from dashboard")
    hidden_reason: Optional[str] = Field(None, description="Reason if user is hidden")
    is_identity_verified: bool = Field(..., description="Whether user is identity verified")
    is_verified: bool = Field(..., description="Whether user has verified their email")
    is_onboarding_complete: bool = Field(..., description="Whether user has completed profile onboarding")


class RecentUsersListResponse(BaseModel):
    items: List[RecentUserItem]
    total: int
    page: int
    size: int
    offset: int = 0
    has_more: bool = False


class AdminUserDetailResponse(BaseModel):
    user_id: str
    email: str
    role: str
    is_verified: bool
    is_identity_verified: bool
    is_onboarding_complete: bool
    is_blocked: bool
    blocked_reason: Optional[str] = None
    is_hidden: bool = False
    hidden_reason: Optional[str] = None
    created_at: datetime
    last_active_at: Optional[datetime] = None
    user_details: Optional[Dict[str, Any]] = None
    verification_info: Optional[Dict[str, Any]] = None
    stats: Dict[str, int] = Field(
        default_factory=lambda: {
            "total_posts": 0,
            "total_trips": 0,
            "total_buddies": 0,
            "total_reports_against": 0,
            "total_verifications": 0,
        }
    )


class UpdateUserStatusRequest(BaseModel):
    is_blocked: bool = Field(..., description="True to block user, False to unblock user")
    reason: Optional[str] = Field(None, max_length=300, description="Optional administrative reason for blocking/unblocking")


class UpdateUserHideStatusRequest(BaseModel):
    is_hidden: bool = Field(..., description="True to hide user account from dashboard, False to unhide")
    reason: Optional[str] = Field(None, max_length=300, description="Optional administrative reason for hiding user")


class AdminUserPostItem(BaseModel):
    post_id: str = Field(..., description="Post unique identifier")
    id: Optional[str] = Field(None, description="Alias for post_id")
    title: Optional[str] = Field(None, description="Post caption/title")
    post_images: List[str] = Field(default_factory=list, description="Post images")
    post_reaction_count: int = Field(0, description="Total reactions count")
    post_comment_count: int = Field(0, description="Total comments count")
    posted_on: datetime = Field(..., description="Timestamp when post was created")
    posted_on_formatted: Optional[str] = Field(None, description="Formatted date string (e.g. 'Jul 12, 2025')")
    city: Optional[str] = Field(None, description="City location if specified")
    views_count: int = Field(0, description="Views count")
    is_pinned: bool = Field(False, description="Whether post is pinned")
    is_hidden: bool = Field(False, description="Whether post is hidden")
    is_deleted: bool = Field(False, description="Whether post is deleted")


class AdminUserTripItem(BaseModel):
    trip_id: str = Field(..., description="Trip unique identifier")
    id: Optional[str] = Field(None, description="Alias for trip_id")
    trip_title: str = Field(..., description="Title / Name of the fishing trip")
    trip_tittle: Optional[str] = Field(None, description="Alias for trip_title")
    trip_image: str = Field(..., description="Trip cover photo URL")
    date: str = Field(..., description="Trip date string (e.g. '2026-08-20')")
    time: Optional[str] = Field(None, description="Trip start time string")
    timezone: Optional[str] = Field(None, description="Viewer-localized timezone name (e.g. 'America/New_York')")
    venue_date: Optional[str] = Field(None, description="Original venue date string (e.g. '2026-08-20')")
    venue_time: Optional[str] = Field(None, description="Original venue time string (e.g. '03:00 PM')")
    venue_timezone: Optional[str] = Field(None, description="Original physical venue timezone (e.g. 'Asia/Dhaka')")
    participant_count: int = Field(0, description="Count of confirmed/accepted participants")
    participent_count: Optional[int] = Field(None, description="Alias for participant_count")
    open_spots: int = Field(0, description="Number of remaining available spots")
    status: str = Field(..., description="Trip status: upcoming, completed, cancelled")
    host_id: str = Field(..., description="User ID of the trip host")
    host_name: Optional[str] = Field(None, description="Display name / Full name of the host")
    host_profile_picture: Optional[str] = Field(None, description="Host profile picture URL")
    user_role: str = Field("host", description="Role of the queried user in this trip: 'host' or 'participant'")


class AdminUserContentListResponse(BaseModel):
    user_id: str = Field(..., description="Target user ID")
    type: str = Field(..., description="Queried content type: 'post' or 'trip'")
    items: List[Any] = Field(default_factory=list, description="Paginated items list")
    total: int = Field(0, description="Total matching items count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Items per page")
    offset: int = Field(0, description="Offset skip position")
    has_more: bool = Field(False, description="Whether subsequent pages exist")


class AdminEntityDetailResponse(BaseModel):
    id: str = Field(..., description="Entity identifier (post_id or trip_id)")
    entity_type: str = Field(..., description="Detected entity type: 'post' or 'trip'")
    data: Dict[str, Any] = Field(default_factory=dict, description="Full details payload for the entity")
    post_details: Optional[Dict[str, Any]] = Field(None, description="Enriched post details if entity_type == 'post'")
    trip_details: Optional[Dict[str, Any]] = Field(None, description="Enriched trip details if entity_type == 'trip'")

