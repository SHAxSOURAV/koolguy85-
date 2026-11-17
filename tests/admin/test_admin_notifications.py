"""Tests for Admin Notification endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, FAKE_USER_ID, make_mock_cursor

FAKE_NOTIF_ID = str(ObjectId())


def make_admin_notification_doc(
    notif_id: str = FAKE_NOTIF_ID,
    user_id: str = FAKE_USER_ID,
    is_read: bool = False,
) -> dict:
    return {
        "_id": ObjectId(notif_id),
        "type": "USER_ONBOARDED",
        "title": "New User Onboarded",
        "message": "User Test completed onboarding",
        "user_id": user_id,
        "is_read": is_read,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestAdminNotifications:
    async def test_get_admin_notifications(self, admin_client, mock_db_with_user, admin_auth_header):
        ndoc = make_admin_notification_doc()
        mock_db_with_user["admin_notifications"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["admin_notifications"].find = MagicMock(return_value=make_mock_cursor([ndoc]))
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([{"user_id": FAKE_USER_ID, "profile_picture": "https://pic.jpg"}]))

        resp = await admin_client.get("/api/v1/admin/notifications?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1
        assert data["items"][0]["id"] == FAKE_NOTIF_ID

    async def test_mark_all_notifications_as_read(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["admin_notifications"].update_many = AsyncMock(return_value=MagicMock(modified_count=3))
        resp = await admin_client.patch("/api/v1/admin/notifications/read-all", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "3" in data["message"]

    async def test_get_notification_by_id(self, admin_client, mock_db_with_user, admin_auth_header):
        ndoc = make_admin_notification_doc(is_read=False)
        mock_db_with_user["admin_notifications"].find_one = AsyncMock(return_value=ndoc)
        mock_db_with_user["admin_notifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "full_name": "Test User"})

        resp = await admin_client.get(f"/api/v1/admin/notifications/{FAKE_NOTIF_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == FAKE_NOTIF_ID
        assert data["is_read"] is True

    async def test_get_notification_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["admin_notifications"].find_one = AsyncMock(return_value=None)
        resp = await admin_client.get(f"/api/v1/admin/notifications/{FAKE_NOTIF_ID}", headers=admin_auth_header)
        assert resp.status_code == 404

    async def test_mark_notification_as_read(self, admin_client, mock_db_with_user, admin_auth_header):
        ndoc = make_admin_notification_doc(is_read=False)
        mock_db_with_user["admin_notifications"].find_one = AsyncMock(return_value=ndoc)
        mock_db_with_user["admin_notifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(f"/api/v1/admin/notifications/{FAKE_NOTIF_ID}/read", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_read"] is True

    async def test_delete_notification(self, admin_client, mock_db_with_user, admin_auth_header):
        ndoc = make_admin_notification_doc()
        mock_db_with_user["admin_notifications"].find_one = AsyncMock(return_value=ndoc)
        mock_db_with_user["admin_notifications"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        resp = await admin_client.delete(f"/api/v1/admin/notifications/{FAKE_NOTIF_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "deleted" in data["message"].lower()

    async def test_cleanup_seen_notifications_after_72h(self, mock_db_with_user):
        from app.services.admin_notification_service import admin_notification_service
        mock_db_with_user["admin_notifications"].delete_many = AsyncMock(return_value=MagicMock(deleted_count=5))
        deleted = await admin_notification_service.cleanup_seen_notifications_after_72h(mock_db_with_user)
        assert deleted == 5
        mock_db_with_user["admin_notifications"].delete_many.assert_called_once()

    async def test_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/notifications")
        assert resp.status_code in (401, 403)

