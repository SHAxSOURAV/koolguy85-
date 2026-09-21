import enum
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ExperienceLabel(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class UserDetailsModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    profile_picture: str
    full_name: str
    username: str
    city: str
    state: str
    experience_label: ExperienceLabel
    favorite_fishing: Optional[List[str]] = Field(default_factory=list)
    phone_number: Optional[str] = Field(default=None, description="Contact Phone / WhatsApp number")
    timezone: Optional[str] = Field(default="UTC", description="User local timezone")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith("@"):
            raise ValueError("Username must start with '@'. Example: @johndoe")
        if len(v) < 2:
            raise ValueError("Username must contain characters after '@'.")
        return v
