from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.models.map import PinCategory, TravelMode
from app.schemas.auth import MessageResponse
from app.schemas.map import (
    MapPinCreateRequest,
    MapPinListResponse,
    MapPinResponse,
    MapPinCommentCreateRequest,
    MapPinCommentResponse,
    MapPinCommentListResponse,
    MapPinVerificationResultResponse,
    PinCategoryInfo,
    PinCategoryListResponse,
    RouteCalculationResponse,
    SavedLocationCreateRequest,
    SavedLocationListResponse,
    SavedLocationResponse,
    SavedLocationUpdateRequest,
)
from app.services.map_service import PIN_CATEGORIES_METADATA, map_service

router = APIRouter(prefix="/maps", tags=["Maps & Saved Locations"])


# --- Community Map Pins / Reports ---

@router.post(
    "/pins",
    response_model=MapPinResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Drop / Report Community Map Pin",
    description=(
        "Drop a temporary community map report pin (e.g. Police, Hazard, Danger Zone, Bait Shop). "
        "Pins auto-expire after 1 hour. Automatically dispatches real-time proximity push notifications to users within 500m radius."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_community_map_pin(
    request: Request,
    body: MapPinCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.create_community_map_pin(
        db=db,
        user=current_user,
        title=body.title,
        category=body.category,
        latitude=body.latitude,
        longitude=body.longitude,
        description=body.description,
        address=body.address,
        expires_in_minutes=body.expires_in_minutes,
        expires_in_hours=body.expires_in_hours,
    )
    return MapPinResponse(**result)


@router.get(
    "/pins",
    response_model=MapPinListResponse,
    summary="Get Active Map Pins (Bounding Box or Radius Query)",
    description=(
        "Retrieve paginated active community map pins matching geospatial bounding box (min_lat, min_lng, max_lat, max_lng) or radius query (lat, lng, radius_miles). "
        "Supports optional category filter."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_community_map_pins(
    request: Request,
    min_lat: Optional[float] = Query(None, description="Minimum latitude bounding box boundary"),
    min_lng: Optional[float] = Query(None, description="Minimum longitude bounding box boundary"),
    max_lat: Optional[float] = Query(None, description="Maximum latitude bounding box boundary"),
    max_lng: Optional[float] = Query(None, description="Maximum longitude bounding box boundary"),
    lat: Optional[float] = Query(None, description="Center latitude for radius query"),
    lng: Optional[float] = Query(None, description="Center longitude for radius query"),
    radius_miles: Optional[float] = Query(None, ge=0.1, le=500.0, description="Radius distance in miles"),
    category: Optional[PinCategory] = Query(None, description="Optional category filter (e.g. police, hazard, camping)"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.get_community_map_pins(
        db=db,
        user=current_user,
        min_lat=min_lat,
        min_lng=min_lng,
        max_lat=max_lat,
        max_lng=max_lng,
        lat=lat,
        lng=lng,
        radius_miles=radius_miles,
        category=category,
        page=page,
        size=size,
        offset=offset,
    )
    return MapPinListResponse(**result)


@router.get(
    "/pins/{pin_id}",
    response_model=MapPinResponse,
    summary="Get Single Map Pin Details",
    description="Retrieve details of a specific community map report pin.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_community_map_pin_by_id(
    request: Request,
    pin_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.get_community_map_pin_by_id(db=db, user=current_user, pin_id=pin_id)
    return MapPinResponse(**result)


@router.delete(
    "/pins/{pin_id}",
    response_model=MessageResponse,
    summary="Delete Map Pin",
    description="Delete a community map report pin. Only allowed for the pin creator or an admin.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_community_map_pin(
    request: Request,
    pin_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.delete_community_map_pin(db=db, user=current_user, pin_id=pin_id)
    return MessageResponse(message=result["message"])


@router.post(
    "/pins/{pin_id}/comments",
    response_model=MapPinVerificationResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Verify / Comment on Map Pin",
    description=(
        "Submit community verification on whether this pin is correct (true) or incorrect/false (false). "
        "Any authenticated user can submit a boolean verification and optional comment. "
        "If three distinct users submit 'is_correct = false', the pin is automatically removed from the database."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def comment_and_verify_map_pin(
    request: Request,
    pin_id: str,
    body: MapPinCommentCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.add_pin_comment_verification(
        db=db,
        user=current_user,
        pin_id=pin_id,
        is_correct=body.is_correct,
        comment=body.comment,
    )
    return MapPinVerificationResultResponse(**result)


@router.get(
    "/pins/{pin_id}/comments",
    response_model=MapPinCommentListResponse,
    summary="Get Map Pin Comments & Verifications",
    description="Retrieve paginated list of user comments and verifications for a specific map pin.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_map_pin_comments(
    request: Request,
    pin_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.get_pin_comments(
        db=db,
        user=current_user,
        pin_id=pin_id,
        page=page,
        size=size,
    )
    return MapPinCommentListResponse(**result)


@router.get(
    "/categories",
    response_model=PinCategoryListResponse,
    summary="Get Pin Categories List",
    description="Retrieve list of available report pin categories along with UI icon asset keys and descriptions.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_pin_categories(request: Request):
    items = [PinCategoryInfo(**c) for c in PIN_CATEGORIES_METADATA]
    return PinCategoryListResponse(items=items, total=len(items))


# --- Personal Saved Locations ---

@router.post(
    "/saved-locations",
    response_model=SavedLocationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save Location (Quick Access)",
    description="Save a custom location (e.g. Hidden Gem, Scenic Viewpoint) to user's saved list for quick access.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_saved_location(
    request: Request,
    body: SavedLocationCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.create_saved_location(
        db=db,
        user=current_user,
        location_name=body.location_name,
        latitude=body.latitude,
        longitude=body.longitude,
        category=body.category,
        address=body.address,
        notes=body.notes,
    )
    return SavedLocationResponse(**result)


@router.get(
    "/saved-locations",
    response_model=SavedLocationListResponse,
    summary="Get User Saved Locations (Paginated & Searchable)",
    description="Retrieve paginated list of user's saved locations. Supports keyword search by location name or notes.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_saved_locations(
    request: Request,
    search: Optional[str] = Query(None, description="Optional search term by location name or notes"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.get_saved_locations(
        db=db,
        user=current_user,
        search=search,
        page=page,
        size=size,
        offset=offset,
    )
    return SavedLocationListResponse(**result)


@router.get(
    "/saved-locations/{saved_id}",
    response_model=SavedLocationResponse,
    summary="Get Single Saved Location Details",
    description="Retrieve full details of a specific saved location.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_saved_location_by_id(
    request: Request,
    saved_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.get_saved_location_by_id(db=db, user=current_user, saved_id=saved_id)
    return SavedLocationResponse(**result)


@router.put(
    "/saved-locations/{saved_id}",
    response_model=SavedLocationResponse,
    summary="Edit Saved Location",
    description="Update location name, category tag, or personal notes of a saved location.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_saved_location(
    request: Request,
    saved_id: str,
    body: SavedLocationUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.update_saved_location(
        db=db,
        user=current_user,
        saved_id=saved_id,
        location_name=body.location_name,
        category=body.category,
        notes=body.notes,
        address=body.address,
    )
    return SavedLocationResponse(**result)


@router.delete(
    "/saved-locations/{saved_id}",
    response_model=MessageResponse,
    summary="Delete Saved Location",
    description="Remove a location from user's saved list.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_saved_location(
    request: Request,
    saved_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.delete_saved_location(db=db, user=current_user, saved_id=saved_id)
    return MessageResponse(message=result["message"])


# --- Navigation & Routing Calculation ---

@router.get(
    "/route",
    response_model=RouteCalculationResponse,
    summary="Calculate Marine Route, Bearing & ETA",
    description=(
        "Calculate a marine route between two points: distance in **nautical miles**, statute "
        "miles and kilometres, true **compass bearing** with a 16-point cardinal label, ETA from "
        "the boat's speed in **knots**, per-leg headings, and the waypoints to draw.\n\n"
        "For `travel_mode=boat` the track is checked against **OpenStreetMap coastline data** and "
        "redrawn through open water if land is in the way. Coastline is cached in MongoDB, so the "
        "first request over a new stretch of coast takes a second or two and every later request "
        "over the same water is instant.\n\n"
        "**Always check `land_avoidance_verified` before presenting a route as safe.** When it is "
        "`false` the waypoints are a direct line that was never checked against a shoreline, and "
        "`land_avoidance_message` explains why.\n\n"
        "**Query parameters**:\n"
        "- `origin_lat` / `origin_lng`: start position (e.g. `25.7617`, `-80.1918`).\n"
        "- `dest_lat` / `dest_lng`: destination (e.g. `25.7950`, `-80.1450`).\n"
        "- `travel_mode`: `boat` (default), `drive`, `walk`. Land avoidance applies to `boat` only.\n"
        "- `cruise_speed_knots`: override the speed used for the ETA, in knots (e.g. `18.0`).\n"
        "- `vessel_profile_id`: plan for a specific saved vessel. Omit to use your default vessel.\n"
        "- `avoid_land`: `true` / `false`. Defaults to `true` for `boat`, `false` otherwise.\n"
        "- `include_hazards`: include community hazard pins found near the track.\n\n"
        "**Note:** this endpoint now requires the same `Authorization: Bearer <token>` header as "
        "every other `/maps` endpoint."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def calculate_navigation_route(
    request: Request,
    origin_lat: float = Query(..., ge=-90.0, le=90.0, description="Origin latitude, e.g. 25.7617"),
    origin_lng: float = Query(..., ge=-180.0, le=180.0, description="Origin longitude, e.g. -80.1918"),
    dest_lat: float = Query(..., ge=-90.0, le=90.0, description="Destination latitude, e.g. 25.7950"),
    dest_lng: float = Query(..., ge=-180.0, le=180.0, description="Destination longitude, e.g. -80.1450"),
    travel_mode: TravelMode = Query(TravelMode.BOAT, description="Travel mode: boat, drive, walk"),
    cruise_speed_knots: Optional[float] = Query(
        None, gt=0.0, le=80.0, description="Override the ETA speed, in knots (e.g. 18.0)",
    ),
    vessel_profile_id: Optional[str] = Query(
        None, description="Plan for a specific vessel profile. Omit to use your default vessel.",
    ),
    avoid_land: Optional[bool] = Query(
        None, description="Route around land. Defaults to true for boat mode, false otherwise.",
    ),
    include_hazards: bool = Query(True, description="Include community hazard pins near the route"),
    strict_marine: bool = Query(
        False, description="If true and a real marine route cannot be calculated, return 422 error.",
    ),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    from app.services.vessel_service import vessel_service

    vessel = await vessel_service.resolve_vessel(db, current_user, vessel_profile_id)
    result = await map_service.calculate_navigation_route(
        db=db,
        origin_lat=origin_lat,
        origin_lng=origin_lng,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        travel_mode=travel_mode,
        vessel_profile=vessel,
        cruise_speed_knots=cruise_speed_knots,
        avoid_land=avoid_land,
        include_hazards=include_hazards,
    )
    if strict_marine and result.get("is_fallback") and travel_mode == TravelMode.BOAT:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Marine route unavailable.",
        )
    return RouteCalculationResponse(**result)


# --- Live GPS User Location Tracking ---

from app.schemas.map import UserLocationResponse, UserLocationUpdateRequest
from app.services.proximity_service import proximity_service


@router.post(
    "/locations/me",
    response_model=UserLocationResponse,
    summary="Update My Current GPS Location",
    description=(
        "Send periodic GPS location heartbeat coordinates for the authenticated user. "
        "Coordinates are indexed using a MongoDB **2dsphere spherical index** to power real-time "
        "**Quarter-Mile (0.25 mi / 402m)** Hazard & Police Proximity Alerts.\n\n"
        "**Fields**:\n"
        "- `latitude`: GPS latitude (-90.0 to 90.0).\n"
        "- `longitude`: GPS longitude (-180.0 to 180.0).\n"
        "- `speed_mph`: Current speed in mph (optional, e.g. `12.5`).\n"
        "- `heading_degrees`: Bearing direction (0-360 degrees, optional).\n"
        "- `accuracy_meters`: GPS accuracy estimate in meters (optional)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_my_location(
    request: Request,
    payload: UserLocationUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    user_id_str = str(current_user["_id"])
    result = await proximity_service.update_user_location(
        db=db,
        user_id=user_id_str,
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed_mph=payload.speed_mph,
        heading_degrees=payload.heading_degrees,
        accuracy_meters=payload.accuracy_meters,
    )
    return UserLocationResponse(**result)


@router.get(
    "/locations/me",
    response_model=Optional[UserLocationResponse],
    summary="Get My Last Known GPS Location",
    description="Retrieve the last recorded GPS coordinates for the current authenticated user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_location(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    user_id_str = str(current_user["_id"])
    result = await proximity_service.get_user_location(db=db, user_id=user_id_str)
    if not result:
        return None
    result["message"] = "Last known location retrieved."
    return UserLocationResponse(**result)

