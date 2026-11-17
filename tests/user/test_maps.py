"""Tests for Maps & Saved Locations endpoints (User API)."""
from datetime import timedelta
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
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


class TestMapsRoute:
    async def test_get_route_boat_mode_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        mock_route_result = {
            "origin_latitude": 26.252633,
            "origin_longitude": -80.07066,
            "dest_latitude": 26.2601,
            "dest_longitude": -80.0822,
            "travel_mode": "boat",
            "distance_miles": 3.6,
            "distance_km": 5.79,
            "estimated_duration_seconds": 540,
            "formatted_eta": "9 min",
            "is_fallback": False,
            "route_status": "ok",
            "geometry_source": "marine_router",
            "min_depth_feet": 10.0,
            "depth_warnings": [],
            "restricted_area_warnings": [],
            "hazards_near_route": [],
            "waypoints": [
                [26.252633, -80.07066],
                [26.2539, -80.0718],
                [26.2564, -80.0752],
                [26.2601, -80.0822],
            ],
            "distance_nautical_miles": 3.128,
            "distance_meters": 5790.0,
            "direct_distance_nautical_miles": 0.88,
            "detour_nautical_miles": 2.248,
            "bearing_degrees": 51.7,
            "bearing_cardinal": "NE",
            "bearing_formatted": "052 deg NE",
            "cruise_speed_knots": 22.0,
            "cruise_speed_mph": 25.32,
            "eta_utc": NOW,
            "land_avoidance": {
                "status": "rerouted",
                "status_message": "Navigable waterway channel route calculated successfully.",
                "verified": True,
                "warnings": [],
            },
            "legs": [],
            "polyline": [[26.252633, -80.07066], [26.2601, -80.0822]],
            "hazards_along_route": [],
            "hazards_detected_along_route": 0,
        }

        with patch("app.services.map_service.map_service.calculate_navigation_route", new_callable=AsyncMock, return_value=mock_route_result):
            resp = await client.get(
                "/api/v1/maps/route?origin_lat=26.252633&origin_lng=-80.07066&dest_lat=26.2601&dest_lng=-80.0822&travel_mode=boat",
                headers=user_auth_header,
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["is_fallback"] is False
            assert data["route_status"] == "ok"
            assert data["geometry_source"] == "marine_router"
            assert data["formatted_eta"] == "9 min"
            assert data["distance_miles"] == 3.6
            assert data["distance_km"] == 5.79
            assert data["min_depth_feet"] == 10.0
            # Waypoints must be in object format {latitude, longitude}
            assert len(data["waypoints"]) == 4
            assert data["waypoints"][0] == {"latitude": 26.252633, "longitude": -80.07066}
            assert data["waypoints"][-1] == {"latitude": 26.2601, "longitude": -80.0822}

    async def test_get_route_fallback(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        mock_fallback_result = {
            "origin_latitude": 25.0,
            "origin_longitude": -80.0,
            "dest_latitude": 25.1,
            "dest_longitude": -80.1,
            "travel_mode": "boat",
            "distance_miles": 10.0,
            "distance_km": 16.09,
            "estimated_duration_seconds": 1200,
            "formatted_eta": "20 min",
            "is_fallback": True,
            "route_status": "fallback",
            "geometry_source": "fallback",
            "waypoints": [
                {"latitude": 25.0, "longitude": -80.0},
                {"latitude": 25.1, "longitude": -80.1},
            ],
            "distance_nautical_miles": 8.68,
            "distance_meters": 16090.0,
            "direct_distance_nautical_miles": 8.68,
            "detour_nautical_miles": 0.0,
            "bearing_degrees": 45.0,
            "bearing_cardinal": "NE",
            "bearing_formatted": "045 deg NE",
            "cruise_speed_knots": 15.0,
            "cruise_speed_mph": 17.26,
            "eta_utc": NOW,
            "land_avoidance": {
                "status": "blocked",
                "status_message": "Land blocks the direct track.",
                "verified": False,
                "warnings": [],
            },
            "legs": [],
            "polyline": [],
            "hazards_along_route": [],
            "hazards_detected_along_route": 0,
        }

        with patch("app.services.map_service.map_service.calculate_navigation_route", new_callable=AsyncMock, return_value=mock_fallback_result):
            resp = await client.get(
                "/api/v1/maps/route?origin_lat=25.0&origin_lng=-80.0&dest_lat=25.1&dest_lng=-80.1&travel_mode=boat",
                headers=user_auth_header,
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["is_fallback"] is True
            assert data["route_status"] == "fallback"
            assert len(data["waypoints"]) == 2

    async def test_get_route_strict_marine_422_on_fallback(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        mock_fallback_result = {
            "origin_latitude": 25.0,
            "origin_longitude": -80.0,
            "dest_latitude": 25.1,
            "dest_longitude": -80.1,
            "travel_mode": "boat",
            "distance_miles": 10.0,
            "distance_km": 16.09,
            "estimated_duration_seconds": 1200,
            "formatted_eta": "20 min",
            "is_fallback": True,
            "route_status": "fallback",
            "geometry_source": "fallback",
            "waypoints": [
                {"latitude": 25.0, "longitude": -80.0},
                {"latitude": 25.1, "longitude": -80.1},
            ],
            "distance_nautical_miles": 8.68,
            "distance_meters": 16090.0,
            "direct_distance_nautical_miles": 8.68,
            "detour_nautical_miles": 0.0,
            "bearing_degrees": 45.0,
            "bearing_cardinal": "NE",
            "bearing_formatted": "045 deg NE",
            "cruise_speed_knots": 15.0,
            "cruise_speed_mph": 17.26,
            "eta_utc": NOW,
            "land_avoidance": {
                "status": "blocked",
                "status_message": "Land blocks the direct track.",
                "verified": False,
                "warnings": [],
            },
            "legs": [],
            "polyline": [],
            "hazards_along_route": [],
            "hazards_detected_along_route": 0,
        }

        with patch("app.services.map_service.map_service.calculate_navigation_route", new_callable=AsyncMock, return_value=mock_fallback_result):
            resp = await client.get(
                "/api/v1/maps/route?origin_lat=25.0&origin_lng=-80.0&dest_lat=25.1&dest_lng=-80.1&travel_mode=boat&strict_marine=true",
                headers=user_auth_header,
            )
            assert resp.status_code == 422
            assert "Marine route unavailable." in resp.json()["detail"]
