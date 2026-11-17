import logging
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import limiter
from app.schemas.subscription import (
    RevenueCatWebhookPayload,
    SubscriptionPlansResponse,
    SubscriptionStatusResponse,
    SubscriptionSyncResponse,
)
from app.services.revenuecat_service import revenuecat_service

logger = logging.getLogger("subscription_endpoints")

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions & RevenueCat"])


@router.get(
    "/plans",
    response_model=SubscriptionPlansResponse,
    summary="Get Subscription Plans & Offerings",
    description="""
    Returns available in-app subscription plans, pricing tiers, and 14-day free trial information.
    
    Supported plans:
    - **Monthly**: $3.99 / month with 14 days free trial.
    - **Annual**: $34.99 / year with 14 days free trial (Save ~27%).
    
    The response contains the target entitlement ID (`gi_premium` or configured `RC_ENTITLEMENT_ID`)
    which unlocks full application functionality upon purchase.
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_subscription_plans(
    request: Request,
):
    return revenuecat_service.get_subscription_plans()


@router.get(
    "/status",
    response_model=SubscriptionStatusResponse,
    summary="Get Authenticated User Subscription Status",
    description="""
    Retrieves the authenticated user's current subscription, trial status, and days remaining.
    
    **Supported `subscription_status` values:**
    - `none`: User has never purchased or initiated a trial.
    - `trial`: User is currently in the active 14-day introductory free trial.
    - `active`: User has an active paid subscription.
    - `cancelled`: Auto-renewal is cancelled in the store, but access remains active until `subscription_expires_at`.
    - `expired`: Subscription or 14-day trial has ended without renewal. Access is locked.
    - `billing_issue`: Payment failed; Apple/Google is attempting billing retry.
    - `lifetime`: Lifetime manual VIP access granted by an administrator.
    
    **Supported `subscription_period_type` values:**
    - `trial`: Free introductory trial.
    - `normal`: Standard paid recurring subscription.
    - `intro`: Promotional introductory pricing.
    - `manual`: Admin-granted complimentary access.
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def get_subscription_status(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await revenuecat_service.get_user_subscription_status(db, current_user)


@router.post(
    "/sync",
    response_model=SubscriptionSyncResponse,
    summary="Synchronize Subscription with RevenueCat REST API",
    description="""
    Triggered by the mobile application immediately after completing a purchase via RevenueCat SDK
    or when restoring purchases.
    
    The backend connects to RevenueCat's REST API v2 (`/v2/projects/{project_id}/customers/{customer_id}/active_entitlements`)
    with a v1 fallback, reads authoritative store entitlements, updates MongoDB, and returns fresh status.
    """,
)
@limiter.limit(settings.RATE_LIMIT_PER_SECOND)
async def sync_subscription(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await revenuecat_service.sync_user_subscription(db, current_user)


@router.post(
    "/webhook",
    summary="RevenueCat Subscription Lifecycle Webhook Handler",
    description="""
    Receives real-time subscription lifecycle webhook notifications from RevenueCat.
    
    **Security:**
    Requires the exact `Authorization` header configured in the RevenueCat dashboard
    (`REVENUECAT_WEBHOOK_AUTH_TOKEN`). Verified via constant-time HMAC comparison.
    
    **Handled Events:**
    - `INITIAL_PURCHASE`: Activates 14-day free trial or regular subscription.
    - `RENEWAL`: Renews subscription or converts trial to paid access.
    - `CANCELLATION`: Flags auto-renewal cancelled while preserving access until expiration.
    - `UNCANCELLATION`: Clears cancellation flag when user re-subscribes.
    - `EXPIRATION`: Immediately revokes access and marks subscription status as expired.
    - `BILLING_ISSUE`: Records payment failure event.
    - `PRODUCT_CHANGE`: Upgrades or downgrades tier between monthly and annual.
    - `TRANSFER`: Re-aliases subscription to transferred user ID.
    
    **Idempotency:**
    All events are tracked in the `revenuecat_webhook_events` collection by unique `event.id`
    to guarantee that duplicate retries from RevenueCat are safely deduplicated.
    """,
)
async def revenuecat_webhook(
    request: Request,
    payload: RevenueCatWebhookPayload,
    authorization: Optional[str] = Header(None, alias="Authorization"),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    # 1. Verify Webhook Authorization Token
    is_valid = revenuecat_service.verify_webhook_token(authorization)
    if not is_valid:
        logger.warning("Unauthorized RevenueCat webhook request: Token mismatch.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing RevenueCat webhook authorization token.",
        )

    # 2. Process Webhook Event with Idempotency
    try:
        result = await revenuecat_service.process_webhook_event(db, payload)
        return result
    except Exception as e:
        logger.error(f"Error executing RevenueCat webhook processing: {str(e)}", exc_info=True)
        # Always return 200 with error summary to prevent webhook cascade if schema mismatch
        return {
            "status": "error",
            "message": str(e),
            "event_id": payload.event.id if payload.event else "unknown",
        }
