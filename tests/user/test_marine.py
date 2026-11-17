"""Tests for Marine endpoints (vessels, route planning)."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_VESSEL_ID = str(ObjectId())


def make_vessel_doc(vessel_id: str = FAKE_VESSEL_ID, user_id: str = FAKE_USER_ID, is_default: bool = True) -> dict:
    return {
        "_id": ObjectId(vessel_id),
        "user_id": user_id,
        "name": "Reel Deal",
        "vessel_type": "center_console",
        "cruise_speed_knots": 22.0,
        "max_speed_knots": 30.0,
        "draft_feet": 2.5,
        "beam_feet": 8.5,
        "length_feet": 24.0,
        "fuel_capacity_gallons": 100.0,
        "fuel_burn_gph": 10.0,
        "is_default": is_default,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestGetVessels:
    async def test_get_vessels_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["vessel_profiles"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/marine/vessels", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 0

    async def test_get_vessels_with_items(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc()
        mock_db_with_user["vessel_profiles"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["vessel_profiles"].find = MagicMock(return_value=make_mock_cursor([vdoc]))
        resp = await client.get("/api/v1/marine/vessels", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1

    async def test_get_vessels_unauthenticated(self, client):
        resp = await client.get("/api/v1/marine/vessels")
        assert resp.status_code in (401, 403)


class TestCreateVessel:
    async def test_create_vessel(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["vessel_profiles"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_VESSEL_ID))
        )
        resp = await client.post(
            "/api/v1/marine/vessels",
            json={
                "name": "Reel Deal",
                "vessel_type": "center_console",
                "cruise_speed_knots": 22.0,
                "max_speed_knots": 30.0,
            },
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Reel Deal"
        assert data["cruise_speed_knots"] == 22.0


class TestGetVesselById:
    async def test_get_vessel(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc()
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=vdoc)
        resp = await client.get(f"/api/v1/marine/vessels/{FAKE_VESSEL_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_VESSEL_ID

    async def test_get_vessel_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/marine/vessels/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404


class TestUpdateVessel:
    async def test_update_vessel(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc()
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=vdoc)
        mock_db_with_user["vessel_profiles"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.put(
            f"/api/v1/marine/vessels/{FAKE_VESSEL_ID}",
            json={"name": "Updated Boat Name"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Boat Name"


class TestDeleteVessel:
    async def test_delete_vessel(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc(is_default=False)
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=vdoc)
        mock_db_with_user["vessel_profiles"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/marine/vessels/{FAKE_VESSEL_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestSetDefaultVessel:
    async def test_set_default(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc(is_default=False)
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=vdoc)
        mock_db_with_user["vessel_profiles"].update_many = AsyncMock()
        mock_db_with_user["vessel_profiles"].update_one = AsyncMock()
        resp = await client.post(f"/api/v1/marine/vessels/{FAKE_VESSEL_ID}/set-default", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_default"] is True


class TestGetDefaultVessel:
    async def test_get_default(self, client, mock_db_with_user, user_auth_header):
        vdoc = make_vessel_doc(is_default=True)
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=vdoc)
        resp = await client.get("/api/v1/marine/vessels/default", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_default"] is True

    async def test_get_default_none_set(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/marine/vessels/default", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json() is None


class TestPlanMarineRoute:
    async def test_plan_route(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["vessel_profiles"].find_one = AsyncMock(return_value=None)
        mock_result = {
            "origin_latitude": 25.7617,
            "origin_longitude": -80.1918,
            "origin_label": "Home Marina",
            "dest_latitude": 25.7950,
            "dest_longitude": -80.1450,
            "dest_label": "Sandbar Reef",
            "travel_mode": "boat",
            "routing_strategy": "rhumb_line",
            "distance_meters": 5972.4,
            "distance_nautical_miles": 3.225,
            "distance_miles": 3.71,
            "distance_km": 5.97,
            "direct_distance_nautical_miles": 3.225,
            "detour_nautical_miles": 0.0,
            "bearing_degrees": 51.7,
            "bearing_cardinal": "NE",
            "bearing_formatted": "052 deg NE",
            "cruise_speed_knots": 22.0,
            "cruise_speed_mph": 25.32,
            "estimated_duration_seconds": 528,
            "formatted_eta": "8 Min Away",
            "eta_utc": NOW,
            "land_avoidance": {
                "status": "clear",
                "status_message": "Coastline checked - the direct track is clear of land.",
                "verified": True,
                "warnings": [],
            },
            "waypoints": [[25.7617, -80.1918], [25.795, -80.145]],
            "waypoint_details": [],
            "legs": [],
            "polyline": [[25.7617, -80.1918], [25.795, -80.145]],
            "hazards_along_route": [],
            "hazards_detected_along_route": 0,
            "calculated_at": NOW,
        }
        with patch("app.services.marine_route_service.marine_route_service.calculate_route", new_callable=AsyncMock, return_value=mock_result):
            payload = {
                "origin_latitude": 25.7617,
                "origin_longitude": -80.1918,
                "dest_latitude": 25.7950,
                "dest_longitude": -80.1450,
            }
            resp = await client.post("/api/v1/marine/route/plan", json=payload, headers=user_auth_header)
            assert resp.status_code == 200
            data = resp.json()
            assert data["distance_nautical_miles"] == 3.225
