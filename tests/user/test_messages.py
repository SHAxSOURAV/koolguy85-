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

    async def test_get_conversations_unauthenticated(self, client):
        resp = await client.get("/api/v1/messages/conversations")
        assert resp.status_code in (401, 403)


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
