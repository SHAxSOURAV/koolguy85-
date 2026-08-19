from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.map import PinCategory, TravelMode


class MapPinCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, description="Pin title or report label (e.g. Police Ahead, Hazard Spot)")
    category: PinCategory = Field(..., description="Report category")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude coordinate")
    description: Optional[str] = Field(None, description="Optional detail note for map report")
    address: Optional[str] = Field(None, description="Optional street address or location name")
    expires_in_hours: int = Field(1, ge=1, le=72, description="Expiration time in hours (default 1 hour)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Police Speed Check Ahead",
                "category": "police",
                "latitude": 25.7617,
                "longitude": -80.1918,
                "description": "Police vehicle monitoring speed near boat ramp",
                "address": "100 Ocean Drive, Miami, FL",
                "expires_in_hours": 1
            }
        }
    )


class MapPinResponse(BaseModel):
    id: str = Field(..., description="Unique pin ID")
    user_id: str = Field(..., description="User ID of creator")
    title: str = Field(..., description="Pin title")
    category: PinCategory = Field(..., description="Pin category")
    description: Optional[str] = Field(None, description="Optional details")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    address: Optional[str] = Field(None, description="Optional address")
    expires_at: datetime = Field(..., description="Expiration timestamp")
    is_my_pin: bool = Field(False, description="Whether current user dropped this pin")
    created_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f99",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "title": "Police Speed Check Ahead",
                "category": "police",
                "description": "Police vehicle near boat ramp",
                "latitude": 25.7617,
                "longitude": -80.1918,
                "address": "100 Ocean Drive, Miami, FL",
                "expires_at": "2026-08-05T15:33:00Z",
                "is_my_pin": True,
                "created_at": "2026-08-05T14:33:00Z"
            }
        }
    )


class MapPinListResponse(BaseModel):
    items: List[MapPinResponse] = Field(default_factory=list, description="Paginated list of active map pins")
    total: int = Field(0, description="Total active pin count")
    page: int = Field(1, description="Current page number")
    size: int = Field(20, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more pins exist")


class SavedLocationCreateRequest(BaseModel):
    location_name: str = Field(..., min_length=2, description="Custom location name (e.g. Hidden Gem)")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude coordinate")
    category: Optional[str] = Field("favorite_spot", description="Category tag (favorite_spot, scenic_viewpoint, prime_location)")
    address: Optional[str] = Field(None, description="Optional address")
    notes: Optional[str] = Field(None, description="Personal quick notes")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location_name": "Hidden Gem Bass Hole",
                "latitude": 25.7620,
                "longitude": -80.1925,
                "category": "favorite_spot",
                "address": "Biscayne Bay South Marina",
                "notes": "Best catches during early morning high tide"
            }
        }
    )


class SavedLocationUpdateRequest(BaseModel):
    location_name: Optional[str] = Field(None, description="Updated location name")
    category: Optional[str] = Field(None, description="Updated category tag")
    notes: Optional[str] = Field(None, description="Updated personal notes")
    address: Optional[str] = Field(None, description="Updated address")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location_name": "Updated Hidden Gem Spot",
                "notes": "Updated notes for evening fishing"
            }
        }
    )


class SavedLocationResponse(BaseModel):
    id: str = Field(..., description="Unique saved location ID")
    user_id: str = Field(..., description="Owner user ID")
    location_name: str = Field(..., description="Saved location title")
    category: Optional[str] = Field(None, description="Category tag")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    address: Optional[str] = Field(None, description="Optional address")
    notes: Optional[str] = Field(None, description="Personal notes")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f88",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "location_name": "Hidden Gem Bass Hole",
                "category": "favorite_spot",
                "latitude": 25.7620,
                "longitude": -80.1925,
                "address": "Biscayne Bay South Marina",
                "notes": "Best catches during early morning high tide",
                "created_at": "2026-08-05T14:33:00Z",
                "updated_at": "2026-08-05T14:33:00Z"
            }
        }
    )


class SavedLocationListResponse(BaseModel):
    items: List[SavedLocationResponse] = Field(default_factory=list, description="Paginated list of saved locations")
    total: int = Field(0, description="Total saved locations count")
    page: int = Field(1, description="Current page number")
    size: int = Field(10, description="Page size")
    offset: int = Field(0, description="Pagination offset")
    has_more: bool = Field(False, description="Whether more saved locations exist")


class RouteCalculationResponse(BaseModel):
    origin_latitude: float = Field(..., description="Origin latitude")
    origin_longitude: float = Field(..., description="Origin longitude")
    dest_latitude: float = Field(..., description="Destination latitude")
    dest_longitude: float = Field(..., description="Destination longitude")
    travel_mode: TravelMode = Field(..., description="Travel mode: boat, drive, walk")
    distance_miles: float = Field(..., description="Distance in miles")
    distance_km: float = Field(..., description="Distance in kilometers")
    estimated_duration_seconds: int = Field(..., description="Estimated travel duration in seconds")
    formatted_eta: str = Field(..., description="Human readable ETA string (e.g. 15 Min Away)")
    waypoints: List[List[float]] = Field(default_factory=list, description="List of [lat, lng] coordinates forming route polyline")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "dest_latitude": 25.7743,
                "dest_longitude": -80.1850,
                "travel_mode": "boat",
                "distance_miles": 1.2,
                "distance_km": 1.93,
                "estimated_duration_seconds": 900,
                "formatted_eta": "15 Min Away",
                "waypoints": [
                    [25.7617, -80.1918],
                    [25.7680, -80.1880],
                    [25.7743, -80.1850]
                ]
            }
        }
    )


class PinCategoryInfo(BaseModel):
    key: str = Field(..., description="Category enum key")
    label: str = Field(..., description="Human readable title label")
    icon_name: str = Field(..., description="UI Icon asset identifier")
    description: str = Field(..., description="Category description")


class PinCategoryListResponse(BaseModel):
    items: List[PinCategoryInfo] = Field(default_factory=list, description="Available pin categories list")
    total: int = Field(0, description="Total categories count")
