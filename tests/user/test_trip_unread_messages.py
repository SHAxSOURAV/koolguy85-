import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor
from app.services.trip_unread_service import trip_unread_service


@pytest.mark.asyncio
class TestTripUnreadServiceUnit:
    async def test_extract_participant_ids_from_trip_as_visitor(self):
        owner_id = str(ObjectId())
        member_id1 = str(ObjectId())
        member_id2 = str(ObjectId())
        visitor_id = str(ObjectId())

        trip_doc = {
            "owner_id": owner_id,
            "join_requests": [
                {"user_id": member_id1, "status": "accepted"},
                {"user_id": member_id2, "status": "accepted"},
                {"user_id": str(ObjectId()), "status": "pending"},
                {"user_id": str(ObjectId()), "status": "declined"},
            ],
        }

        partners = trip_unread_service.extract_participant_ids_from_trip(trip_doc, current_user_id=visitor_id)
        assert partners == {owner_id, member_id1, member_id2}
        assert visitor_id not in partners

    async def test_extract_participant_ids_from_trip_as_owner(self):
        owner_id = str(ObjectId())
        member_id1 = str(ObjectId())
        member_id2 = str(ObjectId())

        trip_doc = {
            "owner_id": owner_id,
            "join_requests": [
                {"user_id": member_id1, "status": "accepted"},
                {"user_id": member_id2, "status": "accepted"},
            ],
        }

        partners = trip_unread_service.extract_participant_ids_from_trip(trip_doc, current_user_id=owner_id)
        assert partners == {member_id1, member_id2}
        assert owner_id not in partners

    async def test_get_user_unread_counts_map_single_sender(self):
        current_uid = str(ObjectId())
        owner_id = str(ObjectId())

        mock_db = {
            "user_messages": MagicMock()
        }
        mock_db["user_messages"].count_documents = AsyncMock(return_value=3)

        results = await trip_unread_service.get_user_unread_counts_map(
            mock_db, {owner_id}, current_user_id=current_uid
        )
        assert results[owner_id] == (3, True)

        called_query = mock_db["user_messages"].count_documents.call_args[0][0]
        assert called_query["recipient_id"] == current_uid
        assert called_query["sender_id"] == owner_id
        assert called_query["status"] == {"$ne": "seen"}
        assert called_query["deleted_for"] == {"$ne": current_uid}

    async def test_get_user_unread_counts_map_multiple_senders(self):
        current_uid = str(ObjectId())
        owner_id = str(ObjectId())
        member_id = str(ObjectId())

        mock_cursor = MagicMock()
        mock_cursor.to_list = AsyncMock(return_value=[
            {"_id": owner_id, "count": 2},
            {"_id": member_id, "count": 5},
        ])
        mock_db = {
            "user_messages": MagicMock()
        }
        mock_db["user_messages"].aggregate = MagicMock(return_value=mock_cursor)

        results = await trip_unread_service.get_user_unread_counts_map(
            mock_db, {owner_id, member_id}, current_user_id=current_uid
        )
        assert results[owner_id] == (2, True)
        assert results[member_id] == (5, True)

    async def test_get_user_unread_counts_map_empty_when_no_user(self):
        mock_db = MagicMock()
        results = await trip_unread_service.get_user_unread_counts_map(
            mock_db, {str(ObjectId())}, current_user_id=None
        )
        assert results == {}


@pytest.mark.asyncio
class TestTripUnreadEndpoints:
    async def test_get_trip_by_id_includes_unread_inside_owner_and_members(self, client, mock_db_with_user, user_auth_header):
        trip_id = str(ObjectId())
        owner_id = str(ObjectId())
        member_id = str(ObjectId())

        trip_doc = {
            "_id": ObjectId(trip_id),
            "owner_id": owner_id,
            "trip_name": "Lake Trip",
            "trip_cover_photo": "https://example.com/cover.jpg",
            "water_type": "fresh",
            "fishing_from": "land",
            "boat_type": None,
            "required_skill_level": "beginner",
            "description": "Fun day",
            "what_to_bring": ["Rod"],
            "date": "2027-05-10",
            "time": "08:00 AM",
            "timezone": "UTC",
            "start_datetime": "2027-05-10T08:00:00Z",
            "rsvp_deadline": "2027-05-09T23:59:59Z",
            "open_spots": 3,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "123 Dock",
            "status": "upcoming",
            "completed_at": None,
            "join_requests": [
                {"user_id": member_id, "status": "accepted"}
            ],
            "reviews": [],
            "created_at": NOW,
            "updated_at": NOW,
        }

        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[
            {"_id": owner_id, "count": 2},
            {"_id": member_id, "count": 1},
        ])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=agg_cursor)

        resp = await client.get(f"/api/v1/trips/{trip_id}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()

        # Unread fields must NOT be at root level
        assert "unread_message_count" not in data
        assert "has_unread_messages" not in data

        # Unread fields MUST be inside owner
        assert data["owner"]["unread_message_count"] == 2
        assert data["owner"]["has_unread_messages"] is True

        # Unread fields MUST be inside joined_members
        assert len(data["joined_members"]) == 1
        assert data["joined_members"][0]["unread_message_count"] == 1
        assert data["joined_members"][0]["has_unread_messages"] is True

    async def test_list_trips_feed_includes_unread_inside_owner_and_members(self, client, mock_db_with_user, user_auth_header):
        trip_id = str(ObjectId())
        owner_id = str(ObjectId())
        member_id = str(ObjectId())

        trip_doc = {
            "_id": ObjectId(trip_id),
            "owner_id": owner_id,
            "trip_name": "Bass Fishing",
            "trip_cover_photo": "https://example.com/cover.jpg",
            "water_type": "fresh",
            "fishing_from": "boat",
            "boat_type": "Bass 21ft",
            "required_skill_level": "intermediate",
            "description": "Morning trip",
            "what_to_bring": ["Bait"],
            "date": "2027-06-15",
            "time": "07:00 AM",
            "timezone": "UTC",
            "start_datetime": "2027-06-15T07:00:00Z",
            "rsvp_deadline": "2027-06-14T23:59:59Z",
            "open_spots": 2,
            "city": "Orlando",
            "state": "Florida",
            "meeting_address": "Lake Pier",
            "status": "upcoming",
            "completed_at": None,
            "join_requests": [
                {"user_id": member_id, "status": "accepted"}
            ],
            "reviews": [],
            "created_at": NOW,
            "updated_at": NOW,
        }

        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([trip_doc]))

        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[
            {"_id": owner_id, "count": 4},
            {"_id": member_id, "count": 0},
        ])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=agg_cursor)

        resp = await client.get("/api/v1/trips", params={"filter_type": "browse"}, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        item = data["items"][0]

        # Root level must NOT have unread message fields
        assert "unread_message_count" not in item
        assert "has_unread_messages" not in item

        # Owner must have unread message fields
        assert item["owner"]["unread_message_count"] == 4
        assert item["owner"]["has_unread_messages"] is True

        # Joined member must have unread message fields
        assert len(item["joined_members"]) == 1
        assert item["joined_members"][0]["unread_message_count"] == 0
        assert item["joined_members"][0]["has_unread_messages"] is False
