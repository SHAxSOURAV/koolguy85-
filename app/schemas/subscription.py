from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# -----------------------------------------------------------------
# Subscription Plans & Offerings Schemas
# -----------------------------------------------------------------

class SubscriptionPlanItem(BaseModel):
    """
    Metadata for an in-app subscription plan offered in the mobile app.
    Reflects App Store & Google Play product definitions configured in RevenueCat.
    """
    id: str = Field(..., description="Store Product ID matching RevenueCat configuration")
    name: str = Field(..., description="Display name of plan (e.g. Monthly, Annual)")
    price: float = Field(..., description="Price in USD")
    price_formatted: str = Field(..., description="Display price string (e.g. '$3.99', '$34.99')")
    currency: str = Field(default="USD", description="Currency code (ISO 4217)")
    billing_period: str = Field(..., description="Billing cycle: 'month' or 'year'")
    trial_days: int = Field(default=14, description="Number of days for introductory free trial (14 days)")
    trial_description: str = Field(..., description="Human readable trial explanation")
    savings_badge: Optional[str] = Field(default=None, description="Optional discount badge for marketing (e.g. 'Save 27%')")
    is_popular: bool = Field(default=False, description="Flag for UI highlight badge")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "com.marinenav.monthly",
                "name": "Monthly Plan",
                "price": 3.99,
                "price_formatted": "$3.99/month",
                "currency": "USD",
                "billing_period": "month",
                "trial_days": 14,
                "trial_description": "14 days free trial, then $3.99 a month",
                "savings_badge": None,
                "is_popular": False
            }
        }
    )


class SubscriptionPlansResponse(BaseModel):
    """
    Response schema returning available subscription tiers and entitlement config.
    """
    entitlement_id: str = Field(..., description="RevenueCat entitlement required to unlock app features")
    trial_period_days: int = Field(default=14, description="Default trial length in days across offered plans")
    trial_policy_note: str = Field(
        ...,
        description="Explains that user must subscribe or be in trial to access app features after 14 days"
    )
    plans: List[SubscriptionPlanItem] = Field(..., description="List of configured subscription tiers")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "entitlement_id": "gi_premium",
                "trial_period_days": 14,
                "trial_policy_note": "A 14-day free trial is included with all plans. After 14 days, an active subscription is required to continue using Marine Social Navigation features.",
                "plans": [
                    {
                        "id": "com.marinenav.monthly",
                        "name": "Monthly",
                        "price": 3.99,
                        "price_formatted": "$3.99 a month",
                        "currency": "USD",
                        "billing_period": "month",
                        "trial_days": 14,
                        "trial_description": "14 days free trial, then $3.99 a month",
                        "savings_badge": None,
                        "is_popular": False
                    },
                    {
                        "id": "com.marinenav.annual",
                        "name": "Annual",
                        "price": 34.99,
                        "price_formatted": "$34.99 one year",
                        "currency": "USD",
                        "billing_period": "year",
                        "trial_days": 14,
                        "trial_description": "14 days free trial, then $34.99 one year",
                        "savings_badge": "Save ~27%",
                        "is_popular": True
                    }
                ]
            }
        }
    )


# -----------------------------------------------------------------
# Subscription Status Schemas (User Facing)
# -----------------------------------------------------------------

class SubscriptionStatusResponse(BaseModel):
    """
    Comprehensive subscription state for the authenticated user.
    Used by mobile app to determine if paywall should be shown or dismissed.
    """
    is_subscription_active: bool = Field(
        ...,
        description="TRUE if user currently has valid access (either via active 14-day trial or paid subscription)"
    )
    subscription_status: str = Field(
        ...,
        description="Current state. Supported values: 'none' (never subscribed), 'trial' (in 14-day trial), 'active' (active paid), 'cancelled' (cancelled auto-renew but unexpired), 'expired' (lapsed/past due), 'billing_issue' (payment retry), 'lifetime' (admin granted lifetime access)"
    )
    subscription_tier: Optional[str] = Field(
        default=None,
        description="Subscribed tier. Supported values: 'monthly', 'yearly', 'manual', 'lifetime', or None"
    )
    subscription_period_type: Optional[str] = Field(
        default=None,
        description="Period type. Supported values: 'trial' (store free trial), 'normal' (standard paid), 'intro' (introductory price), 'manual' (admin granted)"
    )
    subscription_product_id: Optional[str] = Field(
        default=None,
        description="Store Product ID matching RevenueCat (e.g. 'com.marinenav.monthly' or 'com.marinenav.annual')"
    )
    subscription_expires_at: Optional[datetime] = Field(
        default=None,
        description="UTC expiration datetime of active period (null if none or lifetime)"
    )
    days_remaining: Optional[int] = Field(
        default=None,
        description="Number of full days left in current period or trial (null if expired or none)"
    )
    is_in_trial: bool = Field(
        default=False,
        description="TRUE if user is currently inside their 14-day free trial period"
    )
    cancel_at_period_end: bool = Field(
        default=False,
        description="TRUE if user cancelled auto-renewal in App Store / Google Play but access remains active until expires_at"
    )
    entitlement_id: str = Field(
        ...,
        description="Target RevenueCat entitlement identifier (configured in backend environment)"
    )
    environment: Optional[str] = Field(
        default=None,
        description="Store environment: 'SANDBOX' or 'PRODUCTION'"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "is_subscription_active": True,
                "subscription_status": "trial",
                "subscription_tier": "monthly",
                "subscription_period_type": "trial",
                "subscription_product_id": "com.marinenav.monthly",
                "subscription_expires_at": "2026-10-10T12:00:00Z",
                "days_remaining": 14,
                "is_in_trial": True,
                "cancel_at_period_end": False,
                "entitlement_id": "gi_premium",
                "environment": "PRODUCTION"
            }
        }
    )


class SubscriptionSyncResponse(BaseModel):
    """
    Response returned when client requests immediate sync against RevenueCat REST API.
    """
    message: str = Field(..., description="Summary of sync operation result")
    is_subscription_active: bool = Field(..., description="Current access status after sync")
    subscription_status: str = Field(..., description="Updated subscription status")
    subscription_expires_at: Optional[datetime] = Field(default=None, description="Expiration datetime")
    synced_at: datetime = Field(..., description="Timestamp when sync was executed")
    entitlement_found: bool = Field(..., description="Whether required entitlement was active in RevenueCat")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Subscription synchronized successfully with RevenueCat.",
                "is_subscription_active": True,
                "subscription_status": "active",
                "subscription_expires_at": "2026-10-26T12:00:00Z",
                "synced_at": "2026-09-26T12:15:00Z",
                "entitlement_found": True
            }
        }
    )


# -----------------------------------------------------------------
# Admin Subscription Management Schemas
# -----------------------------------------------------------------

class AdminGrantSubscriptionRequest(BaseModel):
    """
    Request payload for admin to manually grant subscription access to one or multiple users.
    """
    user_id: Optional[str] = Field(default=None, description="24-character hexadecimal MongoDB user ObjectId (single user)")
    user_ids: Optional[List[str]] = Field(default=None, description="List of MongoDB user ObjectIds for bulk grant")
    days: Optional[int] = Field(
        default=30,
        ge=1,
        le=3650,
        description="Number of days to grant access. Ignored if granting lifetime access."
    )
    is_lifetime: bool = Field(
        default=False,
        description="If True, grants permanent access without an expiration date"
    )
    tier: Optional[str] = Field(
        default=None,
        description="Granted tier. Defaults to 'lifetime' if is_lifetime else 'vip'"
    )
    reason: Optional[str] = Field(
        default="Admin manual complimentary access",
        description="Reason or internal note for grant"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_ids": ["64f8a9e102f4a56c7d8e9f01", "64f8a9e102f4a56c7d8e9f02"],
                "days": 30,
                "is_lifetime": False,
                "reason": "VIP community promotion"
            }
        }
    )


class AdminRevokeSubscriptionRequest(BaseModel):
    """
    Request payload for admin to immediately revoke subscription access from a user.
    """
    user_id: str = Field(..., description="24-character hexadecimal MongoDB user ObjectId")
    reason: Optional[str] = Field(
        default="Admin manual revocation",
        description="Reason or internal note for revocation"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "64f8a9e102f4a56c7d8e9f01",
                "reason": "Terms violation or requested refund"
            }
        }
    )


class AdminSubscriptionUserItem(BaseModel):
    """
    User subscription overview item for admin dashboard listing.
    """
    user_id: str
    email: str
    full_name: Optional[str] = None
    username: Optional[str] = None
    profile_picture: Optional[str] = None
    role: str
    is_subscription_active: bool
    subscription_status: str
    subscription_tier: Optional[str] = None
    subscription_period_type: Optional[str] = None
    subscription_product_id: Optional[str] = None
    subscription_expires_at: Optional[datetime] = None
    is_sandbox: bool = False
    registered_at: datetime
    updated_at: datetime


class AdminSubscriptionListResponse(BaseModel):
    """
    Paginated response for admin subscriber management.
    """
    total: int = Field(..., description="Total matching users")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    users: List[AdminSubscriptionUserItem] = Field(..., description="List of user subscription profiles")


class AdminSubscriptionStatsResponse(BaseModel):
    """
    Statistical aggregates for admin dashboard.
    """
    total_users: int = Field(..., description="Total registered users")
    active_subscriptions: int = Field(..., description="Users with active paid access or manual grant")
    active_trials: int = Field(..., description="Users currently in 14-day free trial")
    expired_subscriptions: int = Field(..., description="Users whose subscription or trial has lapsed")
    refunded_subscriptions: int = Field(default=0, description="Users whose subscription was refunded")
    unsubscribed_users: int = Field(..., description="Users who have never subscribed")
    conversion_rate_percentage: float = Field(..., description="Percentage of trial users who converted to paid")


class AdminSubscriptionHistoryItem(BaseModel):
    """
    Audit log entry showing state transition, source, and reason.
    """
    id: str
    user_id: str
    source: str
    previous_status: Optional[str] = None
    new_status: str
    is_active: bool
    tier: Optional[str] = None
    period_type: Optional[str] = None
    expires_at: Optional[datetime] = None
    reason: Optional[str] = None
    created_at: datetime


# -----------------------------------------------------------------
# RevenueCat Webhook Schemas
# -----------------------------------------------------------------

class RevenueCatWebhookEventData(BaseModel):
    """
    Validated structure of the 'event' object inside RevenueCat's webhook POST body.
    Reflects the official RevenueCat Webhook v1 specification.
    """
    id: str = Field(..., description="Unique event identifier for idempotency (e.g. '01GW...'), prevents double processing")
    type: str = Field(..., description="Event type: INITIAL_PURCHASE, RENEWAL, CANCELLATION, UNCANCELLATION, EXPIRATION, BILLING_ISSUE, PRODUCT_CHANGE, TRANSFER")
    app_user_id: str = Field(..., description="Customer ID passed from mobile app via Purchases.logIn (corresponds to user _id)")
    original_app_user_id: Optional[str] = Field(default=None, description="Original app user ID before aliasing or login")
    product_id: Optional[str] = Field(default=None, description="Store product identifier")
    entitlement_id: Optional[str] = Field(default=None, description="Entitlement identifier related to event")
    entitlement_ids: Optional[List[str]] = Field(default=None, description="List of all currently active entitlement identifiers")
    period_type: Optional[str] = Field(default=None, description="TRIAL, NORMAL, INTRO, PROMOTIONAL")
    purchased_at_ms: Optional[int] = Field(default=None, description="Purchase timestamp in milliseconds since epoch")
    expiration_at_ms: Optional[int] = Field(default=None, description="Expiration timestamp in milliseconds since epoch (null for non-expiring)")
    environment: Optional[str] = Field(default=None, description="SANDBOX or PRODUCTION")
    is_trial_conversion: Optional[bool] = Field(default=None, description="True if this renewal converted an introductory trial to paid")
    cancel_reason: Optional[str] = Field(default=None, description="Reason for cancellation: UNSUBSCRIBE, BILLING_ERROR, CUSTOMER_SUPPORT (refund)")
    expiration_reason: Optional[str] = Field(default=None, description="Reason for expiration: UNSUBSCRIBE, BILLING_ERROR, CUSTOMER_SUPPORT (refund)")
    transferred_from: Optional[List[str]] = Field(default=None, description="Source user IDs on TRANSFER event")
    transferred_to: Optional[List[str]] = Field(default=None, description="Destination user IDs on TRANSFER event")
    event_timestamp_ms: Optional[int] = Field(default=None, description="Timestamp when event occurred")

    model_config = ConfigDict(extra="ignore")


class RevenueCatWebhookPayload(BaseModel):
    """
    Root webhook payload received from RevenueCat server.
    """
    api_version: Optional[str] = Field(default="1.0", description="RevenueCat Webhook API schema version")
    event: RevenueCatWebhookEventData = Field(..., description="The subscription lifecycle event")

    model_config = ConfigDict(extra="ignore")
