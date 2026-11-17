from datetime import datetime, timezone
from typing import Dict, Optional
from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.core.security import decode_jwt_token
from app.models.user import UserRole
from app.schemas.auth import (
    ChangePasswordRequest,
    CreateAdminRequest,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    MessageResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ResendOtpRequest,
    SigninRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.auth_service import auth_service, format_user_doc

user_router = APIRouter(prefix="/auth", tags=["Authentication"])
admin_router = APIRouter(prefix="/auth", tags=["Authentication"])
router = APIRouter(prefix="/auth", tags=["Authentication"])

security = HTTPBearer()
security_optional = HTTPBearer(auto_error=False)


# --- Dependencies ---

async def get_optional_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> Optional[dict]:
    if not credentials:
        return None
    try:
        return await get_current_user(request=request, credentials=credentials, db=db)
    except Exception:
        return None


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    token = credentials.credentials

    # Check token blacklist
    tokens_col = db["token_blacklist"]
    blacklisted = await tokens_col.find_one({"token": token}, {"_id": 1})
    if blacklisted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_jwt_token(token)
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    try:
        obj_id = ObjectId(user_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    users_col = db["users"]
    user = await users_col.find_one(
        {"_id": obj_id},
        {"password_hash": 0, "otp_code": 0, "reset_otp_code": 0},
    )

    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.get("is_blocked"):
        now = datetime.now(timezone.utc)
        blocked_until = user.get("blocked_until")
        if blocked_until:
            if blocked_until.tzinfo is None:
                blocked_until = blocked_until.replace(tzinfo=timezone.utc)
            if now >= blocked_until:
                await users_col.update_one(
                    {"_id": user["_id"]},
                    {"$set": {"is_blocked": False, "blocked_reason": None, "blocked_until": None, "blocked_days": None, "updated_at": now}},
                )
                user["is_blocked"] = False
                user["blocked_reason"] = None
                user["blocked_until"] = None
            else:
                reason = user.get("blocked_reason")
                until_str = blocked_until.strftime("%b %d, %Y at %H:%M UTC")
                msg = f"User account is suspended until {until_str}. Reason: {reason}" if reason else f"User account is suspended until {until_str}."
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=msg,
                    headers={"WWW-Authenticate": "Bearer"},
                )
        if user.get("is_blocked"):
            reason = user.get("blocked_reason")
            msg = f"User account is blocked. Reason: {reason}" if reason else "User account is blocked."
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=msg,
                headers={"WWW-Authenticate": "Bearer"},
            )
    user["timezone"] = getattr(request.state, "timezone", "UTC") if hasattr(request, "state") else "UTC"
    return user


async def get_current_admin_user(
    current_user: dict = Depends(get_current_user),
) -> dict:
    if current_user.get("role") != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required for this action.",
        )
    return current_user


# --- User-Only Endpoints ---

@user_router.post(
    "/signup",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Signup new user",
    description="Register a new user with email, password, confirm_password, and terms agreement. Unverified users can re-signup.",
)
@router.post(
    "/signup",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Signup new user",
    description="Register a new user with email, password, confirm_password, and terms agreement. Unverified users can re-signup.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def signup(
    request: Request,
    body: SignupRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.signup(db, body)
    return MessageResponse(message=result["message"], data={"email": body.email})


@user_router.post(
    "/verify-email",
    response_model=TokenResponse,
    summary="Verify Email with OTP",
    description="Verify email address using the 6-digit OTP. Accepts optional OneSignal ID.",
)
@router.post(
    "/verify-email",
    response_model=TokenResponse,
    summary="Verify Email with OTP",
    description="Verify email address using the 6-digit OTP. Accepts optional OneSignal ID.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def verify_email(
    request: Request,
    body: VerifyEmailRequest,
    background_tasks: BackgroundTasks,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.verify_email(db, body, background_tasks=background_tasks)
    return TokenResponse(**result)


@user_router.post(
    "/resend-otp",
    response_model=MessageResponse,
    summary="Resend OTP",
    description="Resend verification OTP email to an unverified registered user.",
)
@router.post(
    "/resend-otp",
    response_model=MessageResponse,
    summary="Resend OTP",
    description="Resend verification OTP email to an unverified registered user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def resend_otp(
    request: Request,
    body: ResendOtpRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.resend_otp(db, body)
    return MessageResponse(message=result["message"], data={"email": body.email})


@user_router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete Me",
    description="Permanently delete the authenticated user's account by verifying current password.",
)
@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete Me",
    description="Permanently delete the authenticated user's account by verifying current password.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def delete_me(
    request: Request,
    body: DeleteAccountRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.delete_me(db, current_user, password=body.password)
    return MessageResponse(message=result["message"])


# --- Shared Endpoints (User, Admin, All) ---

@user_router.post(
    "/signin",
    response_model=TokenResponse,
    summary="Signin",
    description="Authenticate user with email and password. Accepts optional OneSignal ID.",
)
@admin_router.post(
    "/signin",
    response_model=TokenResponse,
    summary="Signin",
    description="Authenticate admin with email and password.",
)
@router.post(
    "/signin",
    response_model=TokenResponse,
    summary="Signin",
    description="Authenticate user with email and password. Accepts optional OneSignal ID.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def signin(
    request: Request,
    body: SigninRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.signin(db, body)
    return TokenResponse(**result)


@user_router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Token",
    description="Obtain new access token using a valid refresh token.",
)
@admin_router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Token",
    description="Obtain new access token using a valid refresh token.",
)
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Token",
    description="Obtain new access token using a valid refresh token.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def refresh(
    request: Request,
    body: RefreshTokenRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.refresh_token(db, body)
    return TokenResponse(**result)


@user_router.post(
    "/signout",
    response_model=MessageResponse,
    summary="Signout",
    description="Sign out current user and revoke authentication token.",
)
@admin_router.post(
    "/signout",
    response_model=MessageResponse,
    summary="Signout",
    description="Sign out current admin and revoke authentication token.",
)
@router.post(
    "/signout",
    response_model=MessageResponse,
    summary="Signout",
    description="Sign out current user and revoke authentication token.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def signout(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.signout(db, credentials.credentials)
    return MessageResponse(message=result["message"])


@user_router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Forgot Password",
    description="Request a 6-digit OTP for resetting account password.",
)
@admin_router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Forgot Password",
    description="Request a 6-digit OTP for resetting account password.",
)
@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Forgot Password",
    description="Request a 6-digit OTP for resetting account password.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def forgot_password(
    request: Request,
    body: ForgotPasswordRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.forgot_password(db, body)
    return MessageResponse(message=result["message"], data={"email": body.email})


@user_router.post(
    "/reset-password",
    response_model=TokenResponse,
    summary="Reset Password",
    description="Verify OTP and reset password. Returns access token and refresh token.",
)
@admin_router.post(
    "/reset-password",
    response_model=TokenResponse,
    summary="Reset Password",
    description="Verify OTP and reset password. Returns access token and refresh token.",
)
@router.post(
    "/reset-password",
    response_model=TokenResponse,
    summary="Reset Password",
    description="Verify OTP and reset password. Returns access token and refresh token.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def reset_password(
    request: Request,
    body: ResetPasswordRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.reset_password(db, body)
    return TokenResponse(**result)


@user_router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change Password",
    description="Change password for currently authenticated user.",
)
@admin_router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change Password",
    description="Change password for currently authenticated admin.",
)
@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change Password",
    description="Change password for currently authenticated user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def change_password(
    request: Request,
    body: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    result = await auth_service.change_password(db, current_user, body)
    return MessageResponse(message=result["message"])


@user_router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Me",
    description="Retrieve details of currently authenticated user.",
)
@admin_router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Me",
    description="Retrieve details of currently authenticated admin.",
)
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Me",
    description="Retrieve details of currently authenticated user.",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_me(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    return format_user_doc(current_user)


# --- Admin-Only Endpoints ---

@admin_router.post(
    "/admin/create-admin",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Admin User",
    description="Create a new Admin user. Requires the admin creation secret key configured in .env (can be passed via 'secret_key' query parameter or in the JSON request body).",
)
@router.post(
    "/admin/create-admin",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Admin User",
    description="Create a new Admin user. Requires the admin creation secret key configured in .env (can be passed via 'secret_key' query parameter or in the JSON request body).",
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def create_admin(
    request: Request,
    body: CreateAdminRequest,
    secret_key: Optional[str] = Query(None, description="Admin creation secret key configured in .env"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    provided_secret = (body.secret_key or secret_key or "").strip()
    if not provided_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin creation secret key is required. Pass it in query parameter '?secret_key=...' or in the request body.",
        )
    if not settings.ADMIN_CREATION_SECRET or provided_secret != settings.ADMIN_CREATION_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin creation secret key.",
        )
    result = await auth_service.create_admin(db, body)
    return MessageResponse(message=result["message"], data=result.get("user"))

