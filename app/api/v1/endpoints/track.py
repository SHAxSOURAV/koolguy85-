"""
REST Endpoints for GPS Track Recording and Breadcrumb Path History.

Lifecycle:
1. POST /api/v1/tracks/start -> Start a new GPS recording session (get track_id).
2. Connect to WebSocket ws://<host>/api/v1/ws/tracks/{track_id}?token=... to stream points.
   (Or use POST /api/v1/tracks/{track_id}/point for HTTP fallback/offline buffered sync).
3. POST /api/v1/tracks/{track_id}/pause -> Pause recording.
4. POST /api/v1/tracks/{track_id}/resume -> Resume recording.
5. POST /api/v1/tracks/{track_id}/stop -> Conclude session, calculate duration & distance statistics.
6. GET /api/v1/tracks/{track_id} -> Retrieve the complete path with all recorded GPS points.
7. GET /api/v1/tracks -> List all saved tracks for the user.
8. DELETE /api/v1/tracks/{track_id} -> Delete a track and all its breadcrumbs.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.auth import MessageResponse
from app.schemas.track import (
    TrackDetailResponse,
    TrackListResponse,
    TrackPointCreateRequest,
    TrackPointResponse,
    TrackPointsChunkResponse,
    TrackStartRequest,
    TrackStopRequest,
    TrackSummaryResponse,
)
from app.services.track_service import track_service

router = APIRouter(prefix="/tracks", tags=["GPS Track Recording & Breadcrumbs"])


@router.post(
    "/start",
    response_model=TrackSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a New GPS Tracking Session",
    description=(
        "Initiate a live GPS tracking and breadcrumb recording session.\n\n"
        "**Fields**:\n"
        "- `title` (optional): Name for the track. Defaults to 'Track on <Date/Time>' if omitted.\n"
        "- `activity_type` (optional): One of `boat`, `fishing`, `kayak`, `sailing`, `drive`, `walk`. Default: `boat`.\n"
        "- `vessel_profile_id` (optional): Saved vessel profile ID to associate with this trip.\n"
        "- `notes` (optional): Free-form notes up to 2000 characters.\n"
        "- `replace_active` (boolean, default: `false`): If true, gracefully completes any previous active track.\n\n"
        "**Next step**:\n"
        "Connect to `ws://<host>/api/v1/ws/tracks/{track_id}?token=<JWT>` and stream coordinates."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def start_tracking(
    request: Request,
    payload: TrackStartRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.start_track(
        db=db,
        user=current_user,
        title=payload.title,
        activity_type=payload.activity_type,
        vessel_profile_id=payload.vessel_profile_id,
        notes=payload.notes,
        replace_active=payload.replace_active,
    )
    return TrackSummaryResponse(**result)


@router.post(
    "/{track_id}/point",
    response_model=TrackPointResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record GPS Point via HTTP (Fallback / Buffered Sync)",
    description=(
        "Record a single GPS fix via standard HTTP REST.\n\n"
        "*(Note: WebSocket `ws://<host>/api/v1/ws/tracks/{track_id}` is recommended for lower latency, "
        "but this HTTP endpoint is ideal for offline sync or buffered points.)*\n\n"
        "**Fields**:\n"
        "- `latitude` (required): Latitude (-90.0 to 90.0).\n"
        "- `longitude` (required): Longitude (-180.0 to 180.0).\n"
        "- `speed_mph` (optional): Ground speed in miles per hour.\n"
        "- `heading_degrees` (optional): Bearing in degrees 0-360.\n"
        "- `accuracy_meters` (optional): GPS estimated accuracy in meters.\n"
        "- `altitude_meters` (optional): Elevation in meters.\n"
        "- `recorded_at` (optional): Device GPS fix timestamp (ISO-8601 UTC)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def record_point_http(
    request: Request,
    track_id: str,
    payload: TrackPointCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    user_id_str = str(current_user["_id"])
    result = await track_service.record_point(
        db=db,
        user_id=user_id_str,
        track_id=track_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed_mph=payload.speed_mph,
        heading_degrees=payload.heading_degrees,
        accuracy_meters=payload.accuracy_meters,
        altitude_meters=payload.altitude_meters,
        recorded_at=payload.recorded_at,
    )
    return TrackPointResponse(**result["point"])


@router.post(
    "/{track_id}/pause",
    response_model=TrackSummaryResponse,
    summary="Pause GPS Tracking",
    description="Pauses point recording for a track in 'recording' state.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def pause_tracking(
    request: Request,
    track_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.pause_track(db=db, user=current_user, track_id=track_id)
    return TrackSummaryResponse(**result)


@router.post(
    "/{track_id}/resume",
    response_model=TrackSummaryResponse,
    summary="Resume GPS Tracking",
    description="Resumes point recording for a track in 'paused' state.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def resume_tracking(
    request: Request,
    track_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.resume_track(db=db, user=current_user, track_id=track_id)
    return TrackSummaryResponse(**result)


@router.post(
    "/{track_id}/stop",
    response_model=TrackSummaryResponse,
    summary="Stop / Finish GPS Tracking Session",
    description=(
        "Conclude an active GPS tracking session.\n\n"
        "Computes final total distance, duration, average speed, and seals the track.\n\n"
        "**Fields**:\n"
        "- `title` (optional): Update the final title upon completing the track.\n"
        "- `notes` (optional): Notes or catch recap for this track.\n"
        "- `discard` (boolean, default: false): If true, marks status as 'discarded'."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def stop_tracking(
    request: Request,
    track_id: str,
    payload: TrackStopRequest = TrackStopRequest(),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.stop_track(
        db=db,
        user=current_user,
        track_id=track_id,
        title=payload.title,
        notes=payload.notes,
        discard=payload.discard,
    )
    return TrackSummaryResponse(**result)


@router.get(
    "",
    response_model=TrackListResponse,
    summary="List My Recorded Tracks",
    description=(
        "Retrieve a paginated list of all GPS tracks recorded by the authenticated user.\n\n"
        "**Query parameters**:\n"
        "- `status`: Filter by track status (`recording`, `paused`, `completed`, `discarded`).\n"
        "- `activity_type`: Filter by mode (`boat`, `fishing`, `kayak`, `sailing`, `drive`, `walk`).\n"
        "- `limit`: Max items per page (default: 50, max: 100).\n"
        "- `skip`: Pagination offset (default: 0)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def list_tracks(
    request: Request,
    status: Optional[str] = Query(None, description="Filter by status (recording, completed, paused, discarded)"),
    activity_type: Optional[str] = Query(None, description="Filter by activity (boat, fishing, etc.)"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    skip: int = Query(0, ge=0, description="Items to skip"),
    include_polyline: bool = Query(False, description="Whether to include preview polyline coordinates (default: false for fast loading)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.list_tracks(
        db=db,
        user=current_user,
        status_filter=status,
        activity_type=activity_type,
        limit=limit,
        skip=skip,
        include_polyline=include_polyline,
    )
    return TrackListResponse(**result)


@router.get(
    "/{track_id}",
    response_model=TrackDetailResponse,
    summary="Get Recorded Track by ID (with All GPS Breadcrumb Points)",
    description=(
        "Retrieve full details of a recorded track session including **all historical GPS coordinates**.\n\n"
        "**Fields returned**:\n"
        "- Track summary (title, status, duration, distance in miles/km/nm, average/max speed).\n"
        "- `points`: Array of sequential GPS points (`latitude`, `longitude`, `speed_mph`, `heading_degrees`, `recorded_at`).\n"
        "- `preview_polyline`: Downsampled overview polyline `[[lat, lng], ...]`.\n"
        "- `websocket_url`: WebSocket connection URL for streaming live points."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_track(
    request: Request,
    track_id: str,
    include_points: bool = Query(True, description="Whether to include full granular GPS points array"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.get_track(
        db=db,
        user=current_user,
        track_id=track_id,
        include_points=include_points,
    )
    return TrackDetailResponse(**result)


@router.get(
    "/{track_id}/points",
    response_model=TrackPointsChunkResponse,
    summary="Get GPS Track Breadcrumb Points (Chunked / Paginated)",
    description=(
        "Retrieve sequential GPS breadcrumb points for a track session in safe chunks (up to 1,000 points per request).\n\n"
        "Ideal for streaming track replay, lazy-loading map polylines, and avoiding heavy in-memory JSON payloads."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_track_points(
    request: Request,
    track_id: str,
    skip: int = Query(0, ge=0, description="Number of points to skip for pagination offset"),
    limit: int = Query(500, ge=1, le=1000, description="Maximum number of points to retrieve per chunk"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await track_service.get_track_points_chunked(
        db=db,
        user=current_user,
        track_id=track_id,
        skip=skip,
        limit=limit,
    )
    return TrackPointsChunkResponse(**result)



@router.delete(
    "/{track_id}",
    response_model=MessageResponse,
    summary="Delete a Recorded Track",
    description="Permanently deletes a recorded track and cascades deletion to all its GPS points.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_track(
    request: Request,
    track_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    await track_service.delete_track(db=db, user=current_user, track_id=track_id)
    return MessageResponse(message=f"Track {track_id} and all associated GPS points deleted successfully.")
