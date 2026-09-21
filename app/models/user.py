import enum
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field


class UserRole(str, enum.Enum):
    ADMIN = "Admin"
    USER = "User"


class UserModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    email: str
    hashed_password: str
    role: UserRole = UserRole.USER
    is_verified: bool = False
    is_identity_verified: bool = False
    is_onboarding_complete: bool = False
    is_blocked: bool = False
    blocked_reason: Optional[str] = None
    blocked_until: Optional[datetime] = None
    blocked_days: Optional[int] = None
    is_hidden: bool = False
    onesignal_id: Optional[str] = None

    # OTP fields for email verification
    otp_code: Optional[str] = None
    otp_expires_at: Optional[datetime] = None

    # OTP fields for password reset
    reset_otp_code: Optional[str] = None
    reset_otp_expires_at: Optional[datetime] = None

    is_active: bool = True
    timezone: Optional[str] = Field(default="UTC", description="User preferred timezone")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
