from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.admin_profile import (
    AdminProfileMessageResponse,
    AdminProfileResponse,
    UpdateAdminPasswordRequest,
    UpdateAdminProfileJsonRequest,
)
from app.services.admin_profile_service import admin_profile_service

admin_router = APIRouter(prefix="/admin/profile", tags=["Admin Profile Management"])
router = APIRouter(prefix="/admin/profile", tags=["Admin Profile Management"])


@admin_router.get(
    "",
    response_model=AdminProfileResponse,
    summary="Get Logged-in Admin Profile Information (Manage Profile Screen)",
    description=(
        "Retrieve the authenticated admin's profile information matching the **Manage Profile** screen.\n\n"
        "**Fields Returned**:\n"
        "- `full_name`: Admin Full Name (e.g. `Roberts Junior`).\n"
        "- `email`: Admin Email Address (e.g. `robert@canalotto.com`).\n"
        "- `phone_number`: Contact Phone / WhatsApp (e.g. `+1 919 555 0194`).\n"
        "- `initials`: 2-letter avatar initials badge (e.g. `RJ`).\n"
        "- `profile_picture`: AWS S3 avatar URL or null.\n"
        "- `role`: User role (`Admin`)."
    ),
)
@router.get(
    "",
    response_model=AdminProfileResponse,
    summary="Get Logged-in Admin Profile Information (Manage Profile Screen)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_admin_profile(
    request: Request,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_profile_service.get_admin_profile(db=db, current_admin=current_admin)


@admin_router.patch(
    "",
    response_model=AdminProfileResponse,
    summary="Update Admin Profile (Update Profile Button Action)",
    description=(
        "Update the admin's personal information and avatar picture.\n\n"
        "**Supported Fields**:\n"
        "- `full_name`: Admin Full Name (e.g. `Roberts Junior`).\n"
        "- `phone_number`: Contact Phone / WhatsApp number (e.g. `+1 919 555 0194`).\n"
        "- `email`: Admin Email Address.\n"
        "- `file`: Optional new profile picture image file (JPG, PNG, WebP)."
    ),
)
@router.patch(
    "",
    response_model=AdminProfileResponse,
    summary="Update Admin Profile (Update Profile Button Action)",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_admin_profile(
    request: Request,
    full_name: Optional[str] = Form(None, description="Updated full name (e.g. Roberts Junior)"),
    phone_number: Optional[str] = Form(None, description="Contact Phone / WhatsApp (e.g. +1 919 555 0194)"),
    email: Optional[str] = Form(None, description="Updated admin email address"),
    file: Optional[UploadFile] = File(None, description="Optional profile picture / avatar image"),
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_profile_service.update_admin_profile(
        db=db,
        current_admin=current_admin,
        full_name=full_name,
        phone_number=phone_number,
        email=email,
        file=file,
    )


@admin_router.patch(
    "/password",
    response_model=AdminProfileMessageResponse,
    summary="Update Admin Password (Update Password Button Action)",
    description=(
        "Change the logged-in admin's account password.\n\n"
        "**Fields**:\n"
        "- `current_password`: Current account password.\n"
        "- `new_password`: New password (minimum 8 characters).\n"
        "- `confirm_password`: Must match `new_password` exactly."
    ),
)
@router.patch(
    "/password",
    response_model=AdminProfileMessageResponse,
    summary="Update Admin Password (Update Password Button Action)",
)
@admin_router.post(
    "/password",
    response_model=AdminProfileMessageResponse,
    include_in_schema=False,
)
@router.post(
    "/password",
    response_model=AdminProfileMessageResponse,
    include_in_schema=False,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_admin_password(
    request: Request,
    body: UpdateAdminPasswordRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await admin_profile_service.update_admin_password(
        db=db,
        current_admin=current_admin,
        payload=body,
    )
