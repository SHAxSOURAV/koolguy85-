"""
Per-fix navigation maths.

Everything here is a pure function of a GPS fix, the frozen track and the
session's stored state - no database, no sockets. That keeps the part of live
navigation that is easy to get subtly wrong (cross-track error signs, stale
timestamps, implausible speeds) testable on its own.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Sequence, Tuple

from app.core import geo_math as gm
from app.core.config import settings

LatLon = Tuple[float, float]


def normalise_fix_time(recorded_at: Optional[datetime], now: datetime) -> datetime:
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

def assess_fix(
previous: Dict[str, Any], position: LatLon, fix_time: datetime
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


def compute_progress(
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
