"""Tests for Admin Profile endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, FAKE_ADMIN_ID, FAKE_ADMIN_EMAIL, make_user_doc, make_user_details_doc


class TestAdminProfile:
    async def test_get_admin_profile(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role="Admin")
        ud_doc = {
            "user_id": FAKE_ADMIN_ID,
            "full_name": "Roberts Junior",
            "username": "robertsj",
            "phone_number": "+19195550194",
            "profile_picture": "https://s3.example.com/avatar.jpg",
        }
        mock_db_with_user["users"].find_one = AsyncMock(return_value=admin_doc)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=ud_doc)

        resp = await admin_client.get("/api/v1/admin/profile", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == FAKE_ADMIN_EMAIL
        assert data["full_name"] == "Roberts Junior"
        assert data["role"] == "Admin"

    async def test_update_admin_profile(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role="Admin")
        ud_doc = {
            "user_id": FAKE_ADMIN_ID,
            "full_name": "Roberts Updated",
            "username": "robertsj",
            "phone_number": "+19195559999",
            "profile_picture": "https://s3.example.com/avatar.jpg",
        }
        mock_db_with_user["users"].find_one = AsyncMock(return_value=admin_doc)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=ud_doc)
        mock_db_with_user["user_details"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            "/api/v1/admin/profile",
            data={"full_name": "Roberts Updated", "phone_number": "+19195559999"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["full_name"] == "Roberts Updated"

    async def test_update_admin_password_success(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await admin_client.patch(
            "/api/v1/admin/profile/password",
            json={
                "current_password": "Secure123@",
                "new_password": "NewSecure456@",
                "confirm_password": "NewSecure456@",
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert "success" in resp.json()["message"].lower()

    async def test_update_admin_password_wrong_current(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.patch(
            "/api/v1/admin/profile/password",
            json={
                "current_password": "WrongPassword123@",
                "new_password": "NewSecure456@",
                "confirm_password": "NewSecure456@",
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 400
        assert "incorrect" in resp.json()["detail"].lower()

    async def test_update_admin_password_mismatch(self, admin_client, admin_auth_header):
        resp = await admin_client.patch(
            "/api/v1/admin/profile/password",
            json={
                "current_password": "Secure123@",
                "new_password": "NewSecure456@",
                "confirm_password": "DifferentPassword789@",
            },
            headers=admin_auth_header,
        )
        assert resp.status_code in (400, 422)

    async def test_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/profile")
        assert resp.status_code in (401, 403)
