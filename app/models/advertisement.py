from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class AdvertisementModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    title: Optional[str] = Field(default=None, description="Campaign title or description")
    banner_url: str = Field(..., description="AWS S3 banner image URL")
    redirect_url: str = Field(..., description="Target destination / landing page URL")
    start_date: datetime = Field(..., description="Campaign start date and time")
    end_date: datetime = Field(..., description="Campaign end date and time")
    is_active: bool = Field(default=True, description="Whether the campaign is enabled by admin")
    is_deleted: bool = Field(default=False, description="Soft-deletion flag")
    impressions_count: int = Field(default=0, description="Total number of times the banner was displayed")
    clicks_count: int = Field(default=0, description="Total number of times users clicked the banner")
    created_by_admin_id: Optional[str] = Field(default=None, description="Admin user ID who published this ad")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AdvertisementClickModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    advertisement_id: str = Field(..., description="Target advertisement ID")
    user_id: Optional[str] = Field(default=None, description="User ID if user was authenticated")
    ip_address: Optional[str] = Field(default=None, description="User IP address")
    user_agent: Optional[str] = Field(default=None, description="User browser / client user agent")
    clicked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
