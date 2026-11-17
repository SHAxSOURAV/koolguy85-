from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AdvertisementSettingResponse(BaseModel):
    ad_feed_interval: int = Field(
        12,
        description="Number of regular user posts between each sponsored advertisement card (e.g. 12 means an ad appears after every 12 posts)",
        ge=2,
        le=50,
    )
    is_ad_enabled: bool = Field(
        True,
        description="Whether sponsored advertisements are enabled in community feeds",
    )
    max_ads_per_page: Optional[int] = Field(
        None,
        description="Maximum number of advertisement cards injected in a single feed page (None for unlimited continuous delivery)",
        ge=1,
        le=100,
    )
    updated_at: Optional[datetime] = Field(
        None,
        description="Timestamp when advertisement settings were last updated",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "ad_feed_interval": 12,
                "is_ad_enabled": True,
                "max_ads_per_page": None,
                "updated_at": "2026-08-29T12:00:00Z"
            }
        }
    )


class UpdateAdvertisementSettingRequest(BaseModel):
    ad_feed_interval: Optional[int] = Field(
        None,
        ge=2,
        le=50,
        description="Frequency interval: regular posts between each sponsored ad card (min: 2, max: 50)",
        examples=[12],
    )
    is_ad_enabled: Optional[bool] = Field(
        None,
        description="Enable or disable sponsored ads throughout community feeds",
        examples=[True],
    )
    max_ads_per_page: Optional[int] = Field(
        None,
        ge=1,
        le=100,
        description="Maximum number of ads per page (None for unlimited continuous delivery)",
        examples=[None],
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
