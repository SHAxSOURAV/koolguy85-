from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.schemas.auth import MessageResponse
from app.schemas.fish_id import (
    FishScanHistoryListResponse,
    FishScanResponse,
    RegulationSearchListResponse,
)
from app.services.fish_id_service import fish_id_service

router = APIRouter(prefix="/fish-id", tags=["Fish ID & Regulations"])


@router.post(
    "/scan",
    response_model=FishScanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Scan & Identify Fish Species (AI Vision)",
    description=(
        "Upload a fish photo to automatically run AI Computer Vision species identification (Fishial.AI / GPT-4o Vision). "
        "Retrieves US State and Federal fishing regulation cards (Size limits, Bag limits, Vessel limits, Aggregate limits, Season status, Edibility) "
        "and saves the result to user scan history."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def scan_fish_photo(
    request: Request,
    file: UploadFile = File(..., description="Fish photo captured from camera or selected from gallery"),
    us_state: Optional[str] = Form("Florida", description="US State for regulations (default Florida)"),
    latitude: Optional[float] = Form(None, description="Optional GPS latitude coordinate"),
    longitude: Optional[float] = Form(None, description="Optional GPS longitude coordinate"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await fish_id_service.scan_fish_photo(
        db=db,
        user=current_user,
        file=file,
        us_state=us_state,
        latitude=latitude,
        longitude=longitude,
    )
    return FishScanResponse(**result)


@router.get(
    "/history",
    response_model=FishScanHistoryListResponse,
    summary="Get User Fish Scan History (Paginated)",
    description="Retrieve paginated list of past fish identification scans for the authenticated user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_user_scan_history(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await fish_id_service.get_user_scan_history(
        db=db,
        user=current_user,
        page=page,
        size=size,
        offset=offset,
    )
    return FishScanHistoryListResponse(**result)


@router.get(
    "/history/{scan_id}",
    response_model=FishScanResponse,
    summary="Get Single Scan History Details",
    description="Retrieve complete details and regulation cards of a specific past fish scan from user history.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_scan_history_by_id(
    request: Request,
    scan_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await fish_id_service.get_scan_history_by_id(db=db, user=current_user, scan_id=scan_id)
    return FishScanResponse(**result)


@router.delete(
    "/history/{scan_id}",
    response_model=MessageResponse,
    summary="Delete Scan History Record",
    description="Remove a scan history record from user history.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_scan_history(
    request: Request,
    scan_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await fish_id_service.delete_scan_history(db=db, user=current_user, scan_id=scan_id)
    return MessageResponse(message=result["message"])


@router.get(
    "/regulations",
    response_model=RegulationSearchListResponse,
    summary="Search / Browse US Regulations Library",
    description="Search and browse North American fish species regulations library by species name or US state without taking a photo.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def search_regulations_library(
    request: Request,
    search: Optional[str] = Query(None, description="Optional species common or scientific name search term"),
    state: Optional[str] = Query(None, description="Optional US State filter"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await fish_id_service.search_regulations_library(
        db=db,
        search=search,
        state=state,
        page=page,
        size=size,
        offset=offset,
    )
    return RegulationSearchListResponse(**result)
