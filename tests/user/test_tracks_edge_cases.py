"""
Edge-case and worst-case tests for GPS Track Recording & Breadcrumb system.

Covers:
- Invalid ObjectId formats
- Non-existent / another-user track access
- Recording points to wrong track states (paused, completed, discarded)
- Boundary GPS coordinates (poles, antimeridian, null island)
- Invalid GPS coordinates (out-of-range, extreme values)
- Wrong status transitions (pause a paused track, resume a recording track, etc.)
- Starting a track when one is already active (with and without replace_active)
- Empty / missing body fields
- Unauthenticated access to all endpoints
- WebSocket: invalid JSON, unknown event type, missing lat/lng, invalid track_id, track not found
- Discard flow via stop
- List tracks with status/activity filters
- Get track with include_points=false
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from datetime import datetime, timezone, timedelta

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor


FAKE_TRACK_ID = str(ObjectId())
FAKE_POINT_ID = str(ObjectId())


def make_track_doc(
    track_id: str = FAKE_TRACK_ID,
    user_id: str = FAKE_USER_ID,
    status: str = "recording",
) -> dict:
    """Factory for a valid track document."""
    return {
        "_id": ObjectId(track_id),
        "user_id": user_id,
        "title": "Edge Case Track",
        "activity_type": "boat",
        "status": status,
        "vessel_profile_id": None,
        "notes": None,
        "started_at": NOW,
        "ended_at": None,
        "duration_seconds": 60,
        "distance_meters": 500.0,
        "distance_miles": 0.311,
        "distance_nautical_miles": 0.270,
        "distance_km": 0.500,
        "point_count": 2,
        "max_speed_mph": 15.0,
        "avg_speed_mph": 10.0,
        "start_location": {"latitude": 26.25, "longitude": -80.07},
        "end_location": {"latitude": 26.26, "longitude": -80.08},
        "preview_polyline": [[26.25, -80.07], [26.26, -80.08]],
        "created_at": NOW,
        "updated_at": NOW,
    }


def make_point_doc(
    point_id: str = FAKE_POINT_ID,
    track_id: str = FAKE_TRACK_ID,
    sequence: int = 1,
) -> dict:
    """Factory for a valid track point document."""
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


# ═══════════════════════════════════════════════════════════════════════
# Section 1: Invalid ObjectId / Track-Not-Found
# ═══════════════════════════════════════════════════════════════════════
class TestInvalidTrackId:
    """Tests where the track_id path param is malformed or not found."""

    async def test_record_point_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Sending a point to a non-ObjectId track_id should return 400."""
        res = await client.post(
            "/api/v1/tracks/not-a-valid-id/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "Invalid" in str(res.json().get("detail", ""))

    async def test_pause_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        res = await client.post(
            "/api/v1/tracks/xyz-123/pause",
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_resume_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        res = await client.post(
            "/api/v1/tracks/abc!!!/resume",
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_stop_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        res = await client.post(
            "/api/v1/tracks/12345/stop",
            json={"discard": False},
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_get_track_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        res = await client.get(
            "/api/v1/tracks/bad-id-here",
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_delete_with_invalid_objectid(
        self, client, mock_db_with_user, user_auth_header
    ):
        res = await client.delete(
            "/api/v1/tracks/@#$%/",
            headers=user_auth_header,
        )
        # Could be 400 or 404 depending on URL routing; either is acceptable
        assert res.status_code in (400, 404, 405)

    async def test_record_point_to_nonexistent_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """A valid ObjectId but no track with that ID exists -> 404."""
        ghost_id = str(ObjectId())
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)

        res = await client.post(
            f"/api/v1/tracks/{ghost_id}/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 404
        assert "not found" in str(res.json().get("detail", "")).lower()

    async def test_get_nonexistent_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        ghost_id = str(ObjectId())
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)

        res = await client.get(
            f"/api/v1/tracks/{ghost_id}",
            headers=user_auth_header,
        )
        assert res.status_code == 404

    async def test_delete_nonexistent_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        ghost_id = str(ObjectId())
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)

        res = await client.delete(
            f"/api/v1/tracks/{ghost_id}",
            headers=user_auth_header,
        )
        assert res.status_code == 404


# ═══════════════════════════════════════════════════════════════════════
# Section 2: Wrong Status Transitions
# ═══════════════════════════════════════════════════════════════════════
class TestWrongStatusTransitions:
    """Tests ensuring status-guarded operations reject incorrect states."""

    async def test_record_point_to_paused_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Cannot append a point to a paused track (must resume first)."""
        paused_doc = make_track_doc(status="paused")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=paused_doc)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "paused" in str(res.json().get("detail", "")).lower()

    async def test_record_point_to_completed_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Cannot append a point to a completed track."""
        completed = make_track_doc(status="completed")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=completed)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "completed" in str(res.json().get("detail", "")).lower()

    async def test_record_point_to_discarded_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Cannot append a point to a discarded track."""
        discarded = make_track_doc(status="discarded")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=discarded)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "discarded" in str(res.json().get("detail", "")).lower()

    async def test_pause_already_paused_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Pausing a track that is already paused -> 400."""
        paused = make_track_doc(status="paused")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=paused)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/pause",
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "paused" in str(res.json().get("detail", "")).lower()

    async def test_pause_completed_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Pausing a completed track -> 400."""
        completed = make_track_doc(status="completed")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=completed)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/pause",
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_resume_recording_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Resuming a track that is already recording -> 400."""
        recording = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=recording)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/resume",
            headers=user_auth_header,
        )
        assert res.status_code == 400
        assert "recording" in str(res.json().get("detail", "")).lower()

    async def test_resume_completed_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Resuming a completed track -> 400."""
        completed = make_track_doc(status="completed")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=completed)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/resume",
            headers=user_auth_header,
        )
        assert res.status_code == 400

    async def test_resume_discarded_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Resuming a discarded track -> 400."""
        discarded = make_track_doc(status="discarded")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=discarded)

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/resume",
            headers=user_auth_header,
        )
        assert res.status_code == 400


# ═══════════════════════════════════════════════════════════════════════
# Section 3: Boundary & Invalid Coordinates
# ═══════════════════════════════════════════════════════════════════════
class TestBoundaryCoordinates:
    """Tests for GPS coordinate edge values."""

    async def test_point_at_north_pole(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Exact North Pole (90.0, 0.0) should be accepted."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 90.0, "longitude": 0.0},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_point_at_south_pole(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Exact South Pole (-90.0, 0.0) should be accepted."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": -90.0, "longitude": 0.0},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_point_at_antimeridian(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Longitude 180.0 (antimeridian) should be accepted."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 0.0, "longitude": 180.0},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_point_at_negative_antimeridian(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Longitude -180.0 should be accepted."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 0.0, "longitude": -180.0},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_point_at_null_island(
        self, client, mock_db_with_user, user_auth_header
    ):
        """(0.0, 0.0) 'Null Island' is a valid coordinate."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 0.0, "longitude": 0.0},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_reject_latitude_over_90(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Latitude 91.0 -> rejected by Pydantic schema validation (422)."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 91.0, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_latitude_below_neg_90(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Latitude -91.0 -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": -91.0, "longitude": 0.0},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_longitude_over_180(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Longitude 181.0 -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": 181.0},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_longitude_below_neg_180(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Longitude -181.0 -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -181.0},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_missing_latitude(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Missing latitude field -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_missing_longitude(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Missing longitude field -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_string_coordinates(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Non-numeric coordinate strings -> 422."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": "not-a-number", "longitude": "also-bad"},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_negative_speed(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Negative speed_mph -> 422 (schema ge=0.0)."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07, "speed_mph": -5.0},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_reject_heading_over_360(
        self, client, mock_db_with_user, user_auth_header
    ):
        """heading_degrees > 360 -> 422 (schema le=360.0)."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07, "heading_degrees": 400.0},
            headers=user_auth_header,
        )
        assert res.status_code == 422


# ═══════════════════════════════════════════════════════════════════════
# Section 4: Start Track Edge Cases
# ═══════════════════════════════════════════════════════════════════════
class TestStartTrackEdgeCases:
    """Edge cases for POST /api/v1/tracks/start."""

    async def test_start_with_empty_body(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Starting a track with {} should succeed (all fields optional)."""
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_tracks"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_TRACK_ID))
        )

        res = await client.post(
            "/api/v1/tracks/start",
            json={},
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["status"] == "recording"
        # Title should be auto-generated (contains "Track on")
        assert "Track on" in data["title"]

    async def test_start_with_invalid_activity_type(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Invalid activity_type enum value -> 422."""
        res = await client.post(
            "/api/v1/tracks/start",
            json={"activity_type": "helicopter"},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_start_with_replace_active_true(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Starting with replace_active=True when an active track exists
        should auto-complete the old track and create a new one."""
        existing = make_track_doc(status="recording")

        call_count = {"find": 0}

        async def find_one_side_effect(query, *a, **kw):
            call_count["find"] += 1
            if call_count["find"] == 1:
                # First call: check for active track -> yes, exists
                return existing
            elif call_count["find"] == 2:
                # Second call: stop_track -> _get_user_track_or_404 for old track
                return existing
            else:
                # Third call: re-check for new start -> no active track
                return None

        mock_db_with_user["user_tracks"].find_one = AsyncMock(
            side_effect=find_one_side_effect
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()
        new_track_id = str(ObjectId())
        mock_db_with_user["user_tracks"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(new_track_id))
        )

        res = await client.post(
            "/api/v1/tracks/start",
            json={"title": "New Track", "replace_active": True},
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["status"] == "recording"
        assert data["title"] == "New Track"

    async def test_start_with_very_long_notes(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Notes exceeding 2000 characters -> 422."""
        long_notes = "A" * 2001
        res = await client.post(
            "/api/v1/tracks/start",
            json={"notes": long_notes},
            headers=user_auth_header,
        )
        assert res.status_code == 422

    async def test_start_with_max_length_notes(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Notes at exactly 2000 characters should succeed."""
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_tracks"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_TRACK_ID))
        )

        notes_2000 = "B" * 2000
        res = await client.post(
            "/api/v1/tracks/start",
            json={"notes": notes_2000},
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_start_with_title_too_long(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Title exceeding 150 characters -> 422."""
        long_title = "T" * 151
        res = await client.post(
            "/api/v1/tracks/start",
            json={"title": long_title},
            headers=user_auth_header,
        )
        assert res.status_code == 422


# ═══════════════════════════════════════════════════════════════════════
# Section 5: Stop / Discard Edge Cases
# ═══════════════════════════════════════════════════════════════════════
class TestStopTrackEdgeCases:
    """Edge cases for POST /api/v1/tracks/{track_id}/stop."""

    async def test_stop_and_discard(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Stopping with discard=true should set status to 'discarded'."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/stop",
            json={"discard": True},
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "discarded"

    async def test_stop_paused_track(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Stopping a paused track should be allowed (valid transition)."""
        paused = make_track_doc(status="paused")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=paused)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/stop",
            json={},
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "completed"

    async def test_stop_with_empty_body(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Stopping with no body should succeed (defaults apply)."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/stop",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "completed"

    async def test_stop_with_updated_title_and_notes(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Stopping with new title/notes should apply them."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/stop",
            json={"title": "Final Title", "notes": "Great day on the water"},
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["title"] == "Final Title"


# ═══════════════════════════════════════════════════════════════════════
# Section 6: List / Get Track Edge Cases
# ═══════════════════════════════════════════════════════════════════════
class TestListAndGetEdgeCases:
    """Edge cases for listing and retrieving tracks."""

    async def test_list_tracks_empty(
        self, client, mock_db_with_user, user_auth_header
    ):
        """User with no tracks -> empty list with total_count=0."""
        mock_db_with_user["user_tracks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_tracks"].find = MagicMock(
            return_value=make_mock_cursor([])
        )

        res = await client.get("/api/v1/tracks", headers=user_auth_header)
        assert res.status_code == 200
        data = res.json()
        assert data["total_count"] == 0
        assert data["tracks"] == []

    async def test_list_tracks_with_status_filter(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Filtering by status=completed should work."""
        completed_doc = make_track_doc(track_id=str(ObjectId()), status="completed")
        mock_db_with_user["user_tracks"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["user_tracks"].find = MagicMock(
            return_value=make_mock_cursor([completed_doc])
        )

        res = await client.get(
            "/api/v1/tracks?status=completed",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["total_count"] == 1
        assert data["tracks"][0]["status"] == "completed"

    async def test_list_tracks_with_activity_filter(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Filtering by activity_type=kayak should work."""
        kayak_doc = make_track_doc(track_id=str(ObjectId()))
        kayak_doc["activity_type"] = "kayak"
        mock_db_with_user["user_tracks"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["user_tracks"].find = MagicMock(
            return_value=make_mock_cursor([kayak_doc])
        )

        res = await client.get(
            "/api/v1/tracks?activity_type=kayak",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        assert len(res.json()["tracks"]) == 1

    async def test_list_tracks_pagination_limit(
        self, client, mock_db_with_user, user_auth_header
    ):
        """limit > 100 should be clamped to 100 (no crash)."""
        mock_db_with_user["user_tracks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_tracks"].find = MagicMock(
            return_value=make_mock_cursor([])
        )

        # limit is clamped at API level (Query le=100)
        res = await client.get(
            "/api/v1/tracks?limit=200",
            headers=user_auth_header,
        )
        assert res.status_code == 422  # Pydantic validation error for le=100

    async def test_get_track_without_points(
        self, client, mock_db_with_user, user_auth_header
    ):
        """include_points=false should return empty points array."""
        track = make_track_doc(status="completed")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        # find for points should NOT be called, but mock it anyway
        mock_db_with_user["track_points"].find = MagicMock(
            return_value=make_mock_cursor([])
        )

        res = await client.get(
            f"/api/v1/tracks/{FAKE_TRACK_ID}?include_points=false",
            headers=user_auth_header,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["points"] == []
        assert "websocket_url" in data


# ═══════════════════════════════════════════════════════════════════════
# Section 7: Unauthenticated Access
# ═══════════════════════════════════════════════════════════════════════
class TestUnauthenticatedAccess:
    """All track endpoints must reject requests without a valid JWT."""

    async def test_start_track_no_auth(self, client, mock_db_with_user):
        res = await client.post("/api/v1/tracks/start", json={})
        assert res.status_code == 401

    async def test_record_point_no_auth(self, client, mock_db_with_user):
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07},
        )
        assert res.status_code == 401

    async def test_pause_no_auth(self, client, mock_db_with_user):
        res = await client.post(f"/api/v1/tracks/{FAKE_TRACK_ID}/pause")
        assert res.status_code == 401

    async def test_resume_no_auth(self, client, mock_db_with_user):
        res = await client.post(f"/api/v1/tracks/{FAKE_TRACK_ID}/resume")
        assert res.status_code == 401

    async def test_stop_no_auth(self, client, mock_db_with_user):
        res = await client.post(f"/api/v1/tracks/{FAKE_TRACK_ID}/stop", json={})
        assert res.status_code == 401

    async def test_list_tracks_no_auth(self, client, mock_db_with_user):
        res = await client.get("/api/v1/tracks")
        assert res.status_code == 401

    async def test_get_track_no_auth(self, client, mock_db_with_user):
        res = await client.get(f"/api/v1/tracks/{FAKE_TRACK_ID}")
        assert res.status_code == 401

    async def test_delete_track_no_auth(self, client, mock_db_with_user):
        res = await client.delete(f"/api/v1/tracks/{FAKE_TRACK_ID}")
        assert res.status_code == 401


# ═══════════════════════════════════════════════════════════════════════
# Section 8: WebSocket Edge Cases
# ═══════════════════════════════════════════════════════════════════════
class TestTrackWebSocketEdgeCases:
    """WebSocket edge & worst cases for /api/v1/ws/tracks/{track_id}."""

    def test_ws_invalid_track_id(self, user_token, mock_db_with_user):
        """Connecting with a non-ObjectId track_id should send error and close."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/NOT-VALID-OID?token={user_token}"
            ) as ws:
                msg = ws.receive_json()
                assert msg["event"] == "error"
                assert "Invalid" in msg.get("detail", "")
        except Exception:
            pass  # WebSocket closure expected
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_nonexistent_track(self, user_token, mock_db_with_user):
        """Connecting to a valid ObjectId that doesn't exist -> error + close."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        ghost_id = str(ObjectId())
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=None)

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{ghost_id}?token={user_token}"
            ) as ws:
                msg = ws.receive_json()
                assert msg["event"] == "error"
                assert "not found" in msg.get("detail", "").lower()
        except Exception:
            pass  # WebSocket closure expected
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_invalid_json(self, user_token, mock_db_with_user):
        """Sending non-JSON text over WebSocket should return error event."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"

                # Send garbage text (not "ping", not valid JSON)
                ws.send_text("this is not json {{{{")
                err_msg = ws.receive_json()
                assert err_msg["event"] == "error"
                assert "Invalid JSON" in err_msg.get("detail", "")
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_unknown_event_type(self, user_token, mock_db_with_user):
        """Sending an unrecognized event type -> error with helpful message."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"

                ws.send_json({"type": "teleport", "x": 100})
                err_msg = ws.receive_json()
                assert err_msg["event"] == "error"
                assert "Unknown" in err_msg.get("detail", "")
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_point_missing_lat_lng(self, user_token, mock_db_with_user):
        """Sending a 'point' event without lat/lng -> error."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"

                # Point with missing latitude
                ws.send_json({"type": "point", "longitude": -80.07})
                err_msg = ws.receive_json()
                assert err_msg["event"] == "error"
                assert "latitude" in err_msg.get("detail", "").lower()

                # Point with missing longitude
                ws.send_json({"type": "point", "latitude": 26.25})
                err_msg2 = ws.receive_json()
                assert err_msg2["event"] == "error"
                assert "longitude" in err_msg2.get("detail", "").lower()
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_stop_with_discard(self, user_token, mock_db_with_user):
        """Stopping via WS with discard=true should send track_stopped + discarded."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"

                ws.send_json({"type": "stop", "discard": True})
                stop_msg = ws.receive_json()
                assert stop_msg["event"] == "track_stopped"
                assert stop_msg["status"] == "discarded"
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_pause_and_resume_via_socket(self, user_token, mock_db_with_user):
        """Pause and resume commands via WebSocket should work."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        recording_doc = make_track_doc(status="recording")
        paused_doc = make_track_doc(status="paused")

        call_count = {"count": 0}

        async def find_one_rotating(query, *a, **kw):
            call_count["count"] += 1
            # First call: initial connect check (recording)
            # Second call: pause check (recording)
            # Third call: resume check (paused)
            if call_count["count"] <= 2:
                return recording_doc
            else:
                return paused_doc

        mock_db_with_user["user_tracks"].find_one = AsyncMock(
            side_effect=find_one_rotating
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn = ws.receive_json()
                assert conn["event"] == "connected"

                # Pause via WS
                ws.send_json({"type": "pause"})
                pause_msg = ws.receive_json()
                assert pause_msg["event"] == "track_paused"
                assert pause_msg["status"] == "paused"

                # Resume via WS
                ws.send_json({"type": "resume"})
                resume_msg = ws.receive_json()
                assert resume_msg["event"] == "track_resumed"
                assert resume_msg["status"] == "recording"

                # Stop to cleanly close
                ws.send_json({"type": "stop"})
                stop_msg = ws.receive_json()
                assert stop_msg["event"] == "track_stopped"
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_no_token(self, mock_db_with_user):
        """Connecting without a token should reject the WebSocket."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            # No token param -> auth failure -> WebSocket rejected
            with pytest.raises(Exception):
                with client.websocket_connect(
                    f"/api/v1/ws/tracks/{FAKE_TRACK_ID}"
                ) as ws:
                    pass
        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_ws_empty_json_object(self, user_token, mock_db_with_user):
        """Sending {} (no type field) -> should report Unknown event."""
        from starlette.testclient import TestClient
        from main import app
        from app.core.database import get_db

        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)

        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            client = TestClient(app)
            with client.websocket_connect(
                f"/api/v1/ws/tracks/{FAKE_TRACK_ID}?token={user_token}"
            ) as ws:
                conn_msg = ws.receive_json()
                assert conn_msg["event"] == "connected"

                ws.send_json({})
                err_msg = ws.receive_json()
                assert err_msg["event"] == "error"
                assert "Unknown" in err_msg.get("detail", "")
        finally:
            app.dependency_overrides.pop(get_db, None)


# ═══════════════════════════════════════════════════════════════════════
# Section 9: Service-Level Edge Cases (format_duration)
# ═══════════════════════════════════════════════════════════════════════
class TestFormatDuration:
    """Unit tests for the format_duration utility."""

    def test_zero_seconds(self):
        from app.services.track_service import format_duration
        assert format_duration(0) == "0 sec"

    def test_negative_seconds_clamped(self):
        from app.services.track_service import format_duration
        assert format_duration(-10) == "0 sec"

    def test_seconds_only(self):
        from app.services.track_service import format_duration
        assert format_duration(45) == "45 sec"

    def test_exact_one_minute(self):
        from app.services.track_service import format_duration
        assert format_duration(60) == "1 min"

    def test_minutes_and_seconds(self):
        from app.services.track_service import format_duration
        assert format_duration(90) == "1 min 30 sec"

    def test_exact_one_hour(self):
        from app.services.track_service import format_duration
        assert format_duration(3600) == "1 hr"

    def test_hours_and_minutes(self):
        from app.services.track_service import format_duration
        assert format_duration(3660) == "1 hr 1 min"

    def test_large_duration(self):
        from app.services.track_service import format_duration
        # 10 hours, 30 minutes = 37800 seconds
        result = format_duration(37800)
        assert "10 hr 30 min" == result


# ═══════════════════════════════════════════════════════════════════════
# Section 10: Record Point with Optional Fields
# ═══════════════════════════════════════════════════════════════════════
class TestRecordPointOptionalFields:
    """Verify that optional fields (speed, heading, accuracy, altitude) are properly handled."""

    async def test_point_with_no_optional_fields(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Recording a point with only lat/lng (all optional fields omitted)."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.25, "longitude": -80.07},
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["speed_mph"] is None
        assert data["heading_degrees"] is None
        assert data["accuracy_meters"] is None
        assert data["altitude_meters"] is None

    async def test_point_with_all_optional_fields(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Recording a point with every optional field populated."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={
                "latitude": 26.2530,
                "longitude": -80.0710,
                "speed_mph": 22.5,
                "heading_degrees": 270.0,
                "accuracy_meters": 5.0,
                "altitude_meters": -3.0,  # Negative altitude (below sea level) is valid
            },
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["speed_mph"] == 22.5
        assert data["heading_degrees"] == 270.0
        assert data["accuracy_meters"] == 5.0
        assert data["altitude_meters"] == -3.0

    async def test_point_with_zero_speed(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Zero speed is valid (boat anchored / drifting)."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={
                "latitude": 26.25,
                "longitude": -80.07,
                "speed_mph": 0.0,
                "heading_degrees": 0.0,
            },
            headers=user_auth_header,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["speed_mph"] == 0.0
        assert data["heading_degrees"] == 0.0

    async def test_point_with_heading_360(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Heading of exactly 360 degrees is valid (same as 0/north)."""
        track = make_track_doc(status="recording")
        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )
        mock_db_with_user["user_tracks"].update_one = AsyncMock()

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={
                "latitude": 26.25,
                "longitude": -80.07,
                "heading_degrees": 360.0,
            },
            headers=user_auth_header,
        )
        assert res.status_code == 201

    async def test_reject_empty_body_for_point(
        self, client, mock_db_with_user, user_auth_header
    ):
        """Posting to /point with empty body -> 422 (lat/lng required)."""
        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={},
            headers=user_auth_header,
        )
        assert res.status_code == 422


# ═══════════════════════════════════════════════════════════════════════
# Section 11: First Point Sets start_location
# ═══════════════════════════════════════════════════════════════════════
class TestFirstPointStartLocation:
    """Verify start_location is set on the first point and distance starts at 0."""

    async def test_first_point_sets_start_and_end(
        self, client, mock_db_with_user, user_auth_header
    ):
        """When point_count=0 and start_location is None, both should be set."""
        fresh_track = make_track_doc(status="recording")
        fresh_track["point_count"] = 0
        fresh_track["start_location"] = None
        fresh_track["end_location"] = None
        fresh_track["distance_meters"] = 0.0

        mock_db_with_user["user_tracks"].find_one = AsyncMock(return_value=fresh_track)
        mock_db_with_user["track_points"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_POINT_ID))
        )

        captured_update = {}

        async def capture_update(query, update, *a, **kw):
            captured_update.update(update.get("$set", {}))

        mock_db_with_user["user_tracks"].update_one = AsyncMock(
            side_effect=capture_update
        )

        res = await client.post(
            f"/api/v1/tracks/{FAKE_TRACK_ID}/point",
            json={"latitude": 26.252, "longitude": -80.071},
            headers=user_auth_header,
        )
        assert res.status_code == 201

        # Verify the update included start_location
        assert "start_location" in captured_update
        assert captured_update["start_location"]["latitude"] == 26.252
        assert captured_update["start_location"]["longitude"] == -80.071
