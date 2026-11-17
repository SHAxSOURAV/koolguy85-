import enum
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PinCategory(str, enum.Enum):
    HAZARD = "hazard"
    DEBRIS = "debris"
    SHALLOW_WATER = "shallow_water"
    DISABLED_BOAT = "disabled_boat"
    ACCIDENT = "accident"
    DIVER_DOWN = "diver_down"
    DRINKING_WATER = "drinking_water"
    PARKING_FULL = "parking_full"
    BAIT_FISHING = "bait_fishing"
    WILDLIFE_OFFICER = "wildlife_officer"
    POLICE = "police"
    COAST_GUARD = "coast_guard"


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
    correct_votes: List[str] = Field(default_factory=list, description="List of user IDs who verified pin as correct")
    incorrect_votes: List[str] = Field(default_factory=list, description="List of user IDs who verified pin as incorrect/false")
    comments_count: int = Field(default=0, ge=0, description="Total comments count")
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(hours=1),
        description="Automatic expiration timestamp (default 1 hour)",
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MapPinCommentModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    pin_id: str = Field(..., description="Target map pin ID")
    user_id: str = Field(..., description="User ID who left comment/verification")
    username: str = Field(..., description="Username of the commenter")
    profile_picture: Optional[str] = Field(default=None, description="User profile picture URL")
    is_correct: bool = Field(..., description="Whether the user verified the pin as correct (true) or incorrect/false (false)")
    comment: Optional[str] = Field(default=None, description="Optional user comment or reason")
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


class UserLocationModel(BaseModel):
    """
    Active user GPS location document stored in 'user_locations' collection with 2dsphere index.
    """
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="User ID")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="GPS Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="GPS Longitude coordinate")
    location: GeoJsonPoint = Field(..., description="GeoJSON Point [longitude, latitude] for 2dsphere queries")
    speed_mph: Optional[float] = Field(default=None, ge=0.0, description="Current speed in mph")
    heading_degrees: Optional[float] = Field(default=None, ge=0.0, le=360.0, description="Direction heading in degrees")
    accuracy_meters: Optional[float] = Field(default=None, ge=0.0, description="GPS accuracy radius in meters")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

