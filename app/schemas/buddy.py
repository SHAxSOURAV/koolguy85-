from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.user_details import ExperienceLabel


class BuddyMemberResponse(BaseModel):
    user_id: str = Field(..., description="Buddy User ID")
    email: Optional[str] = Field(None, description="Buddy email address")
    full_name: Optional[str] = Field(None, description="Buddy full name from user details")
    username: Optional[str] = Field(None, description="Buddy username with @ prefix")
    profile_picture: Optional[str] = Field(None, description="Buddy profile picture URL")
    city: Optional[str] = Field(None, description="Buddy city")
    state: Optional[str] = Field(None, description="Buddy state")
    experience_label: Optional[ExperienceLabel] = Field(None, description="Buddy experience level")
    favorite_fishing: List[str] = Field(default_factory=list, description="Buddy favorite fishing styles/spots")
    is_identity_verified: bool = Field(False, description="Whether buddy is identity verified")
    added_at: Optional[datetime] = Field(None, description="Timestamp when user became buddy")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "email": "buddy@example.com",
                "full_name": "Buddy Angler",
                "username": "@buddyangler",
                "profile_picture": "https://s3.amazonaws.com/profile.jpg",
                "city": "Miami",
                "state": "FL",
                "experience_label": "advanced",
                "favorite_fishing": ["Fly Fishing", "Bass Fishing"],
                "is_identity_verified": True,
                "added_at": "2026-08-05T10:00:00Z"
            }
        }
    )


class BuddyListResponse(BaseModel):
    items: List[BuddyMemberResponse] = Field(default_factory=list, description="List of buddy members")
    total: int = Field(0, description="Total count of buddies")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more buddies exist on subsequent pages")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "user_id": "64f8a9e102f4a56c7d8e9f01",
                        "email": "buddy@example.com",
                        "full_name": "Buddy Angler",
                        "username": "@buddyangler",
                        "profile_picture": "https://s3.amazonaws.com/profile.jpg",
                        "city": "Miami",
                        "state": "FL",
                        "experience_label": "advanced",
                        "favorite_fishing": ["Fly Fishing"],
                        "is_identity_verified": True,
                        "added_at": "2026-08-05T10:00:00Z"
                    }
                ],
                "total": 1,
                "page": 1,
                "size": 10,
                "offset": 0,
                "has_more": False
            }
        }
    )


class BuddyCheckResponse(BaseModel):
    user_id: str
    target_user_id: str
    is_buddy: bool

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "target_user_id": "64f8a9e102f4a56c7d8e9f02",
                "is_buddy": True
            }
        }
    )
