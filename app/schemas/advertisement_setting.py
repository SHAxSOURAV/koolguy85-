from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AdvertisementSettingResponse(BaseModel):
    ad_feed_interval: int = Field(
        5,
        description="Number of regular user posts between each sponsored advertisement card (e.g. 5 means an ad appears after every 5 posts)",
        ge=2,
        le=20,
    )
    is_ad_enabled: bool = Field(
        True,
        description="Whether sponsored advertisements are enabled in community feeds",
    )
    max_ads_per_page: int = Field(
        3,
        description="Maximum number of advertisement cards injected in a single feed page",
        ge=1,
        le=10,
    )
    updated_at: Optional[datetime] = Field(
        None,
        description="Timestamp when advertisement settings were last updated",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "ad_feed_interval": 5,
                "is_ad_enabled": True,
                "max_ads_per_page": 3,
                "updated_at": "2026-08-29T12:00:00Z"
            }
        }
    )


class UpdateAdvertisementSettingRequest(BaseModel):
    ad_feed_interval: Optional[int] = Field(
        None,
        ge=2,
        le=20,
        description="Frequency interval: regular posts between each sponsored ad card (min: 2, max: 20)",
        examples=[5],
    )
    is_ad_enabled: Optional[bool] = Field(
        None,
        description="Enable or disable sponsored ads throughout community feeds",
        examples=[True],
    )
    max_ads_per_page: Optional[int] = Field(
        None,
        ge=1,
        le=10,
        description="Maximum number of ads per page (min: 1, max: 10)",
        examples=[3],
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "ad_feed_interval": 5,
                "is_ad_enabled": True,
                "max_ads_per_page": 3
            }
        }
    )
