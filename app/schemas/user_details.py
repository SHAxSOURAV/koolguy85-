from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.user_details import ExperienceLabel


class UserDetailsCreateRequest(BaseModel):
    full_name: str = Field(..., description="User's full name")
    username: str = Field(..., description="User's username (must start with @, e.g. @johndoe)")
    city: str = Field(..., description="City name")
    state: str = Field(..., description="State name")
    experience_label: ExperienceLabel = Field(..., description="Experience level: beginner, intermediate, advanced")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith("@"):
            raise ValueError("Username must start with '@'. Example: @johndoe")
        if len(v) < 2:
            raise ValueError("Username must contain characters after '@'.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "John Doe",
                "username": "@johndoe",
                "city": "New York",
                "state": "NY",
                "experience_label": "intermediate"
            }
        }
    )


class UserDetailsUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, description="Optional updated full name")
    username: Optional[str] = Field(None, description="Optional updated username (must start with @)")
    city: Optional[str] = Field(None, description="Optional updated city")
    state: Optional[str] = Field(None, description="Optional updated state")
    experience_label: Optional[ExperienceLabel] = Field(None, description="Optional updated experience level")

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v.startswith("@"):
                raise ValueError("Username must start with '@'. Example: @johndoe")
            if len(v) < 2:
                raise ValueError("Username must contain characters after '@'.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "full_name": "John Doe Updated",
                "username": "@johndoe_updated",
                "city": "Los Angeles",
                "state": "CA",
                "experience_label": "advanced"
            }
        }
    )


class UserDetailsResponse(BaseModel):
    id: str
    user_id: str
    profile_picture: str
    full_name: str
    username: str
    city: str
    state: str
    experience_label: ExperienceLabel
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f02",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "full_name": "John Doe",
                "username": "@johndoe",
                "city": "New York",
                "state": "NY",
                "experience_label": "intermediate",
                "created_at": "2026-08-01T10:00:00Z",
                "updated_at": "2026-08-01T10:00:00Z"
            }
        }
    )
