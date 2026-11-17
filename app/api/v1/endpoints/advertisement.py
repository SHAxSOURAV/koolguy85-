from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.advertisement import (
    AdvertisementDetailResponse,
    AdvertisementItemResponse,
    AdvertisementListResponse,
    FeedAdvertisementItem,
    UpdateAdvertisementJsonRequest,
)
from app.services.advertisement_service import advertisement_service

user_router = APIRouter(tags=["User Community Operations"])
admin_router = APIRouter(tags=["Admin Advertisement Management"])
router = APIRouter()


# =====================================================================
# 1. Admin Advertisement Endpoints
# =====================================================================
@admin_router.post(
    "/admin/advertisements",
    response_model=AdvertisementItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create / Publish New Advertisement Campaign",
    description=(
        "Upload a banner image, define target redirect URL, and schedule campaign duration.\n\n"
        "**Fields**:\n"
        "- `file`: Upload banner image (`JPG`, `PNG`, `WebP`).\n"
        "- `redirect_url`: Target landing page URL (e.g. `https://example.com/summer-sale`).\n"
        "- `start_date`: Campaign start timestamp (ISO format, e.g. `2025-07-13T00:00:00Z` or `2025-07-13`).\n"
        "- `end_date`: Campaign end timestamp (ISO format, e.g. `2025-08-13T23:59:59Z` or `2025-08-13`).\n"
        "- `title`: Optional campaign title/name."
    ),
)
@router.post(
    "/admin/advertisements",
    response_model=AdvertisementItemResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Admin Advertisement Management"],
    summary="Create / Publish New Advertisement Campaign",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_advertisement_admin(
    request: Request,
    file: UploadFile = File(..., description="Advertisement banner image (JPG, PNG, WebP)"),
    redirect_url: str = Form(..., description="Destination landing page URL (e.g. https://example.com)"),
    start_date: datetime = Form(..., description="Campaign start date (e.g. 2025-07-13T00:00:00Z)"),
    end_date: datetime = Form(..., description="Campaign end date (e.g. 2025-08-13T23:59:59Z)"),
    title: Optional[str] = Form(None, description="Optional campaign title"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.create_advertisement(
        db=db,
        file=file,
        redirect_url=redirect_url,
        start_date=start_date,
        end_date=end_date,
        title=title,
        current_admin=current_admin,
    )


@admin_router.get(
    "/admin/advertisements",
    response_model=AdvertisementListResponse,
    summary="Get Paginated Advertisements List (Admin Table View)",
    description=(
        "Retrieve paginated advertisement records matching the Advertisement admin dashboard table.\n\n"
        "**Columns / Response Data**:\n"
        "- `serial_no`: 2-digit serial number index (`01`, `02`, `03`...).\n"
        "- `banner_url`: S3 banner image thumbnail URL.\n"
        "- `schedule`: Formatted schedule date (`Jul 13, 2025` or `Jul 13, 2025 - Aug 13, 2025`).\n"
        "- `status`: Dynamic campaign status badge (`Active`, `Scheduled`, `Expired`, `Paused`).\n"
        "- `impressions_count` & `clicks_count`: Engagement metrics.\n\n"
        "**Filters**:\n"
        "- `status`: `all`, `active`, `scheduled`, `expired`, `paused`.\n"
        "- `search`: Search campaign title or redirect destination URL."
    ),
)
@router.get(
    "/admin/advertisements",
    response_model=AdvertisementListResponse,
    tags=["Admin Advertisement Management"],
    summary="Get Paginated Advertisements List (Admin Table View)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_advertisements_admin(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination skip offset"),
    status: Optional[str] = Query(None, description="Status filter: Active, Scheduled, Expired, Paused, All"),
    search: Optional[str] = Query(None, description="Search by title or redirect URL"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.get_advertisements_admin(
        db=db,
        page=page,
        size=size,
        offset=offset,
        status_filter=status,
        search=search,
    )


# =====================================================================
# 2. Admin Advertisement Placement & Feed Settings Endpoints
# =====================================================================
from app.schemas.advertisement_setting import (
    AdvertisementSettingResponse,
    UpdateAdvertisementSettingRequest,
)
from app.services.feed_ranking_service import feed_ranking_service


@admin_router.get(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    summary="Get Advertisement Placement & Feed Interval Settings",
    description=(
        "Retrieve global configuration for sponsored advertisement insertion in community post feeds.\n\n"
        "**Fields Returned**:\n"
        "- `ad_feed_interval`: Number of regular user posts between each sponsored ad card (e.g. `12` means an ad appears after every 12 posts).\n"
        "- `is_ad_enabled`: Global switch to enable or disable sponsored ads.\n"
        "- `max_ads_per_page`: Optional maximum ads per feed page (or null for infinite delivery).\n"
        "- `updated_at`: Timestamp of the last setting update."
    ),
)
@router.get(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    tags=["Admin Advertisement Management"],
    summary="Get Advertisement Placement & Feed Interval Settings",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_advertisement_settings(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await feed_ranking_service.get_ad_settings(db=db)


@admin_router.put(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    summary="Update Advertisement Placement & Feed Interval Settings",
    description=(
        "Configure how frequently sponsored advertisements appear in user feeds directly from the Admin Dashboard.\n\n"
        "**Fields**:\n"
        "- `ad_feed_interval`: Regular posts between each ad card (`2` to `50`, default `12`).\n"
        "- `is_ad_enabled`: Enable or disable ads across all feeds (`true` / `false`).\n"
        "- `max_ads_per_page`: Optional maximum ads per page (or null for unlimited continuous delivery)."
    ),
)
@router.put(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    tags=["Admin Advertisement Management"],
    summary="Update Advertisement Placement & Feed Interval Settings",
)
@admin_router.patch(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    include_in_schema=False,
)
@router.patch(
    "/admin/advertisements/settings",
    response_model=AdvertisementSettingResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_advertisement_settings(
    request: Request,
    payload: UpdateAdvertisementSettingRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await feed_ranking_service.update_ad_settings(
        db=db,
        payload=payload,
        current_admin=current_admin,
    )


# =====================================================================
# 3. Single Campaign Action Endpoints ({ad_id})
# =====================================================================
@admin_router.get(
    "/admin/advertisements/{ad_id}",
    response_model=AdvertisementDetailResponse,
    summary="Get Single Advertisement Details (Eye Button Action)",
    description=(
        "Retrieve comprehensive campaign details and engagement analytics including:\n\n"
        "- **Engagement Metrics**: `clicks_count` (total clicks), `unique_clicks_count` (distinct users/visitors), `impressions_count`, `ctr` & `ctr_display` (Click-Through Rate e.g. '6.27%').\n"
        "- **Campaign Timeline**: `days_total`, `days_elapsed`, `days_remaining`.\n"
        "- **Admin Creator**: Information on the admin who created the campaign.\n"
        "- **Recent Click History**: List of recent click events with timestamps, user info, and masked IPs."
    ),
)
@router.get(
    "/admin/advertisements/{ad_id}",
    response_model=AdvertisementDetailResponse,
    tags=["Admin Advertisement Management"],
    summary="Get Single Advertisement Details (Eye Button Action)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_advertisement_by_id_admin(
    request: Request,
    ad_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.get_advertisement_by_id(db=db, ad_id=ad_id)


@admin_router.patch(
    "/admin/advertisements/{ad_id}",
    response_model=AdvertisementItemResponse,
    summary="Update Advertisement Campaign (Pen / Edit Action)",
    description="Update banner image, destination redirect URL, campaign schedule dates, or toggle active status.",
)
@router.patch(
    "/admin/advertisements/{ad_id}",
    response_model=AdvertisementItemResponse,
    tags=["Admin Advertisement Management"],
    summary="Update Advertisement Campaign (Pen / Edit Action)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_advertisement_admin(
    request: Request,
    ad_id: str,
    file: Optional[UploadFile] = File(None, description="Optional new banner image"),
    redirect_url: Optional[str] = Form(None, description="Optional updated destination URL"),
    start_date: Optional[datetime] = Form(None, description="Optional updated start date"),
    end_date: Optional[datetime] = Form(None, description="Optional updated end date"),
    title: Optional[str] = Form(None, description="Optional updated campaign title"),
    is_active: Optional[bool] = Form(None, description="Optional toggle active status"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.update_advertisement(
        db=db,
        ad_id=ad_id,
        file=file,
        redirect_url=redirect_url,
        start_date=start_date,
        end_date=end_date,
        title=title,
        is_active=is_active,
        current_admin=current_admin,
    )


@admin_router.delete(
    "/admin/advertisements/{ad_id}",
    summary="Delete Advertisement Campaign (Trash Action)",
    description="Delete an advertisement campaign from the system.",
)
@router.delete(
    "/admin/advertisements/{ad_id}",
    tags=["Admin Advertisement Management"],
    summary="Delete Advertisement Campaign (Trash Action)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_advertisement_admin(
    request: Request,
    ad_id: str,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.delete_advertisement(
        db=db,
        ad_id=ad_id,
        current_admin=current_admin,
    )


# =====================================================================
# 3. User Advertisements Endpoints
# =====================================================================
@user_router.get(
    "/advertisements/random",
    response_model=Optional[FeedAdvertisementItem],
    summary="Get Random Active Advertisement Banner",
    description="Returns a currently active advertisement banner for mobile display or feed integration and tracks impression count.",
)
@router.get(
    "/advertisements/random",
    response_model=Optional[FeedAdvertisementItem],
    tags=["User Community Operations"],
    summary="Get Random Active Advertisement Banner",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_random_advertisement(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await advertisement_service.get_random_active_advertisement(db=db)


@user_router.post(
    "/advertisements/{ad_id}/click",
    summary="Track Advertisement Click Event",
    description="Record an engagement click event when a user taps an advertisement banner, capturing click timestamp, IP, and metrics.",
)
@router.post(
    "/advertisements/{ad_id}/click",
    tags=["User Community Operations"],
    summary="Track Advertisement Click Event",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def track_advertisement_click(
    request: Request,
    ad_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return await advertisement_service.track_click(
        db=db,
        ad_id=ad_id,
        user=None,
        ip_address=ip,
        user_agent=ua,
    )

