from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AdminNotificationResponse(BaseModel):
    """
    Detailed Admin Notification Model.
    
    Notes:
        - `type`: Category identifier. Supported values:
            * "USER_ONBOARDED": Fired when a newly registered user completes onboarding profile setup.
            * "VERIFICATION_SUBMITTED": Fired when an angler submits identity verification documents for review.
            * "POST_REPORTED": Fired when a community post is flagged by a user.
        - `deep_link`: In-app route for immediate admin action. Supported patterns:
            * "/users/{user_id}" - Navigates directly to the applicant's user profile page.
            * "/users/{user_id}?tab=verification" or "/verification/{verification_id}" - Review verification documents.
            * "/reported-posts" - Review flagged community posts.
        - `data`: Arbitrary metadata payload (e.g. {"user_id": "...", "verification_id": "...", "post_id": "..."}).
        - `read_at`: Timestamp when the notification was viewed/read. Auto-purged 72 hours after this timestamp if not deleted manually.
        - `user_details`: Embedded snapshot of the applicant (full_name, username, profile_picture, city, state, experience_label).
    """
    id: str = Field(..., description="Unique notification MongoDB ObjectId string.")
    type: str = Field(
        default="USER_ONBOARDED",
        description="Notification event category (USER_ONBOARDED, VERIFICATION_SUBMITTED, POST_REPORTED).",
    )
    title: str = Field(..., description="Short summary title.")
    message: str = Field(..., description="Human-readable notification description.")
    user_id: str = Field(..., description="Subject user ID associated with the notification.")
    data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional payload dictionary containing deep-link IDs (e.g., {'user_id': '...', 'verification_id': '...'}).",
    )
    deep_link: Optional[str] = Field(
        default=None,
        description="Resolved dashboard URL path for direct navigation (e.g., '/users/6a6edb134db9b6b7b33c274b').",
    )
    user_details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Embedded actor snapshot including profile_picture, full_name, username, city, state, and experience_label.",
    )
    is_read: bool = Field(default=False, description="Read status flag. True if admin has viewed or marked it read.")
    read_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the notification was marked as read. Automatically purged 72 hours after this timestamp.",
    )
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp in UTC.")
    updated_at: Optional[datetime] = Field(default=None, description="Last update timestamp in UTC.")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f10",
                "type": "USER_ONBOARDED",
                "title": "New User Onboarded",
                "message": "Hosain Developer (@developer1) has successfully completed onboarding.",
                "user_id": "6a6edb134db9b6b7b33c274b",
                "data": {
                    "user_id": "6a6edb134db9b6b7b33c274b",
                    "username": "developer1",
                },
                "deep_link": "/users/6a6edb134db9b6b7b33c274b",
                "user_details": {
                    "user_id": "6a6edb134db9b6b7b33c274b",
                    "full_name": "Hosain Developer",
                    "username": "developer1",
                    "profile_picture": "https://s3.amazonaws.com/reel-circle/profiles/user123.jpg",
                    "city": "Miami",
                    "state": "FL",
                    "experience_label": "Intermediate",
                },
                "is_read": False,
                "read_at": None,
                "created_at": "2026-09-24T12:00:00Z",
                "updated_at": "2026-09-24T12:00:00Z",
            }
        },
    )


class AdminNotificationListResponse(BaseModel):
    items: List[AdminNotificationResponse] = Field(..., description="List of notification items.")
    total: int = Field(..., description="Total count of notifications matching query.")
    page: int = Field(..., description="Current page number (1-indexed).")
    size: int = Field(..., description="Requested page size limit.")
    offset: int = Field(default=0, description="Offset count from beginning of result set.")
    unread_count: int = Field(..., description="Total number of active unread notifications across the system.")
    has_more: bool = Field(..., description="True if subsequent pages exist.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 1,
                "page": 1,
                "size": 10,
                "offset": 0,
                "unread_count": 1,
                "has_more": False,
            }
        },
    )
