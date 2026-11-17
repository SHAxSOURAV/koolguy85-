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

    # Subscription & RevenueCat Entitlement Fields
    is_subscription_active: bool = Field(default=False, description="Whether user currently has active paid access or active trial")
    subscription_status: str = Field(default="none", description="Supported values: none, trial, active, cancelled, expired, billing_issue, lifetime")
    subscription_tier: Optional[str] = Field(default=None, description="Plan tier: monthly, yearly, manual, lifetime")
    subscription_expires_at: Optional[datetime] = Field(default=None, description="UTC expiry datetime of subscription/trial")
    subscription_product_id: Optional[str] = Field(default=None, description="App Store / Google Play product identifier")
    subscription_period_type: Optional[str] = Field(default=None, description="Period type: trial, normal, intro, manual")
    subscription_original_purchase_at: Optional[datetime] = Field(default=None, description="First purchase datetime")
    subscription_latest_purchase_at: Optional[datetime] = Field(default=None, description="Most recent renewal/purchase datetime")
    subscription_environment: Optional[str] = Field(default=None, description="Environment: SANDBOX, PRODUCTION")
    subscription_is_sandbox: bool = Field(default=False, description="True if purchase made in Sandbox/Testflight")
    subscription_cancel_at_period_end: bool = Field(default=False, description="True if user cancelled auto-renew but current period is still unexpired")
    subscription_entitlement_id: Optional[str] = Field(default=None, description="Active RevenueCat entitlement identifier")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
