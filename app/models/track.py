"""
Data models for GPS track recording and live breadcrumb history.

Collections:
- ``user_tracks``: Session metadata, totals, and summary polyline.
- ``track_points``: Sequential stream of high-resolution GPS coordinates.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TrackStatus(str, Enum):
    """Lifecycle states for a GPS tracking session."""
    RECORDING = "recording"
    PAUSED = "paused"
    COMPLETED = "completed"
    DISCARDED = "discarded"


class ActivityType(str, Enum):
    """Supported activity / travel modes for GPS tracking."""
    BOAT = "boat"
    FISHING = "fishing"
    KAYAK = "kayak"
    SAILING = "sailing"
    DRIVE = "drive"
    WALK = "walk"


class TrackPointModel(BaseModel):
    """A single recorded GPS fix in a tracking session."""
    id: Optional[str] = Field(default=None, alias="_id")
    track_id: str = Field(..., description="ID of the parent track session")
    user_id: str = Field(..., description="ID of the user who recorded this point")
    sequence: int = Field(..., ge=1, description="1-indexed sequence order along the path")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="GPS latitude in decimal degrees")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="GPS longitude in decimal degrees")
    speed_mph: Optional[float] = Field(default=None, ge=0.0, description="Ground speed in miles per hour")
    heading_degrees: Optional[float] = Field(default=None, ge=0.0, le=360.0, description="Compass bearing (0-360 deg)")
    accuracy_meters: Optional[float] = Field(default=None, ge=0.0, description="GPS estimated accuracy in meters")
    altitude_meters: Optional[float] = Field(default=None, description="Altitude / elevation in meters")
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Fix timestamp")


class TrackModel(BaseModel):
    """A complete GPS tracking session."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="Angler / Skipper user ID")
    title: str = Field(default="My Track", description="User-friendly name of the track")
    activity_type: ActivityType = Field(default=ActivityType.BOAT, description="Activity mode: boat, fishing, kayak, sailing, drive, walk")
    status: TrackStatus = Field(default=TrackStatus.RECORDING, description="Track state: recording, paused, completed, discarded")
    vessel_profile_id: Optional[str] = Field(default=None, description="Optional vessel profile associated with this track")
    notes: Optional[str] = Field(default=None, description="User notes or comments about the track")

    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="UTC timestamp when recording began")
    ended_at: Optional[datetime] = Field(default=None, description="UTC timestamp when recording stopped")
    duration_seconds: int = Field(default=0, ge=0, description="Total active duration in seconds")

    distance_meters: float = Field(default=0.0, ge=0.0, description="Total distance in meters")
    distance_miles: float = Field(default=0.0, ge=0.0, description="Total distance in statute miles")
    distance_nautical_miles: float = Field(default=0.0, ge=0.0, description="Total distance in nautical miles")
    distance_km: float = Field(default=0.0, ge=0.0, description="Total distance in kilometers")

    point_count: int = Field(default=0, ge=0, description="Total number of GPS points recorded")
    max_speed_mph: float = Field(default=0.0, ge=0.0, description="Maximum observed speed in mph")
    avg_speed_mph: float = Field(default=0.0, ge=0.0, description="Average speed in mph across the track")

    start_location: Optional[Dict[str, float]] = Field(default=None, description="First recorded GPS point {'latitude', 'longitude'}")
    end_location: Optional[Dict[str, float]] = Field(default=None, description="Latest or final GPS point {'latitude', 'longitude'}")
    preview_polyline: List[List[float]] = Field(default_factory=list, description="Downsampled [[lat, lng]] polyline for overview rendering")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
