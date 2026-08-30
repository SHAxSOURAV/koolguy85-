"""
Live marine navigation sessions.

A session is "I am under way on this route, right now". The mobile app starts
one, then posts a GPS fix every few seconds; each fix comes back with everything
the running-navigation screen shows:

* distance and bearing to the next waypoint,
* **cross-track error** - how far the boat has drifted off the drawn track,
* distance remaining and a live ETA,
* automatic waypoint advance and arrival detection,
* hazard pins lying ahead on the remaining track.

Events are also pushed over the existing WebSocket manager so a second device -
or a chartplotter tab left open - stays in step without polling.

The session holds a **frozen copy** of the waypoints. Deleting or recalculating
the saved route it came from cannot change the track under a boat that is
already running it.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core import geo_math as gm
from app.core.config import settings
from app.models.marine import NavigationSessionStatus
from app.services.marine_route_service import (
    DEFAULT_HAZARD_SCAN_METERS,
    marine_route_service,
)
from app.services.saved_route_service import saved_route_service
from app.services.vessel_service import vessel_service

logger = logging.getLogger("marine.navigation")

SESSION_COLLECTION = "navigation_sessions"
LatLon = Tuple[float, float]

# WebSocket event names, all delivered to the skipper's personal channel.
EVENT_PROGRESS = "navigation_progress"
EVENT_OFF_ROUTE = "navigation_off_route"
EVENT_BACK_ON_ROUTE = "navigation_back_on_route"
EVENT_WAYPOINT_REACHED = "navigation_waypoint_reached"
EVENT_ARRIVED = "navigation_arrived"
EVENT_HAZARD_AHEAD = "navigation_hazard_ahead"

# Only sweep for hazards this far ahead; a warning about something 40 NM away is
# noise, not navigation.
HAZARD_LOOKAHEAD_NAUTICAL_MILES = 5.0


class NavigationService:
    """Session lifecycle and per-fix progress calculation."""

    def __init__(self) -> None:
        self._indexes_ready = False

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        if self._indexes_ready:
            return
        try:
            col = db[SESSION_COLLECTION]
            await col.create_index([("user_id", 1), ("status", 1)])
            await col.create_index([("user_id", 1), ("started_at", -1)])
            self._indexes_ready = True
        except Exception as exc:
            logger.warning("Navigation session index creation notice: %s", exc)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _object_id(self, session_id: str) -> ObjectId:
        try:
            return ObjectId(session_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid session ID format."
            )

    async def _load_owned(
        self, db: AsyncIOMotorDatabase, user: dict, session_id: str
    ) -> Dict[str, Any]:
        doc = await db[SESSION_COLLECTION].find_one({"_id": self._object_id(session_id)})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Navigation session not found."
            )
        if str(doc.get("user_id")) != str(user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This navigation session belongs to another user.",
            )
        return doc

    def _track(self, doc: Dict[str, Any]) -> List[LatLon]:
        """Extracts the frozen waypoint list as ``(lat, lon)`` tuples."""
        track: List[LatLon] = []
        for point in doc.get("waypoints") or []:
            lat, lon = point.get("latitude"), point.get("longitude")
            if gm.is_valid_latitude(lat) and gm.is_valid_longitude(lon):
                track.append((float(lat), float(lon)))
        return track

    async def _emit(self, user_id: str, frame: Dict[str, Any]) -> None:
        """
        Pushes a WebSocket frame, never letting a socket problem break the HTTP
        response - the fix has already been recorded by the time we get here.
        """
        try:
            from app.core.websocket import ws_manager
            if ws_manager.is_user_connected(user_id):
                await ws_manager.send_personal_message(frame, user_id)
        except Exception as exc:
            logger.warning("Navigation WebSocket emit failed for user %s: %s", user_id, exc)

    # ------------------------------------------------------------------
    # Start
    # ------------------------------------------------------------------

    async def start_session(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        saved_route_id: Optional[str] = None,
        origin_lat: Optional[float] = None,
        origin_lng: Optional[float] = None,
        dest_lat: Optional[float] = None,
        dest_lng: Optional[float] = None,
        vessel_profile_id: Optional[str] = None,
        arrival_radius_meters: Optional[float] = None,
        off_route_threshold_meters: Optional[float] = None,
        avoid_land: bool = True,
        replace_active: bool = False,
    ) -> Dict[str, Any]:
        """
        Begins a passage, either from a saved route or from a fresh
        origin/destination pair.

        A user may run only one session at a time. Starting a second returns
        409 with the existing session's ID unless ``replace_active`` is set,
        which is the explicit "yes, abandon that one" signal.
        """
        await self.ensure_indexes(db)
        user_id = str(user["_id"])
        col = db[SESSION_COLLECTION]

        existing = await col.find_one(
            {"user_id": user_id, "status": NavigationSessionStatus.ACTIVE.value}
        )
        if existing:
            if not replace_active:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"A navigation session is already running (id {existing['_id']}). "
                        "End it first, or resend with replace_active=true to abandon it."
                    ),
                )
            await col.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "status": NavigationSessionStatus.CANCELLED.value,
                        "ended_at": datetime.now(timezone.utc),
                        "updated_at": datetime.now(timezone.utc),
                    }
                },
            )

        vessel = await vessel_service.resolve_vessel(db, user, vessel_profile_id)
        route_object_id: Optional[ObjectId] = None
        land_avoidance: Dict[str, Any]

        if saved_route_id:
            route_doc = await saved_route_service._load_owned(db, user, saved_route_id)
            route_object_id = route_doc["_id"]
            track = self._track(route_doc)
            if len(track) < 2:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="That saved route does not contain a usable track.",
                )
            waypoints = route_doc.get("waypoints") or []
            speed_knots = route_doc.get("cruise_speed_knots") or (
                (vessel or {}).get("cruise_speed_knots")
                or settings.MARINE_DEFAULT_CRUISE_SPEED_KNOTS
            )
            land_avoidance = {
                "status": route_doc.get("land_avoidance_status"),
                "verified": bool(route_doc.get("land_avoidance_verified", False)),
                "status_message": "Land-avoidance verdict carried over from the saved route.",
            }
        else:
            missing = [
                name
                for name, value in (
                    ("origin_lat", origin_lat), ("origin_lng", origin_lng),
                    ("dest_lat", dest_lat), ("dest_lng", dest_lng),
                )
                if value is None
            ]
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "Provide either 'saved_route_id', or all of origin_lat, origin_lng, "
                        f"dest_lat and dest_lng. Missing: {', '.join(missing)}."
                    ),
                )

            calculated = await marine_route_service.calculate_route(
                db=db,
                origin_lat=origin_lat,
                origin_lng=origin_lng,
                dest_lat=dest_lat,
                dest_lng=dest_lng,
                vessel_profile=vessel,
                avoid_land=avoid_land,
                include_hazards=False,
            )
            waypoints = calculated["waypoint_details"]
            track = [(p["latitude"], p["longitude"]) for p in waypoints]
            speed_knots = calculated["cruise_speed_knots"]
            land_avoidance = {
                "status": calculated["land_avoidance"]["status"].value,
                "verified": calculated["land_avoidance"]["verified"],
                "status_message": calculated["land_avoidance"]["status_message"],
            }

        total_meters = gm.path_length_meters(track)
        now = datetime.now(timezone.utc)

        document = {
            "user_id": user_id,
            "saved_route_id": str(route_object_id) if route_object_id else None,
            "vessel_profile_id": (vessel or {}).get("id"),
            "status": NavigationSessionStatus.ACTIVE.value,
            "waypoints": waypoints,
            "cruise_speed_knots": float(speed_knots),
            "arrival_radius_meters": float(
                arrival_radius_meters
                if arrival_radius_meters is not None
                else settings.MARINE_DEFAULT_ARRIVAL_RADIUS_METERS
            ),
            "off_route_threshold_meters": float(
                off_route_threshold_meters
                if off_route_threshold_meters is not None
                else settings.MARINE_DEFAULT_OFF_ROUTE_METERS
            ),
            "current_leg_index": 0,
            "total_distance_nautical_miles": round(gm.meters_to_nautical_miles(total_meters), 3),
            "distance_remaining_nautical_miles": round(gm.meters_to_nautical_miles(total_meters), 3),
            "distance_travelled_nautical_miles": 0.0,
            "last_position": None,
            "max_speed_knots_observed": None,
            "position_count": 0,
            "is_off_route": False,
            "land_avoidance": land_avoidance,
            "started_at": now,
            "ended_at": None,
            "updated_at": now,
        }

        result = await col.insert_one(document)
        document["_id"] = result.inserted_id

        if route_object_id is not None:
            await saved_route_service.mark_used(db, route_object_id)

        return self._format_session(document)

    # ------------------------------------------------------------------
    # Position fix
    # ------------------------------------------------------------------

    async def record_position(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        session_id: str,
        latitude: float,
        longitude: float,
        speed_knots: Optional[float] = None,
        heading_degrees: Optional[float] = None,
        accuracy_meters: Optional[float] = None,
        recorded_at: Optional[datetime] = None,
        include_hazards: bool = True,
    ) -> Dict[str, Any]:
        """
        Records a GPS fix and returns live progress.

        This is the hot path - a boat under way posts one of these every few
        seconds - so it does exactly one read, one write, and at most one hazard
        query.
        """
        if not gm.is_valid_latitude(latitude) or not gm.is_valid_longitude(longitude):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid GPS fix (latitude {latitude!r}, longitude {longitude!r}).",
            )

        doc = await self._load_owned(db, user, session_id)
        if doc.get("status") != NavigationSessionStatus.ACTIVE.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"This session is already '{doc.get('status')}' and accepts no more fixes.",
            )

        track = self._track(doc)
        if len(track) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="This session has no usable track.",
            )

        user_id = str(user["_id"])
        position: LatLon = (float(latitude), gm.normalize_longitude(longitude))
        now = datetime.now(timezone.utc)
        fix_time = self._normalise_fix_time(recorded_at, now)

        previous = doc.get("last_position") or {}
        stale, anomaly, travelled_meters = self._assess_fix(previous, position, fix_time)

        if stale:
            # An out-of-order fix must not rewind progress or corrupt the
            # distance total; report current state and move on. The response
            # still has to be complete - the client parses the same shape
            # whether or not the fix was used.
            state = self._compute_progress(doc, track, position, speed_knots)
            state.update(
                {
                    "session_id": str(doc["_id"]),
                    "status": doc.get("status"),
                    "position_accepted": False,
                    "position_rejected_reason": (
                        "This fix is older than the last one recorded and was ignored."
                    ),
                    "gps_anomaly": False,
                    "distance_travelled_nautical_miles": float(
                        doc.get("distance_travelled_nautical_miles", 0.0) or 0.0
                    ),
                    "position_count": int(doc.get("position_count", 0)),
                    "waypoints_reached": [],
                    "hazards_ahead": [],
                    "recorded_at": fix_time,
                }
            )
            return state

        # --- Advance through any waypoints now behind us -------------------
        leg_index = int(doc.get("current_leg_index", 0))
        arrival_radius = float(doc.get("arrival_radius_meters", 100.0))
        off_route_limit = float(doc.get("off_route_threshold_meters", 250.0))
        reached: List[Dict[str, Any]] = []

        # A fix we do not believe must never move the boat along the route. A
        # single GPS glitch projecting far past the last waypoint would
        # otherwise "arrive" the skipper and close the session mid-passage.
        while not anomaly and leg_index < len(track) - 1:
            target = track[leg_index + 1]
            to_target = gm.haversine_meters(position[0], position[1], target[0], target[1])
            leg_length = gm.haversine_meters(
                track[leg_index][0], track[leg_index][1], target[0], target[1]
            )
            along = gm.along_track_distance_meters(position, track[leg_index], target)
            abeam = abs(gm.cross_track_distance_meters(position, track[leg_index], target))

            # Close enough to the mark counts as reaching it.
            at_waypoint = to_target <= arrival_radius
            # So does being clearly past it - a boat that cuts a corner at speed
            # can miss the arrival circle entirely. But only when it is still
            # near the track: a position far off to one side projects past the
            # waypoint too, and that is a detour, not an arrival.
            overshot = (
                along > leg_length + arrival_radius
                and abeam <= max(off_route_limit, arrival_radius * 5.0)
            )

            if at_waypoint or overshot:
                waypoint_meta = doc.get("waypoints") or []
                reached.append(
                    {
                        "waypoint_index": leg_index + 1,
                        "name": (
                            waypoint_meta[leg_index + 1].get("name")
                            if len(waypoint_meta) > leg_index + 1 else None
                        ),
                        "latitude": target[0],
                        "longitude": target[1],
                    }
                )
                leg_index += 1
            else:
                break

        arrived = leg_index >= len(track) - 1
        doc["current_leg_index"] = min(leg_index, max(0, len(track) - 2))

        state = self._compute_progress(doc, track, position, speed_knots)

        # --- Off-route transition ----------------------------------------
        threshold = float(doc.get("off_route_threshold_meters", 250.0))
        was_off_route = bool(doc.get("is_off_route", False))
        is_off_route = abs(state["cross_track_error_meters"]) > threshold
        state["is_off_route"] = is_off_route

        # --- Persist ------------------------------------------------------
        travelled_nm = float(doc.get("distance_travelled_nautical_miles", 0.0) or 0.0)
        if not anomaly:
            travelled_nm += gm.meters_to_nautical_miles(travelled_meters)

        observed_max = doc.get("max_speed_knots_observed")
        if isinstance(speed_knots, (int, float)) and speed_knots >= 0:
            observed_max = max(float(speed_knots), float(observed_max or 0.0))

        new_status = (
            NavigationSessionStatus.ARRIVED.value if arrived
            else NavigationSessionStatus.ACTIVE.value
        )
        updates: Dict[str, Any] = {
            "current_leg_index": doc["current_leg_index"],
            "distance_remaining_nautical_miles": state["distance_remaining_nautical_miles"],
            "distance_travelled_nautical_miles": round(travelled_nm, 3),
            "max_speed_knots_observed": observed_max,
            "is_off_route": is_off_route,
            "position_count": int(doc.get("position_count", 0)) + 1,
            "status": new_status,
            "updated_at": now,
        }

        # An implausible fix is shown to the user but never becomes the
        # reference point. Storing a glitch would make the *next* perfectly
        # good fix look like a glitch too - the classic rubber-banding where
        # one bad reading poisons the rest of the passage. Keeping the last
        # trusted position also lets the session heal itself: as time passes,
        # the implied speed to the real position falls back into plausible
        # range on its own.
        if not anomaly:
            updates["last_position"] = {
                "latitude": position[0],
                "longitude": position[1],
                "speed_knots": float(speed_knots) if speed_knots is not None else None,
                "heading_degrees": float(heading_degrees) if heading_degrees is not None else None,
                "accuracy_meters": float(accuracy_meters) if accuracy_meters is not None else None,
                "recorded_at": fix_time,
            }
        if arrived:
            updates["ended_at"] = now

        try:
            await db[SESSION_COLLECTION].update_one({"_id": doc["_id"]}, {"$set": updates})
        except Exception as exc:
            logger.exception("Failed to persist navigation fix for session %s", session_id)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Could not record the position fix: {exc}",
            )

        # --- Hazards ahead -------------------------------------------------
        hazards: List[Dict[str, Any]] = []
        if include_hazards and not arrived:
            hazards = await self._hazards_ahead(db, track, doc["current_leg_index"], position)

        # --- Assemble the response ----------------------------------------
        state.update(
            {
                "session_id": str(doc["_id"]),
                "status": new_status,
                "position_accepted": True,
                "position_rejected_reason": None,
                "gps_anomaly": anomaly,
                "distance_travelled_nautical_miles": round(travelled_nm, 3),
                "position_count": updates["position_count"],
                "waypoints_reached": reached,
                "hazards_ahead": hazards,
                "recorded_at": fix_time,
            }
        )
        if anomaly:
            state["position_rejected_reason"] = (
                "Fix accepted, but the implied speed was impossibly high, so it was excluded "
                "from the distance-travelled total."
            )

        await self._emit_events(
            user_id=user_id,
            session_id=str(doc["_id"]),
            state=state,
            reached=reached,
            arrived=arrived,
            was_off_route=was_off_route,
            is_off_route=is_off_route,
            hazards=hazards,
        )
        return state

    def _normalise_fix_time(self, recorded_at: Optional[datetime], now: datetime) -> datetime:
        """
        Coerces a client timestamp to aware UTC, refusing anything in the future.

        Phone clocks are routinely wrong; a fix stamped tomorrow would freeze
        every later fix out as "stale".
        """
        if recorded_at is None:
            return now
        stamped = recorded_at
        if stamped.tzinfo is None:
            stamped = stamped.replace(tzinfo=timezone.utc)
        return now if stamped > now else stamped

    def _assess_fix(
        self, previous: Dict[str, Any], position: LatLon, fix_time: datetime
    ) -> Tuple[bool, bool, float]:
        """
        Compares a fix against the previous one.

        Returns ``(is_stale, is_anomaly, travelled_meters)``. An "anomaly" is a
        fix implying a speed no boat can make - a GPS glitch or a tunnel exit -
        which is kept for display but excluded from the distance total.
        """
        if not previous:
            return False, False, 0.0

        previous_time = previous.get("recorded_at")
        if isinstance(previous_time, datetime):
            if previous_time.tzinfo is None:
                previous_time = previous_time.replace(tzinfo=timezone.utc)
            if fix_time < previous_time:
                return True, False, 0.0
            elapsed = max(0.0, (fix_time - previous_time).total_seconds())
        else:
            elapsed = 0.0

        prev_lat, prev_lon = previous.get("latitude"), previous.get("longitude")
        if not (gm.is_valid_latitude(prev_lat) and gm.is_valid_longitude(prev_lon)):
            return False, False, 0.0

        travelled = gm.haversine_meters(float(prev_lat), float(prev_lon), position[0], position[1])

        anomaly = False
        if elapsed > 0.5:
            implied_knots = gm.meters_to_nautical_miles(travelled) / (elapsed / 3600.0)
            anomaly = implied_knots > float(settings.MARINE_MAX_PLAUSIBLE_SPEED_KNOTS)

        return False, anomaly, travelled

    # ------------------------------------------------------------------
    # Progress maths
    # ------------------------------------------------------------------

    def _compute_progress(
        self,
        doc: Dict[str, Any],
        track: Sequence[LatLon],
        position: LatLon,
        speed_knots: Optional[float],
    ) -> Dict[str, Any]:
        """Everything the running-navigation screen displays for one fix."""
        leg_index = min(int(doc.get("current_leg_index", 0)), max(0, len(track) - 2))
        leg_start = track[leg_index]
        leg_end = track[leg_index + 1]

        to_waypoint = gm.haversine_meters(position[0], position[1], leg_end[0], leg_end[1])
        bearing_to_waypoint = gm.rhumb_bearing_degrees(
            position[0], position[1], leg_end[0], leg_end[1]
        )
        cross_track = gm.cross_track_distance_meters(position, leg_start, leg_end)

        # Remaining = the rest of this leg, plus every leg still untouched.
        remaining_meters = to_waypoint + sum(
            gm.haversine_meters(track[i][0], track[i][1], track[i + 1][0], track[i + 1][1])
            for i in range(leg_index + 1, len(track) - 1)
        )

        # Prefer the boat's actual speed over the planned cruise: an ETA based
        # on how fast it is really going is the one a skipper can trust.
        cruise = float(doc.get("cruise_speed_knots") or settings.MARINE_DEFAULT_CRUISE_SPEED_KNOTS)
        effective_knots = cruise
        speed_source = "vessel_cruise_speed"
        if isinstance(speed_knots, (int, float)) and speed_knots > 0.5:
            effective_knots = float(speed_knots)
            speed_source = "observed_speed_over_ground"

        speed_ms = gm.knots_to_meters_per_second(max(0.01, effective_knots))
        eta_seconds = int(round(remaining_meters / speed_ms)) if speed_ms > 0 else 0
        now = datetime.now(timezone.utc)

        total_nm = float(doc.get("total_distance_nautical_miles", 0.0) or 0.0)
        remaining_nm = gm.meters_to_nautical_miles(remaining_meters)
        progress_percent = (
            round(max(0.0, min(100.0, (1.0 - (remaining_nm / total_nm)) * 100.0)), 1)
            if total_nm > 0 else 0.0
        )

        waypoints = doc.get("waypoints") or []
        next_name = (
            waypoints[leg_index + 1].get("name")
            if len(waypoints) > leg_index + 1 else None
        )

        return {
            "latitude": position[0],
            "longitude": position[1],
            "current_leg_index": leg_index,
            "total_legs": max(1, len(track) - 1),
            "next_waypoint_index": leg_index + 1,
            "next_waypoint_name": next_name,
            "next_waypoint_latitude": leg_end[0],
            "next_waypoint_longitude": leg_end[1],
            "distance_to_next_waypoint_meters": round(to_waypoint, 1),
            "distance_to_next_waypoint_nautical_miles": round(
                gm.meters_to_nautical_miles(to_waypoint), 3
            ),
            "bearing_to_next_waypoint_degrees": round(bearing_to_waypoint, 1),
            "bearing_to_next_waypoint_cardinal": gm.cardinal_from_bearing(bearing_to_waypoint),
            "bearing_to_next_waypoint_formatted": gm.format_bearing(bearing_to_waypoint),
            # Negative = boat is left of track, positive = right of track.
            "cross_track_error_meters": round(cross_track, 1),
            "cross_track_error_side": "left" if cross_track < 0 else "right",
            "distance_remaining_nautical_miles": round(remaining_nm, 3),
            "distance_remaining_meters": round(remaining_meters, 1),
            "progress_percent": progress_percent,
            "eta_seconds": eta_seconds,
            "formatted_eta": gm.format_duration(eta_seconds),
            "eta_utc": now + timedelta(seconds=eta_seconds),
            "speed_knots": float(speed_knots) if speed_knots is not None else None,
            "eta_speed_knots": round(effective_knots, 2),
            "eta_speed_source": speed_source,
            "is_off_route": bool(doc.get("is_off_route", False)),
        }

    # ------------------------------------------------------------------
    # Hazards
    # ------------------------------------------------------------------

    async def _hazards_ahead(
        self,
        db: AsyncIOMotorDatabase,
        track: Sequence[LatLon],
        leg_index: int,
        position: LatLon,
    ) -> List[Dict[str, Any]]:
        """
        Hazards on the water still in front of the boat.

        The sweep runs over the remaining track only, starting from the boat's
        current position, so a pin already passed stops being reported.
        """
        remaining: List[LatLon] = [position] + list(track[leg_index + 1:])
        if len(remaining) < 2:
            return []

        try:
            hazards = await marine_route_service._scan_hazards(
                db, remaining, DEFAULT_HAZARD_SCAN_METERS
            )
        except Exception as exc:
            logger.warning("Hazard look-ahead failed: %s", exc)
            return []

        return [
            hazard for hazard in hazards
            if hazard["distance_along_route_nautical_miles"] <= HAZARD_LOOKAHEAD_NAUTICAL_MILES
        ]

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    async def _emit_events(
        self,
        user_id: str,
        session_id: str,
        state: Dict[str, Any],
        reached: List[Dict[str, Any]],
        arrived: bool,
        was_off_route: bool,
        is_off_route: bool,
        hazards: List[Dict[str, Any]],
    ) -> None:
        """
        Pushes the WebSocket frames for this fix.

        Off-route and back-on-route fire only on the *transition*, not on every
        fix, so a boat holding station 300 m off track does not spam the helm
        with a warning every three seconds.
        """
        base = {"session_id": session_id, "timestamp": datetime.now(timezone.utc).isoformat()}

        for waypoint in reached:
            await self._emit(user_id, {"event": EVENT_WAYPOINT_REACHED, **base, "waypoint": waypoint})

        if arrived:
            await self._emit(
                user_id,
                {
                    "event": EVENT_ARRIVED,
                    **base,
                    "message": "You have arrived at your destination.",
                },
            )
            return

        if is_off_route and not was_off_route:
            await self._emit(
                user_id,
                {
                    "event": EVENT_OFF_ROUTE,
                    **base,
                    "cross_track_error_meters": state["cross_track_error_meters"],
                    "side": state["cross_track_error_side"],
                    "message": (
                        f"Off track by {abs(state['cross_track_error_meters']):.0f} m "
                        f"to the {state['cross_track_error_side']}."
                    ),
                },
            )
        elif was_off_route and not is_off_route:
            await self._emit(
                user_id, {"event": EVENT_BACK_ON_ROUTE, **base, "message": "Back on track."}
            )

        for hazard in hazards[:3]:
            await self._emit(user_id, {"event": EVENT_HAZARD_AHEAD, **base, "hazard": hazard})

        await self._emit(
            user_id,
            {
                "event": EVENT_PROGRESS,
                **base,
                "distance_remaining_nautical_miles": state["distance_remaining_nautical_miles"],
                "bearing_to_next_waypoint_degrees": state["bearing_to_next_waypoint_degrees"],
                "cross_track_error_meters": state["cross_track_error_meters"],
                "formatted_eta": state["formatted_eta"],
                "progress_percent": state["progress_percent"],
            },
        )

    # ------------------------------------------------------------------
    # Read / end
    # ------------------------------------------------------------------

    def _format_session(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "user_id": str(doc.get("user_id")),
            "saved_route_id": doc.get("saved_route_id"),
            "vessel_profile_id": doc.get("vessel_profile_id"),
            "status": doc.get("status"),
            "waypoints": doc.get("waypoints") or [],
            "cruise_speed_knots": doc.get("cruise_speed_knots"),
            "arrival_radius_meters": doc.get("arrival_radius_meters"),
            "off_route_threshold_meters": doc.get("off_route_threshold_meters"),
            "current_leg_index": doc.get("current_leg_index", 0),
            "total_distance_nautical_miles": doc.get("total_distance_nautical_miles", 0.0),
            "distance_remaining_nautical_miles": doc.get("distance_remaining_nautical_miles", 0.0),
            "distance_travelled_nautical_miles": doc.get("distance_travelled_nautical_miles", 0.0),
            "max_speed_knots_observed": doc.get("max_speed_knots_observed"),
            "position_count": doc.get("position_count", 0),
            "is_off_route": bool(doc.get("is_off_route", False)),
            "last_position": doc.get("last_position"),
            "land_avoidance": doc.get("land_avoidance"),
            "started_at": doc.get("started_at"),
            "ended_at": doc.get("ended_at"),
            "updated_at": doc.get("updated_at"),
        }

    async def get_active_session(
        self, db: AsyncIOMotorDatabase, user: dict
    ) -> Optional[Dict[str, Any]]:
        await self.ensure_indexes(db)
        doc = await db[SESSION_COLLECTION].find_one(
            {"user_id": str(user["_id"]), "status": NavigationSessionStatus.ACTIVE.value}
        )
        return self._format_session(doc) if doc else None

    async def get_session(
        self, db: AsyncIOMotorDatabase, user: dict, session_id: str
    ) -> Dict[str, Any]:
        return self._format_session(await self._load_owned(db, user, session_id))

    async def list_sessions(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        session_status: Optional[NavigationSessionStatus] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        await self.ensure_indexes(db)
        col = db[SESSION_COLLECTION]

        query: Dict[str, Any] = {"user_id": str(user["_id"])}
        if session_status is not None:
            query["status"] = session_status.value

        total = await col.count_documents(query)

        size = max(1, min(100, size))
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = col.find(query).sort("started_at", -1).skip(skip).limit(size)
        items = [self._format_session(doc) async for doc in cursor]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": (skip + len(items)) < total,
        }

    async def end_session(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        session_id: str,
        cancelled: bool = False,
    ) -> Dict[str, Any]:
        """
        Closes a session. ``cancelled`` records that the passage was abandoned
        rather than completed, which keeps the trip history honest.
        """
        doc = await self._load_owned(db, user, session_id)

        if doc.get("status") != NavigationSessionStatus.ACTIVE.value:
            # Already closed - return it as-is rather than erroring, so a
            # retried request from a flaky connection is harmless.
            return self._format_session(doc)

        now = datetime.now(timezone.utc)
        new_status = (
            NavigationSessionStatus.CANCELLED.value if cancelled
            else NavigationSessionStatus.COMPLETED.value
        )
        updates = {"status": new_status, "ended_at": now, "updated_at": now}
        await db[SESSION_COLLECTION].update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)

        await self._emit(
            str(user["_id"]),
            {
                "event": EVENT_ARRIVED if not cancelled else "navigation_cancelled",
                "session_id": str(doc["_id"]),
                "timestamp": now.isoformat(),
                "message": "Navigation cancelled." if cancelled else "Navigation ended.",
            },
        )
        return self._format_session(doc)


navigation_service = NavigationService()
