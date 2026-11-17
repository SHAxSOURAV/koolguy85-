"""
Request and response schemas for saved routes and live navigation sessions.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field

from app.models.marine import NavigationSessionStatus, RoutingStrategy
from app.schemas.marine import (
    LandAvoidanceReport,
    RouteHazard,
    RouteWaypointDetail,
    ROUTING_STRATEGY_VALUES,
    LAND_AVOIDANCE_STATUS_VALUES,
)

SESSION_STATUS_VALUES = (
    "Supported values: `active` (under way), `arrived` (reached the destination "
    "automatically), `completed` (ended by the user), `cancelled` (abandoned)."
)


# =======================================================================
# 1. Saved routes
# =======================================================================

class SavedRouteCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120, description="Route name, e.g. `Marina to Sandbar`.")

    origin_latitude: float = Field(..., ge=-90.0, le=90.0, description="Start latitude.")
    origin_longitude: float = Field(..., ge=-180.0, le=180.0, description="Start longitude.")
    dest_latitude: float = Field(..., ge=-90.0, le=90.0, description="Destination latitude.")
    dest_longitude: float = Field(..., ge=-180.0, le=180.0, description="Destination longitude.")

    origin_label: Optional[str] = Field(None, max_length=120, description="Name for the start, e.g. `Home Marina`.")
    dest_label: Optional[str] = Field(None, max_length=120, description="Name for the destination, e.g. `Sandbar Reef`.")
    notes: Optional[str] = Field(None, max_length=2000, description="Free-form skipper notes.")

    vessel_profile_id: Optional[str] = Field(None, description="Vessel to plan for. Omit to use your default vessel.")
    routing_strategy: RoutingStrategy = Field(default=RoutingStrategy.RHUMB_LINE, description=ROUTING_STRATEGY_VALUES)
    avoid_land: bool = Field(default=True, description="Route around land when planning. Ignored if `waypoints` is supplied.")
    safety_margin_meters: Optional[float] = Field(
        None, ge=0.0, le=20000.0, description="Shore clearance in metres. Defaults to 150 m plus 30 m per foot of draft.",
    )

    waypoints: Optional[List[Union[List[float], Dict[str, Any]]]] = Field(
        None,
        description=(
            "Optional explicit track. Accepts `[[lat, lng], ...]` or "
            "`[{\"latitude\": .., \"longitude\": ..}, ...]` - so you can post back exactly what "
            "a plan response returned. **When supplied the track is stored verbatim and is NOT "
            "checked against land**: your turns are respected as given. Minimum 2 points, "
            "maximum 100. Omit to have the route planned for you."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Marina to Sandbar",
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "dest_latitude": 25.7950,
                "dest_longitude": -80.1450,
                "origin_label": "Home Marina",
                "dest_label": "Sandbar Reef",
                "notes": "Run at first light, watch the shoal off the point.",
                "routing_strategy": "rhumb_line",
                "avoid_land": True,
            }
        }
    )


class SavedRouteUpdateRequest(BaseModel):
    """
    Renames or re-annotates a route.

    Geometry is intentionally not editable here - changing an endpoint would
    invalidate the stored waypoints and the land-avoidance verdict attached to
    them. Use `POST /navigation/routes/{route_id}/recalculate` instead.
    """

    name: Optional[str] = Field(None, min_length=2, max_length=120, description="Updated route name.")
    notes: Optional[str] = Field(None, max_length=2000, description="Updated notes. Send an empty string to clear.")
    origin_label: Optional[str] = Field(None, max_length=120, description="Updated name for the start.")
    dest_label: Optional[str] = Field(None, max_length=120, description="Updated name for the destination.")

    model_config = ConfigDict(
        json_schema_extra={"example": {"name": "Marina to Sandbar (dawn run)", "notes": "Best on an incoming tide."}}
    )


class SavedRouteRecalculateRequest(BaseModel):
    vessel_profile_id: Optional[str] = Field(
        None, description="Re-plan for a different vessel. Omit to keep the one the route was saved with.",
    )
    avoid_land: bool = Field(default=True, description="Route around land using current coastline data.")
    safety_margin_meters: Optional[float] = Field(None, ge=0.0, le=20000.0, description="Shore clearance in metres.")

    model_config = ConfigDict(json_schema_extra={"example": {"avoid_land": True}})


class SavedRouteChanges(BaseModel):
    """What a recalculation altered, so the change can be shown rather than silently applied."""

    previous_distance_nautical_miles: float = Field(..., description="Distance before recalculating.")
    new_distance_nautical_miles: float = Field(..., description="Distance after recalculating.")
    distance_delta_nautical_miles: float = Field(..., description="Change in distance. Positive means the new track is longer.")
    previous_waypoint_count: int = Field(..., description="Waypoint count before.")
    new_waypoint_count: int = Field(..., description="Waypoint count after.")


class SavedRouteResponse(BaseModel):
    id: str = Field(..., description="Saved route ID.")
    user_id: str = Field(..., description="Owner user ID.")
    name: str = Field(..., description="Route name.")
    notes: Optional[str] = Field(None, description="Skipper notes.")

    origin_latitude: float = Field(..., description="Start latitude.")
    origin_longitude: float = Field(..., description="Start longitude.")
    origin_label: Optional[str] = Field(None, description="Name of the start.")
    dest_latitude: float = Field(..., description="Destination latitude.")
    dest_longitude: float = Field(..., description="Destination longitude.")
    dest_label: Optional[str] = Field(None, description="Name of the destination.")

    waypoints: List[RouteWaypointDetail] = Field(default_factory=list, description="Stored track, origin first and destination last.")
    waypoint_count: int = Field(0, description="Number of waypoints, including both endpoints.")

    vessel_profile_id: Optional[str] = Field(None, description="Vessel the route was planned for.")
    routing_strategy: str = Field(..., description=ROUTING_STRATEGY_VALUES)
    land_avoidance_status: str = Field(..., description=f"Verdict at the time it was saved. {LAND_AVOIDANCE_STATUS_VALUES}")
    land_avoidance_verified: bool = Field(
        False, description="Whether the stored track was actually checked against coastline data.",
    )

    distance_nautical_miles: float = Field(0.0, description="Total distance in nautical miles.")
    distance_miles: float = Field(0.0, description="Total distance in statute miles.")
    estimated_duration_seconds: int = Field(0, description="Passage time at the planning speed.")
    formatted_eta: Optional[str] = Field(None, description="Human-readable duration, e.g. `11 Min Away`.")
    bearing_degrees: Optional[float] = Field(None, description="Heading for the first leg, degrees from true north.")
    bearing_cardinal: Optional[str] = Field(None, description="16-point compass label for the first leg.")
    cruise_speed_knots: Optional[float] = Field(None, description="Speed used when the route was planned, in knots.")

    land_avoidance: Optional[LandAvoidanceReport] = Field(
        None, description="Full land-avoidance report. Present on create and recalculate responses only.",
    )
    changes: Optional[SavedRouteChanges] = Field(None, description="Present on recalculate responses only.")

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_used_at: Optional[datetime] = Field(None, description="Last time a navigation session started on this route.")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f20",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "name": "Marina to Sandbar",
                "notes": "Run at first light.",
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "origin_label": "Home Marina",
                "dest_latitude": 25.7950,
                "dest_longitude": -80.1450,
                "dest_label": "Sandbar Reef",
                "waypoints": [
                    {"latitude": 25.7617, "longitude": -80.1918, "name": "Home Marina", "is_generated": False},
                    {"latitude": 25.795, "longitude": -80.145, "name": "Sandbar Reef", "is_generated": False},
                ],
                "waypoint_count": 2,
                "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
                "routing_strategy": "rhumb_line",
                "land_avoidance_status": "clear",
                "land_avoidance_verified": True,
                "distance_nautical_miles": 3.225,
                "distance_miles": 3.71,
                "estimated_duration_seconds": 528,
                "formatted_eta": "8 Min Away",
                "bearing_degrees": 51.7,
                "bearing_cardinal": "NE",
                "cruise_speed_knots": 22.0,
                "created_at": "2026-08-30T10:00:00Z",
                "updated_at": "2026-08-30T10:00:00Z",
                "last_used_at": None,
            }
        },
    )


class SavedRouteListResponse(BaseModel):
    items: List[SavedRouteResponse] = Field(default_factory=list, description="Saved routes, newest first.")
    total: int = Field(0, description="Total saved routes.")
    page: int = Field(1, description="Current page number.")
    size: int = Field(20, description="Page size.")
    offset: int = Field(0, description="Pagination offset.")
    has_more: bool = Field(False, description="Whether more routes exist beyond this page.")


# =======================================================================
# 2. Navigation sessions
# =======================================================================

class NavigationStartRequest(BaseModel):
    """
    Start a passage from **either** a saved route **or** an explicit
    origin/destination pair. Supply `saved_route_id`, or all four coordinates.
    """

    saved_route_id: Optional[str] = Field(
        None, description="Saved route to follow. When set, the coordinate fields are ignored.",
    )
    origin_latitude: Optional[float] = Field(None, ge=-90.0, le=90.0, description="Start latitude. Required if no `saved_route_id`.")
    origin_longitude: Optional[float] = Field(None, ge=-180.0, le=180.0, description="Start longitude. Required if no `saved_route_id`.")
    dest_latitude: Optional[float] = Field(None, ge=-90.0, le=90.0, description="Destination latitude. Required if no `saved_route_id`.")
    dest_longitude: Optional[float] = Field(None, ge=-180.0, le=180.0, description="Destination longitude. Required if no `saved_route_id`.")

    vessel_profile_id: Optional[str] = Field(None, description="Vessel being used. Omit to use your default vessel.")
    avoid_land: bool = Field(default=True, description="Route around land when planning an ad-hoc passage. Ignored with `saved_route_id`.")

    arrival_radius_meters: Optional[float] = Field(
        None, ge=5.0, le=5000.0,
        description=(
            "How close counts as reaching a waypoint or the destination, in metres. "
            "Default 100 m. Raise it for a fast boat that cuts corners."
        ),
    )
    off_route_threshold_meters: Optional[float] = Field(
        None, ge=10.0, le=20000.0,
        description=(
            "Cross-track error beyond which you are warned you are off track, in metres. "
            "Default 250 m."
        ),
    )
    replace_active: bool = Field(
        default=False,
        description=(
            "You may run only one session at a time. Starting a second returns **409** with the "
            "existing session ID. Set `true` to abandon that one and start this instead."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
                "arrival_radius_meters": 100.0,
                "off_route_threshold_meters": 250.0,
                "replace_active": False,
            }
        }
    )


class NavigationPositionRequest(BaseModel):
    """One GPS fix from the boat. Post one every few seconds while under way."""

    latitude: float = Field(..., ge=-90.0, le=90.0, description="Current latitude, e.g. `25.7700`.")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Current longitude, e.g. `-80.1800`.")
    speed_knots: Optional[float] = Field(
        None, ge=0.0, le=200.0,
        description=(
            "Speed over ground in **knots**. When above 0.5 it is used for the live ETA in "
            "place of the planned cruise speed, which makes the ETA reflect what the boat is "
            "really doing. Convert from mph by dividing by 1.15078."
        ),
    )
    heading_degrees: Optional[float] = Field(None, ge=0.0, le=360.0, description="Course over ground, 0-360 degrees from true north.")
    accuracy_meters: Optional[float] = Field(None, ge=0.0, description="GPS accuracy radius in metres, as reported by the device.")
    recorded_at: Optional[datetime] = Field(
        None,
        description=(
            "When the fix was taken, ISO-8601 UTC. Defaults to now. A fix older than the last "
            "one recorded is ignored (the response says so) so a delayed packet cannot rewind "
            "your progress."
        ),
    )
    include_hazards: bool = Field(default=True, description="Include hazard pins lying ahead on the remaining track.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "latitude": 25.7700,
                "longitude": -80.1800,
                "speed_knots": 18.5,
                "heading_degrees": 52.0,
                "accuracy_meters": 4.5,
                "recorded_at": "2026-08-30T10:05:00Z",
                "include_hazards": True,
            }
        }
    )


class NavigationWaypointReached(BaseModel):
    waypoint_index: int = Field(..., description="Index of the waypoint reached, within the session's waypoint list.")
    name: Optional[str] = Field(None, description="Waypoint label.")
    latitude: float = Field(..., description="Waypoint latitude.")
    longitude: float = Field(..., description="Waypoint longitude.")


class NavigationProgressResponse(BaseModel):
    """Live progress returned for every GPS fix."""

    session_id: str = Field(..., description="Session ID.")
    status: str = Field(..., description=f"Session status after this fix. {SESSION_STATUS_VALUES}")

    position_accepted: bool = Field(
        ..., description="`false` when the fix was ignored as out of order. Progress fields then reflect the last good fix.",
    )
    position_rejected_reason: Optional[str] = Field(None, description="Why a fix was ignored or discounted.")
    gps_anomaly: bool = Field(
        False,
        description=(
            "`true` when the implied speed since the previous fix was impossibly high. The fix "
            "is still used for display but excluded from the distance-travelled total."
        ),
    )

    latitude: float = Field(..., description="Latitude used for this calculation.")
    longitude: float = Field(..., description="Longitude used for this calculation.")

    current_leg_index: int = Field(..., description="Leg being run. Leg `i` runs from waypoint `i` to waypoint `i+1`.")
    total_legs: int = Field(..., description="Total legs in the route.")
    next_waypoint_index: int = Field(..., description="Index of the waypoint being steered to.")
    next_waypoint_name: Optional[str] = Field(None, description="Label of the next waypoint.")
    next_waypoint_latitude: float = Field(..., description="Next waypoint latitude.")
    next_waypoint_longitude: float = Field(..., description="Next waypoint longitude.")

    distance_to_next_waypoint_meters: float = Field(..., description="Distance to the next waypoint in metres.")
    distance_to_next_waypoint_nautical_miles: float = Field(..., description="Distance to the next waypoint in nautical miles.")
    bearing_to_next_waypoint_degrees: float = Field(..., description="Heading to steer now, 0-360 degrees from true north.")
    bearing_to_next_waypoint_cardinal: str = Field(..., description="16-point compass label, e.g. `NE`.")
    bearing_to_next_waypoint_formatted: str = Field(..., description="Helm-readable heading, e.g. `052 deg NE`.")

    cross_track_error_meters: float = Field(
        ...,
        description=(
            "**XTE** - perpendicular distance off the drawn track, in metres. "
            "Negative means the boat is left of track, positive means right of track, "
            "looking along the direction of travel. Matches chartplotter convention."
        ),
    )
    cross_track_error_side: str = Field(..., description="Which side of the track the boat is on: `left` or `right`.")
    is_off_route: bool = Field(..., description="`true` when the cross-track error exceeds this session's threshold.")

    distance_remaining_meters: float = Field(..., description="Distance still to run, in metres.")
    distance_remaining_nautical_miles: float = Field(..., description="Distance still to run, in nautical miles.")
    distance_travelled_nautical_miles: float = Field(..., description="Distance covered so far, excluding rejected GPS glitches.")
    progress_percent: float = Field(..., description="Percentage of the route completed, `0.0` to `100.0`.")

    eta_seconds: int = Field(..., description="Seconds to the destination at the current effective speed.")
    formatted_eta: str = Field(..., description="Human-readable time remaining, e.g. `24 Min Away`.")
    eta_utc: datetime = Field(..., description="Projected arrival timestamp in UTC.")
    speed_knots: Optional[float] = Field(None, description="Speed over ground reported with this fix.")
    eta_speed_knots: float = Field(..., description="Speed actually used for the ETA, in knots.")
    eta_speed_source: str = Field(
        ...,
        description=(
            "Where the ETA speed came from. Supported values: "
            "`observed_speed_over_ground` (the boat's reported speed, used when above 0.5 knots), "
            "`vessel_cruise_speed` (the planned cruise speed, used when stopped or no speed sent)."
        ),
    )

    position_count: int = Field(..., description="Total fixes recorded in this session.")
    waypoints_reached: List[NavigationWaypointReached] = Field(
        default_factory=list, description="Waypoints passed on this fix. Usually empty; may hold several if a corner was cut.",
    )
    hazards_ahead: List[RouteHazard] = Field(
        default_factory=list, description="Hazard pins within 5 NM ahead on the remaining track.",
    )
    recorded_at: datetime = Field(..., description="Timestamp the fix was recorded under.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "session_id": "64f8a9e102f4a56c7d8e9f30",
                "status": "active",
                "position_accepted": True,
                "position_rejected_reason": None,
                "gps_anomaly": False,
                "latitude": 25.77,
                "longitude": -80.18,
                "current_leg_index": 0,
                "total_legs": 1,
                "next_waypoint_index": 1,
                "next_waypoint_name": "Sandbar Reef",
                "next_waypoint_latitude": 25.795,
                "next_waypoint_longitude": -80.145,
                "distance_to_next_waypoint_meters": 4113.2,
                "distance_to_next_waypoint_nautical_miles": 2.221,
                "bearing_to_next_waypoint_degrees": 51.9,
                "bearing_to_next_waypoint_cardinal": "NE",
                "bearing_to_next_waypoint_formatted": "052 deg NE",
                "cross_track_error_meters": -38.4,
                "cross_track_error_side": "left",
                "is_off_route": False,
                "distance_remaining_meters": 4113.2,
                "distance_remaining_nautical_miles": 2.221,
                "distance_travelled_nautical_miles": 1.004,
                "progress_percent": 31.1,
                "eta_seconds": 432,
                "formatted_eta": "7 Min Away",
                "eta_utc": "2026-08-30T10:12:12Z",
                "speed_knots": 18.5,
                "eta_speed_knots": 18.5,
                "eta_speed_source": "observed_speed_over_ground",
                "position_count": 42,
                "waypoints_reached": [],
                "hazards_ahead": [],
                "recorded_at": "2026-08-30T10:05:00Z",
            }
        }
    )


class NavigationLastPosition(BaseModel):
    latitude: float = Field(..., description="Latitude of the last recorded fix.")
    longitude: float = Field(..., description="Longitude of the last recorded fix.")
    speed_knots: Optional[float] = Field(None, description="Speed over ground at that fix, in knots.")
    heading_degrees: Optional[float] = Field(None, description="Course over ground at that fix.")
    accuracy_meters: Optional[float] = Field(None, description="GPS accuracy at that fix.")
    recorded_at: Optional[datetime] = Field(None, description="When that fix was taken.")


class NavigationSessionResponse(BaseModel):
    id: str = Field(..., description="Session ID.")
    user_id: str = Field(..., description="Skipper user ID.")
    saved_route_id: Optional[str] = Field(None, description="Saved route this session follows, if any.")
    vessel_profile_id: Optional[str] = Field(None, description="Vessel in use.")
    status: str = Field(..., description=f"Session status. {SESSION_STATUS_VALUES}")

    waypoints: List[RouteWaypointDetail] = Field(
        default_factory=list,
        description=(
            "Frozen copy of the track being followed. Deleting or recalculating the saved route "
            "cannot change this mid-passage."
        ),
    )
    cruise_speed_knots: Optional[float] = Field(None, description="Planned cruise speed for ETA maths, in knots.")
    arrival_radius_meters: Optional[float] = Field(None, description="Waypoint / destination arrival radius in metres.")
    off_route_threshold_meters: Optional[float] = Field(None, description="Cross-track error that triggers the off-track warning.")

    current_leg_index: int = Field(0, description="Leg currently being run.")
    total_distance_nautical_miles: float = Field(0.0, description="Full route length in nautical miles.")
    distance_remaining_nautical_miles: float = Field(0.0, description="Distance still to run.")
    distance_travelled_nautical_miles: float = Field(0.0, description="Distance covered so far.")
    max_speed_knots_observed: Optional[float] = Field(None, description="Fastest speed reported during this session.")
    position_count: int = Field(0, description="GPS fixes recorded.")
    is_off_route: bool = Field(False, description="Whether the boat was off track at the last fix.")
    last_position: Optional[NavigationLastPosition] = Field(None, description="Most recent GPS fix.")

    land_avoidance: Optional[Dict[str, Any]] = Field(
        None, description="Land-avoidance verdict for the track being followed. Check its `verified` field.",
    )

    started_at: Optional[datetime] = Field(None, description="When the passage began.")
    ended_at: Optional[datetime] = Field(None, description="When it finished. `null` while active.")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp.")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f30",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
                "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
                "status": "active",
                "waypoints": [
                    {"latitude": 25.7617, "longitude": -80.1918, "name": "Home Marina", "is_generated": False},
                    {"latitude": 25.795, "longitude": -80.145, "name": "Sandbar Reef", "is_generated": False},
                ],
                "cruise_speed_knots": 22.0,
                "arrival_radius_meters": 100.0,
                "off_route_threshold_meters": 250.0,
                "current_leg_index": 0,
                "total_distance_nautical_miles": 3.225,
                "distance_remaining_nautical_miles": 2.221,
                "distance_travelled_nautical_miles": 1.004,
                "max_speed_knots_observed": 21.3,
                "position_count": 42,
                "is_off_route": False,
                "last_position": {
                    "latitude": 25.77,
                    "longitude": -80.18,
                    "speed_knots": 18.5,
                    "heading_degrees": 52.0,
                    "accuracy_meters": 4.5,
                    "recorded_at": "2026-08-30T10:05:00Z",
                },
                "land_avoidance": {
                    "status": "clear",
                    "verified": True,
                    "status_message": "Coastline checked - the direct track is clear of land.",
                },
                "started_at": "2026-08-30T10:00:00Z",
                "ended_at": None,
                "updated_at": "2026-08-30T10:05:00Z",
            }
        },
    )


class NavigationSessionListResponse(BaseModel):
    items: List[NavigationSessionResponse] = Field(default_factory=list, description="Sessions, newest first.")
    total: int = Field(0, description="Total sessions matching the filter.")
    page: int = Field(1, description="Current page number.")
    size: int = Field(20, description="Page size.")
    offset: int = Field(0, description="Pagination offset.")
    has_more: bool = Field(False, description="Whether more sessions exist beyond this page.")


class NavigationEndRequest(BaseModel):
    cancelled: bool = Field(
        default=False,
        description=(
            "`false` marks the passage `completed` (finished normally). `true` marks it "
            "`cancelled` (abandoned), which keeps the trip history honest."
        ),
    )

    model_config = ConfigDict(json_schema_extra={"example": {"cancelled": False}})
