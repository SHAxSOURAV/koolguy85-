"""Tests for User Details endpoints (User API)."""
import io
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from PIL import Image

from datetime import datetime, timezone, timedelta
from tests.conftest import FAKE_USER_ID, make_user_details_doc, make_user_doc, NOW


def make_dummy_image_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (20, 20), color="blue")
    img.save(buf, format="JPEG")
    return buf.getvalue()


class TestGetUserDetails:
    async def test_get_me_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == "testuser"
        assert data["experience_label"] == "beginner"
        assert data["unread_conversations_count"] == 0

    async def test_get_me_with_unread_conversations(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_msg_agg = MagicMock()
        mock_msg_agg.to_list = AsyncMock(return_value=[{"total_unread": 3}])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=mock_msg_agg)

        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["unread_conversations_count"] == 3

    async def test_get_me_unauthenticated(self, client):
        resp = await client.get("/api/v1/user-details/me")
        assert resp.status_code in (401, 403)

    async def test_get_me_no_details_yet(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 404


class TestCreateUserDetails:
    async def test_create_details_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_details"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "Check Done",
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "beginner",
            "favorite_fishing": "Bass Fishing, Deep Sea",
            "phone_number": "+8801700000000",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 201
        res = resp.json()
        assert res["username"] == "Check Done"
        assert res["full_name"] == "Test User"

    async def test_create_details_valid_username_with_at(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_details"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "@testuser",
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "beginner",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 201
        assert resp.json()["username"] == "@testuser"

    async def test_username_case_sensitive_allowed(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_details"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "check done",
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "beginner",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 201
        assert resp.json()["username"] == "check done"

    async def test_create_details_invalid_username_too_long(self, client, mock_db_with_user, user_auth_header):
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "a" * 25,
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "beginner",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 400
        assert "Username cannot exceed 24 characters" in resp.json()["detail"]

    async def test_create_details_duplicate_username(self, client, mock_db_with_user, user_auth_header):
        other_user_details = make_user_details_doc(user_id=str(ObjectId()))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=other_user_details)
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "testuser",
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "beginner",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 400
        assert "already taken" in resp.json()["detail"]

    async def test_create_details_invalid_experience_label(self, client, mock_db_with_user, user_auth_header):
        files = {"file": ("profile.jpg", make_dummy_image_bytes(), "image/jpeg")}
        data = {
            "full_name": "Test User",
            "username": "testuser",
            "city": "Dhaka",
            "state": "Dhaka",
            "experience_label": "expert_pro_invalid",
        }
        resp = await client.post("/api/v1/user-details", files=files, data=data, headers=user_auth_header)
        assert resp.status_code == 422


class TestUpdateUserDetails:
    async def test_update_details_text_only(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            side_effect=lambda q: make_user_details_doc(user_id=FAKE_USER_ID) if "user_id" in q else None
        )
        resp = await client.put("/api/v1/user-details/me", data={
            "full_name": "Updated Name",
            "city": "Chittagong",
        }, headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["full_name"] == "Updated Name"

    async def test_update_details_with_spaces_username(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            side_effect=lambda q: make_user_details_doc(user_id=FAKE_USER_ID) if "user_id" in q else None
        )
        resp = await client.put("/api/v1/user-details/me", data={
            "username": "Check Done",
        }, headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["username"] == "Check Done"

    async def test_update_details_with_new_image(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            side_effect=lambda q: make_user_details_doc(user_id=FAKE_USER_ID) if "user_id" in q else None
        )
        files = {"file": ("new_pic.jpg", make_dummy_image_bytes(), "image/jpeg")}
        resp = await client.put("/api/v1/user-details/me", files=files, data={
            "experience_label": "intermediate",
        }, headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["experience_label"] == "intermediate"

    async def test_update_details_valid_username_with_at(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(
            side_effect=lambda q: make_user_details_doc(user_id=FAKE_USER_ID) if "user_id" in q else None
        )
        resp = await client.put("/api/v1/user-details/me", data={
            "username": "@angler_pro",
        }, headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["username"] == "@angler_pro"

    async def test_update_details_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)
        resp = await client.put("/api/v1/user-details/me", data={
            "full_name": "New Name",
        }, headers=user_auth_header)
        assert resp.status_code == 404


class TestDeleteUserDetails:
    async def test_delete_details_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.delete("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        assert "Onboarding status reset" in resp.json()["message"]

    async def test_delete_details_unauthenticated(self, client):
        resp = await client.delete("/api/v1/user-details/me")
        assert resp.status_code in (401, 403)


class TestUserDetailsSubscription:
    async def test_get_me_default_no_subscription(self, client, mock_db_with_user, user_auth_header):
        user_doc = make_user_doc(user_id=FAKE_USER_ID, is_subscription_active=False, subscription_status="none")
        user_doc["subscription_tier"] = None
        user_doc["subscription_expires_at"] = None
        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_db_with_user["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "subscription" in data
        sub = data["subscription"]
        assert sub["is_active"] is False
        assert sub["status"] == "none"
        assert sub["tier"] is None
        assert sub["days_remaining"] is None
        assert sub["expires_at"] is None

    async def test_get_me_active_monthly_subscription(self, client, mock_db_with_user, user_auth_header):
        exp_date = datetime.now(timezone.utc) + timedelta(days=20, hours=1)
        user_doc = make_user_doc(user_id=FAKE_USER_ID, is_subscription_active=True, subscription_status="active")
        user_doc["subscription_tier"] = "monthly"
        user_doc["subscription_expires_at"] = exp_date

        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_db_with_user["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        sub = data["subscription"]
        assert sub["is_active"] is True
        assert sub["status"] == "active"
        assert sub["tier"] == "monthly"
        assert sub["days_remaining"] == 20
        assert sub["expires_at"] is not None

    async def test_get_me_in_free_trial(self, client, mock_db_with_user, user_auth_header):
        exp_date = datetime.now(timezone.utc) + timedelta(days=14, hours=1)
        user_doc = make_user_doc(user_id=FAKE_USER_ID, is_subscription_active=True, subscription_status="trial")
        user_doc["subscription_tier"] = "annual"
        user_doc["subscription_period_type"] = "trial"
        user_doc["subscription_expires_at"] = exp_date

        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_db_with_user["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        sub = data["subscription"]
        assert sub["is_active"] is True
        assert sub["status"] == "trial"
        assert sub["tier"] == "annual"
        assert sub["days_remaining"] == 14

    async def test_get_me_expired_subscription_auto_healing(self, client, mock_db_with_user, user_auth_header):
        expired_date = datetime.now(timezone.utc) - timedelta(days=3)
        user_doc = make_user_doc(user_id=FAKE_USER_ID, is_subscription_active=True, subscription_status="active")
        user_doc["subscription_tier"] = "monthly"
        user_doc["subscription_expires_at"] = expired_date

        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_db_with_user["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        sub = data["subscription"]
        assert sub["is_active"] is False
        assert sub["status"] == "expired"
        assert sub["days_remaining"] is None

    async def test_get_me_lifetime_subscription(self, client, mock_db_with_user, user_auth_header):
        user_doc = make_user_doc(user_id=FAKE_USER_ID, is_subscription_active=True, subscription_status="lifetime")
        user_doc["subscription_tier"] = "lifetime"
        user_doc["subscription_expires_at"] = None

        mock_db_with_user["user_details"].find_one = AsyncMock(
            return_value=make_user_details_doc(user_id=FAKE_USER_ID)
        )
        mock_db_with_user["users"].find_one = AsyncMock(return_value=user_doc)
        resp = await client.get("/api/v1/user-details/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        sub = data["subscription"]
        assert sub["is_active"] is True
        assert sub["status"] == "lifetime"
        assert sub["tier"] == "lifetime"
        assert sub["days_remaining"] is None
        assert sub["expires_at"] is None

