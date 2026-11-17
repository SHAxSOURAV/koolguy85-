"""
Admin endpoints for the coastline cache that powers ocean routing.

All routes require an admin ``Authorization: Bearer <access_token>``.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Request

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.models.marine import CoastlineSource
from app.schemas.marine import (
    CoastlineImportRequest,
    CoastlineImportResponse,
    CoastlinePurgeResponse,
    CoastlineStatsResponse,
)
from app.services.marine.coastline_admin import coastline_admin_service

admin_router = APIRouter(tags=["Admin Marine Coastline"])
router = APIRouter()


@admin_router.get(
    "/admin/marine/coastline/stats",
    response_model=CoastlineStatsResponse,
    summary="Coastline Cache Coverage Stats",
    description=(
        "Coverage summary of the coastline cache used for ocean routing.\n\n"
        "The cache is a lat/lon grid (0.5 degree cells, about 55 km). Each cell is fetched from "
        "OpenStreetMap once and then served from MongoDB forever after.\n\n"
        "**`empty_tile_count` is not a problem** - an empty tile is a deliberately cached "
        "\"we asked, there is no coastline here\" result. It records verified open water and is "
        "what stops repeat calls to the upstream API."
    ),
)
@router.get(
    "/admin/marine/coastline/stats",
    response_model=CoastlineStatsResponse,
    tags=["Admin Marine Coastline"],
    summary="Coastline Cache Coverage Stats",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_coastline_stats(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await coastline_admin_service.get_cache_stats(db=db)
    return CoastlineStatsResponse(**result)


@admin_router.post(
    "/admin/marine/coastline/import",
    response_model=CoastlineImportResponse,
    summary="Import Coastline / Exclusion GeoJSON",
    description=(
        "Uploads hand-curated geometry into the coastline cache. Imported tiles are stored under "
        "`source: admin` and are **never overwritten** by an OpenStreetMap refresh, so a "
        "corrected or official chart permanently wins for the area it covers.\n\n"
        "**Accepted geometry** (coordinates are `[longitude, latitude]`, per the GeoJSON standard):\n"
        "- `LineString` / `MultiLineString` - open shoreline.\n"
        "- `Polygon` / `MultiPolygon` - every ring is treated as shoreline to route around. "
        "This is how you import a landmass, a shallow reef, a marine sanctuary, a military zone "
        "or any other exclusion area.\n"
        "- `Feature`, `FeatureCollection`, `GeometryCollection` - unwrapped recursively.\n\n"
        "**Fields**:\n"
        "- `geojson` (required): the GeoJSON object.\n"
        "- `label`: operator note stored with the tiles, e.g. `NOAA ENC US5FL11M - Biscayne Bay`.\n"
        "- `replace_existing`: `true` (default) overwrites previous admin geometry in the tiles "
        "this upload touches; `false` merges into it.\n\n"
        "Useful sources: NOAA ENC (free, US waters), OpenStreetMap water polygons, Natural Earth. "
        "Maximum 500,000 segments per upload - split larger regions."
    ),
)
@router.post(
    "/admin/marine/coastline/import",
    response_model=CoastlineImportResponse,
    tags=["Admin Marine Coastline"],
    summary="Import Coastline / Exclusion GeoJSON",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def import_coastline_geojson(
    request: Request,
    body: CoastlineImportRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await coastline_admin_service.import_geojson(
        db=db,
        geojson=body.geojson,
        label=body.label,
        replace_existing=body.replace_existing,
    )
    return CoastlineImportResponse(**result)


@admin_router.delete(
    "/admin/marine/coastline",
    response_model=CoastlinePurgeResponse,
    summary="Purge Cached Coastline Tiles",
    description=(
        "Deletes cached coastline tiles, forcing a re-fetch on the next route through that water.\n\n"
        "**Query parameters** (at least one is required):\n"
        "- `source`: `overpass` (safe - just re-fetches) or `admin` (**permanently discards an "
        "import**).\n"
        "- `min_lat`, `min_lon`, `max_lat`, `max_lon`: limit to a bounding box. All four must be "
        "given together, and each minimum must be strictly below its maximum. Any tile that "
        "**overlaps** the box is removed, not only those fully inside it.\n\n"
        "A request with no filter at all is rejected, so the whole cache cannot be wiped by "
        "accident."
    ),
)
@router.delete(
    "/admin/marine/coastline",
    response_model=CoastlinePurgeResponse,
    tags=["Admin Marine Coastline"],
    summary="Purge Cached Coastline Tiles",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def purge_coastline_tiles(
    request: Request,
    source: Optional[CoastlineSource] = Query(
        None, description="Limit to a source: overpass or admin",
    ),
    min_lat: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Bounding box minimum latitude"),
    min_lon: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Bounding box minimum longitude"),
    max_lat: Optional[float] = Query(None, ge=-90.0, le=90.0, description="Bounding box maximum latitude"),
    max_lon: Optional[float] = Query(None, ge=-180.0, le=180.0, description="Bounding box maximum longitude"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await coastline_admin_service.purge_tiles(
        db=db,
        source=source,
        min_lat=min_lat,
        min_lon=min_lon,
        max_lat=max_lat,
        max_lon=max_lon,
    )
    return CoastlinePurgeResponse(**result)
