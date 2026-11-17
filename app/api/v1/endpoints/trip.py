from typing import List, Optional
from fastapi import APIRouter, Body, Depends, File, Form, Query, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.models.trip import FishingFrom, JoinRequestStatus, SkillLevel, WaterType
from app.schemas.auth import MessageResponse
from app.schemas.trip import (
    TripDeleteRequest,
    TripJoinRequestListResponse,
    TripJoinStatusUpdateRequest,
    TripListResponse,
    TripMemberListResponse,
    TripResponse,
    TripReviewListResponse,
    TripReviewRequest,
    TripReviewResponse,
    TripStatusDetailResponse,
)
from app.services.trip_datetime_service import resolve_timezone_name
from app.services.trip_service import trip_service

router = APIRouter(prefix="/trips", tags=["User Buddy Operation Flow"])


@router.post(
    "",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Fishing Trip (Buddy Up)",
    description=(
        "Create a new fishing trip / invitation. "
        "REQUIRES USER TO BE IDENTITY VERIFIED (is_identity_verified == true). "
        "If not verified, returns 403 Forbidden with instruction message. Uploads trip cover photo to AWS S3. "
        "what_to_bring accepts a list of items or comma-separated string. "
        "Trip timezone is derived from client timezone query parameter (?timezone=) or X-Timezone header."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_trip(
    request: Request,
    file: UploadFile = File(..., description="Trip cover image file"),
    trip_name: str = Form(..., description="Trip name/title"),
    water_type: WaterType = Form(..., description="Water type: fresh, salt, brackish"),
    fishing_from: FishingFrom = Form(..., description="Fishing from: land or boat"),
    boat_type: Optional[str] = Form(None, description="Boat type (required if fishing_from == boat)"),
    required_skill_level: SkillLevel = Form(..., description="Required skill level: all, beginner, intermediate, advanced"),
    description: str = Form(..., description="Trip detailed description"),
    what_to_bring: Optional[List[str]] = Form(None, description="List of items to bring (or comma-separated string e.g. 'Rods, Sunblock, Tackle')"),
    date: str = Form(..., description="Trip date (e.g. 2026-08-20)"),
    time: str = Form(..., description="Start time (e.g. 06:30 AM)"),
    rsvp_deadline: Optional[str] = Form(None, description="Optional RSVP deadline to join request. Must be at least 1 hour before trip start date and time. Provide in local time (e.g. '2026-09-21 14:45:59') or with offset ('2026-09-21T14:45:59+06:00'). Note: appending 'Z' designates UTC time."),
    open_spots: int = Form(..., ge=1, le=6, description="Number of available participant spots (1-6)"),
    city: str = Form(..., description="City where the trip/meeting is located"),
    state: str = Form(..., description="State where the trip/meeting is located"),
    meeting_address: str = Form(..., description="Meeting point location address"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    tz = getattr(request.state, "timezone", None)
    if not tz:
        raw_tz = (
            request.query_params.get("timezone")
            or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
            or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        )
        tz = resolve_timezone_name(raw_tz)

    result = await trip_service.create_trip(
        db=db,
        user=current_user,
        file=file,
        trip_name=trip_name,
        water_type=water_type,
        fishing_from=fishing_from,
        boat_type=boat_type,
        required_skill_level=required_skill_level,
        description=description,
        what_to_bring=what_to_bring,
        date=date,
        time=time,
        timezone=tz,
        rsvp_deadline=rsvp_deadline,
        open_spots=open_spots,
        city=city,
        state=state,
        meeting_address=meeting_address,
    )
    return TripResponse(**result)


@router.get(
    "",
    response_model=TripListResponse,
    summary="Get Fishing Trips Feed (Buddy Up Screen)",
    description=(
        "Retrieve paginated list of fishing trips for mobile screens (Buddy Up). "
        "Supports filter_type parameter:\n"
        "- 'browse': Discover upcoming community trips available to join (excludes trips hosted by current user, past trips, trips where current user is already an accepted/pending participant, or trips with no open spots remaining).\n"
        "- 'buddies' / 'my_buddies': Upcoming trips hosted or joined by user's buddies that current user has not joined yet (strictly upcoming/active).\n"
        "- 'my_trips': Personal upcoming trip dashboard showing upcoming active trips hosted by current user or trips where current user has requested/joined (excludes past/completed/cancelled trips).\n"
        "- 'completed': User's completed trips where current user was host or an accepted participant.\n"
        "- 'cancelled' / 'canceled': Cancelled trips where current user was host or participant.\n"
        "- 'history' / 'past' / 'my_history': Comprehensive past trip history (completed, cancelled, or past date) where current user hosted or participated.\n"
        "Supports multi-field keyword search across trip name, city/state, meeting address, host name/username, or joined member name."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trips_feed(
    request: Request,
    filter_type: str = Query("browse", description="Filter tab: 'browse', 'buddies', 'my_trips', 'completed', 'cancelled', 'history'"),
    search: Optional[str] = Query(None, description="Optional search term by trip name, address, owner name, or joined member name"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    result = await trip_service.get_trips_feed(
        db=db,
        user=current_user,
        filter_type=filter_type,
        search=search,
        page=page,
        size=size,
        offset=offset,
        viewer_tz=viewer_tz,
    )
    return TripListResponse(**result)


@router.delete(
    "/history",
    response_model=MessageResponse,
    summary="Clear All Trip History",
    description="Removes/hides all past, completed, and cancelled trips from the authenticated user's history and feed.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def clear_trip_history(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.clear_trip_history(db=db, user=current_user)
    return MessageResponse(message=result["message"])


@router.delete(
    "/history/{trip_id}",
    response_model=MessageResponse,
    summary="Delete Trip from History (Alias)",
    description="Alias for DELETE /trips/{trip_id}/history.",
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_trip_from_history_alias(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.delete_trip_from_history(db=db, user=current_user, trip_id=trip_id)
    return MessageResponse(message=result["message"])


@router.get(
    "/{trip_id}",
    response_model=TripResponse,
    summary="Get Single Trip Details",
    description="Retrieve full details of a specific fishing trip including owner info, joined members list, open spots, and current user's join status.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trip_by_id(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    result = await trip_service.get_trip_by_id(
        db=db,
        user=current_user,
        trip_id=trip_id,
        viewer_tz=viewer_tz,
    )
    return TripResponse(**result)


@router.put(
    "/{trip_id}",
    response_model=TripResponse,
    summary="Update Trip Details (Owner Only)",
    description=(
        "Update trip parameters or cover photo. Only allowed for the trip creator/owner. "
        "Trip timezone can be updated via client timezone query parameter (?timezone=) or X-Timezone header."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_trip(
    request: Request,
    trip_id: str,
    trip_name: Optional[str] = Form(None, description="Optional updated trip name"),
    water_type: Optional[WaterType] = Form(None, description="Optional updated water type"),
    fishing_from: Optional[FishingFrom] = Form(None, description="Optional updated fishing from"),
    boat_type: Optional[str] = Form(None, description="Optional updated boat type"),
    required_skill_level: Optional[SkillLevel] = Form(None, description="Optional updated skill level"),
    description: Optional[str] = Form(None, description="Optional updated description"),
    what_to_bring: Optional[List[str]] = Form(None, description="Optional updated list of items to bring"),
    date: Optional[str] = Form(None, description="Optional updated date"),
    time: Optional[str] = Form(None, description="Optional updated time"),
    rsvp_deadline: Optional[str] = Form(None, description="Optional updated RSVP deadline. Must be at least 1 hour before trip start date and time. Note: appending 'Z' designates UTC time."),
    open_spots: Optional[int] = Form(None, ge=1, le=6, description="Optional updated open spots count (1-6)"),
    city: Optional[str] = Form(None, description="Optional updated city"),
    state: Optional[str] = Form(None, description="Optional updated state"),
    meeting_address: Optional[str] = Form(None, description="Optional updated meeting address"),
    file: Optional[UploadFile] = File(None, description="Optional new trip cover photo file"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    # Check if client explicitly wants to update the venue timezone in the form
    form_tz = None
    try:
        form_data = await request.form()
        form_val = form_data.get("venue_timezone") or form_data.get("timezone")
        if form_val and isinstance(form_val, str) and form_val.strip():
            form_tz = form_val.strip()
    except Exception:
        pass

    update_tz = resolve_timezone_name(form_tz) if form_tz else None

    # Viewer timezone for localized response formatting
    raw_viewer_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    viewer_tz = resolve_timezone_name(raw_viewer_tz) if raw_viewer_tz else getattr(request.state, "timezone", None)

    result = await trip_service.update_trip(
        db=db,
        user=current_user,
        trip_id=trip_id,
        trip_name=trip_name,
        water_type=water_type,
        fishing_from=fishing_from,
        boat_type=boat_type,
        required_skill_level=required_skill_level,
        description=description,
        what_to_bring=what_to_bring,
        date=date,
        time=time,
        timezone=update_tz,
        rsvp_deadline=rsvp_deadline,
        open_spots=open_spots,
        city=city,
        state=state,
        meeting_address=meeting_address,
        file=file,
        viewer_tz=viewer_tz,
    )
    return TripResponse(**result)


@router.delete(
    "/{trip_id}",
    response_model=MessageResponse,
    summary="Delete Trip (Owner Only)",
    description=(
        "Delete a fishing trip. Only allowed for the trip owner. "
        "Accepts an optional cancellation reason in the request body. "
        "Sends in-app, OneSignal push notifications, and a styled HTML cancellation email to all confirmed participants."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_trip(
    request: Request,
    trip_id: str,
    body: Optional[TripDeleteRequest] = Body(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    reason = body.reason if body else None
    result = await trip_service.delete_trip(db=db, user=current_user, trip_id=trip_id, reason=reason)
    return MessageResponse(message=result["message"])


@router.delete(
    "/{trip_id}/history",
    response_model=MessageResponse,
    summary="Delete Trip from History (Host or Participant)",
    description=(
        "Removes/hides a specific fishing trip from the authenticated user's history and feeds. "
        "Allowed for both the trip host and any joined participant. "
        "Does not permanently delete the trip for other participants."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_trip_from_history(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.delete_trip_from_history(db=db, user=current_user, trip_id=trip_id)
    return MessageResponse(message=result["message"])


# --- Join Requests & Member Management Endpoints ---

@router.post(
    "/{trip_id}/join-requests",
    response_model=TripResponse,
    summary="Request to Join Trip",
    description=(
        "Submit a request to join a fishing trip. "
        "REQUIRES USER TO BE IDENTITY VERIFIED (is_identity_verified == true). "
        "If not verified, returns 403 Forbidden. Sends notification to trip owner."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def request_to_join_trip(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    tz = getattr(request.state, "timezone", None)
    if not tz:
        raw_tz = (
            request.query_params.get("timezone")
            or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
            or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        )
        tz = resolve_timezone_name(raw_tz)
    result = await trip_service.request_to_join_trip(db=db, user=current_user, trip_id=trip_id, viewer_tz=tz)
    return TripResponse(**result)


@router.get(
    "/{trip_id}/join-requests",
    response_model=TripJoinRequestListResponse,
    summary="Get Trip Join Requests (Owner Only - Paginated)",
    description="Retrieve paginated list of join requests for a trip. Accessible only by the trip owner.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trip_join_requests(
    request: Request,
    trip_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    status_filter: Optional[JoinRequestStatus] = Query(None, alias="status", description="Optional filter by request status: pending, accepted, declined"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.get_trip_join_requests(
        db=db,
        user=current_user,
        trip_id=trip_id,
        page=page,
        size=size,
        offset=offset,
        status_filter=status_filter,
    )
    return TripJoinRequestListResponse(**result)


@router.get(
    "/{trip_id}/members",
    response_model=TripMemberListResponse,
    summary="Get Confirmed Member List of a Trip (Owner Only)",
    description="Retrieve paginated list of confirmed/accepted participants of a trip mapped with user profile details.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trip_confirmed_members(
    request: Request,
    trip_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.get_trip_confirmed_members(
        db=db,
        user=current_user,
        trip_id=trip_id,
        page=page,
        size=size,
        offset=offset,
    )
    return TripMemberListResponse(**result)


@router.patch(
    "/{trip_id}/join-requests/{request_id}",
    response_model=TripResponse,
    summary="Accept or Decline Join Request (Owner Only)",
    description=(
        "Trip owner accepts or declines a join request. "
        "If accepted, open_spots is reduced by 1 and user becomes an accepted joined member. Sends notification to user."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def respond_to_join_request(
    request: Request,
    trip_id: str,
    request_id: str,
    body: TripJoinStatusUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    tz = getattr(request.state, "timezone", None)
    if not tz:
        raw_tz = (
            request.query_params.get("timezone")
            or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
            or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        )
        tz = resolve_timezone_name(raw_tz)
    result = await trip_service.respond_to_join_request(
        db=db,
        user=current_user,
        trip_id=trip_id,
        request_id=request_id,
        new_status=body.status,
        viewer_tz=tz,
    )
    return TripResponse(**result)


@router.delete(
    "/{trip_id}/join-requests/me",
    response_model=MessageResponse,
    summary="Cancel / Leave Trip Request",
    description="Current user cancels their pending join request or leaves an accepted trip (restoring open_spots by 1).",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def cancel_or_leave_trip(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await trip_service.cancel_or_leave_trip(db=db, user=current_user, trip_id=trip_id)
    return MessageResponse(message=result["message"])


# --- Trip Status, Completion & Review Endpoints ---

@router.get(
    "/{trip_id}/show-status",
    response_model=TripStatusDetailResponse,
    summary="Get Trip Status & Countdown Timer",
    description=(
        "Retrieve current trip status (upcoming, completed, cancelled) and countdown timer. "
        "Calculates remaining seconds and formatted countdown time string for upcoming trips."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trip_status_details(
    request: Request,
    trip_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    viewer_tz = (
        request.query_params.get("timezone")
        or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
        or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
    )
    result = await trip_service.get_trip_status_details(
        db=db,
        trip_id=trip_id,
        viewer_tz=viewer_tz,
    )
    return TripStatusDetailResponse(**result)


@router.patch(
    "/{trip_id}/complete",
    response_model=TripResponse,
    summary="Mark Trip as Completed (Owner Only)",
    description="Trip owner marks the fishing trip as completed.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def mark_trip_completed(
    request: Request,
    trip_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    tz = getattr(request.state, "timezone", None)
    if not tz:
        raw_tz = (
            request.query_params.get("timezone")
            or (request.headers.get("X-Timezone") if hasattr(request, "headers") else None)
            or (request.headers.get("Timezone") if hasattr(request, "headers") else None)
        )
        tz = resolve_timezone_name(raw_tz)
    result = await trip_service.mark_trip_completed(db=db, user=current_user, trip_id=trip_id, viewer_tz=tz)
    return TripResponse(**result)


from app.schemas.review import (
    TripReviewListResponse,
    TripReviewRequest,
    TripReviewResponse,
)
from app.services.review_service import review_service


@router.post(
    "/{trip_id}/reviews",
    response_model=TripReviewResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Trip Review (Two-Way: Buddy -> Host & Host -> Buddy)",
    description=(
        "Submit a 1.0 to 5.0 star rating and feedback comment for a concluded fishing trip.\n\n"
        "### 🔄 Two-Way Review Logic:\n"
        "1. **Buddy reviewing the Host**:\n"
        "   - `reviewee_user_id` is optional (automatically targets the trip host/creator).\n"
        "   - Creates a **Host Review** for the host's profile.\n"
        "2. **Host reviewing a Buddy**:\n"
        "   - `reviewee_user_id` is **REQUIRED** (must be a confirmed participant in this trip).\n"
        "   - Creates a **Buddy Review** for the participant's profile.\n\n"
        "### 🛡️ Constraints & Rules:\n"
        "- Trip must be `completed` (or scheduled date must have passed).\n"
        "- Only confirmed trip members and the host can review.\n"
        "- Users cannot review themselves (`reviewer != reviewee`).\n"
        "- Submitting again updates your existing review instead of creating duplicate records."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_trip_review(
    request: Request,
    trip_id: str,
    body: TripReviewRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await review_service.create_trip_review(
        db=db,
        trip_id=trip_id,
        current_user=current_user,
        payload=body,
    )
    return TripReviewResponse(**result)


@router.get(
    "/{trip_id}/reviews",
    response_model=TripReviewListResponse,
    summary="Get Trip Reviews (Paginated & Filterable)",
    description=(
        "Retrieve paginated reviews submitted for a specific fishing trip.\n\n"
        "**Filter Options**:\n"
        "- `review_type`: `all` (default), `host` (reviews received by the host), or `buddy` (reviews received by participants)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_trip_reviews(
    request: Request,
    trip_id: str,
    review_type: Optional[str] = Query("all", description="Review type filter: 'all', 'host', or 'buddy'"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await review_service.get_trip_reviews(
        db=db,
        trip_id=trip_id,
        page=page,
        size=size,
        offset=offset,
        review_type=review_type,
    )
    return TripReviewListResponse(**result)

