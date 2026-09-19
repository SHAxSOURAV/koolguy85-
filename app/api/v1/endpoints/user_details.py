from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.api.v1.endpoints.auth import get_current_user
from app.models.user_details import ExperienceLabel
from app.schemas.auth import MessageResponse
from app.schemas.user_details import UserDetailsResponse
from app.services.user_details_service import user_details_service

router = APIRouter(prefix="/user-details", tags=["User Onboarding Setup"])


@router.post(
    "",
    response_model=UserDetailsResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create User Details (Onboarding)",
    description="Upload profile picture to AWS S3 and save user profile details. Completes user onboarding (sets is_onboarding_complete = True).",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_user_details(
    request: Request,
    file: UploadFile = File(..., description="Profile picture image file"),
    full_name: str = Form(..., description="Full Name"),
    username: str = Form(..., description="Username (must start with @, e.g. @johndoe)"),
    city: str = Form(..., description="City"),
    state: str = Form(..., description="State"),
    experience_label: ExperienceLabel = Form(..., description="Experience level: beginner, intermediate, advanced"),
    favorite_fishing: Optional[List[str]] = Form(None, description="Optional list of favorite fishing styles/spots"),
    phone_number: Optional[str] = Form(None, description="Optional contact phone / WhatsApp number"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_details_service.create_user_details(
        db=db,
        user=current_user,
        file=file,
        full_name=full_name,
        username=username,
        city=city,
        state=state,
        experience_label=experience_label,
        favorite_fishing=favorite_fishing,
        phone_number=phone_number,
    )
    return UserDetailsResponse(**result)


@router.get(
    "/me",
    response_model=UserDetailsResponse,
    summary="Get My User Details",
    tags=["User Onboarding Setup", "User Profile Flow"],
    description="Retrieve current user's profile details.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_my_user_details(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_details_service.get_user_details(db, current_user)
    return UserDetailsResponse(**result)


@router.put(
    "/me",
    response_model=UserDetailsResponse,
    summary="Update My User Details",
    tags=["User Onboarding Setup", "User Profile Flow"],
    description="Update user profile details and optionally replace profile picture.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def update_my_user_details(
    request: Request,
    file: Optional[UploadFile] = File(None, description="Optional new profile picture image file"),
    full_name: Optional[str] = Form(None, description="Optional updated full name"),
    username: Optional[str] = Form(None, description="Optional updated username (must start with @)"),
    city: Optional[str] = Form(None, description="Optional updated city"),
    state: Optional[str] = Form(None, description="Optional updated state"),
    experience_label: Optional[ExperienceLabel] = Form(None, description="Optional updated experience level"),
    favorite_fishing: Optional[List[str]] = Form(None, description="Optional updated list of favorite fishing styles/spots"),
    phone_number: Optional[str] = Form(None, description="Optional updated phone number"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_details_service.update_user_details(
        db=db,
        user=current_user,
        file=file,
        full_name=full_name,
        username=username,
        city=city,
        state=state,
        experience_label=experience_label,
        favorite_fishing=favorite_fishing,
        phone_number=phone_number,
    )
    return UserDetailsResponse(**result)


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete My User Details",
    description="Delete user details profile and reset onboarding completion status to false.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_my_user_details(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await user_details_service.delete_user_details(db, current_user)
    return MessageResponse(message=result["message"])
