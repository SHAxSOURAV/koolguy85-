"""Tests for Notifications endpoints (User In-App Notifications API)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_NOTIF_ID = str(ObjectId())


def make_notification_doc(notif_id: str = FAKE_NOTIF_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(notif_id),
        "user_id": user_id,
        "type": "MESSAGE",
        "title": "New message",
        "message": "Hello there!",
        "target_id": "123",
        "comment_id": None,
        "sender_id": str(ObjectId()),
        "sender_name": "Buddy",
        "sender_avatar": None,
        "is_read": False,
        "created_at": NOW,
    }


class TestGetNotifications:
    async def test_get_notifications_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_notifications"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/notifications", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_get_notifications_with_items(self, client, mock_db_with_user, user_auth_header):
        doc = make_notification_doc()
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["user_notifications"].find = MagicMock(return_value=make_mock_cursor([doc]))
        resp = await client.get("/api/v1/notifications", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["title"] == "New message"

    async def test_get_notifications_unauthenticated(self, client):
        resp = await client.get("/api/v1/notifications")
        assert resp.status_code in (401, 403)

    async def test_get_notifications_pagination(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_notifications"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/notifications", params={"page": 2, "size": 5}, headers=user_auth_header)
        assert resp.status_code == 200


class TestMarkNotificationRead:
    async def test_mark_read_success(self, client, mock_db_with_user, user_auth_header):
        doc = make_notification_doc()
        mock_db_with_user["user_notifications"].find_one = AsyncMock(return_value=doc)
        mock_db_with_user["user_notifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.put(f"/api/v1/notifications/{FAKE_NOTIF_ID}/read", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_mark_read_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].find_one = AsyncMock(return_value=None)
        resp = await client.put(f"/api/v1/notifications/{str(ObjectId())}/read", headers=user_auth_header)
        assert resp.status_code == 404


class TestMarkAllRead:
    async def test_mark_all_read(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].update_many = AsyncMock(return_value=MagicMock(modified_count=5))
        resp = await client.put("/api/v1/notifications/read-all", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestDeleteNotification:
    async def test_delete_success(self, client, mock_db_with_user, user_auth_header):
        doc = make_notification_doc()
        mock_db_with_user["user_notifications"].find_one = AsyncMock(return_value=doc)
        mock_db_with_user["user_notifications"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/notifications/{FAKE_NOTIF_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_delete_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].find_one = AsyncMock(return_value=None)
        resp = await client.delete(f"/api/v1/notifications/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404
