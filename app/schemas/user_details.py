from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.user_details import ExperienceLabel


class UserDetailsCreateRequest(BaseModel):
    full_name: str = Field(..., description="User's full name")
    username: str = Field(..., description="User's unique username (up to 24 characters, spaces and symbols permitted)")
    city: str = Field(..., description="City name")
    state: str = Field(..., description="State name")
    experience_label: ExperienceLabel = Field(..., description="Experience level: beginner, intermediate, advanced")
    favorite_fishing: Optional[List[str]] = Field(default=None, description="Optional list of favorite fishing styles/spots")
    timezone: Optional[str] = Field(default="UTC", description="User preferred timezone e.g. 'Asia/Dhaka' or '+06:00'")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Username cannot be empty.")
        if len(v) > 24:
            raise ValueError("Username cannot exceed 24 characters.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "John Doe",
                "username": "John Doe",
                "city": "New York",
                "state": "NY",
                "experience_label": "intermediate",
                "favorite_fishing": ["Fly Fishing", "Bass Fishing"]
            }
        }
    )


class UserDetailsUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, description="Optional updated full name")
    username: Optional[str] = Field(None, description="Optional updated username (up to 24 characters, spaces and symbols permitted)")
    city: Optional[str] = Field(None, description="Optional updated city")
    state: Optional[str] = Field(None, description="Optional updated state")
    experience_label: Optional[ExperienceLabel] = Field(None, description="Optional updated experience level")
    favorite_fishing: Optional[List[str]] = Field(None, description="Optional updated list of favorite fishing styles/spots")
    timezone: Optional[str] = Field(None, description="Optional updated user preferred timezone")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Username cannot be empty.")
            if len(v) > 24:
                raise ValueError("Username cannot exceed 24 characters.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "John Doe Updated",
                "username": "Check Done",
                "city": "Los Angeles",
                "state": "CA",
                "experience_label": "advanced",
                "favorite_fishing": ["Deep Sea Fishing", "Ice Fishing"]
            }
        }
    )


class UserSubscriptionSummary(BaseModel):
    """
    Current user subscription state and remaining plan duration.
    """
    is_active: bool = Field(
        default=False,
        description="TRUE if user currently has valid active access (either via active free trial or paid subscription).",
        examples=[True],
    )
    status: str = Field(
        default="none",
        description=(
            "Current subscription status. Supported values:\n"
            "- 'none': User has never subscribed to any plan\n"
            "- 'trial': User is currently within their 14-day free trial\n"
            "- 'active': User has an active paid subscription\n"
            "- 'cancelled': User cancelled auto-renewal in App Store / Google Play but access remains active until expires_at\n"
            "- 'expired': User subscription period or trial has lapsed\n"
            "- 'billing_issue': App Store / Google Play payment retry failure state\n"
            "- 'lifetime': User was granted lifetime access by an admin"
        ),
        examples=["active"],
    )
    tier: Optional[str] = Field(
        default=None,
        description=(
            "Subscribed plan tier / name. Supported values:\n"
            "- 'monthly': $3.99/month recurring plan\n"
            "- 'annual': $34.99/year recurring plan\n"
            "- 'lifetime': Granted permanent access\n"
            "- null: No subscribed plan"
        ),
        examples=["monthly"],
    )
    days_remaining: Optional[int] = Field(
        default=None,
        description="Number of full days left in the current active period or free trial. Returns null if expired or not subscribed.",
        examples=[14],
    )
    expires_at: Optional[datetime] = Field(
        default=None,
        description="Exact UTC expiration timestamp of the active subscription or trial. Returns null if not subscribed or lifetime access.",
        examples=["2026-10-15T12:00:00Z"],
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "is_active": True,
                "status": "active",
                "tier": "monthly",
                "days_remaining": 14,
                "expires_at": "2026-10-15T12:00:00Z"
            }
        }
    )


class UserDetailsResponse(BaseModel):
    user_id: str
    profile_picture: str
    full_name: str
    username: str
    city: str
    state: str
    experience_label: ExperienceLabel
    favorite_fishing: List[str] = Field(default_factory=list)
    phone_number: Optional[str] = None
    followers_count: int = Field(default=0, ge=0, description="Total followers count of this user")
    total_reactions_count: int = Field(default=0, ge=0, description="Total reactions/likes count across user's community posts")
    total_reaction_count: Optional[int] = Field(default=0, ge=0, description="Alias for total_reactions_count")
    host_rating: float = Field(default=0.0, ge=0.0, le=5.0, description="Average review rating received as a Trip Host")
    host_reviews_count: int = Field(default=0, ge=0, description="Total reviews received as a Trip Host")
    buddy_rating: float = Field(default=0.0, ge=0.0, le=5.0, description="Average review rating received as a Fishing Buddy/Participant")
    buddy_reviews_count: int = Field(default=0, ge=0, description="Total reviews received as a Fishing Buddy/Participant")
    unread_conversations_count: int = Field(default=0, ge=0, description="Total count of unread conversations")
    timezone: Optional[str] = "UTC"
    subscription: UserSubscriptionSummary = Field(
        default_factory=UserSubscriptionSummary,
        description="Current user subscription plan details and duration info."
    )
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "full_name": "John Doe",
                "username": "@johndoe",
                "city": "New York",
                "state": "NY",
                "experience_label": "intermediate",
                "favorite_fishing": ["Fly Fishing", "Bass Fishing"],
                "phone_number": "+1234567890",
                "followers_count": 150,
                "total_reactions_count": 340,
                "total_reaction_count": 340,
                "host_rating": 4.9,
                "host_reviews_count": 12,
                "buddy_rating": 5.0,
                "buddy_reviews_count": 4,
                "unread_conversations_count": 2,
                "timezone": "UTC",
                "subscription": {
                    "is_active": True,
                    "status": "active",
                    "tier": "monthly",
                    "days_remaining": 14,
                    "expires_at": "2026-10-15T12:00:00Z"
                },
                "created_at": "2026-08-01T10:00:00Z",
                "updated_at": "2026-08-01T10:00:00Z"
            }
        }
    )
