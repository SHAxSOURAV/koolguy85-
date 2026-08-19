from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_admin_user
from app.models.verification import VerificationStatus
from app.schemas.verification import VerificationListResponse, VerificationResponse, VerificationStatusUpdateRequest
from app.services.verification_service import verification_service

router = APIRouter(prefix="/admin/verifications", tags=["Admin Verification Flow"])


@router.get(
    "",
    response_model=VerificationListResponse,
    summary="Get Paginated Verification Requests List",
    description=(
        "Retrieve paginated list of user identity verification requests for admin dashboard review. "
        "Every request is mapped with user account and onboarding details (full_name, username, email, profile_picture)."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_verifications(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination offset (alternative to page)"),
    status_filter: Optional[VerificationStatus] = Query(None, alias="status", description="Optional status filter: draft, pending_admin_approval, approved, rejected"),
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.get_admin_verifications_list(
        db=db,
        page=page,
        size=size,
        offset=offset,
        status_filter=status_filter,
    )
    return VerificationListResponse(**result)


@router.get(
    "/{verification_id}",
    response_model=VerificationResponse,
    summary="Get Single Verification Request Details",
    description="Retrieve full verification request document by ID including uploaded document URLs and mapped user profile details.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_verification_by_id(
    request: Request,
    verification_id: str,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.get_admin_verification_by_id(db=db, verification_id=verification_id)
    return VerificationResponse(**result)


@router.patch(
    "/{verification_id}/status",
    response_model=VerificationResponse,
    summary="Approve or Reject Verification Request",
    description=(
        "Approve or reject a user identity verification request. "
        "If approved, user's is_identity_verified flag is set to True. "
        "If rejected, an optional rejection_reason can be specified. Notifies the user."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_verification_status(
    request: Request,
    verification_id: str,
    body: VerificationStatusUpdateRequest,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.update_verification_status(
        db=db,
        verification_id=verification_id,
        new_status=body.status,
        rejection_reason=body.rejection_reason,
    )
    return VerificationResponse(**result)
