"""
MongoDB document models for the marine navigation engine.

Collections created by this module:

* ``vessel_profiles``      - a user's boats (speed, draft, fuel).
* ``saved_routes``         - named, re-openable planned routes.
* ``navigation_sessions``  - live "I am under way right now" tracking state.
* ``marine_coastline_tiles`` - cached coastline geometry, keyed by grid tile.

Coordinates are stored as ``latitude`` / ``longitude`` floats for readability,
plus a GeoJSON ``location`` point (``[lng, lat]``) wherever a 2dsphere index is
needed - the same dual representation already used by ``app/models/map.py``.
"""

import enum
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.map import GeoJsonPoint


# =======================================================================
# 1. Enumerations
# =======================================================================

class VesselType(str, enum.Enum):
    """Hull class of the user's boat. Drives nothing but display today."""
    CENTER_CONSOLE = "center_console"
    BAY_BOAT = "bay_boat"
    BASS_BOAT = "bass_boat"
    FLATS_SKIFF = "flats_skiff"
    PONTOON = "pontoon"
    CABIN_CRUISER = "cabin_cruiser"
    SPORTFISH = "sportfish"
    SAILBOAT = "sailboat"
    KAYAK = "kayak"
    CANOE = "canoe"
    JET_SKI = "jet_ski"
    INFLATABLE = "inflatable"
    YACHT = "yacht"
    OTHER = "other"


class RoutingStrategy(str, enum.Enum):
    """
    How the track between two points is drawn.

    * ``rhumb_line``    - constant compass heading. What a helm actually steers,
      and the correct default for the short inshore hops this app is built for.
    * ``great_circle``  - shortest path over the sphere. Only meaningfully
      different from a rhumb line on long, high-latitude ocean passages.
    """
    RHUMB_LINE = "rhumb_line"
    GREAT_CIRCLE = "great_circle"


class LandAvoidanceStatus(str, enum.Enum):
    """
    Outcome of the land-avoidance pass. Always present on a route response so
    the client can be honest with the skipper about what was actually checked.

    * ``clear``            - coastline data was loaded and the direct track
      crosses no land. The straight line is safe.
    * ``rerouted``         - land was in the way and a water-only path was
      found. ``waypoints`` has more than two entries.
    * ``no_data``          - no coastline geometry is available for this area
      (nothing cached and the upstream source could not be reached). The direct
      track is returned UNVERIFIED.
    * ``blocked``          - land was in the way and no water-only path could be
      found inside the search corridor. Direct track returned UNVERIFIED.
    * ``skipped_disabled`` - caller asked for ``avoid_land=false``.
    * ``skipped_too_long`` - the route is longer than the configured corridor
      limit, so land avoidance was not attempted.
    * ``skipped_polar``    - endpoint beyond +/-85 deg latitude, where the
      planar geometry used by the planner is not trustworthy.
    * ``timeout``          - the search exceeded its wall-clock budget. Direct
      track returned UNVERIFIED.
    """
    CLEAR = "clear"
    REROUTED = "rerouted"
    NO_DATA = "no_data"
    BLOCKED = "blocked"
    SKIPPED_DISABLED = "skipped_disabled"
    SKIPPED_TOO_LONG = "skipped_too_long"
    SKIPPED_POLAR = "skipped_polar"
    TIMEOUT = "timeout"


class NavigationSessionStatus(str, enum.Enum):
    """Lifecycle of a live navigation session."""
    ACTIVE = "active"
    ARRIVED = "arrived"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CoastlineSource(str, enum.Enum):
    """
    Where a cached coastline tile came from.

    ``admin`` tiles are never overwritten by a refresh - an operator import
    always wins over whatever the public API returns.
    """
    OVERPASS = "overpass"
    ADMIN = "admin"


# =======================================================================
# 2. Vessel profile
# =======================================================================

class VesselProfileModel(BaseModel):
    """A boat belonging to a user. Collection: ``vessel_profiles``."""

    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="Owner user ID")
    name: str = Field(..., description="Display name, e.g. 'Reel Deal'")
    vessel_type: VesselType = Field(default=VesselType.CENTER_CONSOLE, description="Hull class")

    cruise_speed_knots: float = Field(
        ..., gt=0.0, le=80.0,
        description="Normal cruising speed in knots. Drives every ETA the app shows.",
    )
    max_speed_knots: Optional[float] = Field(
        default=None, gt=0.0, le=120.0,
        description="Wide-open-throttle speed in knots (display / planning only).",
    )
    draft_feet: Optional[float] = Field(
        default=None, ge=0.0, le=60.0,
        description="Depth of the hull below the waterline. Widens the coastline safety margin.",
    )
    beam_feet: Optional[float] = Field(default=None, ge=0.0, le=200.0, description="Widest point of the hull")
    length_feet: Optional[float] = Field(default=None, ge=0.0, le=500.0, description="Length overall")

    fuel_capacity_gallons: Optional[float] = Field(
        default=None, ge=0.0, le=10000.0, description="Usable fuel capacity in US gallons",
    )
    fuel_burn_gph: Optional[float] = Field(
        default=None, ge=0.0, le=1000.0,
        description="Fuel burn at cruise, US gallons per hour. Enables the fuel estimate on a route.",
    )

    is_default: bool = Field(default=False, description="Used when a request names no vessel")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# =======================================================================
# 3. Saved route
# =======================================================================

class RouteWaypointModel(BaseModel):
    """One turn point on a route."""
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    name: Optional[str] = Field(default=None, description="Optional label, e.g. 'Channel Marker 4'")
    is_generated: bool = Field(
        default=False,
        description="True when the planner inserted this point to route around land, "
                    "rather than the user placing it.",
    )


class SavedRouteModel(BaseModel):
    """A named, re-openable route. Collection: ``saved_routes``."""

    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="Owner user ID")
    name: str = Field(..., description="Route name, e.g. 'Marina to Reef'")
    notes: Optional[str] = Field(default=None, description="Free-form skipper notes")

    origin_latitude: float = Field(..., ge=-90.0, le=90.0)
    origin_longitude: float = Field(..., ge=-180.0, le=180.0)
    origin_label: Optional[str] = Field(default=None, description="Human name of the start, e.g. 'Home Marina'")

    dest_latitude: float = Field(..., ge=-90.0, le=90.0)
    dest_longitude: float = Field(..., ge=-180.0, le=180.0)
    dest_label: Optional[str] = Field(default=None, description="Human name of the end, e.g. 'Sandbar Reef'")

    waypoints: List[RouteWaypointModel] = Field(
        default_factory=list,
        description="Full ordered track including origin and destination.",
    )
    location: GeoJsonPoint = Field(..., description="Origin as a GeoJSON point, for 2dsphere queries")

    vessel_profile_id: Optional[str] = Field(default=None, description="Vessel the route was planned for")
    routing_strategy: RoutingStrategy = Field(default=RoutingStrategy.RHUMB_LINE)
    land_avoidance_status: LandAvoidanceStatus = Field(default=LandAvoidanceStatus.NO_DATA)

    distance_nautical_miles: float = Field(default=0.0, ge=0.0)
    estimated_duration_seconds: int = Field(default=0, ge=0)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_used_at: Optional[datetime] = Field(default=None, description="Last time a navigation session used this route")


# =======================================================================
# 4. Live navigation session
# =======================================================================

class NavigationPositionModel(BaseModel):
    """One GPS fix recorded during a session."""
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    speed_knots: Optional[float] = Field(default=None, ge=0.0)
    heading_degrees: Optional[float] = Field(default=None, ge=0.0, le=360.0)
    accuracy_meters: Optional[float] = Field(default=None, ge=0.0)
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NavigationSessionModel(BaseModel):
    """
    An in-progress passage. Collection: ``navigation_sessions``.

    A user may hold at most one ``active`` session at a time; the service layer
    enforces that.
    """

    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str = Field(..., description="Skipper user ID")
    saved_route_id: Optional[str] = Field(default=None, description="Source saved route, when started from one")
    vessel_profile_id: Optional[str] = Field(default=None)

    status: NavigationSessionStatus = Field(default=NavigationSessionStatus.ACTIVE)
    waypoints: List[RouteWaypointModel] = Field(
        default_factory=list, description="Frozen copy of the track being followed",
    )

    cruise_speed_knots: float = Field(..., gt=0.0, description="Speed snapshot used for ETA maths")
    arrival_radius_meters: float = Field(
        default=100.0, gt=0.0,
        description="How close counts as 'reached' for a waypoint and for the destination.",
    )
    off_route_threshold_meters: float = Field(
        default=250.0, gt=0.0, description="Cross-track error beyond which the skipper is warned",
    )

    current_leg_index: int = Field(
        default=0, ge=0,
        description="Index of the leg being run: leg i goes waypoints[i] -> waypoints[i+1].",
    )
    total_distance_nautical_miles: float = Field(default=0.0, ge=0.0)
    distance_remaining_nautical_miles: float = Field(default=0.0, ge=0.0)
    distance_travelled_nautical_miles: float = Field(default=0.0, ge=0.0)

    last_position: Optional[NavigationPositionModel] = Field(default=None)
    max_speed_knots_observed: Optional[float] = Field(default=None, ge=0.0)
    position_count: int = Field(default=0, ge=0)
    is_off_route: bool = Field(default=False)

    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: Optional[datetime] = Field(default=None)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# =======================================================================
# 5. Coastline cache tile
# =======================================================================

class CoastlineTileModel(BaseModel):
    """
    One grid cell of cached coastline geometry.
    Collection: ``marine_coastline_tiles``.

    ``segments`` is a flat list of ``[lat1, lng1, lat2, lng2]`` quads rather
    than nested objects - a dense coastal tile holds thousands of them and the
    flat form keeps the BSON document small and fast to decode.

    An **empty** ``segments`` list is a meaningful, deliberately cached result:
    it records "we asked, and there is no coastline here" (open ocean, or deep
    inland), which stops the app from re-querying the upstream API forever.
    """

    id: Optional[str] = Field(default=None, alias="_id")
    tile_key: str = Field(
        ...,
        description="Grid cell identity, formatted '<tile_deg>:<lat_index>:<lon_index>', e.g. '0.5:51:-161'",
    )
    source: CoastlineSource = Field(default=CoastlineSource.OVERPASS)
    tile_degrees: float = Field(..., gt=0.0, description="Cell size in degrees this key was built with")
    min_lat: float = Field(..., ge=-90.0, le=90.0)
    min_lon: float = Field(..., ge=-180.0, le=180.0)
    max_lat: float = Field(..., ge=-90.0, le=90.0)
    max_lon: float = Field(..., ge=-180.0, le=180.0)

    segments: List[List[float]] = Field(
        default_factory=list, description="Flat [lat1, lng1, lat2, lng2] quads",
    )
    segment_count: int = Field(default=0, ge=0)
    label: Optional[str] = Field(default=None, description="Operator note, for admin-imported tiles")

    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_document(self) -> Dict[str, Any]:
        """Mongo-ready dict with the enum flattened to its string value."""
        doc = self.model_dump(exclude={"id"})
        doc["source"] = self.source.value
        return doc
