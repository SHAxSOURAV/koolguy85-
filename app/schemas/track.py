"""
Pydantic schemas for GPS track recording, real-time streaming, and history retrieval.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from app.models.track import ActivityType, TrackStatus


class TrackStartRequest(BaseModel):
    """Payload to initiate a new GPS tracking session."""
    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=150,
        description="Friendly title for the tracking session. Defaults to date/time string if omitted.",
        json_schema_extra={"example": "Morning Offshore Trolling Run"},
    )
    activity_type: Optional[ActivityType] = Field(
        ActivityType.BOAT,
        description="Mode of travel: boat, fishing, kayak, sailing, drive, walk.",
        json_schema_extra={"example": "boat"},
    )
    vessel_profile_id: Optional[str] = Field(
        None,
        description="Optional ID of saved vessel profile used for this trip.",
        json_schema_extra={"example": "64d1f2a4e9b1a2c3d4e5f6a7"},
    )
    notes: Optional[str] = Field(
        None,
        max_length=2000,
        description="Optional skipper / angler notes for this recording.",
        json_schema_extra={"example": "Wind NE 10 knots, targeting kingfish and mahi."},
    )
    replace_active: bool = Field(
        False,
        description="If true, auto-completes any currently recording track for this user instead of raising a 409 Conflict.",
        json_schema_extra={"example": True},
    )


class TrackStopRequest(BaseModel):
    """Payload to conclude or discard an active tracking session."""
    title: Optional[str] = Field(
        None,
        max_length=150,
        description="Optional updated title upon saving the finished track.",
        json_schema_extra={"example": "Key Biscayne Reef Run - Finished"},
    )
    notes: Optional[str] = Field(
        None,
        max_length=2000,
        description="Optional updated or additional notes.",
        json_schema_extra={"example": "Caught 2 mahi near Fowey Rocks."},
    )
    discard: bool = Field(
        False,
        description="If true, marks the track as 'discarded' rather than 'completed'.",
        json_schema_extra={"example": False},
    )


class TrackPointCreateRequest(BaseModel):
    """Payload to add a GPS point via HTTP POST (fallback / offline sync)."""
    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="Latitude in decimal degrees (-90.0 to 90.0).",
        json_schema_extra={"example": 26.252633},
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="Longitude in decimal degrees (-180.0 to 180.0).",
        json_schema_extra={"example": -80.070660},
    )
    speed_mph: Optional[float] = Field(
        None,
        ge=0.0,
        description="Speed in miles per hour (optional).",
        json_schema_extra={"example": 18.5},
    )
    heading_degrees: Optional[float] = Field(
        None,
        ge=0.0,
        le=360.0,
        description="Compass course over ground in degrees 0-360 (optional).",
        json_schema_extra={"example": 45.0},
    )
    accuracy_meters: Optional[float] = Field(
        None,
        ge=0.0,
        description="GPS horizontal accuracy estimate in meters (optional).",
        json_schema_extra={"example": 3.2},
    )
    altitude_meters: Optional[float] = Field(
        None,
        description="Altitude / elevation in meters (optional).",
        json_schema_extra={"example": 1.5},
    )
    recorded_at: Optional[datetime] = Field(
        None,
        description="UTC timestamp from device GPS. Defaults to server UTC now if omitted.",
        json_schema_extra={"example": "2026-09-27T14:30:00Z"},
    )


class TrackPointResponse(BaseModel):
    """A recorded GPS fix item."""
    id: str = Field(..., description="Unique point record ID")
    track_id: str = Field(..., description="Parent track session ID")
    sequence: int = Field(..., description="1-indexed sequence order along the path")
    latitude: float = Field(..., description="Latitude")
    longitude: float = Field(..., description="Longitude")
    speed_mph: Optional[float] = Field(None, description="Speed in mph")
    heading_degrees: Optional[float] = Field(None, description="Compass bearing (0-360 deg)")
    accuracy_meters: Optional[float] = Field(None, description="GPS accuracy in meters")
    altitude_meters: Optional[float] = Field(None, description="Altitude in meters")
    recorded_at: datetime = Field(..., description="UTC timestamp of the fix")


class TrackSummaryResponse(BaseModel):
    """Summary overview of a recorded track."""
    id: str = Field(..., description="Unique track ID")
    user_id: str = Field(..., description="User ID of track owner")
    title: str = Field(..., description="Title of the track")
    activity_type: ActivityType = Field(..., description="Activity mode (boat, fishing, etc.)")
    status: TrackStatus = Field(..., description="Status (recording, paused, completed, discarded)")
    vessel_profile_id: Optional[str] = Field(None, description="Vessel profile ID if linked")
    notes: Optional[str] = Field(None, description="Skipper notes")

    started_at: datetime = Field(..., description="Start timestamp (UTC)")
    ended_at: Optional[datetime] = Field(None, description="Stop timestamp (UTC)")
    duration_seconds: int = Field(..., description="Total duration in seconds")
    formatted_duration: str = Field(..., description="Human-friendly duration string (e.g. '1 hr 25 min')")

    distance_miles: float = Field(..., description="Total distance in statute miles")
    distance_nautical_miles: float = Field(..., description="Total distance in nautical miles")
    distance_km: float = Field(..., description="Total distance in kilometers")

    point_count: int = Field(..., description="Total number of points recorded")
    max_speed_mph: float = Field(..., description="Peak speed recorded in mph")
    avg_speed_mph: float = Field(..., description="Average speed across track in mph")

    start_location: Optional[Dict[str, float]] = Field(None, description="First recorded position")
    end_location: Optional[Dict[str, float]] = Field(None, description="Last recorded position")
    preview_polyline: List[List[float]] = Field(default_factory=list, description="Downsampled [[lat, lng]] overview polyline")

    created_at: datetime = Field(...)
    updated_at: datetime = Field(...)


class TrackDetailResponse(TrackSummaryResponse):
    """Full detail of a recorded track including all high-resolution points."""
    points: List[TrackPointResponse] = Field(
        default_factory=list,
        description="Sequential list of all GPS points recorded during this track.",
    )
    websocket_url: str = Field(
        ...,
        description="Live WebSocket streaming URL for this track session: ws://<host>/api/v1/ws/tracks/{track_id}?token=...",
    )


class TrackListResponse(BaseModel):
    """Paginated list of recorded tracks."""
    tracks: List[TrackSummaryResponse] = Field(default_factory=list)
    total_count: int = Field(..., description="Total count matching filter")


class TrackPointsChunkResponse(BaseModel):
    """Chunk of sequential GPS points for a track session."""
    track_id: str = Field(..., description="Unique track session ID")
    points: List[TrackPointResponse] = Field(default_factory=list, description="Chunk of GPS breadcrumb points")
    total_points: int = Field(..., description="Total points recorded for this track")
    skip: int = Field(0, description="Offset for pagination")
    limit: int = Field(500, description="Chunk size limit")
    has_more: bool = Field(False, description="Whether more points exist after this chunk")

