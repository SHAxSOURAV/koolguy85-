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
                "followers_count": 150,
                "total_reactions_count": 340,
                "total_reaction_count": 340,
                "host_rating": 4.9,
                "host_reviews_count": 12,
                "buddy_rating": 5.0,
                "buddy_reviews_count": 4,
                "unread_conversations_count": 2,
                "created_at": "2026-08-01T10:00:00Z",
                "updated_at": "2026-08-01T10:00:00Z"
            }
        }
    )
