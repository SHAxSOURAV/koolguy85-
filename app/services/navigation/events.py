"""
WebSocket events pushed to a skipper under way.

Frames go to the user's personal channel via the shared
:mod:`app.core.websocket` manager, so a second device - or a chart tab left
open - stays in step without polling.

A socket problem must never break the HTTP response: by the time these run the
GPS fix has already been recorded, and losing a notification is far less bad
than losing the fix.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

logger = logging.getLogger("marine.navigation.events")

# Event names, all delivered to the skipper's personal channel.
EVENT_PROGRESS = "navigation_progress"
EVENT_OFF_ROUTE = "navigation_off_route"
EVENT_BACK_ON_ROUTE = "navigation_back_on_route"
EVENT_WAYPOINT_REACHED = "navigation_waypoint_reached"
EVENT_ARRIVED = "navigation_arrived"
EVENT_HAZARD_AHEAD = "navigation_hazard_ahead"
EVENT_CANCELLED = "navigation_cancelled"


async def emit(user_id: str, frame: Dict[str, Any]) -> None:
    """
    Pushes one frame, swallowing socket failures.

    Delivery is best-effort by design - see the module docstring.
    """
    try:
        from app.core.websocket import ws_manager
        if ws_manager.is_user_connected(user_id):
            await ws_manager.send_personal_message(frame, user_id)
            print(f"🧭 [NAV EVENT] '{frame.get('event', 'unknown')}' → user={user_id}")
        else:
            print(f"🧭 [NAV EVENT SKIP] '{frame.get('event', 'unknown')}' → user={user_id} (not connected)")
    except Exception as exc:
        print(f"❌ [NAV EVENT] Failed '{frame.get('event', 'unknown')}' for user={user_id}: {exc}")
        logger.warning("Navigation WebSocket emit failed for user %s: %s", user_id, exc)


async def emit_progress_events(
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
    print(f"🧭 [NAV PROGRESS] user={user_id} session={session_id} off_route={is_off_route} arrived={arrived} waypoints_reached={len(reached)} hazards={len(hazards)}")

    for waypoint in reached:
        await emit(user_id, {"event": EVENT_WAYPOINT_REACHED, **base, "waypoint": waypoint})

    if arrived:
        await emit(
            user_id,
            {
                "event": EVENT_ARRIVED,
                **base,
                "message": "You have arrived at your destination.",
            },
        )
        return

    if is_off_route and not was_off_route:
        await emit(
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
        await emit(
            user_id, {"event": EVENT_BACK_ON_ROUTE, **base, "message": "Back on track."}
        )

    for hazard in hazards[:3]:
        await emit(user_id, {"event": EVENT_HAZARD_AHEAD, **base, "hazard": hazard})

    await emit(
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
