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
    user_name: str = Field(..., description="Display name / Full name of user")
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
        }
    )


class UpdateUserStatusRequest(BaseModel):
    is_blocked: bool = Field(..., description="True to block user, False to unblock user")
    reason: Optional[str] = Field(None, max_length=300, description="Optional administrative reason for blocking/unblocking")


class UpdateUserHideStatusRequest(BaseModel):
    is_hidden: bool = Field(..., description="True to hide user account from dashboard, False to unhide")
    reason: Optional[str] = Field(None, max_length=300, description="Optional administrative reason for hiding user")
