from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class AdvertisementSettingModel(BaseModel):
    """
    Global platform configuration for advertisement placement and feed injection.
    Stored in 'advertisement_settings' collection.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    ad_feed_interval: int = Field(
        default=5,
        ge=2,
        le=20,
        description="Number of regular user posts between each sponsored advertisement card (e.g. 5 means an ad appears after every 5 posts).",
    )
    is_ad_enabled: bool = Field(
        default=True,
        description="Global master toggle to enable or disable sponsored ads throughout community feeds.",
    )
    max_ads_per_page: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of advertisement cards allowed to be injected within a single feed response page.",
    )
    updated_by_admin_id: Optional[str] = Field(
        default=None,
        description="Admin User ID who last updated the advertisement settings.",
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
