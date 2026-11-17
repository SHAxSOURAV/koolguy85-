from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.map import PinCategory, TravelMode


class MapPinCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, description="Pin title or report label (e.g. Police Ahead, Hazard Spot)")
    category: PinCategory = Field(..., description="Report category")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude coordinate")
    description: Optional[str] = Field(None, description="Optional detail note for map report")
    address: Optional[str] = Field(None, description="Optional street address or location name")
    expires_in_minutes: Optional[int] = Field(20, ge=1, le=4320, description="Expiration time in minutes (default 20 minutes)")
    expires_in_hours: Optional[int] = Field(None, ge=1, le=72, description="Optional legacy expiration time in hours")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Police Speed Check Ahead",
                "category": "police",
                "latitude": 25.7617,
                "longitude": -80.1918,
                "description": "Police vehicle monitoring speed near boat ramp",
                "address": "100 Ocean Drive, Miami, FL",
                "expires_in_minutes": 20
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
    correct_votes_count: int = Field(0, description="Number of users who verified this pin as correct")
    incorrect_votes_count: int = Field(0, description="Number of users who reported this pin as incorrect/false (auto-removed at 3)")
    comments_count: int = Field(0, description="Total number of comments/verifications on this pin")
    user_vote: Optional[bool] = Field(None, description="Current user's verification vote (true: correct, false: incorrect, null: not voted)")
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


class RouteWaypointCoord(BaseModel):
    latitude: float = Field(..., description="Latitude")
    longitude: float = Field(..., description="Longitude")


class RouteCalculationResponse(BaseModel):
    """
    Response of `GET /api/v1/maps/route`.

    Every field the original version returned is still here and still means the
    same thing, so existing mobile builds keep working untouched. The marine
    fields below them are additive.
    """

    # --- Original fields (unchanged) ---
    origin_latitude: float = Field(..., description="Origin latitude")
    origin_longitude: float = Field(..., description="Origin longitude")
    dest_latitude: float = Field(..., description="Destination latitude")
    dest_longitude: float = Field(..., description="Destination longitude")
    travel_mode: TravelMode = Field(..., description="Travel mode. Supported values: `boat` (default), `drive`, `walk`.")
    distance_miles: float = Field(..., description="Distance in statute miles")
    distance_km: float = Field(..., description="Distance in kilometers")
    estimated_duration_seconds: int = Field(..., description="Estimated travel duration in seconds")
    formatted_eta: str = Field(..., description="Human readable ETA string (e.g. `9 min`, `11 Min Away`)")

    # --- Marine router status & geometry source ---
    is_fallback: bool = Field(False, description="Whether the route is a straight-line fallback.")
    route_status: str = Field("ok", description="Status of the route calculation ('ok', 'fallback', etc.).")
    geometry_source: str = Field("marine_router", description="Source of the route geometry.")

    waypoints: List[RouteWaypointCoord] = Field(
        default_factory=list,
        description=(
            "Ordered `{latitude, longitude}` objects forming the route, origin first and destination last."
        ),
    )

    # --- Optional Marine & Nautical Fields ---
    min_depth_feet: Optional[float] = Field(None, description="Minimum water depth encountered along route in feet.")
    depth_warnings: List[str] = Field(default_factory=list, description="Depth warnings along route.")
    restricted_area_warnings: List[str] = Field(default_factory=list, description="Restricted navigation area warnings.")
    hazards_near_route: List[dict] = Field(default_factory=list, description="Community hazard pins near the route.")

    # --- Marine navigation fields ---
    distance_nautical_miles: float = Field(
        0.0, description="Distance in nautical miles - the standard marine unit (1 NM = 1852 m exactly).",
    )
    distance_meters: float = Field(0.0, description="Distance in metres.")
    direct_distance_nautical_miles: float = Field(0.0, description="Straight-line distance in NM, ignoring any land detour.")
    detour_nautical_miles: float = Field(0.0, description="Extra distance added by routing around land. `0.0` when the direct track was clear.")

    bearing_degrees: float = Field(0.0, description="True heading for the first leg, 0-360 degrees clockwise from true north.")
    bearing_cardinal: str = Field("N", description="16-point compass label, e.g. `N`, `NNE`, `NE`, `ENE`, `E` ... `NNW`.")
    bearing_formatted: str = Field("000 deg N", description="Helm-readable heading, e.g. `048 deg NE`.")

    cruise_speed_knots: float = Field(0.0, description="Speed used for the ETA, in knots (1 knot = 1.15078 mph).")
    cruise_speed_mph: float = Field(0.0, description="The same speed converted to mph.")
    eta_utc: Optional[datetime] = Field(None, description="Projected arrival timestamp in UTC.")

    land_avoidance_status: str = Field(
        "no_data",
        description=(
            "Outcome of the land-avoidance pass. Supported values: `clear`, `rerouted`, "
            "`no_data`, `blocked`, `skipped_disabled`, `skipped_too_long`, `skipped_polar`, `timeout`."
        ),
    )
    land_avoidance_verified: bool = Field(
        False,
        description=(
            "**Check this before presenting a route as safe.** `true` only when coastline data "
            "was loaded and the track was actually checked against it."
        ),
    )
    land_avoidance_message: str = Field("", description="Plain-language explanation, safe to show the user directly.")
    land_avoidance_warnings: List[str] = Field(default_factory=list, description="Any problems encountered while planning.")

    legs: List[dict] = Field(
        default_factory=list, description="Per-leg distance, heading and time. One entry per straight run between waypoints.",
    )
    polyline: List[List[float]] = Field(
        default_factory=list,
        description="Densified `[lat, lng]` track for drawing a smooth line that follows the curve of the earth.",
    )
    hazards_along_route: List[dict] = Field(default_factory=list, description="Community hazard pins near the track, in encounter order.")
    hazards_detected_along_route: int = Field(0, description="Count of hazards found near the track.")

    @field_validator("waypoints", mode="before")
    @classmethod
    def normalize_waypoints(cls, v: Any) -> Any:
        if not isinstance(v, list):
            return v
        normalized = []
        for item in v:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                normalized.append({"latitude": float(item[0]), "longitude": float(item[1])})
            elif isinstance(item, dict):
                lat = item.get("latitude") if "latitude" in item else item.get("lat")
                lng = item.get("longitude") if "longitude" in item else item.get("lng")
                if lat is not None and lng is not None:
                    normalized.append({"latitude": float(lat), "longitude": float(lng)})
            elif hasattr(item, "latitude") and hasattr(item, "longitude"):
                normalized.append({"latitude": float(item.latitude), "longitude": float(item.longitude)})
            else:
                normalized.append(item)
        return normalized

    @field_validator("hazards_near_route", mode="before")
    @classmethod
    def populate_hazards_near_route(cls, v: Any, info: Any) -> Any:
        if v:
            return v
        data = getattr(info, "data", {}) if hasattr(info, "data") else {}
        return data.get("hazards_along_route") or []

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "origin_latitude": 26.252633,
                "origin_longitude": -80.07066,
                "dest_latitude": 26.2601,
                "dest_longitude": -80.0822,
                "travel_mode": "boat",
                "distance_miles": 3.6,
                "distance_km": 5.79,
                "estimated_duration_seconds": 540,
                "formatted_eta": "9 min",
                "is_fallback": False,
                "route_status": "ok",
                "geometry_source": "marine_router",
                "waypoints": [
                    {"latitude": 26.252633, "longitude": -80.07066},
                    {"latitude": 26.2539, "longitude": -80.0718},
                    {"latitude": 26.2564, "longitude": -80.0752},
                    {"latitude": 26.2601, "longitude": -80.0822}
                ],
                "min_depth_feet": 10.0,
                "depth_warnings": [],
                "restricted_area_warnings": [],
                "hazards_near_route": [],
                "distance_nautical_miles": 3.128,
                "distance_meters": 5972.4,
                "direct_distance_nautical_miles": 3.225,
                "detour_nautical_miles": 0.0,
                "bearing_degrees": 51.7,
                "bearing_cardinal": "NE",
                "bearing_formatted": "052 deg NE",
                "cruise_speed_knots": 18.0,
                "cruise_speed_mph": 20.71,
                "eta_utc": "2026-08-30T10:10:45Z",
                "land_avoidance_status": "clear",
                "land_avoidance_verified": True,
                "land_avoidance_message": "Coastline checked - the direct track is clear of land.",
                "land_avoidance_warnings": [],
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
                        "duration_seconds": 645,
                        "formatted_duration": "10 Min Away",
                    }
                ],
                "polyline": [[25.7617, -80.1918], [25.7728, -80.1762], [25.7839, -80.1606], [25.795, -80.145]],
                "hazards_along_route": [],
                "hazards_detected_along_route": 0,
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


class UserLocationUpdateRequest(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Current GPS latitude coordinate", examples=[25.7617])
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Current GPS longitude coordinate", examples=[-80.1918])
    speed_mph: Optional[float] = Field(None, ge=0.0, description="Current movement speed in mph (optional)", examples=[12.5])
    heading_degrees: Optional[float] = Field(None, ge=0.0, le=360.0, description="Direction heading in degrees 0-360 (optional)", examples=[180.0])
    accuracy_meters: Optional[float] = Field(None, ge=0.0, description="GPS accuracy in meters (optional)", examples=[5.0])

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "latitude": 25.7617,
                "longitude": -80.1918,
                "speed_mph": 12.5,
                "heading_degrees": 180.0,
                "accuracy_meters": 4.5
            }
        }
    )


class UserLocationResponse(BaseModel):
    user_id: str = Field(..., description="User ID")
    latitude: float = Field(..., description="Last recorded latitude")
    longitude: float = Field(..., description="Last recorded longitude")
    speed_mph: Optional[float] = Field(None, description="Recorded speed in mph")
    heading_degrees: Optional[float] = Field(None, description="Recorded direction heading")
    accuracy_meters: Optional[float] = Field(None, description="GPS accuracy in meters")
    updated_at: datetime = Field(..., description="Timestamp of the location update")
    message: str = Field("Location updated successfully.", description="Status message")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "latitude": 25.7617,
                "longitude": -80.1918,
                "speed_mph": 12.5,
                "heading_degrees": 180.0,
                "accuracy_meters": 4.5,
                "updated_at": "2026-08-30T10:00:00Z",
                "message": "Location updated successfully."
            }
        }
    )


class HazardProximityAlertEvent(BaseModel):
    event: str = Field("hazard_proximity_alert", description="WebSocket event identifier")
    distance_miles: float = Field(..., description="Calculated distance in miles from the user to the hazard pin")
    distance_meters: float = Field(..., description="Calculated distance in meters from the user to the hazard pin")
    pin: MapPinResponse = Field(..., description="Details of the hazard/police pin that triggered the proximity alert")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "event": "hazard_proximity_alert",
                "distance_miles": 0.18,
                "distance_meters": 290.0,
                "pin": {
                    "id": "64f8a9e102f4a56c7d8e9f99",
                    "user_id": "64f8a9e102f4a56c7d8e9f01",
                    "title": "Submerged Tree Stump",
                    "category": "hazard",
                    "description": "Large tree stump right beneath surface near channel marker 4",
                    "latitude": 25.7620,
                    "longitude": -80.1920,
                    "address": "Biscayne Bay South Channel",
                    "expires_at": "2026-08-30T11:00:00Z",
                    "is_my_pin": False,
                    "created_at": "2026-08-30T10:00:00Z"
                }
            }
        }
    )


class MapPinCommentCreateRequest(BaseModel):
    is_correct: bool = Field(
        ...,
        description="Whether this pin report is correct (true) or incorrect/false (false). If 3 distinct users submit false, the pin is automatically removed.",
    )
    comment: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional comment or reason verifying or refuting the pin",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_correct": False,
                "comment": "Hazard has already been cleared by marina staff."
            }
        }
    )


class MapPinCommentResponse(BaseModel):
    id: str = Field(..., description="Comment ID")
    pin_id: str = Field(..., description="Target map pin ID")
    user_id: str = Field(..., description="User ID of the commenter")
    username: str = Field(..., description="Username")
    profile_picture: Optional[str] = Field(None, description="Profile picture URL")
    is_correct: bool = Field(..., description="Whether user voted correct (true) or false (false)")
    comment: Optional[str] = Field(None, description="User comment")
    created_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f22",
                "pin_id": "64f8a9e102f4a56c7d8e9f99",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "username": "@john_boater",
                "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
                "is_correct": False,
                "comment": "Debris has been removed by Coast Guard.",
                "created_at": "2026-08-30T10:15:00Z"
            }
        }
    )


class MapPinCommentListResponse(BaseModel):
    items: List[MapPinCommentResponse] = Field(default_factory=list, description="List of comments/verifications")
    total: int = Field(0, description="Total number of comments")
    correct_votes_count: int = Field(0, description="Total correct votes")
    incorrect_votes_count: int = Field(0, description="Total false/incorrect votes")
    pin_removed: bool = Field(False, description="Whether the pin was removed due to 3 false votes")


class MapPinVerificationResultResponse(BaseModel):
    pin_id: str = Field(..., description="Pin ID")
    user_id: str = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    is_correct: bool = Field(..., description="Submitted vote")
    comment: Optional[str] = Field(None, description="Submitted comment")
    correct_votes_count: int = Field(0, description="Total correct votes on pin")
    incorrect_votes_count: int = Field(0, description="Total false/incorrect votes on pin")
    pin_removed: bool = Field(False, description="True if pin received 3 false votes and was deleted from database")
    message: str = Field(..., description="Result message")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pin_id": "64f8a9e102f4a56c7d8e9f99",
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "username": "@john_boater",
                "is_correct": False,
                "comment": "No hazard seen here.",
                "correct_votes_count": 1,
                "incorrect_votes_count": 3,
                "pin_removed": True,
                "message": "Verification submitted. The pin received 3 false reports and has been removed from the map."
            }
        }
    )


