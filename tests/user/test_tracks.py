"""Tests for GPS Track Recording and Breadcrumb Path History."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from datetime import datetime, timezone

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_TRACK_ID = str(ObjectId())
FAKE_POINT_ID = str(ObjectId())


def make_track_doc(track_id: str = FAKE_TRACK_ID, user_id: str = FAKE_USER_ID, status: str = "recording") -> dict:
    return {
        "_id": ObjectId(track_id),
        "user_id": user_id,
        "title": "Morning Fishing Track",
        "activity_type": "boat",
        "status": status,
        "vessel_profile_id": None,
        "notes": "Testing breadcrumbs",
        "started_at": NOW,
        "ended_at": None,
        "duration_seconds": 120,
        "distance_meters": 1609.34,
        "distance_miles": 1.0,
        "distance_nautical_miles": 0.869,
        "distance_km": 1.609,
        "point_count": 2,
        "max_speed_mph": 25.0,
        "avg_speed_mph": 20.0,
        "start_location": {"latitude": 26.25, "longitude": -80.07},
        "end_location": {"latitude": 26.26, "longitude": -80.08},
        "preview_polyline": [[26.25, -80.07], [26.26, -80.08]],
        "created_at": NOW,
        "updated_at": NOW,
    }


def make_point_doc(point_id: str = FAKE_POINT_ID, track_id: str = FAKE_TRACK_ID, sequence: int = 1) -> dict:
    return {
        "_id": ObjectId(point_id),
        "track_id": track_id,
        "user_id": FAKE_USER_ID,
        "sequence": sequence,
        "latitude": 26.252633,
        "longitude": -80.070660,
        "speed_mph": 18.5,
        "heading_degrees": 45.0,
        "accuracy_meters": 3.2,
        "altitude_meters": 1.0,
        "recorded_at": NOW,
    }


class TestTrackEndpoints:

    async def test_start_track_success(self, client, mock_db_with_user, user_auth_header):
        # No existing active track
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_tracks"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_TRACK_ID))
        )

        res = await client.post(
            "/api/v1/tracks/start",
            json={"title": "Test Offshore Track", "activity_type": "boat"},
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["id"] == FAKE_TRACK_ID
        assert data["status"] == "recording"
        assert data["title"] == "Test Offshore Track"

    async def test_start_track_conflict_when_active(self, client, mock_db_with_user, user_auth_header):
        # Active track already exists
        existing = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=existing)

        res = await client.post(
            "/api/v1/tracks/start",
            json={"title": "Another Track", "replace_active": False},
            headers=user_auth_header,
        )
        assert res.status_code == 409
        data = res.json()
        assert "detail" in data
        assert "already active" in str(data["detail"])

    async def test_record_point_http(self, client, mock_db_with_user, user_auth_header):
        track_doc = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={
                "latitude": 26.2530,
                "longitude": -80.0710,
                "speed_mph": 22.0,
                "heading_degrees": 50.0,
            },
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["track_id"] == FAKE_TRACK_ID
        assert data["sequence"] == 3
        assert data["latitude"] == 26.2530
        assert data["longitude"] == -80.0710

    async def test_pause_and_resume_track(self, client, mock_db_with_user, user_auth_header):
        recording_doc = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=recording_doc)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        # Pause
        res = await client.post(f"/api/v1/tracks/{FAKE_TRACK_ID}/pause", headers=user_auth_header)
        assert res.status_code == 200
        assert res.json()["status"] == "paused"

        # Resume
        paused_doc = make_track_doc(status="paused")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=paused_doc)
        res = await client.post(f"/api/v1/tracks/{FAKE_TRACK_ID}/resume", headers=user_auth_header)
        assert res.status_code == 200
        assert res.json()["status"] == "recording"

    async def test_stop_track(self, client, mock_db_with_user, user_auth_header):
        track_doc = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/stop",
            json={"title": "Completed Trip", "notes": "Great day on water", "discard": False},
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "completed"
        assert data["title"] == "Completed Trip"

    async def test_get_track_with_points(self, client, mock_db_with_user, user_auth_header):
        track_doc = make_track_doc(status="completed")
        pt1 = make_point_doc(sequence=1)
        pt2 = make_point_doc(point_id=str(ObjectId()), sequence=2)

        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].find = MagicMock(return_value=make_mock_cursor([pt1, pt2]))

        res = await client.get(
            f"/api/v1/tracks/{FAKE_TRACK_ID}?include_points=true",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["id"] == FAKE_TRACK_ID
        assert len(data["points"]) == 2
        assert data["points"][0]["sequence"] == 1
        assert data["points"][1]["sequence"] == 2
        assert f"/api/v1/ws/tracks/{FAKE_TRACK_ID}" in data["websocket_url"]

    async def test_get_track_points_chunked(self, client, mock_db_with_user, user_auth_header):
        track_doc = make_track_doc(status="completed")
        pt1 = make_point_doc(sequence=1)
        pt2 = make_point_doc(point_id=str(ObjectId()), sequence=2)

        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].count_documents = AsyncMock(return_value=5)
        mock_db_with_user["track_points"].find = MagicMock(return_value=make_mock_cursor([pt1, pt2]))

        res = await client.get(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/points?skip=0&limit=2",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["track_id"] == FAKE_TRACK_ID
        assert len(data["points"]) == 2
        assert data["total_points"] == 5
        assert data["skip"] == 0
        assert data["limit"] == 2
        assert data["has_more"] is True

    async def test_record_point_stride_decimation(self, client, mock_db_with_user, user_auth_header):
        # Create a track with already 500 preview points
        initial_preview = [[26.0 + i * 0.001, -80.0 - i * 0.001] for i in range(500)]
        track_doc = make_track_doc(status="recording")
        track_doc["preview_polyline"] = initial_preview
        track_doc["point_count"] = 500

        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={
                "latitude": 27.123456,
                "longitude": -81.654321,
                "speed_mph": 25.0,
            },
            headers=user_auth_header,
        )
        assert res.status_code == 201
        update_call = mock_db_with_user["user_tracks"].update_one.call_args
        updated_preview = update_call[0][1]["$set"]["preview_polyline"]
        # Decimated by stride 2 (250 points) + 1 new point = 251 points (<= 500)
        assert len(updated_preview) == 251
        assert updated_preview[-1] == [27.123456, -81.654321]
        # Preserves initial journey start
        assert updated_preview[0] == initial_preview[0]

    async def test_list_tracks(self, client, mock_db_with_user, user_auth_header):
        t1 = make_track_doc(track_id=str(ObjectId()))
        t2 = make_track_doc(track_id=str(ObjectId()))

        mock_db_with_user["user_tracks"].count_documents = AsyncMock(return_value=2)
        mock_db_with_user["user_tracks"].find = MagicMock(return_value=make_mock_cursor([t1, t2]))

        res = await client.get("/api/v1/tracks?limit=10", headers=user_auth_header)
        assert res.status_code == 200
        data = res.json()
        assert data["total_count"] == 2
        assert len(data["tracks"]) == 2

    async def test_delete_track(self, client, mock_db_with_user, user_auth_header):
        track_doc = make_track_doc()
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].delete_many = AsyncMock()
        mock_db_with_user["user_tracks"].delete_one = AsyncMock()

        res = await client.delete(f"/api/v1/tracks/{FAKE_TRACK_ID}", headers=user_auth_header)
        assert res.status_code == 200
        data = res.json()
        assert "deleted successfully" in data["message"]

    def test_track_websocket_flow(self, user_token, mock_db_with_user):
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track_doc = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track_doc)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}") as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"
                assert conn_msg["track_id"] == FAKE_TRACK_ID

                # Send ping
                ws.send_text("ping")
                pong = ws.receive_text()
                assert pong == "pong"

                # Send point
                ws.send_json({
                    "type": "point",
                    "latitude": 26.254,
                    "longitude": -80.072,
                    "speed_mph": 20.0,
                })
                pt_msg = ws.receive_json()
                assert pt_msg["event"] == "point_recorded"
                assert pt_msg["track_id"] == FAKE_TRACK_ID
                assert pt_msg["sequence"] == 3

                # Stop
                ws.send_json({"type": "stop", "title": "End of Track"})
                stop_msg = ws.receive_json()
                assert stop_msg["event"] == "track_stopped"
        finally:
            app.dependency_overrides.pop(get_db, None)
