from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import Depends, HTTPException, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.endpoints.auth import get_optional_current_user
from app.core.database import get_db
from app.models.user import UserRole


async def require_active_subscription(
    current_user: Optional[dict] = Depends(get_optional_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> Optional[dict]:
    """
    FastAPI dependency that enforces the subscription paywall.
    
    Access Rules:
    1. If user is unauthenticated, returns None (allowing public routes to function,
       while routes requiring authentication will still raise 401 via get_current_user).
    2. Admin accounts bypass the paywall automatically.
    3. Regular logged-in users must have `is_subscription_active == True`.
    4. If `subscription_expires_at` is set and has elapsed, the user is marked expired in DB and blocked.
    5. Blocked users receive HTTP 403 Forbidden with detail code 'SUBSCRIPTION_REQUIRED'.
    """
    if current_user is None:
        return None

    # 1. Admin accounts always bypass paywall
    if current_user.get("role") == UserRole.ADMIN:
        return current_user

    now = datetime.now(timezone.utc)
    is_active = bool(current_user.get("is_subscription_active", False))
    expires_at = current_user.get("subscription_expires_at")

    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    # 2. Check if expired by clock (auto-heal DB state)
    if is_active and expires_at and expires_at <= now:
        is_active = False
        await db["users"].update_one(
            {"_id": current_user["_id"]},
            {
                "$set": {
                    "is_subscription_active": False,
                    "subscription_status": "expired",
                    "subscription_cancel_at_period_end": False,
                    "updated_at": now,
                }
            },
        )
        current_user["is_subscription_active"] = False
        current_user["subscription_status"] = "expired"

    # 3. Valid active subscription or trial
    if is_active and (expires_at is None or expires_at > now):
        return current_user

    # 4. Paywall Triggered: Raise 403 Forbidden
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Active subscription or 14-day free trial required to access this feature.",
        headers={
            "WWW-Authenticate": "Bearer",
            "X-Error-Code": "SUBSCRIPTION_REQUIRED",
        },
    )
