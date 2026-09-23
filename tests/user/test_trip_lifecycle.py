"""Tests for Trip Lifecycle Service (1m auto-completion & 1m post-completion review prompts)."""
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from app.services.trip_lifecycle_service import (
    TRIP_AUTO_COMPLETE_MINUTES,
    TRIP_REVIEW_PROMPT_MINUTES,
    trip_lifecycle_service,
)
from tests.conftest import FAKE_USER_ID, make_mock_cursor

FAKE_BUDDY_ID = str(ObjectId())


def make_lifecycle_trip(start_time_offset_mins: float, completed_offset_mins: float = None, has_buddy: bool = True):
    now = datetime.now(timezone.utc)
    start_dt = now + timedelta(minutes=start_time_offset_mins)
    trip_id = ObjectId()
    doc = {
        "_id": trip_id,
        "owner_id": FAKE_USER_ID,
        "trip_name": "Test Lifecycle Trip",
        "date": start_dt.strftime("%Y-%m-%d"),
        "time": start_dt.strftime("%I:%M %p"),
        "timezone": "UTC",
        "start_datetime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "upcoming",
        "is_deleted": False,
        "review_prompt_sent": False,
        "join_requests": [
            {
                "user_id": FAKE_BUDDY_ID,
                "status": "accepted",
            }
        ] if has_buddy else [],
    }
    if completed_offset_mins is not None:
        doc["status"] = "completed"
        doc["completed_at"] = (now + timedelta(minutes=completed_offset_mins)).isoformat()
    return doc


class TestTripLifecycleWorker:
    def test_threshold_constants(self):
        assert TRIP_AUTO_COMPLETE_MINUTES == 3
        assert TRIP_REVIEW_PROMPT_MINUTES == 5

    @pytest.mark.asyncio
    async def test_auto_complete_threshold(self):
        # Trip started 3.5 minutes ago -> should auto-complete (threshold is 3m)
        expired_trip = make_lifecycle_trip(start_time_offset_mins=-3.5)
        # Trip started 2.0 minutes ago -> should NOT auto-complete
        pending_trip = make_lifecycle_trip(start_time_offset_mins=-2.0)

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([expired_trip, pending_trip]))
        db["trips"].update_one = AsyncMock()

        count = await trip_lifecycle_service.auto_complete_expired_trips(db)

        assert count == 1
        db["trips"].update_one.assert_called_once()
        args, kwargs = db["trips"].update_one.call_args
        assert args[0] == {"_id": expired_trip["_id"]}
        assert args[1]["$set"]["status"] == "completed"
        assert args[1]["$set"]["auto_completed"] is True

    @pytest.mark.asyncio
    async def test_review_prompt_post_completion(self):
        # Trip completed 2.5 minutes ago -> should dispatch review prompt (post-completion gap is 5-3=2m)
        ready_trip = make_lifecycle_trip(start_time_offset_mins=-6.0, completed_offset_mins=-2.5)
        # Trip completed 1.0 minute ago -> should NOT dispatch yet
        not_ready_trip = make_lifecycle_trip(start_time_offset_mins=-4.0, completed_offset_mins=-1.0)

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([ready_trip, not_ready_trip]))
        db["trips"].update_one = AsyncMock()
        db["users"].find_one = AsyncMock(return_value=None)
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Test User", "username": "testuser"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock):
            count = await trip_lifecycle_service.send_trip_review_prompts(db)

        assert count == 1
        db["trips"].update_one.assert_called_once()
        args, _ = db["trips"].update_one.call_args
        assert args[0] == {"_id": ready_trip["_id"]}
        assert args[1]["$set"]["review_prompt_sent"] is True
        assert mock_notif.call_count == 2  # Host and buddy
