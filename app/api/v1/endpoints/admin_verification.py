from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.models.verification import VerificationStatus
from app.schemas.verification import (
    BanUserFromVerificationRequest,
    HideVerificationRequest,
    RejectVerificationRequest,
    UserVerificationDetailResponse,
    VerificationListResponse,
    VerificationResponse,
    VerificationStatusUpdateRequest,
)
from app.services.verification_service import verification_service

router = APIRouter(prefix="/admin/verifications", tags=["Admin Verification Flow"])


@router.get(
    "",
    response_model=VerificationListResponse,
    summary="Get Paginated Verification Requests List",
    description=(
        "Retrieve a paginated list of identity verification requests for admin review. "
        "By default, returns active (non-hidden) verification requests. "
        "Each record is populated with the applicant's profile details (full_name, username, email, profile_picture, city, state, is_blocked).\n\n"
        "**Supported Status Filter Values**:\n"
        "- `draft`: Initial step submitted without selfie\n"
        "- `pending_admin_approval`: Awaiting admin review\n"
        "- `approved`: Approved identity verifications\n"
        "- `rejected`: Rejected identity verifications"
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_verifications(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    size: int = Query(10, ge=1, le=100, description="Items per page (max 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination skip offset (alternative to page)"),
    status_filter: Optional[VerificationStatus] = Query(None, alias="status", description="Filter by status: draft, pending_admin_approval, approved, rejected"),
    is_hidden: Optional[bool] = Query(False, description="Set True to query hidden requests, False to query active queue (default: False)"),
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.get_admin_verifications_list(
        db=db,
        page=page,
        size=size,
        offset=offset,
        status_filter=status_filter,
        is_hidden=is_hidden,
    )
    return VerificationListResponse(**result)


@router.get(
    "/hidden",
    response_model=VerificationListResponse,
    summary="Get Hidden Verification Requests List",
    description="Retrieve a paginated list of identity verification requests that have been hidden from the main review queue.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_hidden_admin_verifications(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    size: int = Query(10, ge=1, le=100, description="Items per page (max 100)"),
    offset: Optional[int] = Query(None, ge=0, description="Pagination skip offset"),
    status_filter: Optional[VerificationStatus] = Query(None, alias="status", description="Filter by status: draft, pending_admin_approval, approved, rejected"),
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.get_admin_verifications_list(
        db=db,
        page=page,
        size=size,
        offset=offset,
        status_filter=status_filter,
        is_hidden=True,
    )
    return VerificationListResponse(**result)


@router.get(
    "/user/{user_id}",
    response_model=UserVerificationDetailResponse,
    summary="Get User Identity Verification Details by User ID",
    description=(
        "Ultra-fast endpoint to retrieve identity verification data and document photos for a specific user ID.\n\n"
        "**Supported Status Values**:\n"
        "- `draft`: Step 1 submitted without selfie\n"
        "- `pending_admin_approval`: Awaiting admin review\n"
        "- `approved`: Approved identity verification\n"
        "- `rejected`: Rejected identity verification with reason\n\n"
        "**Supported Document ID Types**:\n"
        "- `nid`: National ID card\n"
        "- `passport`: Passport\n"
        "- `driving_license`: Driving License"
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_verification_by_user_id(
    request: Request,
    user_id: str,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await verification_service.get_user_verification(db=db, user_id=user_id)


@router.get(
    "/{verification_id}",
    response_model=VerificationResponse,
    summary="Get Single Verification Request Details",
    description="Retrieve complete verification request document by ID including uploaded document URLs (front, back, selfie), rejection reason, hide status, and applicant profile details.",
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
    "/{verification_id}/approve",
    response_model=VerificationResponse,
    summary="Approve Identity Verification Request",
    description=(
        "Approve the specified identity verification request.\n"
        "- Sets verification `status` to `approved`.\n"
        "- Sets `is_identity_verified` to `True` on the applicant's user record in the `users` collection.\n"
        "- Automatically sends an in-app system push notification to the user."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def approve_verification(
    request: Request,
    verification_id: str,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.approve_verification(db=db, verification_id=verification_id)
    return VerificationResponse(**result)


@router.patch(
    "/{verification_id}/reject",
    response_model=VerificationResponse,
    summary="Reject Identity Verification Request",
    description=(
        "Reject the specified identity verification request with a mandatory reason.\n"
        "- Sets verification `status` to `rejected` and stores `rejection_reason`.\n"
        "- Sets `is_identity_verified` to `False` on the applicant's user record.\n"
        "- Sends an in-app system push notification to the applicant containing the rejection reason."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def reject_verification(
    request: Request,
    verification_id: str,
    body: RejectVerificationRequest,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.reject_verification(
        db=db,
        verification_id=verification_id,
        rejection_reason=body.rejection_reason,
    )
    return VerificationResponse(**result)


@router.patch(
    "/{verification_id}/hide",
    response_model=VerificationResponse,
    summary="Hide / Unhide Verification Request",
    description=(
        "Hide this verification request from the main review queue (or unhide back to the active queue).\n"
        "- Pass `{\"is_hidden\": true, \"reason\": \"Duplicate attempt\"}` to hide.\n"
        "- Pass `{\"is_hidden\": false}` to restore to the active review queue."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def hide_verification(
    request: Request,
    verification_id: str,
    body: HideVerificationRequest,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.hide_verification(
        db=db,
        verification_id=verification_id,
        is_hidden=body.is_hidden,
        reason=body.reason,
    )
    return VerificationResponse(**result)


@router.patch(
    "/{verification_id}/ban",
    response_model=VerificationResponse,
    summary="Ban / Block User from Verification",
    description=(
        "Immediately ban/block the applicant account associated with this verification request.\n"
        "- Sets `is_blocked: True` and stores `blocked_reason` on the `users` collection.\n"
        "- Marks the verification request status as `rejected` with the ban reason.\n"
        "- Revokes applicant active sign-in access immediately."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def ban_user_from_verification(
    request: Request,
    verification_id: str,
    body: BanUserFromVerificationRequest,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.ban_user_from_verification(
        db=db,
        verification_id=verification_id,
        reason=body.reason,
    )
    return VerificationResponse(**result)


@router.patch(
    "/{verification_id}/status",
    response_model=VerificationResponse,
    summary="Approve or Reject Verification Request (Combined Status Endpoint)",
    description=(
        "Approve or reject a user identity verification request via status field.\n"
        "- Supported status values: `approved`, `rejected`.\n"
        "- If approved, sets `is_identity_verified` to `True`.\n"
        "- If rejected, sets `is_identity_verified` to `False` and stores `rejection_reason`."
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


@router.delete(
    "/{verification_id}/id-documents",
    response_model=VerificationResponse,
    summary="Purge / Delete NID & Document Files (Storage & Database)",
    description=(
        "Permanently delete uploaded NID/identity document photos (front, back, selfie) from AWS S3 storage and clear the URLs from the database.\n\n"
        "**Important Guarantee**:\n"
        "- Deleting NID files does **NOT** alter or revoke the user's verification status (e.g. approved users remain approved with `is_identity_verified=True`).\n"
        "- Only the file assets in S3 and document URLs in the database are deleted for privacy and compliance."
    ),
)
@router.delete(
    "/{verification_id}/nid-data",
    response_model=VerificationResponse,
    summary="Purge / Delete NID & Document Files (Alias)",
    description="Alias endpoint for deleting NID document files from storage and database without affecting verification approval status.",
    include_in_schema=True,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_verification_documents(
    request: Request,
    verification_id: str,
    background_tasks: BackgroundTasks,
    admin_user: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.purge_verification_documents(
        db=db,
        verification_id=verification_id,
        background_tasks=background_tasks,
    )
    return VerificationResponse(**result)

