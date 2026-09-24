"""Tests for Maps & Saved Locations endpoints (User API)."""
from datetime import timedelta
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_PIN_ID = str(ObjectId())
FAKE_SAVED_ID = str(ObjectId())


def make_pin_doc(pin_id: str = FAKE_PIN_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(pin_id),
        "user_id": user_id,
        "title": "Hazard Ahead",
        "category": "hazard",
        "latitude": 25.76,
        "longitude": -80.19,
        "description": "Rock submerged",
        "address": "Miami Harbor",
        "expires_at": NOW + timedelta(hours=2),
        "created_at": NOW,
        "comments": [],
        "verifications": {},
        "correct_votes_count": 0,
        "incorrect_votes_count": 0,
    }


def make_saved_location_doc(saved_id: str = FAKE_SAVED_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(saved_id),
        "user_id": user_id,
        "location_name": "My Favorite Dock",
        "category": "favorite_spot",
        "latitude": 25.76,
        "longitude": -80.19,
        "address": "123 Ocean Dr",
        "notes": "Good fishing spot",
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestMapCategories:
    async def test_get_categories(self, client):
        resp = await client.get("/api/v1/maps/categories")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert len(data["items"]) > 0


class TestMapPins:
    async def test_create_pin(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_PIN_ID))
        )
        payload = {
            "title": "Hazard Ahead",
            "category": "hazard",
            "latitude": 25.76,
            "longitude": -80.19,
            "description": "Rock submerged",
            "expires_in_hours": 2,
        }
        resp = await client.post("/api/v1/maps/pins", json=payload, headers=user_auth_header)
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Hazard Ahead"

    async def test_get_pins(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["community_map_pins"].find = MagicMock(return_value=make_mock_cursor([pdoc]))
        resp = await client.get("/api/v1/maps/pins", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1

    async def test_get_pin_by_id(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=pdoc)
        resp = await client.get(f"/api/v1/maps/pins/{FAKE_PIN_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_PIN_ID

    async def test_get_pin_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/maps/pins/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404

    async def test_get_pin_expired_returns_404(self, client, mock_db_with_user, user_auth_header):
        from datetime import datetime, timedelta, timezone
        expired_pdoc = make_pin_doc()
        expired_pdoc["expires_at"] = datetime.now(timezone.utc) - timedelta(minutes=5)
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=expired_pdoc)
        mock_db_with_user["community_map_pins"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        resp = await client.get(f"/api/v1/maps/pins/{FAKE_PIN_ID}", headers=user_auth_header)
        assert resp.status_code == 404
        assert "expired" in resp.json()["detail"].lower()
        mock_db_with_user["community_map_pins"].delete_one.assert_called_once()

    async def test_delete_pin(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=pdoc)
        mock_db_with_user["community_map_pins"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/maps/pins/{FAKE_PIN_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_comment_and_verify_pin(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=pdoc)
        mock_db_with_user["community_map_pins"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        payload = {"is_correct": True, "comment": "Confirmed present"}
        resp = await client.post(f"/api/v1/maps/pins/{FAKE_PIN_ID}/comments", json=payload, headers=user_auth_header)
        assert resp.status_code == 201
        data = resp.json()
        assert data["pin_id"] == FAKE_PIN_ID
        assert data["is_correct"] is True

    async def test_get_pin_comments(self, client, mock_db_with_user, user_auth_header):
        pdoc = make_pin_doc()
        mock_db_with_user["community_map_pins"].find_one = AsyncMock(return_value=pdoc)
        resp = await client.get(f"/api/v1/maps/pins/{FAKE_PIN_ID}/comments", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data


class TestSavedLocations:
    async def test_create_saved_location(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["saved_locations"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_SAVED_ID))
        )
        payload = {
            "location_name": "My Favorite Dock",
            "latitude": 25.76,
            "longitude": -80.19,
            "category": "favorite_spot",
            "notes": "Good fishing spot",
        }
        resp = await client.post("/api/v1/maps/saved-locations", json=payload, headers=user_auth_header)
        assert resp.status_code == 201
        data = resp.json()
        assert data["location_name"] == "My Favorite Dock"

    async def test_get_saved_locations(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_saved_location_doc()
        mock_db_with_user["saved_locations"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["saved_locations"].find = MagicMock(return_value=make_mock_cursor([sdoc]))
        resp = await client.get("/api/v1/maps/saved-locations", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1

    async def test_get_saved_location_by_id(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_saved_location_doc()
        mock_db_with_user["saved_locations"].find_one = AsyncMock(return_value=sdoc)
        resp = await client.get(f"/api/v1/maps/saved-locations/{FAKE_SAVED_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_SAVED_ID

    async def test_update_saved_location(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_saved_location_doc()
        mock_db_with_user["saved_locations"].find_one = AsyncMock(return_value=sdoc)
        mock_db_with_user["saved_locations"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        payload = {"location_name": "Updated Dock Name"}
        resp = await client.put(f"/api/v1/maps/saved-locations/{FAKE_SAVED_ID}", json=payload, headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["location_name"] == "Updated Dock Name"

    async def test_delete_saved_location(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_saved_location_doc()
        mock_db_with_user["saved_locations"].find_one = AsyncMock(return_value=sdoc)
        mock_db_with_user["saved_locations"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/maps/saved-locations/{FAKE_SAVED_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestMyLocation:
    async def test_update_my_location(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_locations"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        payload = {"latitude": 25.76, "longitude": -80.19, "speed_mph": 12.5}
        resp = await client.post("/api/v1/maps/locations/me", json=payload, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["latitude"] == 25.76

    async def test_get_my_location(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_locations"].find_one = AsyncMock(return_value={
            "user_id": FAKE_USER_ID,
            "latitude": 25.76,
            "longitude": -80.19,
            "updated_at": NOW,
        })
        resp = await client.get("/api/v1/maps/locations/me", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["latitude"] == 25.76
