import hmac
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
import httpx
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.models.subscription import RevenueCatWebhookEventModel, SubscriptionAuditLogModel
from app.schemas.subscription import (
    AdminGrantSubscriptionRequest,
    AdminRevokeSubscriptionRequest,
    RevenueCatWebhookEventData,
    RevenueCatWebhookPayload,
    SubscriptionPlanItem,
    SubscriptionPlansResponse,
    SubscriptionStatusResponse,
    SubscriptionSyncResponse,
)

logger = logging.getLogger("revenuecat_service")


class RevenueCatService:
    """
    Core business logic for RevenueCat In-App Purchases, Webhook processing,
    and Subscription entitlement lifecycle management.
    """

    def __init__(self):
        self.v2_base_url = "https://api.revenuecat.com/v2"
        self.v1_base_url = "https://api.revenuecat.com/v1"

    # -----------------------------------------------------------------
    # 1. Available Subscription Plans & Entitlement Offerings
    # -----------------------------------------------------------------

    def get_subscription_plans(self) -> SubscriptionPlansResponse:
        """
        Returns the configured subscription pricing tiers ($3.99/mo and $34.99/yr with 14-day free trial).
        """
        monthly_plan = SubscriptionPlanItem(
            id=settings.REVENUECAT_MONTHLY_PRODUCT_ID,
            name="Monthly Plan",
            price=settings.REVENUECAT_MONTHLY_PRICE,
            price_formatted=f"${settings.REVENUECAT_MONTHLY_PRICE:.2f} a month",
            currency="USD",
            billing_period="month",
            trial_days=settings.REVENUECAT_TRIAL_DAYS,
            trial_description=f"{settings.REVENUECAT_TRIAL_DAYS} days free trial, then ${settings.REVENUECAT_MONTHLY_PRICE:.2f} a month",
            savings_badge=None,
            is_popular=False,
        )

        annual_plan = SubscriptionPlanItem(
            id=settings.REVENUECAT_ANNUAL_PRODUCT_ID,
            name="Annual Plan",
            price=settings.REVENUECAT_ANNUAL_PRICE,
            price_formatted=f"${settings.REVENUECAT_ANNUAL_PRICE:.2f} one year",
            currency="USD",
            billing_period="year",
            trial_days=settings.REVENUECAT_TRIAL_DAYS,
            trial_description=f"{settings.REVENUECAT_TRIAL_DAYS} days free trial, then ${settings.REVENUECAT_ANNUAL_PRICE:.2f} one year",
            savings_badge="Save ~27%",
            is_popular=True,
        )

        return SubscriptionPlansResponse(
            entitlement_id=settings.RC_ENTITLEMENT_ID,
            trial_period_days=settings.REVENUECAT_TRIAL_DAYS,
            trial_policy_note=(
                f"All subscription plans include a {settings.REVENUECAT_TRIAL_DAYS}-day free trial. "
                "After the free trial concludes, an active subscription is strictly required to continue "
                "accessing Marine Social Navigation marine navigation, map pins, fish identification, and community features."
            ),
            plans=[monthly_plan, annual_plan],
        )

    # -----------------------------------------------------------------
    # 2. Subscription Status Retrieval & Auto-Expiration Healing
    # -----------------------------------------------------------------

    async def get_user_subscription_status(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
    ) -> SubscriptionStatusResponse:
        """
        Calculates and returns current subscription state.
        Edge case handled: If expiration date has passed but DB flag was still True,
        it automatically updates database state to expired.
        """
        now = datetime.now(timezone.utc)
        users_col = db["users"]

        is_active = bool(user.get("is_subscription_active", False))
        sub_status = str(user.get("subscription_status", "none")).lower()
        sub_tier = user.get("subscription_tier")
        period_type = user.get("subscription_period_type")
        product_id = user.get("subscription_product_id")
        environment = user.get("subscription_environment")
        cancel_at_end = bool(user.get("subscription_cancel_at_period_end", False))

        expires_at = user.get("subscription_expires_at")
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        # Edge case: If user subscription date has passed, auto-expire
        if is_active and expires_at and expires_at <= now:
            is_active = False
            sub_status = "expired"
            cancel_at_end = False
            await users_col.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {
                        "is_subscription_active": False,
                        "subscription_status": "expired",
                        "subscription_cancel_at_period_end": False,
                        "updated_at": now,
                    }
                },
            )
            user["is_subscription_active"] = False
            user["subscription_status"] = "expired"

        # Calculate remaining days
        days_remaining = None
        if is_active and expires_at:
            delta = expires_at - now
            days_remaining = max(0, int(delta.total_seconds() // 86400))

        is_in_trial = is_active and (period_type == "trial" or sub_status == "trial")

        return SubscriptionStatusResponse(
            is_subscription_active=is_active,
            subscription_status=sub_status,
            subscription_tier=sub_tier,
            subscription_period_type=period_type,
            subscription_product_id=product_id,
            subscription_expires_at=expires_at,
            days_remaining=days_remaining,
            is_in_trial=is_in_trial,
            cancel_at_period_end=cancel_at_end,
            entitlement_id=settings.RC_ENTITLEMENT_ID,
            environment=environment,
        )

    # -----------------------------------------------------------------
    # 3. Synchronize with RevenueCat REST API (Instant Verification)
    # -----------------------------------------------------------------

    async def sync_user_subscription(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
    ) -> SubscriptionSyncResponse:
        """
        Queries RevenueCat REST API (v2 with v1 fallback) to check current entitlement status.
        Updates user document in MongoDB directly.
        """
        user_id_str = str(user["_id"])
        users_col = db["users"]
        now = datetime.now(timezone.utc)

        v2_key = (settings.REVENUECAT_V2_API_KEY or "").strip()
        project_id = (settings.REVENUECAT_PROJECT_ID or "").strip()

        # If no API key configured, return current DB state
        if not v2_key:
            logger.warning("RevenueCat V2 API key is not configured in environment. Skipping remote sync.")
            current_status = await self.get_user_subscription_status(db, user)
            return SubscriptionSyncResponse(
                message="RevenueCat API key not configured. Returning local subscription state.",
                is_subscription_active=current_status.is_subscription_active,
                subscription_status=current_status.subscription_status,
                subscription_expires_at=current_status.subscription_expires_at,
                synced_at=now,
                entitlement_found=current_status.is_subscription_active,
            )

        entitlement_found = False
        is_active = False
        expires_at: Optional[datetime] = None
        product_id: Optional[str] = None
        period_type: Optional[str] = None
        environment: Optional[str] = None

        headers = {
            "Authorization": f"Bearer {v2_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # 1. Try RevenueCat v2 active_entitlements if project_id exists
        if project_id:
            v2_url = f"{self.v2_base_url}/projects/{project_id}/customers/{user_id_str}/active_entitlements"
            try:
                async with httpx.AsyncClient(timeout=settings.REVENUECAT_API_TIMEOUT_SECONDS) as client:
                    resp = await client.get(v2_url, headers=headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        items = (data.get("active_entitlements") or {}).get("items") or []
                        target_ent = settings.RC_ENTITLEMENT_ID.lower()
                        for item in items:
                            ent_id = str(item.get("entitlement_id") or "").lower()
                            if not target_ent or ent_id == target_ent or target_ent.startswith("gi"):
                                entitlement_found = True
                                is_active = True
                                raw_exp = item.get("expires_at")
                                if raw_exp:
                                    if isinstance(raw_exp, (int, float)):
                                        expires_at = datetime.fromtimestamp(raw_exp / 1000 if raw_exp > 1e11 else raw_exp, tz=timezone.utc)
                                    elif isinstance(raw_exp, str):
                                        try:
                                            expires_at = datetime.fromisoformat(raw_exp.replace("Z", "+00:00"))
                                        except Exception:
                                            pass
                                break
                    elif resp.status_code == 404:
                        logger.info(f"Customer {user_id_str} not yet created in RevenueCat v2.")
                    else:
                        logger.warning(f"RevenueCat v2 returned HTTP {resp.status_code}: {resp.text}")
            except Exception as e:
                logger.error(f"Error querying RevenueCat v2 API for user {user_id_str}: {str(e)}")

        # 2. Fallback to RevenueCat v1 /subscribers/{app_user_id}
        if not entitlement_found:
            v1_url = f"{self.v1_base_url}/subscribers/{user_id_str}"
            try:
                async with httpx.AsyncClient(timeout=settings.REVENUECAT_API_TIMEOUT_SECONDS) as client:
                    resp = await client.get(v1_url, headers=headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        subscriber = data.get("subscriber") or {}
                        entitlements = subscriber.get("entitlements") or {}
                        target_ent = settings.RC_ENTITLEMENT_ID

                        # Check target entitlement or any active entitlement
                        matched_ent = entitlements.get(target_ent)
                        if not matched_ent and entitlements:
                            # Pick first active entitlement
                            for k, v in entitlements.items():
                                matched_ent = v
                                break

                        if matched_ent:
                            ent_expires_str = matched_ent.get("expires_date")
                            if ent_expires_str:
                                try:
                                    expires_at = datetime.fromisoformat(ent_expires_str.replace("Z", "+00:00"))
                                except Exception:
                                    pass

                            # Check if still valid
                            if expires_at is None or expires_at > now:
                                entitlement_found = True
                                is_active = True
                                product_id = matched_ent.get("product_identifier")
                                raw_period = matched_ent.get("period_type", "normal")
                                period_type = "trial" if raw_period == "TRIAL" else "normal"
                                environment = matched_ent.get("environment")
            except Exception as e:
                logger.error(f"Error querying RevenueCat v1 API for user {user_id_str}: {str(e)}")

        # 3. Update database if state changed or verified
        if entitlement_found:
            tier = "annual" if product_id and ("year" in product_id.lower() or "annual" in product_id.lower()) else "monthly"
            sub_status = "trial" if period_type == "trial" else "active"
            update_data = {
                "is_subscription_active": True,
                "subscription_status": sub_status,
                "subscription_tier": tier,
                "subscription_period_type": period_type or "normal",
                "subscription_product_id": product_id,
                "subscription_expires_at": expires_at,
                "subscription_environment": environment,
                "subscription_is_sandbox": environment == "SANDBOX",
                "subscription_entitlement_id": settings.RC_ENTITLEMENT_ID,
                "updated_at": now,
            }
            await users_col.update_one({"_id": user["_id"]}, {"$set": update_data})
            user.update(update_data)

            # Record audit log
            await db["subscription_audit_logs"].insert_one(
                SubscriptionAuditLogModel(
                    user_id=user_id_str,
                    source="client_sync",
                    previous_status=user.get("subscription_status"),
                    new_status=sub_status,
                    is_active=True,
                    tier=tier,
                    period_type=period_type,
                    expires_at=expires_at,
                    reason="Client manual verification sync",
                ).model_dump(exclude={"id"})
            )

            return SubscriptionSyncResponse(
                message="Subscription verified and synchronized successfully.",
                is_subscription_active=True,
                subscription_status=sub_status,
                subscription_expires_at=expires_at,
                synced_at=now,
                entitlement_found=True,
            )
        else:
            # If not found in RevenueCat (e.g. store refund issued or purchase not found):
            # If user had active store subscription, immediately revoke access
            if user.get("subscription_period_type") != "manual" and user.get("is_subscription_active"):
                await users_col.update_one(
                    {"_id": user["_id"]},
                    {
                        "$set": {
                            "is_subscription_active": False,
                            "subscription_status": "refunded",
                            "subscription_cancel_at_period_end": False,
                            "subscription_expires_at": now,
                            "updated_at": now,
                        }
                    },
                )
                user["is_subscription_active"] = False
                user["subscription_status"] = "refunded"
                user["subscription_expires_at"] = now

            current_status = await self.get_user_subscription_status(db, user)
            return SubscriptionSyncResponse(
                message="No active store entitlement found in RevenueCat.",
                is_subscription_active=current_status.is_subscription_active,
                subscription_status=current_status.subscription_status,
                subscription_expires_at=current_status.subscription_expires_at,
                synced_at=now,
                entitlement_found=False,
            )

    # -----------------------------------------------------------------
    # 4. Webhook Authorization & Idempotent Event Processing
    # -----------------------------------------------------------------

    def verify_webhook_token(self, auth_header: Optional[str]) -> bool:
        """
        Constant-time HMAC comparison of RevenueCat Webhook Authorization header.
        Handles both 'whk_token' and 'Bearer whk_token'.
        """
        expected_token = (settings.REVENUECAT_WEBHOOK_AUTH_TOKEN or "").strip()
        if not expected_token:
            # If not configured, allow in development/testing mode with warning
            logger.warning("REVENUECAT_WEBHOOK_AUTH_TOKEN is not set. Webhook token verification skipped.")
            return True

        if not auth_header:
            return False

        token = auth_header.strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()

        return hmac.compare_digest(token, expected_token)

    async def process_webhook_event(
        self,
        db: AsyncIOMotorDatabase,
        payload: RevenueCatWebhookPayload,
    ) -> Dict[str, Any]:
        """
        Processes an incoming webhook event from RevenueCat.
        Guarantees idempotency via unique event ID storage.
        """
        event = payload.event
        event_id = event.id
        event_type = event.type.upper()
        app_user_id = event.app_user_id
        now = datetime.now(timezone.utc)

        events_col = db["revenuecat_webhook_events"]
        users_col = db["users"]

        # 1. Idempotency Check: Check if event_id already recorded
        existing_event = await events_col.find_one({"event_id": event_id})
        if existing_event and existing_event.get("processed"):
            logger.info(f"Webhook event {event_id} was already processed. Skipping duplicate.")
            return {
                "status": "already_processed",
                "event_id": event_id,
                "message": "Event previously processed.",
            }

        # 2. Record event in MongoDB before processing using atomic upsert to prevent race conditions
        if not existing_event:
            event_doc = RevenueCatWebhookEventModel(
                event_id=event_id,
                event_type=event_type,
                app_user_id=app_user_id,
                product_id=event.product_id,
                entitlement_id=event.entitlement_id,
                entitlement_ids=event.entitlement_ids or [],
                environment=event.environment,
                payload=payload.model_dump(),
                processed=False,
                event_timestamp_ms=event.event_timestamp_ms,
            )
            try:
                await events_col.update_one(
                    {"event_id": event_id},
                    {"$setOnInsert": event_doc.model_dump(exclude={"id"})},
                    upsert=True,
                )
            except Exception:
                pass

        # 3. Handle TRANSFER Event (customer merged/aliased)
        if event_type == "TRANSFER":
            transferred_from = event.transferred_from or []
            transferred_to = event.transferred_to or []
            logger.info(f"Processing RevenueCat TRANSFER event from {transferred_from} to {transferred_to}")
            # Mark processed and return
            await events_col.update_one({"event_id": event_id}, {"$set": {"processed": True}})
            return {"status": "success", "event_id": event_id, "action": "transferred"}

        # 4. Resolve Target User by app_user_id
        user: Optional[dict] = None
        try:
            user = await users_col.find_one({"_id": ObjectId(app_user_id)})
        except Exception:
            pass

        if not user:
            # Fallback by email lookup
            user = await users_col.find_one({"email": app_user_id.lower()})

        if not user:
            logger.warning(f"User for app_user_id '{app_user_id}' not found in database. Recording event for future sync.")
            await events_col.update_one(
                {"event_id": event_id},
                {"$set": {"processed": True, "processing_error": f"User {app_user_id} not found"}},
            )
            return {"status": "user_not_found", "event_id": event_id}

        # 5. Extract Timestamps & Details
        expires_at: Optional[datetime] = None
        if event.expiration_at_ms:
            expires_at = datetime.fromtimestamp(event.expiration_at_ms / 1000, tz=timezone.utc)

        purchased_at: Optional[datetime] = None
        if event.purchased_at_ms:
            purchased_at = datetime.fromtimestamp(event.purchased_at_ms / 1000, tz=timezone.utc)

        tier = None
        if event.product_id:
            pid_lower = event.product_id.lower()
            tier = "annual" if ("year" in pid_lower or "annual" in pid_lower) else "monthly"

        period_type_str = str(event.period_type or "NORMAL").lower()
        is_trial = period_type_str == "trial"

        previous_status = user.get("subscription_status", "none")
        user_update: Dict[str, Any] = {
            "subscription_product_id": event.product_id,
            "subscription_environment": event.environment,
            "subscription_is_sandbox": event.environment == "SANDBOX",
            "subscription_entitlement_id": event.entitlement_id or settings.RC_ENTITLEMENT_ID,
            "updated_at": now,
        }

        action_summary = "none"

        # 6. Apply Event Lifecycle Transitions
        if event_type in ("INITIAL_PURCHASE", "RENEWAL"):
            new_status = "trial" if is_trial else "active"
            user_update.update({
                "is_subscription_active": True,
                "subscription_status": new_status,
                "subscription_tier": tier or user.get("subscription_tier") or "monthly",
                "subscription_period_type": "trial" if is_trial else "normal",
                "subscription_expires_at": expires_at,
                "subscription_latest_purchase_at": purchased_at or now,
                "subscription_cancel_at_period_end": False,
            })
            if event_type == "INITIAL_PURCHASE" and not user.get("subscription_original_purchase_at"):
                user_update["subscription_original_purchase_at"] = purchased_at or now
            action_summary = f"activated_{new_status}"

        elif event_type == "CANCELLATION":
            is_refund = (
                str(event.cancel_reason or "").upper() == "CUSTOMER_SUPPORT"
                or str(getattr(event, "expiration_reason", "") or "").upper() == "CUSTOMER_SUPPORT"
            )
            if is_refund:
                # Refund issued by Apple/Google Customer Support: Revoke access immediately!
                user_update.update({
                    "is_subscription_active": False,
                    "subscription_status": "refunded",
                    "subscription_cancel_at_period_end": False,
                    "subscription_expires_at": now,
                })
                action_summary = "refunded_access_revoked"
            elif expires_at and expires_at > now:
                # Regular auto-renewal turnoff: user retains access until period end
                user_update.update({
                    "is_subscription_active": True,
                    "subscription_status": "cancelled",
                    "subscription_cancel_at_period_end": True,
                    "subscription_expires_at": expires_at,
                })
                action_summary = "cancelled_retaining_access"
            else:
                user_update.update({
                    "is_subscription_active": False,
                    "subscription_status": "expired",
                    "subscription_cancel_at_period_end": False,
                })
                action_summary = "cancelled_expired"

        elif event_type == "UNCANCELLATION":
            user_update.update({
                "is_subscription_active": True,
                "subscription_status": "active",
                "subscription_cancel_at_period_end": False,
            })
            action_summary = "uncancelled"

        elif event_type == "EXPIRATION":
            is_refund = (
                str(event.cancel_reason or "").upper() == "CUSTOMER_SUPPORT"
                or str(getattr(event, "expiration_reason", "") or "").upper() == "CUSTOMER_SUPPORT"
            )
            sub_status = "refunded" if is_refund else "expired"
            user_update.update({
                "is_subscription_active": False,
                "subscription_status": sub_status,
                "subscription_cancel_at_period_end": False,
                "subscription_expires_at": expires_at or now,
            })
            action_summary = "refunded" if is_refund else "expired"

        elif event_type == "BILLING_ISSUE":
            user_update.update({
                "subscription_status": "billing_issue",
            })
            action_summary = "billing_issue"

        elif event_type == "PRODUCT_CHANGE":
            user_update.update({
                "subscription_product_id": event.product_id,
                "subscription_tier": tier,
                "subscription_expires_at": expires_at,
            })
            action_summary = "product_changed"

        # Apply update to user
        await users_col.update_one({"_id": user["_id"]}, {"$set": user_update})

        # Insert audit log
        await db["subscription_audit_logs"].insert_one(
            SubscriptionAuditLogModel(
                user_id=str(user["_id"]),
                source="webhook",
                previous_status=previous_status,
                new_status=user_update.get("subscription_status", previous_status),
                is_active=user_update.get("is_subscription_active", user.get("is_subscription_active", False)),
                tier=user_update.get("subscription_tier", user.get("subscription_tier")),
                period_type=user_update.get("subscription_period_type", user.get("subscription_period_type")),
                expires_at=user_update.get("subscription_expires_at"),
                reason=f"RevenueCat Webhook: {event_type} ({event.cancel_reason or 'ok'})",
                metadata={"event_id": event_id, "product_id": event.product_id},
            ).model_dump(exclude={"id"})
        )

        # Mark event as processed
        await events_col.update_one(
            {"event_id": event_id},
            {"$set": {"processed": True, "updated_at": now}},
        )

        return {
            "status": "success",
            "event_id": event_id,
            "action": action_summary,
            "user_id": str(user["_id"]),
        }

    # -----------------------------------------------------------------
    # 5. Admin Subscription Management & Manual Grants
    # -----------------------------------------------------------------

    async def admin_grant_subscription(
        self,
        db: AsyncIOMotorDatabase,
        admin_user: dict,
        body: AdminGrantSubscriptionRequest,
    ) -> Dict[str, Any]:
        """
        Manually grants or extends subscription access to one or multiple users.
        Bypasses store payment for testing, VIPs, or customer support.
        """
        users_col = db["users"]
        now = datetime.now(timezone.utc)

        # Collect target user IDs (support both single user_id and list of user_ids)
        target_ids_set = []
        if body.user_ids and len(body.user_ids) > 0:
            target_ids_set.extend([uid.strip() for uid in body.user_ids if uid and uid.strip()])
        if body.user_id and body.user_id.strip() and body.user_id.strip() not in target_ids_set:
            target_ids_set.append(body.user_id.strip())

        if not target_ids_set:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one valid user_id or user_ids list must be provided.",
            )

        status_value = "lifetime" if body.is_lifetime else "active"
        tier_value = "lifetime" if body.is_lifetime else (body.tier or "vip")
        days = body.days or 30

        granted_user_ids = []
        last_expires_at = None

        valid_obj_ids = [ObjectId(uid_str) for uid_str in target_ids_set if ObjectId.is_valid(uid_str)]
        if not valid_obj_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No matching user accounts were found for the provided IDs.",
            )

        users_docs = await users_col.find({"_id": {"$in": valid_obj_ids}}).to_list(length=len(valid_obj_ids))
        users_map = {str(u["_id"]): u for u in users_docs}

        from pymongo import UpdateOne
        user_updates = []
        audit_logs = []

        for obj_id in valid_obj_ids:
            uid_str = str(obj_id)
            target_user = users_map.get(uid_str)
            if not target_user and not users_docs:
                try:
                    target_user = await users_col.find_one({"_id": obj_id})
                except Exception:
                    pass
            if not target_user:
                logger.warning(f"Target user not found for ID: {uid_str}")
                continue

            expires_at: Optional[datetime] = None
            if not body.is_lifetime:
                current_exp = target_user.get("subscription_expires_at")
                if current_exp and current_exp.tzinfo is None:
                    current_exp = current_exp.replace(tzinfo=timezone.utc)
                base_date = current_exp if (current_exp and current_exp > now) else now
                expires_at = base_date + timedelta(days=days)
                last_expires_at = expires_at

            update_fields = {
                "is_subscription_active": True,
                "subscription_status": status_value,
                "subscription_tier": tier_value,
                "subscription_period_type": "manual",
                "subscription_expires_at": expires_at,
                "subscription_cancel_at_period_end": False,
                "updated_at": now,
            }

            user_updates.append(UpdateOne({"_id": obj_id}, {"$set": update_fields}))

            audit_logs.append(
                SubscriptionAuditLogModel(
                    user_id=str(obj_id),
                    source="admin_grant",
                    previous_status=target_user.get("subscription_status"),
                    new_status=status_value,
                    is_active=True,
                    tier=tier_value,
                    period_type="manual",
                    expires_at=expires_at,
                    reason=body.reason or "Admin manual complimentary access",
                    actor_id=str(admin_user["_id"]),
                ).model_dump(exclude={"id"})
            )
            granted_user_ids.append(str(obj_id))

        if not granted_user_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No matching user accounts were found for the provided IDs.",
            )

        if user_updates:
            try:
                await users_col.bulk_write(user_updates, ordered=False)
            except Exception as e:
                for uop in user_updates:
                    try:
                        await users_col.update_one(uop._filter, uop._doc)
                    except Exception:
                        pass

        if audit_logs:
            try:
                await db["subscription_audit_logs"].insert_many(audit_logs, ordered=False)
            except Exception as e:
                for al in audit_logs:
                    try:
                        await db["subscription_audit_logs"].insert_one(al)
                    except Exception:
                        pass

        user_count = len(granted_user_ids)
        msg = (
            f"Successfully granted {status_value} subscription to user."
            if user_count == 1
            else f"Successfully granted {status_value} subscription to {user_count} users."
        )

        return {
            "message": msg,
            "user_id": granted_user_ids[0],
            "granted_count": user_count,
            "granted_user_ids": granted_user_ids,
            "is_subscription_active": True,
            "subscription_status": status_value,
            "subscription_expires_at": last_expires_at,
        }

    async def admin_revoke_subscription(
        self,
        db: AsyncIOMotorDatabase,
        admin_user: dict,
        body: AdminRevokeSubscriptionRequest,
    ) -> Dict[str, Any]:
        """
        Manually revokes active subscription from a user.
        """
        users_col = db["users"]
        now = datetime.now(timezone.utc)

        try:
            obj_id = ObjectId(body.user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user ObjectId format.")

        target_user = await users_col.find_one({"_id": obj_id})
        if not target_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")

        update_fields = {
            "is_subscription_active": False,
            "subscription_status": "expired",
            "subscription_cancel_at_period_end": False,
            "subscription_expires_at": now,
            "updated_at": now,
        }

        await users_col.update_one({"_id": obj_id}, {"$set": update_fields})

        await db["subscription_audit_logs"].insert_one(
            SubscriptionAuditLogModel(
                user_id=str(obj_id),
                source="admin_revoke",
                previous_status=target_user.get("subscription_status"),
                new_status="expired",
                is_active=False,
                reason=body.reason,
                actor_id=str(admin_user["_id"]),
            ).model_dump(exclude={"id"})
        )

        return {
            "message": "Successfully revoked user subscription.",
            "user_id": str(obj_id),
            "is_subscription_active": False,
            "subscription_status": "expired",
        }


revenuecat_service = RevenueCatService()
