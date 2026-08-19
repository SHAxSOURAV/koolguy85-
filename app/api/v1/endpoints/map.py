from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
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
    summary="Calculate Route Navigation & ETA",
    description="Calculate distance, estimated travel time (ETA formatted string e.g. '15 Min Away'), and polyline waypoints between origin and destination.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def calculate_navigation_route(
    request: Request,
    origin_lat: float = Query(..., ge=-90.0, le=90.0, description="Origin latitude"),
    origin_lng: float = Query(..., ge=-180.0, le=180.0, description="Origin longitude"),
    dest_lat: float = Query(..., ge=-90.0, le=90.0, description="Destination latitude"),
    dest_lng: float = Query(..., ge=-180.0, le=180.0, description="Destination longitude"),
    travel_mode: TravelMode = Query(TravelMode.BOAT, description="Travel mode: boat, drive, walk"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await map_service.calculate_navigation_route(
        origin_lat=origin_lat,
        origin_lng=origin_lng,
        dest_lat=dest_lat,
        dest_lng=dest_lng,
        travel_mode=travel_mode,
    )
    return RouteCalculationResponse(**result)
