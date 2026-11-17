"""Tests for Buddies endpoints (User API)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_user_doc


class TestGetMyBuddies:
    async def test_get_buddies_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "buddies": []})
        resp = await client.get("/api/v1/buddies/me", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["items"] == []

    async def test_get_buddies_unauthenticated(self, client):
        resp = await client.get("/api/v1/buddies/me")
        assert resp.status_code in (401, 403)

    async def test_get_buddies_with_items(self, client, mock_db_with_user, user_auth_header):
        target_id = str(ObjectId())
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value={
            "user_id": FAKE_USER_ID,
            "buddies": [{"buddy_user_id": target_id, "created_at": NOW}],
        })
        buddy_user_doc = {
            "_id": ObjectId(target_id),
            "email": "buddy@example.com",
            "is_identity_verified": True,
        }
        user_doc = make_user_doc(user_id=FAKE_USER_ID)
        async def mock_user_find(q, *a, **kw):
            if isinstance(q, dict):
                qid = q.get("_id")
                if qid == ObjectId(FAKE_USER_ID):
                    return user_doc
                if qid == ObjectId(target_id):
                    return buddy_user_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=mock_user_find)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": target_id, "full_name": "Buddy Guy"})

        resp = await client.get("/api/v1/buddies/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1
        assert data["items"][0]["user_id"] == target_id


class TestRemoveBuddy:
    async def test_remove_buddy_success(self, client, mock_db_with_user, user_auth_header):
        target_id = str(ObjectId())
        mock_db_with_user["user_buddies"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_follows"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        resp = await client.delete(f"/api/v1/buddies/{target_id}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "removed" in resp.json()["message"].lower()


class TestCheckIsBuddy:
    async def test_check_is_buddy_true(self, client, mock_db_with_user, user_auth_header):
        target_id = str(ObjectId())
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value={
            "user_id": FAKE_USER_ID,
            "buddies": [{"buddy_user_id": target_id}],
        })
        resp = await client.get(f"/api/v1/buddies/check/{target_id}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_buddy"] is True

    async def test_check_is_buddy_false(self, client, mock_db_with_user, user_auth_header):
        target_id = str(ObjectId())
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/buddies/check/{target_id}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_buddy"] is False
