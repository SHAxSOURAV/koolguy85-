from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole


# --- Request Schemas ---

class DeleteAccountRequest(BaseModel):
    password: str = Field(..., description="Current account password for confirmation")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "password": "Secure123@"
            }
        }
    )


class SignupRequest(BaseModel):
    email: EmailStr = Field(..., description="Valid email address (case-insensitive, auto-trimmed)")
    password: str = Field(..., min_length=8, max_length=32, description="Secure password (8-32 chars, requires uppercase, lowercase, number, symbol)")
    confirm_password: str = Field(..., min_length=8, max_length=32, description="Password confirmation")
    is_agree: bool = Field(..., description="Must agree to terms and conditions")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("is_agree")
    @classmethod
    def validate_is_agree(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("You must agree to the terms and conditions to sign up.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "confirm_password": "Secure123@",
                "email": "x1@yopmail.com",
                "is_agree": True,
                "password": "Secure123@"
            }
        }
    )


class VerifyEmailRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered email address (case-insensitive, auto-trimmed)")
    otp: str = Field(..., description="6-digit verification OTP code")
    onesignal_id: Optional[str] = Field(None, description="Optional OneSignal notification player ID")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("otp", mode="before")
    @classmethod
    def normalize_otp(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip()
        if isinstance(v, str) and (len(v) != 6 or not v.isdigit()):
            raise ValueError("OTP verification code must be a 6-digit numeric string.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x1@yopmail.com",
                "otp": "123456",
                "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789"
            }
        }
    )


class ResendOtpRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered email address (case-insensitive, auto-trimmed)")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x1@yopmail.com"
            }
        }
    )


class SigninRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered user email (case-insensitive, auto-trimmed)")
    password: str = Field(..., description="Account password")
    onesignal_id: Optional[str] = Field(None, description="Optional OneSignal notification player ID")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x1@yopmail.com",
                "password": "Secure123@",
                "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789"
            }
        }
    )


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., description="Valid JWT refresh token")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }
    )


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered user email to receive reset OTP (case-insensitive, auto-trimmed)")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x1@yopmail.com"
            }
        }
    )


class ResetPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered user email (case-insensitive, auto-trimmed)")
    otp: str = Field(..., description="6-digit reset OTP code")
    new_password: Optional[str] = Field(None, min_length=8, max_length=32, description="Optional new secure password")
    confirm_new_password: Optional[str] = Field(None, min_length=8, max_length=32, description="Optional confirmation of new password")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("otp", mode="before")
    @classmethod
    def normalize_otp(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip()
        if isinstance(v, str) and (len(v) != 6 or not v.isdigit()):
            raise ValueError("Reset OTP code must be a 6-digit numeric string.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x1@yopmail.com",
                "otp": "654321",
                "new_password": "Secure123@",
                "confirm_new_password": "Secure123@"
            }
        }
    )


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, max_length=32, description="New secure password")
    confirm_new_password: str = Field(..., min_length=8, max_length=32, description="Confirmation of new password")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "old_password": "Secure123@",
                "new_password": "Secure123@",
                "confirm_new_password": "Secure123@"
            }
        }
    )


class CreateAdminRequest(BaseModel):
    email: EmailStr = Field(..., description="Admin email address (case-insensitive, auto-trimmed)")
    password: str = Field(..., min_length=8, max_length=32, description="Secure password for admin")
    confirm_password: str = Field(..., min_length=8, max_length=32, description="Confirm admin password")
    secret_key: Optional[str] = Field(
        None,
        description="Admin creation secret key (configured in .env; can also be passed as query parameter ?secret_key=...)",
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: Any) -> Any:
        return v.strip().lower() if isinstance(v, str) else v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "x@yopmail.com",
                "password": "Secure123@",
                "confirm_password": "Secure123@",
                "secret_key": "your_admin_creation_secret"
            }
        }
    )


# --- Response Schemas ---

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    role: UserRole
    is_verified: bool
    is_identity_verified: bool = False
    is_onboarding_complete: bool = False
    is_blocked: bool = False
    onesignal_id: Optional[str] = None
    timezone: Optional[str] = "UTC"

    # Subscription State
    is_subscription_active: bool = Field(default=False, description="Whether user currently has active paid access or trial")
    subscription_status: str = Field(default="none", description="Supported values: none, trial, active, cancelled, expired, billing_issue, lifetime")
    subscription_tier: Optional[str] = Field(default=None, description="Subscribed tier: monthly, yearly, manual, lifetime")
    subscription_period_type: Optional[str] = Field(default=None, description="Period type: trial, normal, intro, manual")
    subscription_expires_at: Optional[datetime] = Field(default=None, description="Expiration datetime")
    subscription_cancel_at_period_end: bool = Field(default=False, description="Whether auto-renewal is cancelled but period unexpired")
    subscription_product_id: Optional[str] = Field(default=None, description="RevenueCat product ID")

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "64f8a9e102f4a56c7d8e9f01",
                "email": "x1@yopmail.com",
                "role": "User",
                "is_verified": True,
                "is_identity_verified": False,
                "is_onboarding_complete": False,
                "is_blocked": False,
                "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789",
                "is_subscription_active": True,
                "subscription_status": "trial",
                "subscription_tier": "monthly",
                "subscription_period_type": "trial",
                "subscription_expires_at": "2026-10-10T12:00:00Z",
                "subscription_cancel_at_period_end": False,
                "subscription_product_id": "com.marinenav.monthly",
                "created_at": "2026-08-01T10:00:00Z",
                "updated_at": "2026-08-01T10:05:00Z"
            }
        }
    )


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Optional[UserResponse] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "64f8a9e102f4a56c7d8e9f01",
                    "email": "x1@yopmail.com",
                    "role": "User",
                    "is_verified": True,
                    "is_identity_verified": False,
                    "is_onboarding_complete": False,
                    "is_blocked": False,
                    "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789",
                    "created_at": "2026-08-01T10:00:00Z",
                    "updated_at": "2026-08-01T10:05:00Z"
                }
            }
        }
    )


class MessageResponse(BaseModel):
    message: str
    data: Optional[Any] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Operation completed successfully.",
                "data": {
                    "email": "x1@yopmail.com"
                }
            }
        }
    )
