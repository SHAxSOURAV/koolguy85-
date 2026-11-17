"""Tests for Messages endpoints (User API)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor, make_user_doc, make_user_details_doc

FAKE_RECIPIENT_ID = str(ObjectId())
FAKE_MSG_ID = str(ObjectId())


class TestSearchUsers:
    async def test_search_users(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["users"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/messages/users/search", params={"q": "test"}, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data

    async def test_search_users_unauthenticated(self, client):
        resp = await client.get("/api/v1/messages/users/search")
        assert resp.status_code in (401, 403)


class TestSendMessage:
    async def test_send_text_message(self, client, mock_db_with_user, user_auth_header):
        orig_find_one = mock_db_with_user["users"].find_one

        async def find_user(query, *args, **kwargs):
            res = await orig_find_one(query, *args, **kwargs)
            if res is not None:
                return res
            if isinstance(query, dict) and query.get("_id") == ObjectId(FAKE_RECIPIENT_ID):
                return make_user_doc(user_id=FAKE_RECIPIENT_ID, email="recipient@example.com")
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_user)
        mock_db_with_user["user_blocks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_messages"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_MSG_ID))
        )

        resp = await client.post(
            "/api/v1/messages",
            data={
                "recipient_id": FAKE_RECIPIENT_ID,
                "content": "Hello buddy!",
            },
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["content"] == "Hello buddy!"
        assert data["recipient_id"] == FAKE_RECIPIENT_ID
        assert data["is_unread"] is True
        assert data["status"] == "sent"


class TestGetConversations:
    async def test_get_conversations_empty(self, client, mock_db_with_user, user_auth_header):
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=agg_cursor)
        resp = await client.get("/api/v1/messages/conversations", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 0

    async def test_get_conversations_with_is_unread(self, client, mock_db_with_user, user_auth_header):
        conv_cursor = MagicMock()
        conv_cursor.to_list = AsyncMock(return_value=[
            {"_id": FAKE_RECIPIENT_ID, "last_message_time": NOW}
        ])
        unread_cursor = MagicMock()
        unread_cursor.to_list = AsyncMock(return_value=[
            {"_id": FAKE_RECIPIENT_ID, "unread": 2}
        ])
        mock_db_with_user["user_messages"].aggregate = MagicMock(side_effect=[conv_cursor, unread_cursor])

        users_cursor = MagicMock()
        users_cursor.to_list = AsyncMock(return_value=[
            make_user_doc(user_id=FAKE_RECIPIENT_ID, email="fatema@example.com")
        ])
        mock_db_with_user["users"].find = MagicMock(return_value=users_cursor)

        details_cursor = MagicMock()
        d_doc = make_user_details_doc(user_id=FAKE_RECIPIENT_ID)
        d_doc["username"] = "fatema"
        details_cursor.to_list = AsyncMock(return_value=[d_doc])
        mock_db_with_user["user_details"].find = MagicMock(return_value=details_cursor)

        mock_db_with_user["user_messages"].find_one = AsyncMock(return_value={
            "_id": ObjectId(FAKE_MSG_ID),
            "sender_id": FAKE_RECIPIENT_ID,
            "recipient_id": FAKE_USER_ID,
            "content": "string 1",
            "image_url": None,
            "status": "sent",
            "created_at": NOW,
            "updated_at": NOW,
        })

        resp = await client.get("/api/v1/messages/conversations", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        item = data["items"][0]
        assert item["unread_count"] == 2
        assert item["is_unread"] is True
        assert item["last_message"]["is_unread"] is True
        assert item["last_message"]["status"] == "sent"

    async def test_get_conversations_unauthenticated(self, client):
        resp = await client.get("/api/v1/messages/conversations")
        assert resp.status_code in (401, 403)

    async def test_get_conversations_with_timezone(self, client, mock_db_with_user, user_auth_header):
        from datetime import datetime, timezone
        conv_cursor = MagicMock()
        conv_cursor.to_list = AsyncMock(return_value=[
            {"_id": FAKE_RECIPIENT_ID, "last_message_time": datetime(2026, 9, 27, 9, 57, 51, 224000, tzinfo=timezone.utc)}
        ])
        unread_cursor = MagicMock()
        unread_cursor.to_list = AsyncMock(return_value=[
            {"_id": FAKE_RECIPIENT_ID, "unread": 1}
        ])
        mock_db_with_user["user_messages"].aggregate = MagicMock(side_effect=[conv_cursor, unread_cursor])

        users_cursor = MagicMock()
        users_cursor.to_list = AsyncMock(return_value=[
            make_user_doc(user_id=FAKE_RECIPIENT_ID, email="fatema@example.com")
        ])
        mock_db_with_user["users"].find = MagicMock(return_value=users_cursor)

        details_cursor = MagicMock()
        d_doc = make_user_details_doc(user_id=FAKE_RECIPIENT_ID)
        d_doc["username"] = "fatema"
        details_cursor.to_list = AsyncMock(return_value=[d_doc])
        mock_db_with_user["user_details"].find = MagicMock(return_value=details_cursor)

        mock_db_with_user["user_messages"].find_one = AsyncMock(return_value={
            "_id": ObjectId(FAKE_MSG_ID),
            "sender_id": FAKE_RECIPIENT_ID,
            "recipient_id": FAKE_USER_ID,
            "content": "Hello from Fatema!",
            "image_url": None,
            "status": "sent",
            "created_at": datetime(2026, 9, 27, 9, 57, 51, 224000, tzinfo=timezone.utc),
            "updated_at": datetime(2026, 9, 27, 9, 57, 51, 224000, tzinfo=timezone.utc),
        })

        resp = await client.get("/api/v1/messages/conversations?timezone=Asia/Dhaka", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        item = data["items"][0]
        # In UTC: 09:57:51 -> In Asia/Dhaka (+06:00): 15:57:51+06:00
        assert "+06:00" in item["updated_at"]
        assert "15:57:51" in item["updated_at"]
        assert "+06:00" in item["last_message"]["created_at"]
        assert "15:57:51" in item["last_message"]["created_at"]


class TestGetMessages:
    async def test_get_messages(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_messages"].update_many = AsyncMock(return_value=MagicMock(modified_count=0))
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_messages"].find = MagicMock(return_value=make_mock_cursor([]))

        orig_find_one = mock_db_with_user["users"].find_one

        async def find_user(query, *args, **kwargs):
            res = await orig_find_one(query, *args, **kwargs)
            if res is not None:
                return res
            if isinstance(query, dict) and query.get("_id") == ObjectId(FAKE_RECIPIENT_ID):
                return make_user_doc(user_id=FAKE_RECIPIENT_ID, email="recipient@example.com")
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_user)

        resp = await client.get(f"/api/v1/messages/conversations/{FAKE_RECIPIENT_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["other_user"]["user_id"] == FAKE_RECIPIENT_ID

    async def test_get_messages_with_is_unread(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_messages"].update_many = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=0)
        mock_msg = {
            "_id": ObjectId(FAKE_MSG_ID),
            "sender_id": FAKE_RECIPIENT_ID,
            "recipient_id": FAKE_USER_ID,
            "content": "Hello",
            "image_url": None,
            "status": "seen",
            "created_at": NOW,
            "updated_at": NOW,
        }
        cursor = MagicMock()
        cursor.sort = MagicMock(return_value=cursor)
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=make_mock_cursor([mock_msg]))
        mock_db_with_user["user_messages"].find = MagicMock(return_value=cursor)

        orig_find_one = mock_db_with_user["users"].find_one
        async def find_user(query, *args, **kwargs):
            if isinstance(query, dict) and query.get("_id") == ObjectId(FAKE_RECIPIENT_ID):
                return make_user_doc(user_id=FAKE_RECIPIENT_ID, email="recipient@example.com")
            return await orig_find_one(query, *args, **kwargs)

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_user)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=make_user_details_doc(user_id=FAKE_RECIPIENT_ID))

        resp = await client.get(f"/api/v1/messages/conversations/{FAKE_RECIPIENT_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["is_unread"] is False
        assert data["items"][0]["status"] == "seen"


class TestMarkConversationRead:
    async def test_mark_read(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].update_many = AsyncMock(return_value=MagicMock(modified_count=2))
        resp = await client.put(f"/api/v1/messages/conversations/{FAKE_RECIPIENT_ID}/read", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestDeleteConversation:
    async def test_delete_conversation(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].update_many = AsyncMock()
        resp = await client.delete(f"/api/v1/messages/conversations/{FAKE_RECIPIENT_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestDeleteMessage:
    async def test_delete_message(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].find_one = AsyncMock(return_value={
            "_id": ObjectId(FAKE_MSG_ID),
            "sender_id": FAKE_USER_ID,
            "recipient_id": FAKE_RECIPIENT_ID,
            "content": "hi",
            "deleted_for": [],
        })
        mock_db_with_user["user_messages"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.delete(f"/api/v1/messages/{FAKE_MSG_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_delete_message_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].find_one = AsyncMock(return_value=None)
        resp = await client.delete(f"/api/v1/messages/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404


class TestPresencePing:
    async def test_ping_presence(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["users"].update_one = AsyncMock()
        resp = await client.post("/api/v1/messages/presence/ping", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data or "message" in data or "is_online" in data


class TestChatPushSuppression:
    async def test_push_suppression_when_recipient_in_chat(self, client, mock_db_with_user, user_auth_header):
        from unittest.mock import patch
        from app.core.websocket import ws_manager

        orig_find_one = mock_db_with_user["users"].find_one

        async def find_user(query, *args, **kwargs):
            res = await orig_find_one(query, *args, **kwargs)
            if res is not None:
                return res
            if isinstance(query, dict) and query.get("_id") == ObjectId(FAKE_RECIPIENT_ID):
                return make_user_doc(user_id=FAKE_RECIPIENT_ID, email="recipient@example.com")
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_user)
        mock_db_with_user["user_blocks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_messages"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_MSG_ID))
        )

        # Case 1: Recipient IS in chat -> Notification should be SUPPRESSED
        with patch.object(ws_manager, "is_user_in_chat", return_value=True), \
             patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif:
            resp = await client.post(
                "/api/v1/messages",
                data={"recipient_id": FAKE_RECIPIENT_ID, "content": "Live inside chat!"},
                headers=user_auth_header,
            )
            assert resp.status_code == 201
            mock_notif.assert_not_called()

        # Case 2: Recipient is NOT in chat -> Notification should be SENT
        with patch.object(ws_manager, "is_user_in_chat", return_value=False), \
             patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif:
            resp = await client.post(
                "/api/v1/messages",
                data={"recipient_id": FAKE_RECIPIENT_ID, "content": "You are offline!"},
                headers=user_auth_header,
            )
            assert resp.status_code == 201
            mock_notif.assert_called_once()

    def test_connection_manager_active_chat_logic(self):
        from app.core.websocket import ws_manager

        user_a = "user_aaa_111"
        user_b = "user_bbb_222"
        mock_ws = MagicMock()

        # When not connected
        assert ws_manager.is_user_in_chat(user_a, user_b) is False

        # Connect user_a
        ws_manager.user_connections[user_a] = [mock_ws]
        assert ws_manager.is_user_in_chat(user_a, user_b) is False

        # Set active chat with user_b
        ws_manager.set_socket_active_chat(mock_ws, user_b)
        assert ws_manager.is_user_in_chat(user_a, user_b) is True
        assert ws_manager.is_user_in_chat(user_a, "user_ccc_333") is False

        # Clear active chat
        ws_manager.set_socket_active_chat(mock_ws, None)
        assert ws_manager.is_user_in_chat(user_a, user_b) is False

        # Clean up
        ws_manager.disconnect(mock_ws, user_a)
        assert ws_manager.is_user_in_chat(user_a, user_b) is False
