"""
Request and response schemas for vessel profiles and marine route calculation.

Every field carries its unit and its full set of accepted values, so the mobile
developer can build forms straight from ``/docs`` without guessing.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.map import TravelMode
from app.models.marine import LandAvoidanceStatus, RoutingStrategy, VesselType

# Reusable documentation fragments. Keeping the supported-value lists in one
# place means the enum and its documentation cannot drift apart.
VESSEL_TYPE_VALUES = (
    "Supported values: `center_console`, `bay_boat`, `bass_boat`, `flats_skiff`, "
    "`pontoon`, `cabin_cruiser`, `sportfish`, `sailboat`, `kayak`, `canoe`, "
    "`jet_ski`, `inflatable`, `yacht`, `other`."
)

ROUTING_STRATEGY_VALUES = (
    "Supported values: `rhumb_line` (constant compass heading - what the helm "
    "actually steers, and the default), `great_circle` (shortest path over the "
    "sphere; only meaningfully different on long high-latitude passages)."
)

TRAVEL_MODE_VALUES = "Supported values: `boat` (default), `drive`, `walk`."

LAND_AVOIDANCE_STATUS_VALUES = (
    "Supported values: `clear` (checked, direct track is clear of land), "
    "`rerouted` (land was in the way, track redrawn through water), "
    "`no_data` (no coastline data for this area - track UNVERIFIED), "
    "`blocked` (land in the way, no water route found - track UNVERIFIED), "
    "`skipped_disabled` (caller passed avoid_land=false), "
    "`skipped_too_long` (passage exceeds the land-avoidance distance limit), "
    "`skipped_polar` (beyond +/-85 deg latitude), "
    "`timeout` (search ran out of time - track UNVERIFIED)."
)


# =======================================================================
# 1. Vessel profiles
# =======================================================================

class VesselProfileCreateRequest(BaseModel):
    name: str = Field(
        ..., min_length=2, max_length=80,
        description="Boat name shown in the app, e.g. `Reel Deal`.",
    )
    cruise_speed_knots: float = Field(
        ..., gt=0.0, le=80.0,
        description=(
            "Normal cruising speed in **knots** (1 knot = 1.15078 mph = 1.852 km/h). "
            "This drives every ETA the app shows. Typical: bass boat `25`, "
            "center console `22`, pontoon `10`, sailboat `6`, kayak `3`."
        ),
    )
    vessel_type: VesselType = Field(
        default=VesselType.CENTER_CONSOLE, description=f"Hull class. {VESSEL_TYPE_VALUES}",
    )
    max_speed_knots: Optional[float] = Field(
        default=None, gt=0.0, le=120.0,
        description="Wide-open-throttle speed in knots. Must be >= `cruise_speed_knots` if given.",
    )
    draft_feet: Optional[float] = Field(
        default=None, ge=0.0, le=60.0,
        description=(
            "Depth of hull below the waterline, in feet. Widens the shore clearance "
            "used when routing (about 30 m of extra offing per foot of draft)."
        ),
    )
    beam_feet: Optional[float] = Field(default=None, ge=0.0, le=200.0, description="Widest point of the hull, in feet.")
    length_feet: Optional[float] = Field(default=None, ge=0.0, le=500.0, description="Length overall, in feet.")
    fuel_capacity_gallons: Optional[float] = Field(
        default=None, ge=0.0, le=10000.0, description="Usable fuel capacity in US gallons.",
    )
    fuel_burn_gph: Optional[float] = Field(
        default=None, ge=0.0, le=1000.0,
        description=(
            "Fuel burn at cruise, US gallons per hour. Supply this **and** "
            "`fuel_capacity_gallons` to get fuel and range estimates on routes."
        ),
    )
    is_default: bool = Field(
        default=False,
        description=(
            "Make this the vessel used when a request names none. Your first boat "
            "becomes the default automatically."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Reel Deal",
                "vessel_type": "center_console",
                "cruise_speed_knots": 22.0,
                "max_speed_knots": 42.0,
                "draft_feet": 2.5,
                "beam_feet": 8.5,
                "length_feet": 24.0,
                "fuel_capacity_gallons": 120.0,
                "fuel_burn_gph": 14.0,
                "is_default": True,
            }
        }
    )


class VesselProfileUpdateRequest(BaseModel):
    """Every field is optional - send only what changed."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=80, description="Updated boat name.")
    vessel_type: Optional[VesselType] = Field(default=None, description=f"Updated hull class. {VESSEL_TYPE_VALUES}")
    cruise_speed_knots: Optional[float] = Field(default=None, gt=0.0, le=80.0, description="Updated cruising speed in knots.")
    max_speed_knots: Optional[float] = Field(default=None, gt=0.0, le=120.0, description="Updated top speed in knots.")
    draft_feet: Optional[float] = Field(default=None, ge=0.0, le=60.0, description="Updated draft in feet.")
    beam_feet: Optional[float] = Field(default=None, ge=0.0, le=200.0, description="Updated beam in feet.")
    length_feet: Optional[float] = Field(default=None, ge=0.0, le=500.0, description="Updated length in feet.")
    fuel_capacity_gallons: Optional[float] = Field(default=None, ge=0.0, le=10000.0, description="Updated fuel capacity in US gallons.")
    fuel_burn_gph: Optional[float] = Field(default=None, ge=0.0, le=1000.0, description="Updated burn rate, gallons per hour.")
    is_default: Optional[bool] = Field(
        default=None,
        description=(
            "Set `true` to make this the default vessel. Sending `false` for the "
            "current default is rejected - promote another vessel instead."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={"example": {"cruise_speed_knots": 24.0, "fuel_burn_gph": 15.5}}
    )


class VesselProfileResponse(BaseModel):
    id: str = Field(..., description="Vessel profile ID.")
    user_id: str = Field(..., description="Owner user ID.")
    name: str = Field(..., description="Boat name.")
    vessel_type: Optional[str] = Field(None, description=f"Hull class. {VESSEL_TYPE_VALUES}")
    cruise_speed_knots: Optional[float] = Field(None, description="Cruising speed in knots.")
    cruise_speed_mph: Optional[float] = Field(None, description="The same cruising speed converted to mph.")
    max_speed_knots: Optional[float] = Field(None, description="Top speed in knots.")
    draft_feet: Optional[float] = Field(None, description="Draft in feet.")
    beam_feet: Optional[float] = Field(None, description="Beam in feet.")
    length_feet: Optional[float] = Field(None, description="Length overall in feet.")
    fuel_capacity_gallons: Optional[float] = Field(None, description="Fuel capacity in US gallons.")
    fuel_burn_gph: Optional[float] = Field(None, description="Burn rate at cruise, gallons per hour.")
    estimated_range_nautical_miles: Optional[float] = Field(
        None,
        description=(
            "Full-tank range at cruise, in nautical miles. `null` unless capacity, "
            "burn rate and cruise speed are all set - a partial guess would be unsafe."
        ),
    )
    is_default: bool = Field(False, description="Whether this is the vessel used when none is named.")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f10",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "name": "Reel Deal",
                "vessel_type": "center_console",
                "cruise_speed_knots": 22.0,
                "cruise_speed_mph": 25.32,
                "max_speed_knots": 42.0,
                "draft_feet": 2.5,
                "beam_feet": 8.5,
                "length_feet": 24.0,
                "fuel_capacity_gallons": 120.0,
                "fuel_burn_gph": 14.0,
                "estimated_range_nautical_miles": 188.6,
                "is_default": True,
                "created_at": "2026-08-30T10:00:00Z",
                "updated_at": "2026-08-30T10:00:00Z",
            }
        },
    )


class VesselProfileListResponse(BaseModel):
    items: List[VesselProfileResponse] = Field(default_factory=list, description="Vessels, default first then newest.")
    total: int = Field(0, description="Total vessels owned by this user.")
    page: int = Field(1, description="Current page number.")
    size: int = Field(20, description="Page size.")
    offset: int = Field(0, description="Pagination offset.")
    has_more: bool = Field(False, description="Whether more vessels exist beyond this page.")


# =======================================================================
# 2. Shared route building blocks
# =======================================================================

class RouteWaypointDetail(BaseModel):
    latitude: float = Field(..., description="Waypoint latitude.")
    longitude: float = Field(..., description="Waypoint longitude.")
    name: Optional[str] = Field(None, description="Label, e.g. `Origin`, `Waypoint 1`, `Destination`.")
    is_generated: bool = Field(
        False,
        description="`true` when the planner inserted this point to get around land, `false` for the endpoints.",
    )


class RouteLeg(BaseModel):
    """One straight run between two consecutive waypoints."""

    leg_index: int = Field(..., description="Zero-based leg number.")
    from_latitude: float = Field(..., description="Leg start latitude.")
    from_longitude: float = Field(..., description="Leg start longitude.")
    to_latitude: float = Field(..., description="Leg end latitude.")
    to_longitude: float = Field(..., description="Leg end longitude.")
    distance_meters: float = Field(..., description="Leg length in metres.")
    distance_nautical_miles: float = Field(..., description="Leg length in nautical miles.")
    bearing_degrees: float = Field(..., description="Compass heading to steer for this leg, 0-360 degrees from true north.")
    bearing_cardinal: str = Field(..., description="16-point compass label, e.g. `NE`, `SSW`.")
    bearing_formatted: str = Field(..., description="Helm-readable heading, e.g. `048 deg NE`.")
    duration_seconds: int = Field(..., description="Time for this leg at the planning speed.")
    formatted_duration: str = Field(..., description="Human-readable leg time, e.g. `11 Min Away`.")


class LandAvoidanceReport(BaseModel):
    """
    What the land-avoidance pass actually did.

    **Check `verified` before telling a skipper a route is safe.** When it is
    `false` the waypoints are still returned, but they are a direct line that
    was never checked against a shoreline.
    """

    status: LandAvoidanceStatus = Field(..., description=f"Outcome. {LAND_AVOIDANCE_STATUS_VALUES}")
    status_message: str = Field(..., description="Plain-language explanation, safe to show the user directly.")
    verified: bool = Field(
        ...,
        description=(
            "`true` only when coastline data was loaded and the track was checked against it "
            "(status `clear` or `rerouted`). `false` for every other status."
        ),
    )
    warnings: List[str] = Field(default_factory=list, description="Any problems encountered while planning.")
    safety_margin_meters: Optional[float] = Field(None, description="Shore clearance that was requested, in metres.")
    achieved_safety_margin_meters: Optional[float] = Field(
        None,
        description=(
            "Shore clearance the returned track actually holds. Lower than `safety_margin_meters` "
            "when the route had to squeeze through a narrow channel - an inlet, a cut, a canal. "
            "When they differ, `warnings` says so explicitly."
        ),
    )
    corridor_half_width_meters: Optional[float] = Field(None, description="How far off the direct track a detour was allowed to wander.")
    coastline_segments_checked: int = Field(0, description="Number of coastline segments tested against the track.")
    coastline_source: Optional[str] = Field(
        None, description="Where the coastline came from: `overpass`, `admin`, or `overpass+admin`.",
    )
    coastline_tiles_cached: int = Field(0, description="Grid tiles served from the MongoDB cache (no external call).")
    coastline_tiles_fetched: int = Field(0, description="Grid tiles fetched live from OpenStreetMap this request.")
    planner_seconds: Optional[float] = Field(None, description="Wall-clock time the land-avoidance search took.")


class RouteFuelEstimate(BaseModel):
    estimated_gallons: float = Field(..., description="US gallons burned one way at cruise.")
    burn_rate_gph: float = Field(..., description="Burn rate used, gallons per hour.")
    capacity_gallons: Optional[float] = Field(None, description="Tank capacity, when the vessel profile records one.")
    percent_of_capacity: Optional[float] = Field(None, description="One-way burn as a percentage of a full tank.")
    round_trip_feasible: Optional[bool] = Field(
        None,
        description=(
            "`true` when a round trip fits the one-third rule (a third out, a third "
            "back, a third in reserve). `null` when tank capacity is unknown."
        ),
    )
    note: str = Field(..., description="Caveats on the estimate.")


class RouteHazard(BaseModel):
    id: str = Field(..., description="Community map pin ID.")
    title: Optional[str] = Field(None, description="Pin title, e.g. `Submerged Tree Stump`.")
    category: Optional[str] = Field(
        None,
        description=(
            "Pin category. Only navigation-relevant categories are swept: "
            "`hazard`, `danger_zone`, `police`, `no_fishing`, `private_property`."
        ),
    )
    description: Optional[str] = Field(None, description="Reporter's note.")
    latitude: float = Field(..., description="Hazard latitude.")
    longitude: float = Field(..., description="Hazard longitude.")
    distance_from_route_meters: float = Field(..., description="Closest approach of the track to the hazard, in metres.")
    distance_from_route_nautical_miles: float = Field(..., description="Closest approach in nautical miles.")
    distance_along_route_nautical_miles: float = Field(
        ..., description="How far along the route the boat comes abeam of it. Sort ascending to get encounter order.",
    )
    expires_at: Optional[datetime] = Field(None, description="When the pin expires.")


# =======================================================================
# 3. Route calculation
# =======================================================================

class MarineRoutePlanRequest(BaseModel):
    origin_latitude: float = Field(..., ge=-90.0, le=90.0, description="Start latitude, e.g. `25.7617`.")
    origin_longitude: float = Field(..., ge=-180.0, le=180.0, description="Start longitude, e.g. `-80.1918`.")
    dest_latitude: float = Field(..., ge=-90.0, le=90.0, description="Destination latitude, e.g. `25.7950`.")
    dest_longitude: float = Field(..., ge=-180.0, le=180.0, description="Destination longitude, e.g. `-80.1450`.")

    origin_label: Optional[str] = Field(None, max_length=120, description="Name for the start, e.g. `Home Marina`.")
    dest_label: Optional[str] = Field(None, max_length=120, description="Name for the destination, e.g. `Sandbar Reef`.")

    vessel_profile_id: Optional[str] = Field(
        None,
        description=(
            "Vessel to plan for. Omit to use your default vessel. Its cruise speed sets the "
            "ETA, its draft widens the shore clearance, its burn rate produces the fuel estimate."
        ),
    )
    cruise_speed_knots: Optional[float] = Field(
        None, gt=0.0, le=80.0,
        description="Override the vessel's cruise speed for this one calculation, in knots.",
    )
    travel_mode: TravelMode = Field(default=TravelMode.BOAT, description=f"Mode of travel. {TRAVEL_MODE_VALUES}")
    routing_strategy: RoutingStrategy = Field(
        default=RoutingStrategy.RHUMB_LINE, description=ROUTING_STRATEGY_VALUES,
    )

    avoid_land: bool = Field(
        default=True,
        description=(
            "Route around land using OpenStreetMap coastline data. The first request over a "
            "new stretch of coast fetches and caches it (a second or two); later requests over "
            "the same water are served from the database. Set `false` for a plain direct line."
        ),
    )
    safety_margin_meters: Optional[float] = Field(
        None, ge=0.0, le=20000.0,
        description=(
            "Clearance to hold off the shore, in metres. Defaults to 150 m plus 30 m per foot "
            "of the vessel's draft."
        ),
    )
    include_hazards: bool = Field(default=True, description="Include community hazard pins found near the track.")
    hazard_scan_meters: float = Field(
        default=926.0, ge=50.0, le=20000.0,
        description="Half-width of the hazard sweep either side of the track, in metres. Default 926 m (0.5 NM).",
    )
    polyline_resolution_meters: float = Field(
        default=2000.0, ge=100.0, le=100000.0,
        description=(
            "Spacing of the densified drawing polyline, in metres. Smaller means a smoother "
            "curve on the map and a larger response."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "dest_latitude": 25.7950,
                "dest_longitude": -80.1450,
                "origin_label": "Home Marina",
                "dest_label": "Sandbar Reef",
                "travel_mode": "boat",
                "routing_strategy": "rhumb_line",
                "avoid_land": True,
                "include_hazards": True,
            }
        }
    )


class MarineRouteResponse(BaseModel):
    """The full marine route. Everything a chartplotter screen needs."""

    origin_latitude: float = Field(..., description="Start latitude.")
    origin_longitude: float = Field(..., description="Start longitude.")
    origin_label: Optional[str] = Field(None, description="Name given to the start.")
    dest_latitude: float = Field(..., description="Destination latitude.")
    dest_longitude: float = Field(..., description="Destination longitude.")
    dest_label: Optional[str] = Field(None, description="Name given to the destination.")

    travel_mode: TravelMode = Field(..., description=f"Mode used. {TRAVEL_MODE_VALUES}")
    routing_strategy: RoutingStrategy = Field(..., description=ROUTING_STRATEGY_VALUES)

    distance_meters: float = Field(..., description="Total track length in metres.")
    distance_nautical_miles: float = Field(..., description="Total in nautical miles - the marine standard unit.")
    distance_miles: float = Field(..., description="Total in statute miles.")
    distance_km: float = Field(..., description="Total in kilometres.")
    direct_distance_nautical_miles: float = Field(..., description="Straight-line distance, ignoring any land detour.")
    detour_nautical_miles: float = Field(..., description="Extra distance the land detour added. `0.0` when the direct track was clear.")

    bearing_degrees: float = Field(..., description="Heading for the first leg, 0-360 degrees from true north.")
    bearing_cardinal: str = Field(..., description="16-point compass label for the first leg, e.g. `NE`.")
    bearing_formatted: str = Field(..., description="Helm-readable first heading, e.g. `048 deg NE`.")

    cruise_speed_knots: float = Field(..., description="Speed used for the ETA, in knots.")
    cruise_speed_mph: float = Field(..., description="The same speed in mph.")

    estimated_duration_seconds: int = Field(..., description="Total passage time in seconds.")
    formatted_eta: str = Field(..., description="Human-readable duration, e.g. `11 Min Away`, `1 Hour 24 Mins`.")
    eta_utc: datetime = Field(..., description="Projected arrival timestamp in UTC.")

    fuel: Optional[RouteFuelEstimate] = Field(
        None, description="Fuel estimate. `null` unless the vessel profile carries a burn rate.",
    )
    land_avoidance: LandAvoidanceReport = Field(..., description="What the land-avoidance pass did. Check `verified`.")

    waypoints: List[List[float]] = Field(
        default_factory=list,
        description="Track as `[[lat, lng], ...]`, origin first and destination last. Draw this as the route line.",
    )
    waypoint_details: List[RouteWaypointDetail] = Field(
        default_factory=list, description="The same waypoints with labels and a flag for planner-inserted turns.",
    )
    legs: List[RouteLeg] = Field(default_factory=list, description="Per-leg distance, heading and time.")
    polyline: List[List[float]] = Field(
        default_factory=list,
        description=(
            "Densified `[[lat, lng], ...]` for drawing. Follows the curve of the earth, so a "
            "long leg does not render as a wrong straight line on the map."
        ),
    )

    hazards_along_route: List[RouteHazard] = Field(default_factory=list, description="Hazard pins near the track, in encounter order.")
    hazards_detected_along_route: int = Field(0, description="Count of the above.")
    vessel_profile_id: Optional[str] = Field(None, description="Vessel the route was planned for.")
    calculated_at: datetime = Field(..., description="When this route was calculated, UTC.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "origin_label": "Home Marina",
                "dest_latitude": 25.7950,
                "dest_longitude": -80.1450,
                "dest_label": "Sandbar Reef",
                "travel_mode": "boat",
                "routing_strategy": "rhumb_line",
                "distance_meters": 5972.4,
                "distance_nautical_miles": 3.225,
                "distance_miles": 3.71,
                "distance_km": 5.97,
                "direct_distance_nautical_miles": 3.225,
                "detour_nautical_miles": 0.0,
                "bearing_degrees": 51.7,
                "bearing_cardinal": "NE",
                "bearing_formatted": "052 deg NE",
                "cruise_speed_knots": 22.0,
                "cruise_speed_mph": 25.32,
                "estimated_duration_seconds": 528,
                "formatted_eta": "8 Min Away",
                "eta_utc": "2026-08-30T10:08:48Z",
                "fuel": {
                    "estimated_gallons": 2.05,
                    "burn_rate_gph": 14.0,
                    "capacity_gallons": 120.0,
                    "percent_of_capacity": 1.7,
                    "round_trip_feasible": True,
                    "note": "One-way estimate at cruising speed. Excludes current, wind, sea state and manoeuvring.",
                },
                "land_avoidance": {
                    "status": "clear",
                    "status_message": "Coastline checked - the direct track is clear of land.",
                    "verified": True,
                    "warnings": [],
                    "safety_margin_meters": 225.0,
                    "achieved_safety_margin_meters": 225.0,
                    "corridor_half_width_meters": 3583.4,
                    "coastline_segments_checked": 418,
                    "coastline_source": "overpass",
                    "coastline_tiles_cached": 2,
                    "coastline_tiles_fetched": 0,
                    "planner_seconds": 0.012,
                },
                "waypoints": [[25.7617, -80.1918], [25.795, -80.145]],
                "waypoint_details": [
                    {"latitude": 25.7617, "longitude": -80.1918, "name": "Home Marina", "is_generated": False},
                    {"latitude": 25.795, "longitude": -80.145, "name": "Sandbar Reef", "is_generated": False},
                ],
                "legs": [
                    {
                        "leg_index": 0,
                        "from_latitude": 25.7617,
                        "from_longitude": -80.1918,
                        "to_latitude": 25.795,
                        "to_longitude": -80.145,
                        "distance_meters": 5972.4,
                        "distance_nautical_miles": 3.225,
                        "bearing_degrees": 51.7,
                        "bearing_cardinal": "NE",
                        "bearing_formatted": "052 deg NE",
                        "duration_seconds": 528,
                        "formatted_duration": "8 Min Away",
                    }
                ],
                "polyline": [[25.7617, -80.1918], [25.7728, -80.1762], [25.7839, -80.1606], [25.795, -80.145]],
                "hazards_along_route": [],
                "hazards_detected_along_route": 0,
                "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
                "calculated_at": "2026-08-30T10:00:00Z",
            }
        }
    )


# =======================================================================
# 4. Admin: coastline cache
# =======================================================================

class CoastlineImportRequest(BaseModel):
    geojson: Dict[str, Any] = Field(
        ...,
        description=(
            "A GeoJSON object. Accepts `FeatureCollection`, `Feature`, `GeometryCollection`, "
            "`LineString`, `MultiLineString`, `Polygon` and `MultiPolygon`. Coordinates are "
            "`[longitude, latitude]` per the GeoJSON standard. Polygon rings are treated as "
            "shoreline to route around - that is how you import a landmass, a shallow reef, "
            "a marine sanctuary or any other exclusion zone."
        ),
    )
    label: Optional[str] = Field(
        None, max_length=120,
        description="Operator note stored with the tiles, e.g. `NOAA ENC US5FL11M - Biscayne Bay`.",
    )
    replace_existing: bool = Field(
        default=True,
        description=(
            "`true` overwrites any previous admin geometry in the tiles this upload touches. "
            "`false` merges into it. Overpass tiles are never affected either way."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "label": "Biscayne Bay restricted zone",
                "replace_existing": True,
                "geojson": {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "properties": {"name": "Restricted zone"},
                            "geometry": {
                                "type": "Polygon",
                                "coordinates": [[
                                    [-80.20, 25.70], [-80.10, 25.70],
                                    [-80.10, 25.90], [-80.20, 25.90],
                                    [-80.20, 25.70],
                                ]],
                            },
                        }
                    ],
                },
            }
        }
    )


class CoastlineImportResponse(BaseModel):
    segments_imported: int = Field(..., description="Coastline segments parsed out of the upload.")
    coordinates_rejected: int = Field(..., description="Coordinate pairs skipped as malformed or out of range.")
    tiles_written: int = Field(..., description="Grid tiles created or updated.")
    label: Optional[str] = Field(None, description="Operator note stored with the tiles.")
    replace_existing: bool = Field(..., description="Whether existing admin geometry was overwritten.")
    bounds: Dict[str, float] = Field(..., description="Bounding box of the imported geometry.")
    message: str = Field(..., description="Summary of what happened.")


class CoastlineSourceStats(BaseModel):
    source: str = Field(..., description="Data source: `overpass` or `admin`.")
    tile_count: int = Field(..., description="Tiles stored for this source.")
    segment_count: int = Field(..., description="Total coastline segments held.")
    empty_tile_count: int = Field(
        ...,
        description=(
            "Tiles cached as empty. These are deliberate and valuable: they record verified "
            "open water and stop repeat calls to the upstream API."
        ),
    )
    oldest_fetched_at: Optional[datetime] = Field(None, description="Oldest tile in this source.")
    newest_fetched_at: Optional[datetime] = Field(None, description="Newest tile in this source.")


class CoastlineStatsResponse(BaseModel):
    tile_degrees: float = Field(..., description="Cache grid cell size in degrees (default `0.5`, about 55 km).")
    total_tiles: int = Field(..., description="Total cached tiles across all sources.")
    total_segments: int = Field(..., description="Total cached coastline segments.")
    by_source: List[CoastlineSourceStats] = Field(default_factory=list, description="Breakdown per source.")


class CoastlinePurgeResponse(BaseModel):
    deleted_tiles: int = Field(..., description="Number of tiles removed.")
    message: str = Field(..., description="Summary of what was purged.")
