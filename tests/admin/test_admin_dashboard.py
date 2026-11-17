"""Tests for Admin Dashboard endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import (
    FAKE_USER_ID, FAKE_ADMIN_ID, FAKE_ADMIN_EMAIL,
    make_user_doc, make_user_details_doc, NOW,
)
from app.models.user import UserRole


class TestAdminDashboardStats:
    async def test_get_stats_success(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["users"].count_documents = AsyncMock(return_value=10)
        mock_db_with_user["user_verifications"].count_documents = AsyncMock(return_value=2)
        mock_db_with_user["post_reports"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["support_tickets"].count_documents = AsyncMock(return_value=3)

        resp = await admin_client.get("/api/v1/admin/dashboard/stats", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_users" in data
        assert "verified_anglers" in data
        assert "pending_verify" in data
        assert "reported_posts" in data
        assert "help_and_support" in data

    async def test_get_stats_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert resp.status_code in (401, 403)


class TestAdminDashboardActivities:
    @pytest.mark.parametrize("period", ["today", "yesterday", "last_7_days", "last_30_days", "this_month"])
    async def test_get_activities_periods(self, admin_client, mock_db_with_user, admin_auth_header, period):
        mock_db_with_user["users"].count_documents = AsyncMock(return_value=5)
        mock_db_with_user["user_verifications"].count_documents = AsyncMock(return_value=2)
        mock_db_with_user["support_tickets"].count_documents = AsyncMock(return_value=1)

        resp = await admin_client.get(f"/api/v1/admin/dashboard/activities?period={period}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["period"] == period
        assert "users_joined" in data
        assert "new_verifications" in data
        assert "new_help_and_support" in data


class TestAdminDashboardUsers:
    async def test_get_recent_users(self, admin_client, mock_db_with_user, admin_auth_header):
        user_doc = make_user_doc(user_id=FAKE_USER_ID)
        cursor = MagicMock()
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=cursor)
        cursor.sort = MagicMock(return_value=cursor)
        cursor.to_list = AsyncMock(return_value=[user_doc])
        mock_db_with_user["users"].find = MagicMock(return_value=cursor)
        mock_db_with_user["users"].count_documents = AsyncMock(return_value=1)

        resp = await admin_client.get("/api/v1/admin/dashboard/recent-users", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    async def test_get_all_users_admin(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/users?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200

    async def test_get_hidden_users(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/users/hidden", headers=admin_auth_header)
        assert resp.status_code == 200

    async def test_get_blocked_users(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/users/blocked", headers=admin_auth_header)
        assert resp.status_code == 200

    async def test_get_single_user_details(self, admin_client, mock_db_with_user, admin_auth_header):
        user_doc = make_user_doc(user_id=FAKE_USER_ID)
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_community"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["post_reports"].count_documents = AsyncMock(return_value=0)

        resp = await admin_client.get(f"/api/v1/admin/users/{FAKE_USER_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == FAKE_USER_ID


class TestAdminUserManagementActions:
    async def test_block_user(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/users/{FAKE_USER_ID}/status",
            json={"is_blocked": True, "reason": "Violation of community standards"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["is_blocked"] is True

    async def test_unblock_user(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)
        blocked_user_doc = make_user_doc(user_id=FAKE_USER_ID, is_blocked=True)

        async def find_one(query, *args, **kwargs):
            if isinstance(query, dict):
                qid = query.get("_id")
                if qid == ObjectId(FAKE_ADMIN_ID):
                    return admin_doc
                if qid == ObjectId(FAKE_USER_ID):
                    return blocked_user_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_one)
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/users/{FAKE_USER_ID}/status",
            json={"is_blocked": False},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["is_blocked"] is False

    async def test_hide_user(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/users/{FAKE_USER_ID}/hide",
            json={"is_hidden": True, "reason": "Test hide"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["is_hidden"] is True


class TestAdminUserContent:
    async def test_get_user_posts(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        cursor = MagicMock()
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=cursor)
        cursor.sort = MagicMock(return_value=cursor)
        cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].find = MagicMock(return_value=cursor)

        resp = await admin_client.get(
            f"/api/v1/admin/users/{FAKE_USER_ID}/content?type=post",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["type"] == "post"

    async def test_get_user_trips(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        cursor = MagicMock()
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=cursor)
        cursor.sort = MagicMock(return_value=cursor)
        cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["trips"].find = MagicMock(return_value=cursor)

        resp = await admin_client.get(
            f"/api/v1/admin/users/{FAKE_USER_ID}/content?type=trip",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["type"] == "trip"

    async def test_get_user_trips_viewer_timezone(self, admin_client, mock_db_with_user, admin_auth_header):
        trip_doc = {
            "_id": ObjectId(),
            "trip_name": "Lake Trip",
            "trip_cover_photo": "http://img.jpg",
            "date": "2026-09-22",
            "time": "02:00 PM",
            "timezone": "Asia/Dhaka",
            "start_datetime": "2026-09-22T08:00:00Z",
            "status": "upcoming",
            "owner_id": FAKE_USER_ID,
            "open_spots": 2,
            "join_requests": [],
        }
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=1)
        cursor = MagicMock()
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=cursor)
        cursor.sort = MagicMock(return_value=cursor)
        cursor.to_list = AsyncMock(return_value=[trip_doc])
        mock_db_with_user["trips"].find = MagicMock(return_value=cursor)

        resp = await admin_client.get(
            f"/api/v1/admin/users/{FAKE_USER_ID}/content?type=trip&timezone=America/New_York",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["type"] == "trip"
        assert len(data["items"]) == 1
        item = data["items"][0]
        assert item["time"] == "04:00 AM"
        assert item["timezone"] == "America/New_York"
        assert item["venue_time"] == "02:00 PM"
        assert item["venue_timezone"] == "Asia/Dhaka"

    async def test_get_trip_detail_viewer_timezone(self, admin_client, mock_db_with_user, admin_auth_header):
        trip_id = str(ObjectId())
        trip_doc = {
            "_id": ObjectId(trip_id),
            "trip_name": "Entity Lake Trip",
            "trip_cover_photo": "http://img.jpg",
            "date": "2026-09-22",
            "time": "02:00 PM",
            "timezone": "Asia/Dhaka",
            "start_datetime": "2026-09-22T08:00:00Z",
            "status": "upcoming",
            "owner_id": FAKE_USER_ID,
            "open_spots": 2,
            "join_requests": [],
            "what_to_bring": [],
        }
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        resp = await admin_client.get(
            f"/api/v1/admin/posts-or-trips/{trip_id}?timezone=America/New_York",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["entity_type"] == "trip"
        trip_data = data["data"]
        assert trip_data["time"] == "04:00 AM"
        assert trip_data["timezone"] == "America/New_York"
        assert trip_data["venue_time"] == "02:00 PM"
        assert trip_data["venue_timezone"] == "Asia/Dhaka"
