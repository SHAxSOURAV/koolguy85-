"""Tests for Navigation endpoints (routes, sessions)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_ROUTE_ID = str(ObjectId())
FAKE_SESSION_ID = str(ObjectId())


def make_saved_route_doc(route_id: str = FAKE_ROUTE_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(route_id),
        "user_id": user_id,
        "name": "Marina to Island",
        "notes": "Good route",
        "origin_latitude": 25.76,
        "origin_longitude": -80.19,
        "origin_label": "Home",
        "dest_latitude": 25.79,
        "dest_longitude": -80.14,
        "dest_label": "Island",
        "waypoints": [
            {"latitude": 25.76, "longitude": -80.19, "is_generated": False},
            {"latitude": 25.79, "longitude": -80.14, "is_generated": False},
        ],
        "vessel_profile_id": None,
        "routing_strategy": "rhumb_line",
        "land_avoidance_status": "clear",
        "land_avoidance_verified": True,
        "distance_nautical_miles": 3.5,
        "distance_miles": 4.0,
        "estimated_duration_seconds": 600,
        "formatted_eta": "10 Min Away",
        "bearing_degrees": 45.0,
        "bearing_cardinal": "NE",
        "cruise_speed_knots": 20.0,
        "created_at": NOW,
        "updated_at": NOW,
        "last_used_at": None,
    }


def make_navigation_session_doc(session_id: str = FAKE_SESSION_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(session_id),
        "user_id": user_id,
        "saved_route_id": None,
        "vessel_profile_id": None,
        "status": "active",
        "waypoints": [
            {"latitude": 25.76, "longitude": -80.19, "is_generated": False},
            {"latitude": 25.79, "longitude": -80.14, "is_generated": False},
        ],
        "cruise_speed_knots": 20.0,
        "arrival_radius_meters": 100.0,
        "off_route_threshold_meters": 250.0,
        "current_leg_index": 0,
        "total_distance_nautical_miles": 3.5,
        "distance_remaining_nautical_miles": 3.5,
        "distance_travelled_nautical_miles": 0.0,
        "max_speed_knots_observed": None,
        "position_count": 0,
        "is_off_route": False,
        "last_position": None,
        "land_avoidance": {
            "status": "clear",
            "verified": True,
            "status_message": "Clear",
        },
        "started_at": NOW,
        "ended_at": None,
        "updated_at": NOW,
    }


class TestGetRoutes:
    async def test_get_routes_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["saved_routes"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["saved_routes"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/navigation/routes", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 0

    async def test_get_routes_with_items(self, client, mock_db_with_user, user_auth_header):
        rdoc = make_saved_route_doc()
        mock_db_with_user["saved_routes"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["saved_routes"].find = MagicMock(return_value=make_mock_cursor([rdoc]))
        resp = await client.get("/api/v1/navigation/routes", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1

    async def test_get_routes_unauthenticated(self, client):
        resp = await client.get("/api/v1/navigation/routes")
        assert resp.status_code in (401, 403)


class TestGetRouteById:
    async def test_get_route(self, client, mock_db_with_user, user_auth_header):
        rdoc = make_saved_route_doc()
        mock_db_with_user["saved_routes"].find_one = AsyncMock(return_value=rdoc)
        resp = await client.get(f"/api/v1/navigation/routes/{FAKE_ROUTE_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_ROUTE_ID

    async def test_get_route_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["saved_routes"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/navigation/routes/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404


class TestUpdateRoute:
    async def test_update_route(self, client, mock_db_with_user, user_auth_header):
        rdoc = make_saved_route_doc()
        mock_db_with_user["saved_routes"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["saved_routes"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.put(
            f"/api/v1/navigation/routes/{FAKE_ROUTE_ID}",
            json={"name": "Updated Route Name"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Route Name"


class TestDeleteRoute:
    async def test_delete_route(self, client, mock_db_with_user, user_auth_header):
        rdoc = make_saved_route_doc()
        mock_db_with_user["saved_routes"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["saved_routes"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/navigation/routes/{FAKE_ROUTE_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestNavigationSessions:
    async def test_get_sessions(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_navigation_session_doc()
        mock_db_with_user["navigation_sessions"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["navigation_sessions"].find = MagicMock(return_value=make_mock_cursor([sdoc]))
        resp = await client.get("/api/v1/navigation/sessions", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1

    async def test_get_active_session_none(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["navigation_sessions"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/navigation/sessions/active", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json() is None

    async def test_get_active_session_found(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_navigation_session_doc()
        mock_db_with_user["navigation_sessions"].find_one = AsyncMock(return_value=sdoc)
        resp = await client.get("/api/v1/navigation/sessions/active", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_SESSION_ID

    async def test_get_session_by_id(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_navigation_session_doc()
        mock_db_with_user["navigation_sessions"].find_one = AsyncMock(return_value=sdoc)
        resp = await client.get(f"/api/v1/navigation/sessions/{FAKE_SESSION_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["id"] == FAKE_SESSION_ID

    async def test_post_position(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_navigation_session_doc()
        mock_db_with_user["navigation_sessions"].find_one = AsyncMock(return_value=sdoc)
        mock_db_with_user["navigation_sessions"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        payload = {
            "latitude": 25.76,
            "longitude": -80.19,
            "speed_knots": 15.0,
            "heading_degrees": 45.0,
        }
        resp = await client.post(
            f"/api/v1/navigation/sessions/{FAKE_SESSION_ID}/position",
            json=payload,
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert "distance_remaining_nautical_miles" in data

    async def test_end_session(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_navigation_session_doc()
        mock_db_with_user["navigation_sessions"].find_one = AsyncMock(return_value=sdoc)
        mock_db_with_user["navigation_sessions"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.post(
            f"/api/v1/navigation/sessions/{FAKE_SESSION_ID}/end",
            json={"cancelled": False},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
