import enum
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PinCategory(str, enum.Enum):
    HAZARD = "hazard"
    CAMPING = "camping"
    DRINKING_WATER = "drinking_water"
    PARKING_SPOT = "parking_spot"
    NO_FISHING = "no_fishing"
    RESTROOM = "restroom"
    BAIT_SHOP = "bait_shop"
    WILDLIFE_HOTSPOT = "wildlife_hotspot"
    POLICE = "police"
    DANGER_ZONE = "danger_zone"
    PRIVATE_PROPERTY = "private_property"
    CUSTOM = "custom"


class TravelMode(str, enum.Enum):
    BOAT = "boat"
    DRIVE = "drive"
    WALK = "walk"


class GeoJsonPoint(BaseModel):
    type: str = "Point"
    coordinates: List[float] = Field(..., description="[longitude, latitude]")


class CommunityMapPinModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID of the pin creator")
    title: str = Field(..., description="Pin title or report label")
    category: PinCategory = Field(..., description="Report category")
    description: Optional[str] = Field(default=None, description="Optional report details")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    address: Optional[str] = Field(default=None, description="Optional street address or location name")
    location: GeoJsonPoint = Field(..., description="GeoJSON Point for 2DSphere indexing")
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(hours=1),
        description="Automatic expiration timestamp (default 1 hour)",
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SavedLocationModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID of the owner")
    location_name: str = Field(..., description="Name of the saved location (e.g. Hidden Gem)")
    category: Optional[str] = Field(default="favorite_spot", description="Category or tag (e.g. scenic_viewpoint, prime_location)")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    address: Optional[str] = Field(default=None, description="Optional address")
    notes: Optional[str] = Field(default=None, description="User personal notes")
    location: GeoJsonPoint = Field(..., description="GeoJSON Point")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
