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


def make_lifecycle_trip(
    start_time_offset_mins: float,
    completed_offset_mins: float = None,
    has_buddy: bool = True,
    created_offset_mins: float = -4320,  # default created 3 days ago
):
    now = datetime.now(timezone.utc)
    start_dt = now + timedelta(minutes=start_time_offset_mins)
    created_dt = now + timedelta(minutes=created_offset_mins)
    trip_id = ObjectId()
    doc = {
        "_id": trip_id,
        "owner_id": FAKE_USER_ID,
        "trip_name": "Test Lifecycle Trip",
        "date": start_dt.strftime("%Y-%m-%d"),
        "time": start_dt.strftime("%I:%M %p"),
        "timezone": "UTC",
        "start_datetime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "created_at": created_dt,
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
        assert TRIP_AUTO_COMPLETE_MINUTES == 600
        assert TRIP_REVIEW_PROMPT_MINUTES == 960

    @pytest.mark.asyncio
    async def test_auto_complete_threshold(self):
        # Trip started 10.5 hours ago -> should auto-complete (threshold is 10h / 600m)
        expired_trip = make_lifecycle_trip(start_time_offset_mins=-630)
        # Trip started 9.0 hours ago -> should NOT auto-complete
        pending_trip = make_lifecycle_trip(start_time_offset_mins=-540)

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([expired_trip, pending_trip]))
        db["trips"].update_one = AsyncMock()

        count = await trip_lifecycle_service.auto_complete_expired_trips(db)

        assert count == 1
        db["trips"].update_one.assert_called_once()
        args, kwargs = db["trips"].update_one.call_args
        assert args[0] == {"_id": expired_trip["_id"], "status": "upcoming"}
        assert args[1]["$set"]["status"] == "completed"
        assert args[1]["$set"]["auto_completed"] is True

    @pytest.mark.asyncio
    async def test_review_prompt_post_completion(self):
        # Post-completion gap is 960 - 600 = 360m (6 hours)
        # Trip completed 7 hours ago -> should dispatch review prompt
        ready_trip = make_lifecycle_trip(start_time_offset_mins=-700, completed_offset_mins=-420)
        # Trip completed 5 hours ago -> should NOT dispatch yet
        not_ready_trip = make_lifecycle_trip(start_time_offset_mins=-600, completed_offset_mins=-300)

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
        assert args[0] == {"_id": ready_trip["_id"], "review_prompt_sent": {"$ne": True}}
        assert args[1]["$set"]["review_prompt_sent"] is True
        assert mock_notif.call_count == 2  # Host and buddy

    @pytest.mark.asyncio
    async def test_24h_trip_reminders_dispatched(self):
        # Trip created 3 days ago, starts in 20 hours -> should trigger 24h reminder (offset = 20 * 60 = 1200m)
        trip_in_20h = make_lifecycle_trip(start_time_offset_mins=1200, has_buddy=True)
        # Trip created 3 days ago, starts in 26 hours -> should NOT trigger yet (offset = 26 * 60 = 1560m)
        trip_in_26h = make_lifecycle_trip(start_time_offset_mins=1560, has_buddy=True)

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([trip_in_20h, trip_in_26h]))
        db["trips"].update_one = AsyncMock()
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Host User", "username": "host_user"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock) as mock_ws:
            count = await trip_lifecycle_service.send_24h_trip_reminders(db)

        assert count == 1
        db["trips"].update_one.assert_called_once()
        args, _ = db["trips"].update_one.call_args
        assert args[0] == {"_id": trip_in_20h["_id"], "reminder_24h_sent": {"$ne": True}}
        assert args[1]["$set"]["reminder_24h_sent"] is True
        assert mock_notif.call_count == 2  # Host and buddy
        assert mock_ws.call_count == 2

        # Verify host notification
        host_call = mock_notif.call_args_list[0]
        assert host_call.kwargs["recipient_user_id"] == FAKE_USER_ID
        assert host_call.kwargs["notification_type"] == "TRIP_REMINDER_24H"
        assert "hosting" in host_call.kwargs["message"].lower()
        assert "24 hours" in host_call.kwargs["message"].lower()

        # Verify buddy notification
        buddy_call = mock_notif.call_args_list[1]
        assert buddy_call.kwargs["recipient_user_id"] == FAKE_BUDDY_ID
        assert buddy_call.kwargs["notification_type"] == "TRIP_REMINDER_24H"
        assert "starts in 24 hours" in buddy_call.kwargs["message"].lower()

    @pytest.mark.asyncio
    async def test_2h_trip_reminders_dispatched_short_notice(self):
        # Trip created 10 hours before start (created_offset_mins = -480, start in 100 mins = 1.67h)
        # Lead time = 100 - (-480) = 580m = 9.67h (<24h, >=2h).
        # At 100 mins before start, now >= start - 2h (120m) -> triggers 2h reminder!
        short_notice_trip = make_lifecycle_trip(
            start_time_offset_mins=100,
            created_offset_mins=-480,
            has_buddy=True,
        )

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([short_notice_trip]))
        db["trips"].update_one = AsyncMock()
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Host User", "username": "host_user"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock) as mock_ws:
            count = await trip_lifecycle_service.send_24h_trip_reminders(db)

        assert count == 1
        db["trips"].update_one.assert_called_once()
        args, _ = db["trips"].update_one.call_args
        assert args[0] == {"_id": short_notice_trip["_id"], "reminder_2h_sent": {"$ne": True}}
        assert args[1]["$set"]["reminder_2h_sent"] is True
        assert args[1]["$set"]["reminder_24h_sent"] is True
        assert mock_notif.call_count == 2
        assert mock_ws.call_count == 2

        # Verify 2h notification
        host_call = mock_notif.call_args_list[0]
        assert host_call.kwargs["notification_type"] == "TRIP_REMINDER_2H"
        assert "2 hours" in host_call.kwargs["message"]

        buddy_call = mock_notif.call_args_list[1]
        assert buddy_call.kwargs["notification_type"] == "TRIP_REMINDER_2H"
        assert "starts in 2 hours" in buddy_call.kwargs["message"]

    @pytest.mark.asyncio
    async def test_immediate_trip_under_2h_skipped(self):
        # Trip created 45 mins before start (lead time < 2 hours) -> skipped!
        immediate_trip = make_lifecycle_trip(
            start_time_offset_mins=45,
            created_offset_mins=-5,
            has_buddy=True,
        )

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([immediate_trip]))
        db["trips"].update_one = AsyncMock()

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif:
            count = await trip_lifecycle_service.send_24h_trip_reminders(db)

        assert count == 0
        assert mock_notif.call_count == 0
        db["trips"].update_one.assert_called_once()
        args, _ = db["trips"].update_one.call_args
        assert args[1]["$set"]["reminder_2h_sent"] is True
        assert args[1]["$set"]["reminder_24h_sent"] is True

    @pytest.mark.asyncio
    async def test_24h_trip_reminders_host_only(self):
        # Trip starts in 15 hours with no buddies joined -> host still gets reminded
        host_only_trip = make_lifecycle_trip(start_time_offset_mins=900, has_buddy=False)

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([host_only_trip]))
        db["trips"].update_one = AsyncMock()
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Host Only", "username": "host_only"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock):
            count = await trip_lifecycle_service.send_24h_trip_reminders(db)

        assert count == 1
        assert mock_notif.call_count == 1
        call_kwargs = mock_notif.call_args.kwargs
        assert call_kwargs["recipient_user_id"] == FAKE_USER_ID
        assert "hosting" in call_kwargs["message"].lower()

    @pytest.mark.asyncio
    async def test_concurrent_review_prompt_race_condition_prevented(self):
        # When another worker has already claimed the trip (modified_count == 0)
        ready_trip = make_lifecycle_trip(start_time_offset_mins=-700, completed_offset_mins=-420)

        mock_update_res = MagicMock()
        mock_update_res.modified_count = 0

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([ready_trip]))
        db["trips"].update_one = AsyncMock(return_value=mock_update_res)
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Test User", "username": "testuser"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock):
            count = await trip_lifecycle_service.send_trip_review_prompts(db)

        # Since modified_count was 0, it was skipped and no notifications were sent!
        assert count == 0
        assert mock_notif.call_count == 0

    @pytest.mark.asyncio
    async def test_duplicate_buddy_in_join_requests_deduplicated(self):
        # Trip has duplicate join_requests for the same buddy
        ready_trip = make_lifecycle_trip(start_time_offset_mins=-700, completed_offset_mins=-420)
        ready_trip["join_requests"] = [
            {"user_id": FAKE_BUDDY_ID, "status": "accepted"},
            {"user_id": FAKE_BUDDY_ID, "status": "accepted"},
        ]

        mock_update_res = MagicMock()
        mock_update_res.modified_count = 1

        db = MagicMock()
        db["trips"].find = MagicMock(return_value=make_mock_cursor([ready_trip]))
        db["trips"].update_one = AsyncMock(return_value=mock_update_res)
        db["user_details"].find_one = AsyncMock(return_value={"full_name": "Test User", "username": "testuser"})

        with patch("app.services.notification_service.notification_service.create_and_send_notification", new_callable=AsyncMock) as mock_notif, \
             patch("app.core.websocket.ws_manager.send_personal_message", new_callable=AsyncMock):
            count = await trip_lifecycle_service.send_trip_review_prompts(db)

        assert count == 1
        # Buddy only called once, host only called once -> total 2 calls, NOT 3
        assert mock_notif.call_count == 2


