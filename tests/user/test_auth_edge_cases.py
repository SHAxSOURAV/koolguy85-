"""Exhaustive Edge Case and Worst Case Tests for Authentication (Signup, Signin, Verify Email, Resend OTP)."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone as tz
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from tests.conftest import (
    FAKE_USER_ID, FAKE_USER_EMAIL, FAKE_PASSWORD_HASH,
    make_user_doc, NOW,
)
from app.core.security import hash_password


@pytest.fixture
def auth_app(mock_db):
    from app.core.database import db_instance, get_db
    from app.core.rate_limiter import limiter
    from main import create_app

    old_db = db_instance.db
    db_instance.db = mock_db

    with patch("app.core.database.connect_to_mongo", new_callable=AsyncMock), \
         patch("app.core.database.close_mongo_connection", new_callable=AsyncMock), \
         patch("app.db.init_db.init_db", new_callable=AsyncMock), \
         patch("app.services.trip_lifecycle_service.run_trip_lifecycle_worker", new_callable=AsyncMock), \
         patch("app.services.email_service.email_service") as mock_email:
        mock_email.generate_otp = MagicMock(return_value="654321")
        mock_email.send_verification_otp = AsyncMock()
        mock_email.send_reset_password_otp = AsyncMock()
        mock_email._send_email_async = AsyncMock()
        limiter.enabled = False
        app = create_app(mode="user")
        app.state.limiter.enabled = False
        app.dependency_overrides[get_db] = lambda: mock_db
        try:
            yield app
        finally:
            db_instance.db = old_db


@pytest.fixture
async def client(auth_app):
    transport = ASGITransport(app=auth_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ==============================================================================
# 1. CASE-INSENSITIVITY & NORMALIZATION TESTS
# ==============================================================================

class TestEmailNormalizationAndCaseSensitivity:
    """Verifies that email casing and trailing/leading spaces never break auth."""

    async def test_signup_normalizes_uppercase_email(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        mock_db["users"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))

        resp = await client.post("/api/v1/auth/signup", json={
            "email": "  USER_TEST@YOPMAIL.COM  ",
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": True,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["data"]["email"] == "user_test@yopmail.com"

        # Verify inserted document has lowercase email
        insert_args = mock_db["users"].insert_one.call_args[0][0]
        assert insert_args["email"] == "user_test@yopmail.com"

    async def test_signin_with_mixed_case_email(self, client, mock_db):
        user_doc = make_user_doc(email="testangler@yopmail.com")
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "TestAngler@YopMail.Com",
            "password": "Secure123@",
        })
        assert resp.status_code == 200
        assert resp.json()["user"]["email"] == "testangler@yopmail.com"

    async def test_verify_email_with_mixed_case(self, client, mock_db):
        user_doc = make_user_doc(email="angler55@yopmail.com", is_verified=False)
        user_doc["otp_code"] = "112233"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "ANGLER55@YOPMAIL.COM",
            "otp": "112233",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_resend_otp_with_mixed_case(self, client, mock_db):
        user_doc = make_user_doc(email="angler55@yopmail.com", is_verified=False)
        user_doc["otp_code"] = "112233"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/resend-otp", json={
            "email": "Angler55@YopMail.Com",
        })
        assert resp.status_code == 200
        assert resp.json()["data"]["email"] == "angler55@yopmail.com"


# ==============================================================================
# 2. OTP RACE CONDITION & RAPID OVERWRITE PROTECTION
# ==============================================================================

class TestOtpRaceConditionAndCooldown:
    """
    Critical Edge Case:
    If a user signs up, the email takes 5-15s to arrive. If they re-click signup
    or click resend within 60s, the system must NOT overwrite the active OTP with
    a different code, avoiding invalidating the code the user is about to read in their inbox.
    """

    async def test_re_signup_within_60s_reuses_active_otp(self, client, mock_db):
        # User already signed up 20 seconds ago, active OTP is "542534"
        unverified_user = make_user_doc(email="x55@yopmail.com", is_verified=False)
        unverified_user["otp_code"] = "542534"
        # 10 minutes total, 9m40s remaining (created 20s ago)
        unverified_user["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=9, seconds=40)

        mock_db["users"].find_one = AsyncMock(return_value=unverified_user)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/signup", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": True,
        })
        assert resp.status_code == 201

        # The update call must have preserved the existing OTP "542534"
        update_args = mock_db["users"].update_one.call_args[0][1]["$set"]
        assert update_args["otp_code"] == "542534"

    async def test_resend_otp_within_60s_reuses_active_otp(self, client, mock_db):
        unverified_user = make_user_doc(email="x55@yopmail.com", is_verified=False)
        unverified_user["otp_code"] = "542534"
        unverified_user["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=9, seconds=45)

        mock_db["users"].find_one = AsyncMock(return_value=unverified_user)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/resend-otp", json={
            "email": "x55@yopmail.com",
        })
        assert resp.status_code == 200

        update_args = mock_db["users"].update_one.call_args[0][1]["$set"]
        assert update_args["otp_code"] == "542534"

    async def test_resend_otp_after_cooldown_generates_new_otp(self, client, mock_db):
        # User requested OTP 3 minutes ago (> 60s cooldown)
        unverified_user = make_user_doc(email="x55@yopmail.com", is_verified=False)
        unverified_user["otp_code"] = "542534"
        unverified_user["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=7)

        mock_db["users"].find_one = AsyncMock(return_value=unverified_user)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/resend-otp", json={
            "email": "x55@yopmail.com",
        })
        assert resp.status_code == 200

        # Should generate a fresh 6-digit OTP different from the previous one
        update_args = mock_db["users"].update_one.call_args[0][1]["$set"]
        assert update_args["otp_code"] != "542534"
        assert len(update_args["otp_code"]) == 6
        assert update_args["otp_code"].isdigit()


# ==============================================================================
# 3. OTP FORMATTING & WHITESPACE TRIMMING
# ==============================================================================

class TestOtpFormatting:
    """Verifies that whitespace copied from SMS or email does not fail validation."""

    async def test_verify_email_with_padded_whitespace_otp(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=False)
        user_doc["otp_code"] = "542534"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["users"].update_one = AsyncMock()

        # Whitespace surrounding OTP
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "  542534  ",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_verify_email_invalid_otp_length(self, client):
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "123",
        })
        assert resp.status_code == 422

    async def test_verify_email_non_numeric_otp(self, client):
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "abcdef",
        })
        assert resp.status_code == 422


# ==============================================================================
# 4. OTP EXPIRATION VS INVALID CODE PRECEDENCE
# ==============================================================================

class TestOtpExpirationPrecedence:
    async def test_expired_otp_returns_explicit_expiration_message(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=False)
        user_doc["otp_code"] = "542534"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) - timedelta(seconds=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "542534",
        })
        assert resp.status_code == 400
        assert "expired" in resp.json()["detail"].lower()

    async def test_wrong_otp_returns_invalid_code_message(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=False)
        user_doc["otp_code"] = "542534"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=8)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "999999",
        })
        assert resp.status_code == 400
        assert "invalid otp" in resp.json()["detail"].lower()


# ==============================================================================
# 5. IDEMPOTENT VERIFICATION & ALREADY VERIFIED FLOWS
# ==============================================================================

class TestAlreadyVerifiedFlows:
    async def test_verify_email_already_verified_returns_tokens_and_updates_onesignal(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": "x55@yopmail.com",
            "otp": "542534",
            "onesignal_id": "new-onesignal-player-id",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()
        assert resp.json()["user"]["is_verified"] is True

    async def test_signup_already_verified_email_fails(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/signup", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": True,
        })
        assert resp.status_code == 400
        assert "already registered" in resp.json()["detail"].lower()

    async def test_resend_otp_already_verified_email_fails(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/resend-otp", json={
            "email": "x55@yopmail.com",
        })
        assert resp.status_code == 400
        assert "already verified" in resp.json()["detail"].lower()


# ==============================================================================
# 6. SIGNIN EDGE CASES (BANS, SUSPENSIONS, UNVERIFIED, DEACTIVATED)
# ==============================================================================

class TestSigninEdgeCases:
    async def test_signin_unverified_account_rejected(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=False)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 403
        assert "not verified" in resp.json()["detail"].lower()

    async def test_signin_deactivated_account_rejected(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True)
        user_doc["is_active"] = False
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 403
        assert "deactivated" in resp.json()["detail"].lower()

    async def test_signin_permanent_ban_rejected(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True, is_blocked=True)
        user_doc["blocked_until"] = None
        user_doc["blocked_reason"] = "Severe policy violation"
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 403
        assert "blocked" in resp.json()["detail"].lower()
        assert "Severe policy violation" in resp.json()["detail"]

    async def test_signin_active_temporary_suspension_rejected(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True, is_blocked=True)
        user_doc["blocked_until"] = datetime.now(tz.utc) + timedelta(days=3)
        user_doc["blocked_reason"] = "Repeated spamming"
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 403
        assert "suspended until" in resp.json()["detail"].lower()

    async def test_signin_expired_temporary_suspension_auto_unblocks(self, client, mock_db):
        user_doc = make_user_doc(email="x55@yopmail.com", is_verified=True, is_blocked=True)
        user_doc["blocked_until"] = datetime.now(tz.utc) - timedelta(hours=1)
        user_doc["blocked_reason"] = "Old suspension"
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["users"].update_one = AsyncMock()

        resp = await client.post("/api/v1/auth/signin", json={
            "email": "x55@yopmail.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

        # Check that is_blocked was cleared to False in DB
        update_args = mock_db["users"].update_one.call_args[0][1]["$set"]
        assert update_args["is_blocked"] is False
        assert update_args["blocked_until"] is None


# ==============================================================================
# 7. PASSWORD COMPLEXITY & SIGNUP INTEGRITY
# ==============================================================================

class TestPasswordComplexityAndSignupIntegrity:
    async def test_signup_missing_digit(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "user@example.com",
            "password": "SecurePassword@",
            "confirm_password": "SecurePassword@",
            "is_agree": True,
        })
        assert resp.status_code == 400
        assert "digit" in resp.json()["detail"].lower()

    async def test_signup_missing_special_character(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "user@example.com",
            "password": "SecurePassword123",
            "confirm_password": "SecurePassword123",
            "is_agree": True,
        })
        assert resp.status_code == 400
        assert "special character" in resp.json()["detail"].lower()

    async def test_signup_missing_uppercase(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "user@example.com",
            "password": "securepassword123@",
            "confirm_password": "securepassword123@",
            "is_agree": True,
        })
        assert resp.status_code == 400
        assert "uppercase" in resp.json()["detail"].lower()

    async def test_signup_missing_lowercase(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "user@example.com",
            "password": "SECUREPASSWORD123@",
            "confirm_password": "SECUREPASSWORD123@",
            "is_agree": True,
        })
        assert resp.status_code == 400
        assert "lowercase" in resp.json()["detail"].lower()
