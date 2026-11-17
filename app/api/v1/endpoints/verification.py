from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.models.verification import IDType
from app.schemas.auth import MessageResponse
from app.schemas.verification import VerificationResponse
from app.services.verification_service import verification_service

router = APIRouter(prefix="/verifications", tags=["User Verification Flow"])


@router.post(
    "/id-document",
    response_model=VerificationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit ID Document (Step 1 of Verification)",
    description=(
        "Step 1 of 2-step verification: Upload identity document (front side required, back side optional) "
        "and select ID type (nid, passport, driving_license). Saves a draft verification request returning a unique verification document ID."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def submit_id_document(
    request: Request,
    id_type: IDType = Form(..., description="Type of ID document: nid, passport, driving_license"),
    front: UploadFile = File(..., description="Front side image file of ID document (required)"),
    back: Optional[UploadFile] = File(default=None, description="Optional back side image file of ID document (optional - no longer required for NID/cards)"),
    is_agree_accurate: bool = Form(True, description="User confirmation that provided information is accurate"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.submit_id_document(
        db=db,
        user=current_user,
        id_type=id_type,
        front_file=front,
        back_file=back,
        is_agree_accurate=is_agree_accurate,
    )
    return VerificationResponse(**result)


@router.post(
    "/{verification_id}/selfie",
    response_model=VerificationResponse,
    summary="Attach Selfie & Submit Verification for Admin Review (Step 2 of Verification)",
    description=(
        "Step 2 of 2-step verification: Upload selfie image attached with the ID. "
        "Updates verification status to pending_admin_approval and triggers notification to admin for verification check."
    ),
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def submit_selfie(
    request: Request,
    verification_id: str,
    selfie: UploadFile = File(..., description="Selfie image file attached with ID"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.submit_selfie(
        db=db,
        user=current_user,
        verification_id=verification_id,
        selfie_file=selfie,
    )
    return VerificationResponse(**result)


@router.get(
    "/me",
    response_model=VerificationResponse,
    summary="Get My Verification Request",
    description="Retrieve status and submitted details of current user's identity verification request.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_verification(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.get_my_verification(db=db, user=current_user)
    return VerificationResponse(**result)


@router.put(
    "/me",
    response_model=VerificationResponse,
    summary="Update / Re-verify My Verification Request",
    description="Update or re-submit ID document files or selfie image if previous verification request was rejected or in draft status.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_my_verification(
    request: Request,
    id_type: Optional[IDType] = Form(None, description="Optional updated ID document type"),
    front: Optional[UploadFile] = File(None, description="Optional updated front image file of ID document"),
    back: Optional[UploadFile] = File(None, description="Optional updated back image file of ID document"),
    selfie: Optional[UploadFile] = File(None, description="Optional updated selfie image file"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.update_my_verification(
        db=db,
        user=current_user,
        id_type=id_type,
        front_file=front,
        back_file=back,
        selfie_file=selfie,
    )
    return VerificationResponse(**result)


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete My Verification Request",
    description="Delete current user's identity verification request document.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_my_verification(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await verification_service.delete_my_verification(db=db, user=current_user)
    return MessageResponse(message=result["message"])
