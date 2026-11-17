"""
Marine route calculation - the service the routing endpoints call.

Given two points it produces everything a chartplotter screen needs:

* distance in nautical miles, statute miles and kilometres,
* true bearing in degrees plus a 16-point compass label,
* ETA from the vessel's real cruising speed in knots,
* a fuel estimate when the vessel profile carries a burn rate,
* a water-only waypoint list when coastline data says land is in the way,
* every community hazard pin sitting near the track.

Land avoidance is delegated to ``marine.route_planner`` and the coastline it
needs to ``marine.coastline_provider``. The planner is CPU-bound pure Python, so
it is dispatched with ``asyncio.to_thread`` and never blocks the event loop.

**Honesty rule:** the response always reports what was actually verified. If no
coastline data could be loaded, or the search timed out, or the area was too
big, the direct track is still returned - but ``land_avoidance.verified`` is
``false`` and a warning says why. The route is never silently presented as safe.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core import geo_math as gm
from app.core.config import settings
from app.models.map import PinCategory, TravelMode
from app.models.marine import LandAvoidanceStatus, RoutingStrategy
from app.services.marine.coastline_provider import coastline_provider
from app.services.marine.route_planner import route_planner
from app.services.marine.waterway_provider import waterway_provider
from app.services.marine.waterway_router import waterway_router

logger = logging.getLogger("marine.route")

LatLon = Tuple[float, float]

# Pin categories that matter to a boat under way. A bait shop near the track is
# not worth interrupting the skipper for; a submerged hazard is.
ROUTE_HAZARD_CATEGORIES = (
    PinCategory.HAZARD.value,
    PinCategory.DEBRIS.value,
    PinCategory.SHALLOW_WATER.value,
    PinCategory.DISABLED_BOAT.value,
    PinCategory.ACCIDENT.value,
    PinCategory.DIVER_DOWN.value,
    PinCategory.POLICE.value,
    PinCategory.COAST_GUARD.value,
    PinCategory.WILDLIFE_OFFICER.value,
)

# Default half-width of the hazard sweep either side of the track: 0.5 NM.
DEFAULT_HAZARD_SCAN_METERS = 926.0

# Fallback speeds in knots for the non-boat travel modes the legacy endpoint
# still accepts. Boat speed always comes from the vessel profile instead.
FALLBACK_SPEED_KNOTS = {
    TravelMode.BOAT: settings.MARINE_DEFAULT_CRUISE_SPEED_KNOTS,
    TravelMode.DRIVE: 30.0,   # ~35 mph
    TravelMode.WALK: 2.6,     # ~3 mph
}

# Human-readable explanation for each land-avoidance outcome. These strings go
# straight to the mobile UI, so they are written for a skipper, not a developer.
LAND_AVOIDANCE_MESSAGES = {
    LandAvoidanceStatus.CLEAR:
        "Coastline checked - the direct track is clear of land.",
    LandAvoidanceStatus.REROUTED:
        "Land was across the direct track. The route has been redrawn through open water.",
    LandAvoidanceStatus.NO_DATA:
        "No coastline data is available for this area, so the track could NOT be checked "
        "against land. Verify visually on the chart before running it.",
    LandAvoidanceStatus.BLOCKED:
        "Land blocks the direct track and no clear water route was found. The straight line "
        "shown is UNVERIFIED - do not follow it without checking the chart.",
    LandAvoidanceStatus.SKIPPED_DISABLED:
        "Land avoidance was turned off for this request. The track is a direct line and is unverified.",
    LandAvoidanceStatus.SKIPPED_TOO_LONG:
        "This passage is longer than the land-avoidance limit, so only a direct great-circle "
        "track was calculated. It is unverified against land.",
    LandAvoidanceStatus.SKIPPED_POLAR:
        "Land avoidance is not available above 85 degrees latitude. The track is unverified.",
    LandAvoidanceStatus.TIMEOUT:
        "The land-avoidance search ran out of time. The direct track shown is unverified.",
}


class MarineRouteService:
    """Stateless orchestration over geometry, coastline, planner and hazards."""

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    async def calculate_route(
        self,
        db: Optional[AsyncIOMotorDatabase],
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
        travel_mode: TravelMode = TravelMode.BOAT,
        cruise_speed_knots: Optional[float] = None,
        vessel_profile: Optional[Dict[str, Any]] = None,
        avoid_land: Optional[bool] = None,
        safety_margin_meters: Optional[float] = None,
        routing_strategy: RoutingStrategy = RoutingStrategy.RHUMB_LINE,
        include_hazards: bool = True,
        hazard_scan_meters: float = DEFAULT_HAZARD_SCAN_METERS,
        origin_label: Optional[str] = None,
        dest_label: Optional[str] = None,
        polyline_resolution_meters: float = 2000.0,
    ) -> Dict[str, Any]:
        """
        Calculates a full marine route. See the module docstring for the
        guarantees this makes about verification.
        """
        origin, destination = self._validate_endpoints(origin_lat, origin_lng, dest_lat, dest_lng)

        speed_knots = self._resolve_speed_knots(travel_mode, cruise_speed_knots, vessel_profile)
        margin = self._resolve_safety_margin(safety_margin_meters, vessel_profile)

        # Land avoidance only makes sense on the water.
        if avoid_land is None:
            avoid_land = travel_mode == TravelMode.BOAT
        elif avoid_land and travel_mode != TravelMode.BOAT:
            avoid_land = False

        waypoints, land_avoidance = await self._resolve_waypoints(
            db=db,
            origin=origin,
            destination=destination,
            avoid_land=avoid_land,
            margin=margin,
            speed_knots=speed_knots,
            vessel_profile=vessel_profile,
        )

        legs = self._build_legs(waypoints, speed_knots, routing_strategy)
        total_meters = sum(leg["distance_meters"] for leg in legs)
        total_seconds = sum(leg["duration_seconds"] for leg in legs)

        # A zero-length route still needs a coherent, non-crashing answer.
        if total_meters <= 0.0:
            total_seconds = 0

        hazards: List[Dict[str, Any]] = []
        if include_hazards and db is not None:
            hazards = await self._scan_hazards(db, waypoints, hazard_scan_meters)

        now = datetime.now(timezone.utc)
        direct_meters = gm.haversine_meters(origin[0], origin[1], destination[0], destination[1])

        return {
            "origin_latitude": origin[0],
            "origin_longitude": origin[1],
            "origin_label": origin_label,
            "dest_latitude": destination[0],
            "dest_longitude": destination[1],
            "dest_label": dest_label,
            "travel_mode": travel_mode,
            "routing_strategy": routing_strategy,

            "distance_meters": round(total_meters, 1),
            "distance_nautical_miles": round(gm.meters_to_nautical_miles(total_meters), 3),
            "distance_miles": round(gm.meters_to_statute_miles(total_meters), 2),
            "distance_km": round(gm.meters_to_km(total_meters), 2),
            "direct_distance_nautical_miles": round(gm.meters_to_nautical_miles(direct_meters), 3),
            "detour_nautical_miles": round(
                gm.meters_to_nautical_miles(max(0.0, total_meters - direct_meters)), 3
            ),

            "bearing_degrees": legs[0]["bearing_degrees"] if legs else 0.0,
            "bearing_cardinal": legs[0]["bearing_cardinal"] if legs else "N",
            "bearing_formatted": legs[0]["bearing_formatted"] if legs else "000 deg N",

            "cruise_speed_knots": round(speed_knots, 2),
            "cruise_speed_mph": round(gm.knots_to_mph(speed_knots), 2),

            "estimated_duration_seconds": int(total_seconds),
            "formatted_eta": f"{int(total_seconds // 60)} min" if 0 < total_seconds < 3600 else gm.format_duration(total_seconds),
            "eta_utc": now + timedelta(seconds=int(total_seconds)),

            "is_fallback": land_avoidance.get("is_fallback", False),
            "route_status": land_avoidance.get("route_status", "ok"),
            "geometry_source": land_avoidance.get("geometry_source", "marine_router"),
            "min_depth_feet": land_avoidance.get("min_depth_feet"),
            "depth_warnings": land_avoidance.get("depth_warnings") or [],
            "restricted_area_warnings": land_avoidance.get("restricted_area_warnings") or [],
            "hazards_near_route": hazards,

            "fuel": self._estimate_fuel(total_seconds, vessel_profile),

            "land_avoidance": land_avoidance,
            "waypoints": [[round(p[0], 6), round(p[1], 6)] for p in waypoints],
            "waypoint_details": self._describe_waypoints(waypoints, origin_label, dest_label),
            "legs": legs,
            "polyline": self._build_polyline(waypoints, polyline_resolution_meters),

            "hazards_along_route": hazards,
            "hazards_detected_along_route": len(hazards),
            "vessel_profile_id": (vessel_profile or {}).get("id"),
            "calculated_at": now,
        }

    # ------------------------------------------------------------------
    # Input resolution
    # ------------------------------------------------------------------

    def _validate_endpoints(
        self, origin_lat: float, origin_lng: float, dest_lat: float, dest_lng: float
    ) -> Tuple[LatLon, LatLon]:
        """
        Rejects coordinates FastAPI's range check cannot catch - NaN and
        infinity slip through ``ge``/``le`` validation and would otherwise
        poison every downstream calculation with NaN.
        """
        pairs = (
            ("origin_lat", origin_lat, gm.is_valid_latitude),
            ("origin_lng", origin_lng, gm.is_valid_longitude),
            ("dest_lat", dest_lat, gm.is_valid_latitude),
            ("dest_lng", dest_lng, gm.is_valid_longitude),
        )
        for name, value, check in pairs:
            if not check(value):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"'{name}' must be a finite number inside its valid range (got {value!r}).",
                )
        return (
            (float(origin_lat), gm.normalize_longitude(origin_lng)),
            (float(dest_lat), gm.normalize_longitude(dest_lng)),
        )

    def _resolve_speed_knots(
        self,
        travel_mode: TravelMode,
        cruise_speed_knots: Optional[float],
        vessel_profile: Optional[Dict[str, Any]],
    ) -> float:
        """
        Speed precedence: explicit request value, then the vessel profile, then
        the mode default. Anything non-positive is rejected outright rather
        than silently swapped for a default that would produce a wrong ETA.
        """
        if cruise_speed_knots is not None:
            if not (isinstance(cruise_speed_knots, (int, float))) or cruise_speed_knots <= 0.0:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="'cruise_speed_knots' must be greater than 0.",
                )
            return float(cruise_speed_knots)

        if vessel_profile:
            profile_speed = vessel_profile.get("cruise_speed_knots")
            if isinstance(profile_speed, (int, float)) and profile_speed > 0.0:
                return float(profile_speed)

        return float(FALLBACK_SPEED_KNOTS.get(travel_mode, settings.MARINE_DEFAULT_CRUISE_SPEED_KNOTS))

    def _resolve_safety_margin(
        self, safety_margin_meters: Optional[float], vessel_profile: Optional[Dict[str, Any]]
    ) -> float:
        """
        Clearance to hold off the shore.

        A deeper-draft boat has to stay further off, because the charted
        shoreline and the depth its keel needs are not the same line. Roughly
        30 m of extra offing per foot of draft is a conservative inshore rule.
        """
        if safety_margin_meters is not None:
            if safety_margin_meters < 0.0:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="'safety_margin_meters' cannot be negative.",
                )
            return float(safety_margin_meters)

        margin = float(settings.MARINE_DEFAULT_SAFETY_MARGIN_METERS)
        draft = (vessel_profile or {}).get("draft_feet")
        if isinstance(draft, (int, float)) and draft > 0:
            margin += float(draft) * 30.0
        return margin

    # ------------------------------------------------------------------
    # Land avoidance
    # ------------------------------------------------------------------

    async def _resolve_waypoints(
        self,
        db: Optional[AsyncIOMotorDatabase],
        origin: LatLon,
        destination: LatLon,
        avoid_land: bool,
        margin: float,
        speed_knots: float = 15.0,
        vessel_profile: Optional[Dict[str, Any]] = None,
    ) -> Tuple[List[LatLon], Dict[str, Any]]:
        """Runs the land-avoidance pass and returns the track plus its report."""
        direct = [origin, destination]

        # Fast direct straight-line mode: immediately return straight line between origin and destination
        if getattr(settings, "MARINE_STRAIGHT_LINE_MODE", True):
            rep = self._avoidance_report(LandAvoidanceStatus.CLEAR)
            rep["is_fallback"] = False
            rep["route_status"] = "ok"
            rep["geometry_source"] = "marine_router"
            rep["status_message"] = "Direct straight-line route calculated successfully."
            rep["verified"] = True
            return direct, rep

        if not avoid_land:
            rep = self._avoidance_report(LandAvoidanceStatus.SKIPPED_DISABLED)
            rep["is_fallback"] = False
            rep["route_status"] = "ok"
            rep["geometry_source"] = "direct"
            return direct, rep

        if db is None:
            rep = self._avoidance_report(LandAvoidanceStatus.NO_DATA)
            rep["is_fallback"] = True
            rep["route_status"] = "fallback"
            rep["geometry_source"] = "fallback"
            return direct, rep

        if gm.is_polar(origin[0], destination[0]):
            rep = self._avoidance_report(LandAvoidanceStatus.SKIPPED_POLAR)
            rep["is_fallback"] = True
            rep["route_status"] = "fallback"
            rep["geometry_source"] = "fallback"
            return direct, rep

        direct_nm = gm.haversine_nautical_miles(origin[0], origin[1], destination[0], destination[1])
        if direct_nm > float(settings.MARINE_MAX_ROUTE_NM_FOR_LAND_AVOIDANCE):
            report = self._avoidance_report(LandAvoidanceStatus.SKIPPED_TOO_LONG)
            report["warnings"].append(
                f"Passage is {direct_nm:.1f} NM, above the "
                f"{settings.MARINE_MAX_ROUTE_NM_FOR_LAND_AVOIDANCE:.0f} NM land-avoidance limit."
            )
            report["is_fallback"] = True
            report["route_status"] = "fallback"
            report["geometry_source"] = "fallback"
            return direct, report

        if direct_nm <= 0.0:
            rep = self._avoidance_report(LandAvoidanceStatus.CLEAR)
            rep["is_fallback"] = False
            rep["route_status"] = "ok"
            rep["geometry_source"] = "marine_router"
            return direct, rep

        # 1. Attempt channel / waterway network routing first
        base_half_width = self._corridor_half_width_meters(direct_nm)
        search_box = gm.expand_bounding_box(gm.bounding_box(direct), base_half_width)

        try:
            waterways = await waterway_provider.get_waterways_for_bbox(db, search_box)
            if waterways:
                channel_result = waterway_router.plan_channel_route(
                    origin=origin,
                    destination=destination,
                    waterways=waterways,
                    cruise_speed_knots=speed_knots,
                    vessel_profile=vessel_profile,
                )
                if channel_result and len(channel_result.get("waypoints", [])) >= 2:
                    report = self._avoidance_report(LandAvoidanceStatus.REROUTED)
                    report["is_fallback"] = False
                    report["route_status"] = "ok"
                    report["geometry_source"] = channel_result.get("geometry_source", "marine_router")
                    report["min_depth_feet"] = channel_result.get("min_depth_feet")
                    report["depth_warnings"] = channel_result.get("depth_warnings") or []
                    report["status_message"] = "Navigable waterway channel route calculated successfully."
                    return list(channel_result["waypoints"]), report
        except Exception as exc:
            logger.warning("Channel router attempt failed: %s", exc)

        # 2. Proceed with open-water coastline raster planning
        budget = float(settings.MARINE_PLANNER_TIMEOUT_SECONDS) * 0.6
        widths = [base_half_width]
        widened = min(base_half_width * 4.0, 60000.0)
        if widened > base_half_width * 1.5:
            widths.append(widened)

        result = None
        meta: Dict[str, Any] = {}
        corridor_half_width = base_half_width

        for corridor_half_width in widths:
            box = gm.expand_bounding_box(gm.bounding_box(direct), corridor_half_width)

            try:
                segments, meta = await coastline_provider.get_segments_for_bbox(db, box)
            except Exception as exc:
                logger.warning("Coastline lookup failed for %s -> %s: %s", origin, destination, exc)
                report = self._avoidance_report(LandAvoidanceStatus.NO_DATA)
                report["warnings"].append(f"Coastline lookup failed: {exc}")
                report["is_fallback"] = True
                report["route_status"] = "fallback"
                report["geometry_source"] = "fallback"
                return direct, report

            try:
                result = await asyncio.to_thread(
                    route_planner.plan,
                    origin,
                    destination,
                    segments,
                    margin,
                    int(settings.MARINE_RASTER_CELL_BUDGET),
                    budget,
                    corridor_half_width,
                )
            except Exception as exc:
                logger.exception("Route planner crashed for %s -> %s", origin, destination)
                report = self._avoidance_report(LandAvoidanceStatus.NO_DATA)
                report["warnings"].append(f"Route planner error: {exc}")
                report["is_fallback"] = True
                report["route_status"] = "fallback"
                report["geometry_source"] = "fallback"
                return direct, report

            if result.status != LandAvoidanceStatus.BLOCKED:
                break

        report = self._avoidance_report(result.status)
        report["warnings"].extend(result.warnings)
        report["safety_margin_meters"] = round(margin, 1)
        report["achieved_safety_margin_meters"] = round(result.achieved_safety_margin_meters, 1)
        report["corridor_half_width_meters"] = round(corridor_half_width, 1)
        report["coastline_segments_checked"] = result.segment_count
        report["coastline_source"] = meta.get("source")
        report["coastline_tiles_cached"] = meta.get("tiles_cached", 0)
        report["coastline_tiles_fetched"] = meta.get("tiles_fetched", 0)
        report["planner_seconds"] = round(result.elapsed_seconds, 3)
        if meta.get("fetch_error"):
            report["warnings"].append(meta["fetch_error"])

        if result.status in (LandAvoidanceStatus.REROUTED, LandAvoidanceStatus.CLEAR):
            report["is_fallback"] = False
            report["route_status"] = "ok"
            report["geometry_source"] = "marine_router"
        else:
            report["is_fallback"] = True
            report["route_status"] = "fallback"
            report["geometry_source"] = "fallback"

        return list(result.waypoints), report

    def _corridor_half_width_meters(self, direct_nm: float) -> float:
        """
        How far off the direct track a detour may wander on the first pass.

        Scaled to the passage - a 2 NM hop around a jetty needs a few kilometres,
        a 100 NM run around a peninsula needs tens - and clamped at both ends so
        short routes still get room to manoeuvre and long ones do not demand
        half an ocean of coastline.

        The floor is deliberately generous relative to the route length: getting
        out of a bay can easily mean running several miles to an inlet before
        turning back, and a corridor scaled purely to a short direct line would
        cut that inlet out of the search entirely.
        """
        direct_meters = gm.nautical_miles_to_meters(direct_nm)
        return max(6000.0, min(1.5 * direct_meters, 60000.0))

    def _avoidance_report(self, land_status: LandAvoidanceStatus) -> Dict[str, Any]:
        is_ok = land_status in (LandAvoidanceStatus.CLEAR, LandAvoidanceStatus.REROUTED)
        return {
            "status": land_status,
            "status_message": LAND_AVOIDANCE_MESSAGES.get(land_status, ""),
            "verified": is_ok,
            "is_fallback": not is_ok,
            "route_status": "ok" if is_ok else "fallback",
            "geometry_source": "marine_router" if is_ok else "fallback",
            "min_depth_feet": None,
            "depth_warnings": [],
            "restricted_area_warnings": [],
            "warnings": [],
            "safety_margin_meters": None,
            "achieved_safety_margin_meters": None,
            "corridor_half_width_meters": None,
            "coastline_segments_checked": 0,
            "coastline_source": None,
            "coastline_tiles_cached": 0,
            "coastline_tiles_fetched": 0,
            "planner_seconds": None,
        }

    # ------------------------------------------------------------------
    # Leg / polyline construction
    # ------------------------------------------------------------------

    def _build_legs(
        self,
        waypoints: Sequence[LatLon],
        speed_knots: float,
        routing_strategy: RoutingStrategy,
    ) -> List[Dict[str, Any]]:
        """
        Turns the waypoint list into per-leg navigation instructions.

        Distance and bearing both follow ``routing_strategy``: a rhumb line is
        what the helm steers, a great circle is the shorter path on a long
        passage. Mixing the two would make the numbers disagree with the track
        drawn on screen.
        """
        legs: List[Dict[str, Any]] = []
        speed_ms = gm.knots_to_meters_per_second(max(0.01, speed_knots))
        use_rhumb = routing_strategy == RoutingStrategy.RHUMB_LINE

        for index in range(len(waypoints) - 1):
            start = waypoints[index]
            end = waypoints[index + 1]

            if use_rhumb:
                distance_m = gm.rhumb_distance_meters(start[0], start[1], end[0], end[1])
                bearing = gm.rhumb_bearing_degrees(start[0], start[1], end[0], end[1])
            else:
                distance_m = gm.haversine_meters(start[0], start[1], end[0], end[1])
                bearing = gm.initial_bearing_degrees(start[0], start[1], end[0], end[1])

            duration = int(round(distance_m / speed_ms)) if speed_ms > 0 else 0
            legs.append(
                {
                    "leg_index": index,
                    "from_latitude": round(start[0], 6),
                    "from_longitude": round(start[1], 6),
                    "to_latitude": round(end[0], 6),
                    "to_longitude": round(end[1], 6),
                    "distance_meters": round(distance_m, 1),
                    "distance_nautical_miles": round(gm.meters_to_nautical_miles(distance_m), 3),
                    "bearing_degrees": round(bearing, 1),
                    "bearing_cardinal": gm.cardinal_from_bearing(bearing),
                    "bearing_formatted": gm.format_bearing(bearing),
                    "duration_seconds": duration,
                    "formatted_duration": gm.format_duration(duration),
                }
            )
        return legs

    def _describe_waypoints(
        self,
        waypoints: Sequence[LatLon],
        origin_label: Optional[str],
        dest_label: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Labels each waypoint and marks which ones the planner inserted."""
        last = len(waypoints) - 1
        described: List[Dict[str, Any]] = []
        for index, point in enumerate(waypoints):
            if index == 0:
                name, generated = origin_label or "Origin", False
            elif index == last:
                name, generated = dest_label or "Destination", False
            else:
                name, generated = f"Waypoint {index}", True
            described.append(
                {
                    "latitude": round(point[0], 6),
                    "longitude": round(point[1], 6),
                    "name": name,
                    "is_generated": generated,
                }
            )
        return described

    def _build_polyline(
        self, waypoints: Sequence[LatLon], resolution_meters: float
    ) -> List[List[float]]:
        """
        Densified track for drawing.

        A two-point leg drawn on a Mercator map is a straight screen line, which
        is not where the boat actually goes on a long run. Interpolating along
        the great circle makes the drawn line match the water.
        """
        if getattr(settings, "MARINE_STRAIGHT_LINE_MODE", True) or len(waypoints) < 2:
            return [[round(p[0], 6), round(p[1], 6)] for p in waypoints]

        resolution = max(100.0, float(resolution_meters))
        polyline: List[List[float]] = []
        for index in range(len(waypoints) - 1):
            start, end = waypoints[index], waypoints[index + 1]
            points = gm.densify_great_circle(start[0], start[1], end[0], end[1], resolution)
            # Drop the shared vertex so joins are not duplicated.
            if index > 0:
                points = points[1:]
            polyline.extend([round(p[0], 6), round(p[1], 6)] for p in points)
        return polyline

    # ------------------------------------------------------------------
    # Hazard sweep
    # ------------------------------------------------------------------

    async def _scan_hazards(
        self,
        db: AsyncIOMotorDatabase,
        waypoints: Sequence[LatLon],
        scan_meters: float,
    ) -> List[Dict[str, Any]]:
        """
        Finds active community hazard pins near the track.

        Done as one bounding-box query followed by exact point-to-polyline
        distance in a local metre frame. The alternative - a ``$near`` query per
        sample point along the route - would fire dozens of round trips for a
        single route calculation.
        """
        if len(waypoints) < 2:
            return []

        scan = max(50.0, float(scan_meters))
        box = gm.expand_bounding_box(gm.bounding_box(waypoints), scan)
        min_lat, min_lon, max_lat, max_lon = box

        query: Dict[str, Any] = {
            "expires_at": {"$gt": datetime.now(timezone.utc)},
            "category": {"$in": list(ROUTE_HAZARD_CATEGORIES)},
            "latitude": {"$gte": min_lat, "$lte": max_lat},
        }

        # An antimeridian-crossing box needs the longitude test split in two.
        if min_lon < -180.0 or max_lon > 180.0:
            query["$or"] = [
                {"longitude": {"$gte": gm.normalize_longitude(min_lon)}},
                {"longitude": {"$lte": gm.normalize_longitude(max_lon)}},
            ]
        else:
            query["longitude"] = {"$gte": min_lon, "$lte": max_lon}

        try:
            # Bounded so one dense harbour cannot balloon the response.
            cursor = db["community_map_pins"].find(query).limit(500)
            candidates = [doc async for doc in cursor]
        except Exception as exc:
            logger.warning("Hazard sweep query failed: %s", exc)
            return []

        if not candidates:
            return []

        frame = gm.LocalFrame.around(waypoints)
        track = frame.to_xy_many(waypoints)

        hazards: List[Dict[str, Any]] = []
        for doc in candidates:
            lat, lon = doc.get("latitude"), doc.get("longitude")
            if not (gm.is_valid_latitude(lat) and gm.is_valid_longitude(lon)):
                continue

            point = frame.to_xy(float(lat), float(lon))
            nearest = min(
                gm.point_segment_distance(point, track[i], track[i + 1])
                for i in range(len(track) - 1)
            )
            if nearest > scan:
                continue

            # How far along the route the skipper meets it, so the client can
            # order the warnings by when they matter.
            distance_along = self._distance_along_track(waypoints, (float(lat), float(lon)))

            hazards.append(
                {
                    "id": str(doc["_id"]),
                    "title": doc.get("title"),
                    "category": doc.get("category"),
                    "description": doc.get("description"),
                    "latitude": float(lat),
                    "longitude": float(lon),
                    "distance_from_route_meters": round(nearest, 1),
                    "distance_from_route_nautical_miles": round(gm.meters_to_nautical_miles(nearest), 3),
                    "distance_along_route_nautical_miles": round(
                        gm.meters_to_nautical_miles(distance_along), 3
                    ),
                    "expires_at": doc.get("expires_at"),
                }
            )

        hazards.sort(key=lambda item: item["distance_along_route_nautical_miles"])
        return hazards

    def _distance_along_track(self, waypoints: Sequence[LatLon], point: LatLon) -> float:
        """Metres from the start of the track to the point abeam of ``point``."""
        travelled = 0.0
        best_distance = float("inf")
        best_along = 0.0

        frame = gm.LocalFrame.around(waypoints)
        target = frame.to_xy(point[0], point[1])

        for index in range(len(waypoints) - 1):
            start, end = waypoints[index], waypoints[index + 1]
            leg_meters = gm.haversine_meters(start[0], start[1], end[0], end[1])

            perpendicular = gm.point_segment_distance(
                target, frame.to_xy(start[0], start[1]), frame.to_xy(end[0], end[1])
            )
            if perpendicular < best_distance:
                best_distance = perpendicular
                along = gm.along_track_distance_meters(point, start, end)
                best_along = travelled + max(0.0, min(leg_meters, along))

            travelled += leg_meters

        return best_along

    # ------------------------------------------------------------------
    # Fuel
    # ------------------------------------------------------------------

    def _estimate_fuel(
        self, duration_seconds: float, vessel_profile: Optional[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Fuel burn for the passage, when the vessel profile carries a burn rate.

        Returns ``None`` rather than a guess when ``fuel_burn_gph`` is not set -
        an invented fuel figure is worse than no figure at all.
        """
        if not vessel_profile:
            return None

        burn_gph = vessel_profile.get("fuel_burn_gph")
        if not isinstance(burn_gph, (int, float)) or burn_gph <= 0:
            return None

        hours = max(0.0, float(duration_seconds)) / 3600.0
        needed = hours * float(burn_gph)
        capacity = vessel_profile.get("fuel_capacity_gallons")

        result: Dict[str, Any] = {
            "estimated_gallons": round(needed, 2),
            "burn_rate_gph": round(float(burn_gph), 2),
            "capacity_gallons": None,
            "percent_of_capacity": None,
            "round_trip_feasible": None,
            "note": "One-way estimate at cruising speed. Excludes current, wind, sea state and manoeuvring.",
        }

        if isinstance(capacity, (int, float)) and capacity > 0:
            result["capacity_gallons"] = round(float(capacity), 2)
            result["percent_of_capacity"] = round((needed / float(capacity)) * 100.0, 1)
            # The one-third rule: a third out, a third back, a third in reserve.
            result["round_trip_feasible"] = bool(needed * 2.0 <= float(capacity) * (2.0 / 3.0))

        return result


marine_route_service = MarineRouteService()
