"""Tests for Admin Authentication endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone as tz
from bson import ObjectId

from tests.conftest import (
    FAKE_ADMIN_ID, FAKE_ADMIN_EMAIL, FAKE_PASSWORD_HASH,
    make_user_doc, NOW,
)
from app.core.config import settings
from app.core.security import create_refresh_token, hash_password
from app.models.user import UserRole


class TestAdminSignin:
    async def test_admin_signin_success(self, admin_client, mock_db_with_user):
        resp = await admin_client.post("/api/v1/auth/signin", json={
            "email": FAKE_ADMIN_EMAIL,
            "password": "Secure123@",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data

    async def test_admin_signin_wrong_password(self, admin_client, mock_db_with_user):
        resp = await admin_client.post("/api/v1/auth/signin", json={
            "email": FAKE_ADMIN_EMAIL,
            "password": "WrongPassword123@",
        })
        assert resp.status_code == 401


class TestAdminMe:
    async def test_get_me_success(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.get("/api/v1/auth/me", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == FAKE_ADMIN_EMAIL
        assert data["role"] == UserRole.ADMIN

    async def test_get_me_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/auth/me")
        assert resp.status_code in (401, 403)


class TestAdminChangePassword:
    async def test_change_password_success(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.post(
            "/api/v1/auth/change-password",
            json={
                "old_password": "Secure123@",
                "new_password": "NewSecure123@",
                "confirm_new_password": "NewSecure123@",
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 200

    async def test_change_password_wrong_old(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.post(
            "/api/v1/auth/change-password",
            json={
                "old_password": "WrongOldPassword123@",
                "new_password": "NewSecure123@",
                "confirm_new_password": "NewSecure123@",
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 400


class TestAdminSignout:
    async def test_signout_success(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.post("/api/v1/auth/signout", headers=admin_auth_header)
        assert resp.status_code == 200


class TestAdminRefreshToken:
    async def test_refresh_success(self, admin_client, mock_db_with_user):
        refresh_token = create_refresh_token(subject=FAKE_ADMIN_ID, role=UserRole.ADMIN)
        resp = await admin_client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()


class TestAdminForgotPassword:
    async def test_forgot_password(self, admin_client, mock_db_with_user):
        resp = await admin_client.post("/api/v1/auth/forgot-password", json={
            "email": FAKE_ADMIN_EMAIL,
        })
        assert resp.status_code == 200


class TestCreateAdmin:
    async def test_create_admin_success(self, admin_client, mock_db_with_user, monkeypatch):
        secret = settings.ADMIN_CREATION_SECRET or "test_admin_creation_secret"
        monkeypatch.setattr(settings, "ADMIN_CREATION_SECRET", secret)
        resp = await admin_client.post(
            f"/api/v1/auth/admin/create-admin?secret_key={secret}",
            json={
                "email": "brandnewadmin@example.com",
                "password": "Secure123@",
                "confirm_password": "Secure123@",
                "secret_key": secret,
            },
        )
        assert resp.status_code == 201

    async def test_create_admin_invalid_secret(self, admin_client, mock_db_with_user):
        resp = await admin_client.post(
            "/api/v1/auth/admin/create-admin?secret_key=invalid_secret_key",
            json={
                "email": "brandnewadmin@example.com",
                "password": "Secure123@",
                "confirm_password": "Secure123@",
                "secret_key": "invalid_secret_key",
            },
        )
        assert resp.status_code == 403
