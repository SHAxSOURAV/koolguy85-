"""Tests for Authentication endpoints (User API)."""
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


# ---- Fixtures ----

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
        mock_email.generate_otp = MagicMock(return_value="123456")
        mock_email.send_otp_email = AsyncMock()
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


# ---- Signup Tests ----

class TestSignup:
    async def test_signup_success(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        mock_db["users"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "new@example.com",
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": True,
        })
        assert resp.status_code == 201

    async def test_signup_passwords_dont_match(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "new@example.com",
            "password": "Secure123@",
            "confirm_password": "DifferentPass1@",
            "is_agree": True,
        })
        assert resp.status_code == 400

    async def test_signup_weak_password(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "new@example.com",
            "password": "weak",
            "confirm_password": "weak",
            "is_agree": True,
        })
        assert resp.status_code == 422  # pydantic min_length validation

    async def test_signup_terms_not_agreed(self, client, mock_db):
        resp = await client.post("/api/v1/auth/signup", json={
            "email": "new@example.com",
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": False,
        })
        assert resp.status_code == 422

    async def test_signup_duplicate_verified_email(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=make_user_doc(is_verified=True))
        resp = await client.post("/api/v1/auth/signup", json={
            "email": FAKE_USER_EMAIL,
            "password": "Secure123@",
            "confirm_password": "Secure123@",
            "is_agree": True,
        })
        assert resp.status_code == 400


# ---- Signin Tests ----

class TestSignin:
    async def test_signin_success(self, client, mock_db):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signin", json={
            "email": FAKE_USER_EMAIL,
            "password": "Secure123@",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_signin_wrong_password(self, client, mock_db):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/signin", json={
            "email": FAKE_USER_EMAIL,
            "password": "WrongPass123@",
        })
        assert resp.status_code == 401

    async def test_signin_user_not_found(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signin", json={
            "email": "noone@example.com",
            "password": "Secure123@",
        })
        assert resp.status_code == 401

    async def test_signin_unverified_user(self, client, mock_db):
        user_doc = make_user_doc(is_verified=False)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/signin", json={
            "email": FAKE_USER_EMAIL,
            "password": "Secure123@",
        })
        assert resp.status_code == 403

    async def test_signin_blocked_user(self, client, mock_db):
        user_doc = make_user_doc(is_blocked=True)
        user_doc["blocked_reason"] = "Spam"
        user_doc["blocked_until"] = datetime.now(tz.utc) + timedelta(days=7)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/signin", json={
            "email": FAKE_USER_EMAIL,
            "password": "Secure123@",
        })
        assert resp.status_code == 403


# ---- Verify Email Tests ----

class TestVerifyEmail:
    async def test_verify_email_success(self, client, mock_db):
        user_doc = make_user_doc(is_verified=False)
        user_doc["otp_code"] = "123456"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": FAKE_USER_EMAIL,
            "otp": "123456",
        })
        assert resp.status_code == 200

    async def test_verify_email_invalid_otp(self, client, mock_db):
        user_doc = make_user_doc(is_verified=False)
        user_doc["otp_code"] = "123456"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) + timedelta(minutes=10)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": FAKE_USER_EMAIL,
            "otp": "999999",
        })
        assert resp.status_code == 400

    async def test_verify_email_expired_otp(self, client, mock_db):
        user_doc = make_user_doc(is_verified=False)
        user_doc["otp_code"] = "123456"
        user_doc["otp_expires_at"] = datetime.now(tz.utc) - timedelta(minutes=1)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/verify-email", json={
            "email": FAKE_USER_EMAIL,
            "otp": "123456",
        })
        assert resp.status_code == 400


# ---- Get Me Tests ----

class TestGetMe:
    async def test_get_me_authenticated(self, client, mock_db, user_auth_header):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/auth/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == FAKE_USER_EMAIL

    async def test_get_me_unauthenticated(self, client):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code in (401, 403)

    async def test_get_me_invalid_token(self, client):
        resp = await client.get("/api/v1/auth/me", headers={
            "Authorization": "Bearer invalid.token.here"
        })
        assert resp.status_code == 401


# ---- Signout Tests ----

class TestSignout:
    async def test_signout_success(self, client, mock_db, user_auth_header):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/signout", headers=user_auth_header)
        assert resp.status_code == 200


# ---- Resend OTP Tests ----

class TestResendOtp:
    async def test_resend_otp_success(self, client, mock_db):
        user_doc = make_user_doc(is_verified=False)
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/resend-otp", json={
            "email": FAKE_USER_EMAIL,
        })
        assert resp.status_code == 200


# ---- Forgot Password Tests ----

class TestForgotPassword:
    async def test_forgot_password_success(self, client, mock_db):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.post("/api/v1/auth/forgot-password", json={
            "email": FAKE_USER_EMAIL,
        })
        assert resp.status_code == 200

    async def test_forgot_password_unknown_email(self, client, mock_db):
        mock_db["users"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/forgot-password", json={
            "email": "noone@example.com",
        })
        assert resp.status_code == 404


# ---- Change Password Tests ----

class TestChangePassword:
    async def test_change_password_success(self, client, mock_db, user_auth_header):
        user_doc = make_user_doc()
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/change-password", headers=user_auth_header, json={
            "old_password": "Secure123@",
            "new_password": "NewSecure456@",
            "confirm_new_password": "NewSecure456@",
        })
        assert resp.status_code == 200


# ---- Refresh Token Tests ----

class TestRefreshToken:
    async def test_refresh_token_success(self, client, mock_db):
        from app.core.security import create_refresh_token
        user_doc = make_user_doc()
        refresh = create_refresh_token(subject=FAKE_USER_ID, role="User")
        mock_db["users"].find_one = AsyncMock(return_value=user_doc)
        mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)
        resp = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh,
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()
