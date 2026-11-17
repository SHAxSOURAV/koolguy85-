"""
Saved routes and live navigation session endpoints.

All routes require ``Authorization: Bearer <access_token>``.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.models.marine import NavigationSessionStatus
from app.schemas.auth import MessageResponse
from app.schemas.navigation import (
    NavigationEndRequest,
    NavigationPositionRequest,
    NavigationProgressResponse,
    NavigationSessionListResponse,
    NavigationSessionResponse,
    NavigationStartRequest,
    SavedRouteCreateRequest,
    SavedRouteListResponse,
    SavedRouteRecalculateRequest,
    SavedRouteResponse,
    SavedRouteUpdateRequest,
)
from app.services.navigation_service import navigation_service
from app.services.saved_route_service import saved_route_service

router = APIRouter(prefix="/navigation", tags=["Marine Navigation"])


# =====================================================================
# 1. Saved routes
# =====================================================================

@router.post(
    "/routes",
    response_model=SavedRouteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a Route",
    description=(
        "Saves a planned passage so it can be re-opened and run again without re-planning.\n\n"
        "**Two ways to use this**:\n"
        "1. **Let the backend plan it** - send the four coordinates and omit `waypoints`. The "
        "route is planned around land (unless `avoid_land: false`) and the resulting track is "
        "stored.\n"
        "2. **Store your own track** - send `waypoints`. The track is stored **verbatim and is "
        "NOT checked against land**; your turns are respected exactly as given, and "
        "`land_avoidance_verified` comes back `false`.\n\n"
        "**Fields**:\n"
        "- `name` (required): route name, minimum 2 characters.\n"
        "- `origin_latitude` / `origin_longitude` / `dest_latitude` / `dest_longitude` (required).\n"
        "- `origin_label` / `dest_label`: friendly names, e.g. `Home Marina`, `Sandbar Reef`.\n"
        "- `notes`: free-form skipper notes, up to 2000 characters.\n"
        "- `vessel_profile_id`: vessel to plan for. Omit to use your default vessel.\n"
        "- `routing_strategy`: `rhumb_line` (default) or `great_circle`.\n"
        "- `avoid_land`: `true` (default) or `false`. Ignored when `waypoints` is supplied.\n"
        "- `safety_margin_meters`: shore clearance. Defaults to 150 m plus 30 m per foot of draft.\n"
        "- `waypoints`: optional explicit track, `[[lat, lng], ...]` or "
        "`[{\"latitude\": .., \"longitude\": ..}, ...]`. 2 to 100 points.\n\n"
        "Limited to 200 saved routes per user."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_saved_route(
    request: Request,
    body: SavedRouteCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.create_route(
        db=db,
        user=current_user,
        name=body.name,
        origin_lat=body.origin_latitude,
        origin_lng=body.origin_longitude,
        dest_lat=body.dest_latitude,
        dest_lng=body.dest_longitude,
        origin_label=body.origin_label,
        dest_label=body.dest_label,
        notes=body.notes,
        vessel_profile_id=body.vessel_profile_id,
        waypoints=body.waypoints,
        avoid_land=body.avoid_land,
        routing_strategy=body.routing_strategy,
        safety_margin_meters=body.safety_margin_meters,
    )
    return SavedRouteResponse(**result)


@router.get(
    "/routes",
    response_model=SavedRouteListResponse,
    summary="List My Saved Routes",
    description=(
        "Paginated list of your saved routes, newest first.\n\n"
        "**Query parameters**:\n"
        "- `search`: matches route name, notes, origin label or destination label.\n"
        "- `page`: page number, from `1`. Default `1`.\n"
        "- `size`: results per page, `1` to `100`. Default `20`.\n"
        "- `offset`: pagination offset, an alternative to `page`."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def list_saved_routes(
    request: Request,
    search: Optional[str] = Query(None, description="Search route name, notes or endpoint labels"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.list_routes(
        db=db, user=current_user, search=search, page=page, size=size, offset=offset
    )
    return SavedRouteListResponse(**result)


@router.get(
    "/routes/{route_id}",
    response_model=SavedRouteResponse,
    summary="Get Saved Route",
    description="Full details of one saved route, including its stored waypoint track.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_saved_route(
    request: Request,
    route_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.get_route(db=db, user=current_user, route_id=route_id)
    return SavedRouteResponse(**result)


@router.put(
    "/routes/{route_id}",
    response_model=SavedRouteResponse,
    summary="Rename / Annotate Saved Route",
    description=(
        "Updates the name, notes or endpoint labels.\n\n"
        "Geometry is deliberately **not** editable here - moving an endpoint would invalidate "
        "the stored waypoints and the land-avoidance verdict attached to them. Use "
        "`POST /navigation/routes/{route_id}/recalculate` for that."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_saved_route(
    request: Request,
    route_id: str,
    body: SavedRouteUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.update_route(
        db=db,
        user=current_user,
        route_id=route_id,
        name=body.name,
        notes=body.notes,
        origin_label=body.origin_label,
        dest_label=body.dest_label,
    )
    return SavedRouteResponse(**result)


@router.post(
    "/routes/{route_id}/recalculate",
    response_model=SavedRouteResponse,
    summary="Recalculate Saved Route",
    description=(
        "Re-plans a saved route against **current** coastline data and the current vessel, then "
        "overwrites the stored track.\n\n"
        "A saved route is a frozen snapshot and can go out of date - a corrected chart, a new "
        "vessel with a deeper draft. The response carries a `changes` block showing the old and "
        "new distance and waypoint count, so you can show the skipper what moved instead of "
        "silently swapping the track under them.\n\n"
        "**Fields**:\n"
        "- `vessel_profile_id`: re-plan for a different vessel. Omit to keep the saved one.\n"
        "- `avoid_land`: `true` (default) or `false`.\n"
        "- `safety_margin_meters`: shore clearance override, in metres."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def recalculate_saved_route(
    request: Request,
    route_id: str,
    body: SavedRouteRecalculateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.recalculate_route(
        db=db,
        user=current_user,
        route_id=route_id,
        vessel_profile_id=body.vessel_profile_id,
        avoid_land=body.avoid_land,
        safety_margin_meters=body.safety_margin_meters,
    )
    return SavedRouteResponse(**result)


@router.delete(
    "/routes/{route_id}",
    response_model=MessageResponse,
    summary="Delete Saved Route",
    description=(
        "Deletes a saved route. An active navigation session holds its own frozen copy of the "
        "waypoints, so this cannot strand a boat that is already under way on it."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_saved_route(
    request: Request,
    route_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await saved_route_service.delete_route(db=db, user=current_user, route_id=route_id)
    return MessageResponse(message=result["message"])


# =====================================================================
# 2. Live navigation sessions
# =====================================================================

@router.post(
    "/sessions/start",
    response_model=NavigationSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start Navigation Session",
    description=(
        "Begins a passage. Post GPS fixes to `/navigation/sessions/{session_id}/position` while "
        "under way.\n\n"
        "**Start from either**:\n"
        "- a saved route: send `saved_route_id`, or\n"
        "- a fresh passage: send `origin_latitude`, `origin_longitude`, `dest_latitude` and "
        "`dest_longitude` (all four required), which are planned around land on the spot.\n\n"
        "**Fields**:\n"
        "- `vessel_profile_id`: vessel in use. Omit to use your default vessel.\n"
        "- `avoid_land`: route around land for an ad-hoc passage. Ignored with `saved_route_id`.\n"
        "- `arrival_radius_meters`: how close counts as reaching a waypoint. Default `100`. "
        "Raise it for a fast boat that cuts corners.\n"
        "- `off_route_threshold_meters`: cross-track error that triggers the off-track warning. "
        "Default `250`.\n"
        "- `replace_active`: see below.\n\n"
        "**One session at a time.** Starting a second returns **409** with the running session's "
        "ID. Send `replace_active: true` to abandon that one and start this instead.\n\n"
        "The session stores a **frozen copy** of the waypoints, so deleting or recalculating the "
        "saved route mid-passage cannot change the track under you."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def start_navigation_session(
    request: Request,
    body: NavigationStartRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.start_session(
        db=db,
        user=current_user,
        saved_route_id=body.saved_route_id,
        origin_lat=body.origin_latitude,
        origin_lng=body.origin_longitude,
        dest_lat=body.dest_latitude,
        dest_lng=body.dest_longitude,
        vessel_profile_id=body.vessel_profile_id,
        arrival_radius_meters=body.arrival_radius_meters,
        off_route_threshold_meters=body.off_route_threshold_meters,
        avoid_land=body.avoid_land,
        replace_active=body.replace_active,
    )
    return NavigationSessionResponse(**result)


@router.post(
    "/sessions/{session_id}/position",
    response_model=NavigationProgressResponse,
    summary="Post GPS Fix & Get Live Progress",
    description=(
        "The hot path while under way - post one of these every few seconds. Returns everything "
        "the running-navigation screen shows.\n\n"
        "**What comes back**:\n"
        "- `distance_to_next_waypoint_nautical_miles` and `bearing_to_next_waypoint_degrees` - "
        "the heading to steer right now.\n"
        "- `cross_track_error_meters` - **XTE**, how far off the drawn track you are. "
        "Negative is left of track, positive is right of track. `is_off_route` is `true` once it "
        "passes this session's threshold.\n"
        "- `distance_remaining_nautical_miles`, `progress_percent`, `formatted_eta`, `eta_utc`.\n"
        "- `waypoints_reached` - waypoints passed on this fix. Usually empty; may hold several "
        "at once if a corner was cut at speed.\n"
        "- `hazards_ahead` - hazard pins within 5 NM ahead on the remaining track.\n\n"
        "**ETA speed**: when `speed_knots` is above `0.5` it is used for the ETA in place of the "
        "planned cruise speed, so the ETA reflects what the boat is really doing. "
        "`eta_speed_source` tells you which was used.\n\n"
        "**Automatic behaviour**:\n"
        "- Waypoints advance on their own once inside `arrival_radius_meters`, or once clearly "
        "past the mark.\n"
        "- Reaching the last waypoint sets the session to `arrived` and closes it.\n"
        "- A fix older than the last recorded one is ignored: `position_accepted` comes back "
        "`false` and progress reflects the last good fix, so a delayed packet cannot rewind you.\n"
        "- A fix implying an impossible speed sets `gps_anomaly: true`. It is still used for "
        "display but excluded from the distance-travelled total.\n\n"
        "**WebSocket**: `navigation_progress`, `navigation_off_route`, `navigation_back_on_route`, "
        "`navigation_waypoint_reached`, `navigation_hazard_ahead` and `navigation_arrived` are "
        "pushed to your personal channel. Off-track warnings fire on the **transition** only, not "
        "on every fix."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def record_navigation_position(
    request: Request,
    session_id: str,
    body: NavigationPositionRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.record_position(
        db=db,
        user=current_user,
        session_id=session_id,
        latitude=body.latitude,
        longitude=body.longitude,
        speed_knots=body.speed_knots,
        heading_degrees=body.heading_degrees,
        accuracy_meters=body.accuracy_meters,
        recorded_at=body.recorded_at,
        include_hazards=body.include_hazards,
    )
    return NavigationProgressResponse(**result)


@router.get(
    "/sessions/active",
    response_model=Optional[NavigationSessionResponse],
    summary="Get My Active Navigation Session",
    description=(
        "The passage currently under way, or `null` when none is running. Call this on app "
        "launch to restore the navigation screen after the app was backgrounded or killed."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_active_navigation_session(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.get_active_session(db=db, user=current_user)
    return NavigationSessionResponse(**result) if result else None


@router.get(
    "/sessions",
    response_model=NavigationSessionListResponse,
    summary="List My Navigation Sessions (History)",
    description=(
        "Paginated passage history, newest first.\n\n"
        "**Query parameters**:\n"
        "- `session_status`: filter by `active`, `arrived`, `completed` or `cancelled`.\n"
        "- `page`: page number, from `1`. Default `1`.\n"
        "- `size`: results per page, `1` to `100`. Default `20`.\n"
        "- `offset`: pagination offset, an alternative to `page`."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def list_navigation_sessions(
    request: Request,
    session_status: Optional[NavigationSessionStatus] = Query(
        None, description="Filter by status: active, arrived, completed, cancelled",
    ),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.list_sessions(
        db=db,
        user=current_user,
        session_status=session_status,
        page=page,
        size=size,
        offset=offset,
    )
    return NavigationSessionListResponse(**result)


@router.get(
    "/sessions/{session_id}",
    response_model=NavigationSessionResponse,
    summary="Get Navigation Session",
    description="Full details of one session, including its frozen waypoint track and final stats.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_navigation_session(
    request: Request,
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.get_session(db=db, user=current_user, session_id=session_id)
    return NavigationSessionResponse(**result)


@router.post(
    "/sessions/{session_id}/end",
    response_model=NavigationSessionResponse,
    summary="End Navigation Session",
    description=(
        "Closes a session.\n\n"
        "- `cancelled: false` (default) marks it `completed` - the passage finished normally.\n"
        "- `cancelled: true` marks it `cancelled` - the passage was abandoned.\n\n"
        "Ending an already-closed session is harmless and returns it unchanged, so a retry from "
        "a flaky connection cannot fail."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def end_navigation_session(
    request: Request,
    session_id: str,
    body: NavigationEndRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await navigation_service.end_session(
        db=db, user=current_user, session_id=session_id, cancelled=body.cancelled
    )
    return NavigationSessionResponse(**result)
