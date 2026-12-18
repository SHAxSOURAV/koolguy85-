import pytest
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from unittest.mock import AsyncMock, patch

from app.core.config import settings
from app.models.user import UserRole
from tests.conftest import FAKE_USER_ID, FAKE_ADMIN_ID, FAKE_ADMIN_EMAIL, make_user_doc


@pytest.mark.asyncio
async def test_get_subscription_plans(user_client):
    """
    Test retrieving public subscription plans:
    Must contain 14-day free trial, $3.99 monthly, and $34.95 annual plans.
    """
    resp = await user_client.get("/api/v1/subscriptions/plans")
    assert resp.status_code == 200
    data = resp.json()

    assert data["trial_period_days"] == 14
    assert len(data["plans"]) == 2

    monthly = next(p for p in data["plans"] if p["billing_period"] == "month")
    annual = next(p for p in data["plans"] if p["billing_period"] == "year")

    assert monthly["price"] == settings.REVENUECAT_MONTHLY_PRICE
    assert monthly["trial_days"] == settings.REVENUECAT_TRIAL_DAYS
    assert annual["price"] == settings.REVENUECAT_ANNUAL_PRICE
    assert annual["trial_days"] == settings.REVENUECAT_TRIAL_DAYS


@pytest.mark.asyncio
async def test_get_subscription_status_active(user_client, mock_db, user_auth_header):
    """
    Test checking subscription status for an active user.
    """
    exp = datetime.now(timezone.utc) + timedelta(days=10)
    user_doc = make_user_doc(
        is_subscription_active=True,
        subscription_status="trial",
    )
    user_doc["subscription_expires_at"] = exp
    user_doc["subscription_period_type"] = "trial"

    mock_db["users"].find_one = AsyncMock(return_value=user_doc)

    resp = await user_client.get("/api/v1/subscriptions/status", headers=user_auth_header)
    assert resp.status_code == 200
    data = resp.json()

    assert data["is_subscription_active"] is True
    assert data["subscription_status"] == "trial"
    assert data["is_in_trial"] is True
    assert data["days_remaining"] >= 9


@pytest.mark.asyncio
async def test_get_subscription_status_expired_auto_heal(user_client, mock_db, user_auth_header):
    """
    Test that when an expiration date is in the past, get_subscription_status
    automatically transitions status to expired and is_subscription_active to False.
    """
    past_exp = datetime.now(timezone.utc) - timedelta(days=1)
    user_doc = make_user_doc(
        is_subscription_active=True,
        subscription_status="active",
    )
    user_doc["subscription_expires_at"] = past_exp

    mock_db["users"].find_one = AsyncMock(return_value=user_doc)
    mock_db["users"].update_one = AsyncMock()

    resp = await user_client.get("/api/v1/subscriptions/status", headers=user_auth_header)
    assert resp.status_code == 200
    data = resp.json()

    assert data["is_subscription_active"] is False
    assert data["subscription_status"] == "expired"
    mock_db["users"].update_one.assert_called_once()


@pytest.mark.asyncio
async def test_protected_feature_blocked_without_subscription(user_client, mock_db, user_auth_header):
    """
    Test that un-subscribed users get HTTP 403 Forbidden with SUBSCRIPTION_REQUIRED header
    when attempting to access protected feature endpoints.
    """
    user_doc = make_user_doc(
        is_subscription_active=False,
        subscription_status="none",
    )
    mock_db["users"].find_one = AsyncMock(return_value=user_doc)

    # Calling trips list without active subscription
    resp = await user_client.get("/api/v1/trips", headers=user_auth_header)
    assert resp.status_code == 403
    assert resp.headers.get("X-Error-Code") == "SUBSCRIPTION_REQUIRED"


@pytest.mark.asyncio
async def test_admin_bypasses_paywall(admin_client, mock_db, admin_auth_header):
    """
    Test that Admin users automatically bypass the subscription paywall.
    """
    admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)
    admin_doc["is_subscription_active"] = False
    admin_doc["subscription_status"] = "none"

    mock_db["users"].find_one = AsyncMock(return_value=admin_doc)
    mock_db["trips"].count_documents = AsyncMock(return_value=0)
    mock_db["trips"].find = AsyncMock(return_value=AsyncMock(__aiter__=AsyncMock(return_value=iter([]))))

    resp = await admin_client.get("/api/v1/trips", headers=admin_auth_header)
    # Should not be 403 Forbidden due to subscription
    assert resp.status_code != 403


@pytest.mark.asyncio
async def test_revenuecat_webhook_token_unauthorized(user_client):
    """
    Test that RevenueCat webhook rejects requests with invalid Authorization tokens.
    """
    with patch.object(settings, "REVENUECAT_WEBHOOK_AUTH_TOKEN", "whk_secret_123"):
        resp = await user_client.post(
            "/api/v1/subscriptions/webhook",
            headers={"Authorization": "Bearer wrong_token"},
            json={
                "api_version": "1.0",
                "event": {
                    "id": "evt_test_123",
                    "type": "INITIAL_PURCHASE",
                    "app_user_id": FAKE_USER_ID,
                },
            },
        )
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_revenuecat_webhook_initial_purchase_trial(user_client, mock_db):
    """
    Test that RevenueCat INITIAL_PURCHASE webhook activates a 14-day trial in the database.
    """
    target_user_id = str(ObjectId())
    user_doc = make_user_doc(user_id=target_user_id, is_subscription_active=False)

    mock_db["users"].find_one = AsyncMock(return_value=user_doc)
    mock_db["users"].update_one = AsyncMock()
    mock_db["revenuecat_webhook_events"].find_one = AsyncMock(return_value=None)
    mock_db["revenuecat_webhook_events"].insert_one = AsyncMock()
    mock_db["revenuecat_webhook_events"].update_one = AsyncMock()
    mock_db["subscription_audit_logs"].insert_one = AsyncMock()

    future_exp_ms = int((datetime.now(timezone.utc) + timedelta(days=14)).timestamp() * 1000)

    webhook_payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_trial_001",
            "type": "INITIAL_PURCHASE",
            "app_user_id": target_user_id,
            "product_id": "com.marinenav.monthly",
            "entitlement_id": "gi_premium",
            "entitlement_ids": ["gi_premium"],
            "period_type": "TRIAL",
            "expiration_at_ms": future_exp_ms,
            "environment": "PRODUCTION",
        },
    }

    with patch.object(settings, "REVENUECAT_WEBHOOK_AUTH_TOKEN", "whk_valid_token"):
        resp = await user_client.post(
            "/api/v1/subscriptions/webhook",
            headers={"Authorization": "Bearer whk_valid_token"},
            json=webhook_payload,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["action"] == "activated_trial"
        mock_db["users"].update_one.assert_called_once()


@pytest.mark.asyncio
async def test_revenuecat_webhook_idempotency(user_client, mock_db):
    """
    Test that repeated delivery of the same RevenueCat webhook event ID returns
    'already_processed' without duplicating database writes.
    """
    mock_db["revenuecat_webhook_events"].find_one = AsyncMock(return_value={"event_id": "evt_dup_999", "processed": True})

    webhook_payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_dup_999",
            "type": "RENEWAL",
            "app_user_id": FAKE_USER_ID,
        },
    }

    with patch.object(settings, "REVENUECAT_WEBHOOK_AUTH_TOKEN", "whk_valid"):
        resp = await user_client.post(
            "/api/v1/subscriptions/webhook",
            headers={"Authorization": "whk_valid"},
            json=webhook_payload,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "already_processed"


@pytest.mark.asyncio
async def test_admin_grant_and_revoke_subscription(admin_client, mock_db, admin_auth_header):
    """
    Test admin manual grant of complimentary access and revocation.
    """
    target_id = str(ObjectId())
    user_doc = make_user_doc(user_id=target_id, is_subscription_active=False)

    admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)
    mock_db["users"].find_one = AsyncMock(side_effect=[admin_doc, user_doc, admin_doc, user_doc])
    mock_db["users"].update_one = AsyncMock()
    mock_db["subscription_audit_logs"].insert_one = AsyncMock()

    # 1. Admin Grants Subscription
    grant_resp = await admin_client.post(
        "/api/v1/admin/subscriptions/grant",
        json={"user_id": target_id, "days": 60, "tier": "yearly", "reason": "Beta tester pass"},
        headers=admin_auth_header,
    )
    assert grant_resp.status_code == 200
    assert grant_resp.json()["is_subscription_active"] is True

    # 2. Admin Revokes Subscription
    revoke_resp = await admin_client.post(
        "/api/v1/admin/subscriptions/revoke",
        json={"user_id": target_id, "reason": "Testing completed"},
        headers=admin_auth_header,
    )
    assert revoke_resp.status_code == 200
    assert revoke_resp.json()["is_subscription_active"] is False


@pytest.mark.asyncio
async def test_revenuecat_webhook_refund_revokes_access_immediately(user_client, mock_db):
    """
    Test that when Apple/Google issues a Refund (cancel_reason='CUSTOMER_SUPPORT'),
    access is revoked IMMEDIATELY even if expiration_at_ms was originally set to a future date!
    """
    target_user_id = str(ObjectId())
    user_doc = make_user_doc(user_id=target_user_id, is_subscription_active=True, subscription_status="active")

    mock_db["users"].find_one = AsyncMock(return_value=user_doc)
    mock_db["users"].update_one = AsyncMock()
    mock_db["revenuecat_webhook_events"].find_one = AsyncMock(return_value=None)
    mock_db["revenuecat_webhook_events"].insert_one = AsyncMock()
    mock_db["revenuecat_webhook_events"].update_one = AsyncMock()
    mock_db["subscription_audit_logs"].insert_one = AsyncMock()

    # Expiration is in the future, but cancel_reason is CUSTOMER_SUPPORT (Refund)
    future_exp_ms = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp() * 1000)

    webhook_payload = {
        "api_version": "1.0",
        "event": {
            "id": "evt_rc_refund_001",
            "type": "CANCELLATION",
            "app_user_id": target_user_id,
            "product_id": "com.marinenav.monthly",
            "cancel_reason": "CUSTOMER_SUPPORT",
            "expiration_at_ms": future_exp_ms,
            "environment": "PRODUCTION",
        },
    }

    with patch.object(settings, "REVENUECAT_WEBHOOK_AUTH_TOKEN", "whk_valid"):
        resp = await user_client.post(
            "/api/v1/subscriptions/webhook",
            headers={"Authorization": "Bearer whk_valid"},
            json=webhook_payload,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["action"] == "refunded_access_revoked"

        # Verify update_one was called with is_subscription_active = False and subscription_status = 'refunded'
        update_call = mock_db["users"].update_one.call_args[0][1]
        assert update_call["$set"]["is_subscription_active"] is False
        assert update_call["$set"]["subscription_status"] == "refunded"


@pytest.mark.asyncio
async def test_admin_bulk_grant_subscription(admin_client, mock_db, admin_auth_header):
    """
    Test admin bulk granting subscription to multiple users at once without requiring tier dropdown.
    """
    user_id_1 = str(ObjectId())
    user_id_2 = str(ObjectId())
    user_doc_1 = make_user_doc(user_id=user_id_1, email="user1@example.com")
    user_doc_2 = make_user_doc(user_id=user_id_2, email="user2@example.com")
    admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)

    mock_db["users"].find_one = AsyncMock(side_effect=[admin_doc, user_doc_1, user_doc_2])
    mock_db["users"].update_one = AsyncMock()
    mock_db["subscription_audit_logs"].insert_one = AsyncMock()

    grant_resp = await admin_client.post(
        "/api/v1/admin/subscriptions/grant",
        json={
            "user_ids": [user_id_1, user_id_2],
            "days": 45,
            "is_lifetime": False,
            "reason": "Bulk VIP reward",
        },
        headers=admin_auth_header,
    )
    assert grant_resp.status_code == 200
    data = grant_resp.json()
    assert data["granted_count"] == 2
    assert user_id_1 in data["granted_user_ids"]
    assert user_id_2 in data["granted_user_ids"]
    assert mock_db["users"].bulk_write.called or mock_db["users"].update_one.call_count == 2
    assert mock_db["subscription_audit_logs"].insert_many.called or mock_db["subscription_audit_logs"].insert_one.call_count == 2

