"""
Marine navigation endpoints: vessel profiles and full route planning.

All routes require ``Authorization: Bearer <access_token>``.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.auth import MessageResponse
from app.schemas.marine import (
    MarineRoutePlanRequest,
    MarineRouteResponse,
    VesselProfileCreateRequest,
    VesselProfileListResponse,
    VesselProfileResponse,
    VesselProfileUpdateRequest,
)
from app.services.marine_route_service import marine_route_service
from app.services.vessel_service import vessel_service

router = APIRouter(prefix="/marine", tags=["Marine Navigation"])


# =====================================================================
# 1. Vessel profiles
# =====================================================================

@router.post(
    "/vessels",
    response_model=VesselProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Vessel Profile",
    description=(
        "Register a boat. Its cruising speed in **knots** becomes the basis of every ETA the "
        "app shows, its **draft** widens the clearance held off the shore when routing, and its "
        "**fuel burn** produces the fuel and range estimates.\n\n"
        "**Fields**:\n"
        "- `name` (required): boat name, e.g. `Reel Deal`. Minimum 2 characters.\n"
        "- `cruise_speed_knots` (required): normal cruising speed in knots, `0` to `80`. "
        "Typical: bass boat `25`, center console `22`, pontoon `10`, sailboat `6`, kayak `3`.\n"
        "- `vessel_type`: `center_console`, `bay_boat`, `bass_boat`, `flats_skiff`, `pontoon`, "
        "`cabin_cruiser`, `sportfish`, `sailboat`, `kayak`, `canoe`, `jet_ski`, `inflatable`, "
        "`yacht`, `other`. Default `center_console`.\n"
        "- `max_speed_knots`: wide-open-throttle speed. Must be >= `cruise_speed_knots`.\n"
        "- `draft_feet`: depth of hull below the waterline, in feet.\n"
        "- `beam_feet`, `length_feet`: hull dimensions in feet.\n"
        "- `fuel_capacity_gallons`, `fuel_burn_gph`: US gallons. Supply **both** for range.\n"
        "- `is_default`: use this boat when a request names none. Your first boat is set as "
        "the default automatically.\n\n"
        "Limited to 20 vessels per user."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_vessel_profile(
    request: Request,
    body: VesselProfileCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.create_vessel(
        db=db,
        user=current_user,
        name=body.name,
        cruise_speed_knots=body.cruise_speed_knots,
        vessel_type=body.vessel_type,
        max_speed_knots=body.max_speed_knots,
        draft_feet=body.draft_feet,
        beam_feet=body.beam_feet,
        length_feet=body.length_feet,
        fuel_capacity_gallons=body.fuel_capacity_gallons,
        fuel_burn_gph=body.fuel_burn_gph,
        is_default=body.is_default,
    )
    return VesselProfileResponse(**result)


@router.get(
    "/vessels",
    response_model=VesselProfileListResponse,
    summary="List My Vessel Profiles",
    description=(
        "Paginated list of your boats, **default first** then newest.\n\n"
        "**Query parameters**:\n"
        "- `search`: filter by boat name (case-insensitive substring).\n"
        "- `page`: page number, from `1`. Default `1`.\n"
        "- `size`: results per page, `1` to `100`. Default `20`.\n"
        "- `offset`: pagination offset, an alternative to `page`."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def list_vessel_profiles(
    request: Request,
    search: Optional[str] = Query(None, description="Filter by boat name, e.g. 'reel'"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.list_vessels(
        db=db, user=current_user, search=search, page=page, size=size, offset=offset
    )
    return VesselProfileListResponse(**result)


@router.get(
    "/vessels/default",
    response_model=Optional[VesselProfileResponse],
    summary="Get My Default Vessel",
    description=(
        "The boat used when a route request names no vessel. Returns `null` when you have "
        "not created any vessel yet - routing then falls back to a generic 15-knot assumption."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_default_vessel_profile(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.resolve_vessel(db=db, user=current_user)
    return VesselProfileResponse(**result) if result else None


@router.get(
    "/vessels/{vessel_id}",
    response_model=VesselProfileResponse,
    summary="Get Vessel Profile",
    description="Full details of one of your boats, including its estimated full-tank range.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_vessel_profile(
    request: Request,
    vessel_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.get_vessel(db=db, user=current_user, vessel_id=vessel_id)
    return VesselProfileResponse(**result)


@router.put(
    "/vessels/{vessel_id}",
    response_model=VesselProfileResponse,
    summary="Update Vessel Profile",
    description=(
        "Partial update - send only the fields that changed.\n\n"
        "Sending `is_default: false` for your current default is rejected with **409**: promote "
        "a different boat instead, so you are never left without a default."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_vessel_profile(
    request: Request,
    vessel_id: str,
    body: VesselProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.update_vessel(
        db=db, user=current_user, vessel_id=vessel_id, **body.model_dump(exclude_unset=True)
    )
    return VesselProfileResponse(**result)


@router.post(
    "/vessels/{vessel_id}/set-default",
    response_model=VesselProfileResponse,
    summary="Set Default Vessel",
    description="Makes this boat the one used when a route request names no vessel.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def set_default_vessel_profile(
    request: Request,
    vessel_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.set_default_vessel(db=db, user=current_user, vessel_id=vessel_id)
    return VesselProfileResponse(**result)


@router.delete(
    "/vessels/{vessel_id}",
    response_model=MessageResponse,
    summary="Delete Vessel Profile",
    description=(
        "Deletes a boat. If it was your default, your most recently created remaining boat is "
        "promoted automatically and the response message says which one."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_vessel_profile(
    request: Request,
    vessel_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await vessel_service.delete_vessel(db=db, user=current_user, vessel_id=vessel_id)
    return MessageResponse(message=result["message"])


# =====================================================================
# 2. Route planning
# =====================================================================

@router.post(
    "/route/plan",
    response_model=MarineRouteResponse,
    summary="Plan Marine Route (Full Detail)",
    description=(
        "Plans a full ocean route and returns everything a chartplotter screen needs: distance "
        "in nautical miles, true bearing with cardinal label, ETA from the boat's speed in knots, "
        "a fuel estimate, per-leg headings, a densified drawing polyline, and every community "
        "hazard pin near the track.\n\n"
        "### How the ocean routing works\n"
        "With `avoid_land: true` (the default) the direct track is tested against "
        "**OpenStreetMap coastline data**. If land is in the way, a water-only path is found "
        "using a visibility-graph A* search that holds a safety margin off the shore, and the "
        "extra waypoints come back in `waypoints` with `is_generated: true`.\n\n"
        "Coastline is fetched from the free Overpass API and cached permanently in MongoDB by "
        "grid tile. The **first** request over a new stretch of coast takes a second or two; "
        "every later request over the same water is served from the database.\n\n"
        "### Reading the result honestly\n"
        "**Check `land_avoidance.verified` before telling a skipper a route is safe.** When it "
        "is `false` the waypoints are still returned, but they are a direct line that was never "
        "checked against a shoreline. `land_avoidance.status` says exactly why:\n"
        "- `clear` - checked, direct track is clear of land.\n"
        "- `rerouted` - land was in the way, track redrawn through water.\n"
        "- `no_data` - no coastline data for this area. **Unverified.**\n"
        "- `blocked` - land in the way, no water route found. **Unverified.**\n"
        "- `skipped_disabled` - you passed `avoid_land: false`.\n"
        "- `skipped_too_long` - passage exceeds the 300 NM land-avoidance limit.\n"
        "- `skipped_polar` - beyond +/-85 degrees latitude.\n"
        "- `timeout` - the search ran out of time. **Unverified.**\n\n"
        "### Limits\n"
        "Land avoidance runs for passages up to **300 NM** and is given a **4 second** budget. "
        "Beyond either, a direct great-circle track is returned with the matching status."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def plan_marine_route(
    request: Request,
    body: MarineRoutePlanRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    vessel = await vessel_service.resolve_vessel(db, current_user, body.vessel_profile_id)
    result = await marine_route_service.calculate_route(
        db=db,
        origin_lat=body.origin_latitude,
        origin_lng=body.origin_longitude,
        dest_lat=body.dest_latitude,
        dest_lng=body.dest_longitude,
        travel_mode=body.travel_mode,
        cruise_speed_knots=body.cruise_speed_knots,
        vessel_profile=vessel,
        avoid_land=body.avoid_land,
        safety_margin_meters=body.safety_margin_meters,
        routing_strategy=body.routing_strategy,
        include_hazards=body.include_hazards,
        hazard_scan_meters=body.hazard_scan_meters,
        origin_label=body.origin_label,
        dest_label=body.dest_label,
        polyline_resolution_meters=body.polyline_resolution_meters,
    )
    return MarineRouteResponse(**result)
