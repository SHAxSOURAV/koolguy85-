"""Tests for Trips endpoints (User API) — CRUD, join requests, RSVP, reviews."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone as tz
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor, make_user_doc

FAKE_TRIP_ID = str(ObjectId())


def make_trip_doc(owner_id: str = FAKE_USER_ID, trip_id: str = FAKE_TRIP_ID) -> dict:
    return {
        "_id": ObjectId(trip_id),
        "owner_id": str(owner_id),
        "trip_name": "Test Fishing Trip",
        "trip_cover_photo": "https://s3.example.com/cover.jpg",
        "water_type": "fresh",
        "fishing_from": "land",
        "boat_type": None,
        "required_skill_level": "beginner",
        "description": "A test trip",
        "what_to_bring": ["Rod", "Bait"],
        "date": "2027-01-15",
        "time": "08:30 AM",
        "timezone": "UTC",
        "start_datetime": "2027-01-15T08:30:00Z",
        "rsvp_deadline": "2027-01-14T23:59:59Z",
        "open_spots": 5,
        "city": "Miami",
        "state": "Florida",
        "meeting_address": "123 Dock Way",
        "status": "upcoming",
        "is_completed": False,
        "is_cancelled": False,
        "is_deleted": False,
        "completed_at": None,
        "join_requests": [],
        "reviews": [],
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestTripsFeed:
    async def test_get_trips_browse(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse"}, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data

    async def test_get_trips_my_trips(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "my_trips"}, headers=user_auth_header)
        assert resp.status_code == 200

    async def test_get_trips_buddies(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "buddies": []})
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "buddies"}, headers=user_auth_header)
        assert resp.status_code == 200

    async def test_get_trips_unauthenticated(self, client):
        resp = await client.get("/api/v1/trips")
        assert resp.status_code in (401, 403)

    async def test_get_trips_with_search(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse", "search": "bass"}, headers=user_auth_header)
        assert resp.status_code == 200

    async def test_get_trips_pagination(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse", "page": 2, "size": 5}, headers=user_auth_header)
        assert resp.status_code == 200

    async def test_get_trips_with_timezone(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse", "timezone": "Asia/Dhaka"}, headers=user_auth_header)
        assert resp.status_code == 200

    async def test_browse_feed_excludes_hosted_and_joined_trips(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        # Query must contain $and with owner exclusion and join_requests exclusion
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        # Owner exclusion check
        assert any(cond.get("owner_id") == {"$ne": FAKE_USER_ID} for cond in and_conditions)
        # Joined/pending exclusion check
        has_join_exclusion = False
        for cond in and_conditions:
            if "join_requests" in cond and "$not" in cond["join_requests"]:
                elem = cond["join_requests"]["$not"].get("$elemMatch", {})
                if elem.get("user_id") == FAKE_USER_ID:
                    has_join_exclusion = True
                    break
        assert has_join_exclusion

    async def test_browse_feed_excludes_zero_open_spots(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "browse"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        assert any(cond.get("open_spots") == {"$gt": 0} for cond in and_conditions)

    async def test_buddies_feed_excludes_hosted_and_joined_trips(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_buddies"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "buddies": [{"buddy_user_id": "buddy_123"}]})
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "buddies"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        assert any(cond.get("owner_id") == {"$ne": FAKE_USER_ID} for cond in and_conditions)

    async def test_my_trips_feed_includes_hosted_and_joined_trips(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "my_trips"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        # Must include user hosted or joined condition
        user_cond = next((c for c in and_conditions if "$or" in c and any(sub.get("owner_id") == FAKE_USER_ID for sub in c["$or"])), None)
        assert user_cond is not None
        assert {"owner_id": FAKE_USER_ID} in user_cond["$or"]
        assert {"join_requests.user_id": FAKE_USER_ID} in user_cond["$or"]
        # Must exclude past/completed trips (strictly upcoming)
        upcoming_cond = next((c for c in and_conditions if c.get("status") == "upcoming"), None)
        assert upcoming_cond is not None

    async def test_get_trips_completed(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "completed"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        # Must check completed status
        completed_cond = next((c for c in and_conditions if "$or" in c and any(sub.get("status") == "completed" for sub in c["$or"])), None)
        assert completed_cond is not None

    async def test_get_trips_cancelled(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "cancelled"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        # Must check cancelled status
        assert any(c.get("status") == "cancelled" for c in and_conditions)

    async def test_get_trips_history(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/trips", params={"filter_type": "history"}, headers=user_auth_header)
        assert resp.status_code == 200
        called_query = mock_db_with_user["trips"].find.call_args[0][0]
        assert "$and" in called_query
        and_conditions = called_query["$and"]
        # Must check past/completed/cancelled condition
        history_cond = next((c for c in and_conditions if "$or" in c and any("completed" in sub.get("status", {}).get("$in", []) for sub in c["$or"] if isinstance(sub.get("status"), dict))), None)
        assert history_cond is not None



class TestGetTripById:
    async def test_get_trip_success(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["trip_name"] == "Test Fishing Trip"

    async def test_get_trip_viewer_timezone_conversion(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        trip_doc["date"] = "2026-09-22"
        trip_doc["time"] = "02:00 PM"
        trip_doc["timezone"] = "Asia/Dhaka"
        trip_doc["start_datetime"] = "2026-09-22T08:00:00Z"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}", params={"timezone": "America/New_York"}, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["time"] == "04:00 AM"
        assert data["timezone"] == "America/New_York"
        assert data["venue_time"] == "02:00 PM"
        assert data["venue_timezone"] == "Asia/Dhaka"

    async def test_get_trip_without_viewer_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        trip_doc["date"] = "2026-09-22"
        trip_doc["time"] = "02:00 PM"
        trip_doc["timezone"] = "Asia/Dhaka"
        trip_doc["start_datetime"] = "2026-09-22T08:00:00Z"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["time"] == "02:00 PM"
        assert data["timezone"] == "Asia/Dhaka"
        assert data["venue_time"] == "02:00 PM"
        assert data["venue_timezone"] == "Asia/Dhaka"

    async def test_get_trip_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/trips/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404

    async def test_get_trip_unauthenticated(self, client):
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}")
        assert resp.status_code in (401, 403)


class TestDeleteTrip:
    async def test_delete_trip_owner(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 200

    async def test_delete_trip_not_owner(self, client, mock_db_with_user, user_auth_header):
        other_user = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_user)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 403


class TestJoinRequests:
    async def test_join_request_success(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests", headers=user_auth_header)
        assert resp.status_code == 200

    async def test_join_request_own_trip(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests", headers=user_auth_header)
        assert resp.status_code == 400

    async def test_join_request_rsvp_closed(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["rsvp_deadline"] = "2020-01-01T00:00:00Z"
        trip_doc["start_datetime"] = "2020-01-01T08:00:00Z"
        trip_doc["date"] = "2020-01-01"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests", headers=user_auth_header)
        assert resp.status_code == 400

    async def test_join_request_no_spots(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["open_spots"] = 0
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests", headers=user_auth_header)
        assert resp.status_code == 400

    async def test_get_join_requests_populates_email_city_state(self, client, mock_db_with_user, user_auth_header):
        applicant_id = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        trip_doc["join_requests"] = [
            {"request_id": "req-1", "user_id": applicant_id, "status": "pending", "requested_at": NOW}
        ]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        async def mock_user_find(query, *args, **kwargs):
            if query.get("_id") == ObjectId(FAKE_USER_ID):
                from tests.conftest import make_user_doc
                return make_user_doc(user_id=FAKE_USER_ID)
            return {"_id": ObjectId(applicant_id), "email": "angler@example.com"}

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=mock_user_find)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={
            "user_id": applicant_id,
            "full_name": "Test Angler",
            "username": "@angler",
            "city": "Key Largo",
            "state": "Florida",
        })
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        user_info = data["items"][0]["user"]
        assert user_info["email"] == "angler@example.com"
        assert user_info["city"] == "Key Largo"
        assert user_info["state"] == "Florida"




class TestTripStatus:
    async def test_trip_status_success(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/show-status", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "upcoming"

    async def test_trip_status_viewer_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        trip_doc["timezone"] = "Asia/Dhaka"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/show-status", params={"timezone": "America/New_York"}, headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["timezone"] == "America/New_York"
        assert data["venue_timezone"] == "Asia/Dhaka"

    async def test_trip_status_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/trips/{str(ObjectId())}/show-status", headers=user_auth_header)
        assert resp.status_code == 404


class TestCancelLeaveTrip:
    async def test_cancel_join_request(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["join_requests"] = [{"user_id": FAKE_USER_ID, "status": "pending", "requested_at": NOW}]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests/me", headers=user_auth_header)
        assert resp.status_code == 200

    async def test_cancel_no_request_exists(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["join_requests"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests/me", headers=user_auth_header)
        assert resp.status_code in (400, 404)


class TestTripMembers:
    async def test_get_members_owner(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        trip_doc["join_requests"] = [
            {"user_id": str(ObjectId()), "status": "accepted", "requested_at": NOW, "responded_at": NOW}
        ]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/members", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestTripReviews:
    async def test_get_reviews_empty(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        trip_doc["reviews"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/reviews", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 0


class TestCreateTrip:
    async def test_create_trip_with_timezone_query_param(self, client, mock_db_with_user, user_auth_header):
        inserted_id = ObjectId()
        mock_db_with_user["trips"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=inserted_id))

        saved_doc = make_trip_doc(trip_id=str(inserted_id))
        saved_doc["timezone"] = "Asia/Dhaka"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=saved_doc)

        form_data = {
            "trip_name": "Lake Bass Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Fun weekend fishing trip",
            "date": "2027-08-20",
            "time": "06:30 AM",
            "open_spots": 4,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 4",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            params={"timezone": "Asia/Dhaka"},
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["timezone"] == "Asia/Dhaka"

        insert_args = mock_db_with_user["trips"].insert_one.call_args[0][0]
        assert insert_args["timezone"] == "Asia/Dhaka"

    async def test_create_trip_with_timezone_header(self, client, mock_db_with_user, user_auth_header):
        inserted_id = ObjectId()
        mock_db_with_user["trips"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=inserted_id))

        saved_doc = make_trip_doc(trip_id=str(inserted_id))
        saved_doc["timezone"] = "America/New_York"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=saved_doc)

        form_data = {
            "trip_name": "Ocean Salt Trip",
            "water_type": "salt",
            "fishing_from": "land",
            "required_skill_level": "intermediate",
            "description": "Ocean fishing",
            "date": "2027-08-20",
            "time": "06:30 AM",
            "open_spots": 2,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 1",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            headers={**user_auth_header, "X-Timezone": "America/New_York"},
        )
        assert resp.status_code == 201
        insert_args = mock_db_with_user["trips"].insert_one.call_args[0][0]
        assert insert_args["timezone"] == "America/New_York"

    async def test_create_trip_default_utc(self, client, mock_db_with_user, user_auth_header):
        inserted_id = ObjectId()
        mock_db_with_user["trips"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=inserted_id))

        saved_doc = make_trip_doc(trip_id=str(inserted_id))
        saved_doc["timezone"] = "UTC"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=saved_doc)

        form_data = {
            "trip_name": "Default UTC Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "all",
            "description": "Default timezone trip",
            "date": "2027-08-20",
            "time": "06:30 AM",
            "open_spots": 3,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 2",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        insert_args = mock_db_with_user["trips"].insert_one.call_args[0][0]
        assert insert_args["timezone"] == "UTC"


class TestUpdateTrip:
    async def test_update_trip_viewer_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=FAKE_USER_ID)
        trip_doc["date"] = "2026-09-22"
        trip_doc["time"] = "02:00 PM"
        trip_doc["timezone"] = "Asia/Dhaka"
        trip_doc["start_datetime"] = "2026-09-22T08:00:00Z"
        trip_doc["rsvp_deadline"] = "2026-09-22T06:00:00Z"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        form_data = {
            "trip_name": "Updated Trip Title",
        }
        resp = await client.put(
            f"/api/v1/trips/{FAKE_TRIP_ID}",
            data=form_data,
            params={"timezone": "America/New_York"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["time"] == "04:00 AM"
        assert data["timezone"] == "America/New_York"
        assert data["venue_time"] == "02:00 PM"
        assert data["venue_timezone"] == "Asia/Dhaka"

    async def test_update_trip_updates_date_time_and_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=FAKE_USER_ID)
        trip_doc["timezone"] = "UTC"
        trip_doc["date"] = "2027-01-15"
        trip_doc["time"] = "08:30 AM"
        trip_doc["start_datetime"] = "2027-01-15T08:30:00Z"
        trip_doc["rsvp_deadline"] = "2027-01-14T23:59:59Z"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        form_data = {
            "date": "2027-01-20",
            "time": "03:00 PM",
            "venue_timezone": "Asia/Dhaka",
        }
        resp = await client.put(
            f"/api/v1/trips/{FAKE_TRIP_ID}",
            data=form_data,
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        update_args = mock_db_with_user["trips"].update_one.call_args[0][1]["$set"]
        assert update_args["timezone"] == "Asia/Dhaka"
        assert update_args["start_datetime"] == "2027-01-20T09:00:00Z"


class TestTripActionsTimezone:
    async def test_join_request_viewer_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=str(ObjectId()))
        trip_doc["date"] = "2026-09-22"
        trip_doc["time"] = "02:00 PM"
        trip_doc["timezone"] = "Asia/Dhaka"
        trip_doc["start_datetime"] = "2026-09-22T08:00:00Z"
        trip_doc["join_requests"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.post(
            f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests",
            params={"timezone": "America/New_York"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["timezone"] == "America/New_York"
        assert data["time"] == "04:00 AM"
        assert data["venue_timezone"] == "Asia/Dhaka"

    async def test_mark_trip_completed_viewer_timezone(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=FAKE_USER_ID)
        trip_doc["date"] = "2026-09-22"
        trip_doc["time"] = "02:00 PM"
        trip_doc["timezone"] = "Asia/Dhaka"
        trip_doc["start_datetime"] = "2026-09-22T08:00:00Z"
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.patch(
            f"/api/v1/trips/{FAKE_TRIP_ID}/complete",
            params={"timezone": "America/New_York"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["timezone"] == "America/New_York"
        assert data["status"] == "completed"


class TestTripMemberVerification:
    async def test_trip_detail_confirmed_buddy_shows_verified(self, client, mock_db_with_user, user_auth_header):
        other_host_id = str(ObjectId())
        sample_buddy_id = str(ObjectId())

        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=other_host_id)
        trip_doc["join_requests"] = [
            {"user_id": sample_buddy_id, "status": "accepted", "requested_at": NOW, "responded_at": NOW}
        ]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        buddy_user_doc = {
            "_id": ObjectId(sample_buddy_id),
            "email": "buddy@example.com",
            "is_identity_verified": True,
        }
        host_user_doc = {
            "_id": ObjectId(other_host_id),
            "email": "host@example.com",
            "is_identity_verified": True,
        }

        def mock_users_find(q, *a, **kw):
            in_list = q.get("_id", {}).get("$in", []) if isinstance(q, dict) else []
            results = []
            for oid in in_list:
                if oid == ObjectId(sample_buddy_id):
                    results.append(buddy_user_doc)
                elif oid == ObjectId(other_host_id):
                    results.append(host_user_doc)
            return make_mock_cursor(results)

        mock_db_with_user["users"].find = MagicMock(side_effect=mock_users_find)
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([
            {"user_id": sample_buddy_id, "full_name": "SampleBuddy", "username": "marine_navigation"},
            {"user_id": other_host_id, "full_name": "Trip Host", "username": "host85"},
        ]))

        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["joined_members"]) == 1
        buddy = data["joined_members"][0]
        assert buddy["user_id"] == sample_buddy_id
        assert buddy["is_identity_verified"] is True
        assert buddy["is_verified"] is True

    async def test_trip_confirmed_members_endpoint_shows_verified(self, client, mock_db_with_user, user_auth_header):
        sample_buddy_id = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        trip_doc["join_requests"] = [
            {"user_id": sample_buddy_id, "status": "accepted", "requested_at": NOW, "responded_at": NOW}
        ]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        current_user_doc = make_user_doc(user_id=FAKE_USER_ID)
        buddy_user_doc = {
            "_id": ObjectId(sample_buddy_id),
            "email": "buddy@example.com",
            "is_identity_verified": True,
        }

        async def mock_user_find_one(q, *a, **kw):
            if isinstance(q, dict):
                qid = q.get("_id")
                if qid == ObjectId(FAKE_USER_ID):
                    return current_user_doc
                if qid == ObjectId(sample_buddy_id):
                    return buddy_user_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=mock_user_find_one)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={
            "user_id": sample_buddy_id,
            "full_name": "SampleBuddy",
            "username": "marine_navigation"
        })

        resp = await client.get(f"/api/v1/trips/{FAKE_TRIP_ID}/members", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["is_identity_verified"] is True
        assert data["items"][0]["is_verified"] is True


class TestTripHistoryDeletion:
    async def test_delete_trip_from_history_owner(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/history", headers=user_auth_header)
        assert resp.status_code == 200
        assert "removed from your history" in resp.json()["message"]
        update_call = mock_db_with_user["trips"].update_one.call_args[0]
        assert update_call[1]["$addToSet"]["deleted_for"] == FAKE_USER_ID

    async def test_delete_trip_from_history_participant(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["join_requests"] = [{"user_id": FAKE_USER_ID, "status": "accepted"}]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/history", headers=user_auth_header)
        assert resp.status_code == 200
        assert "removed from your history" in resp.json()["message"]
        update_call = mock_db_with_user["trips"].update_one.call_args[0]
        assert update_call[1]["$addToSet"]["deleted_for"] == FAKE_USER_ID

    async def test_delete_trip_from_history_not_involved(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(owner_id=other_owner)
        trip_doc["join_requests"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)

        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/history", headers=user_auth_header)
        assert resp.status_code == 403
        assert "only remove trips that you hosted or joined" in resp.json()["detail"]

    async def test_delete_trip_from_history_alias_endpoint(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc(owner_id=FAKE_USER_ID)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.delete(f"/api/v1/trips/history/{FAKE_TRIP_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "removed from your history" in resp.json()["message"]

    async def test_clear_all_trip_history(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trips"].update_many = AsyncMock(return_value=MagicMock(modified_count=3))

        resp = await client.delete("/api/v1/trips/history", headers=user_auth_header)
        assert resp.status_code == 200
        assert "Successfully cleared 3 trips" in resp.json()["message"]
        update_call = mock_db_with_user["trips"].update_many.call_args[0]
        assert update_call[1]["$addToSet"]["deleted_for"] == FAKE_USER_ID


class TestTripPushNotifications:
    async def test_create_trip_notifies_buddies(self, client, mock_db_with_user, user_auth_header):
        inserted_id = ObjectId()
        mock_db_with_user["trips"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=inserted_id))
        saved_doc = make_trip_doc(trip_id=str(inserted_id), owner_id=FAKE_USER_ID)
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=saved_doc)

        buddy_id = str(ObjectId())
        mock_db_with_user["user_buddies"].find_one = AsyncMock(
            return_value={"user_id": FAKE_USER_ID, "buddies": [{"buddy_user_id": buddy_id}]}
        )
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        form_data = {
            "trip_name": "Buddy Fishing Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "all",
            "description": "Buddy notification test",
            "date": "2027-08-20",
            "time": "06:30 AM",
            "open_spots": 3,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 3",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        assert mock_db_with_user["user_notifications"].insert_one.called
        notif_doc = mock_db_with_user["user_notifications"].insert_one.call_args[0][0]
        assert notif_doc["user_id"] == buddy_id
        assert notif_doc["type"] == "TRIP_CREATED"

    async def test_update_trip_notifies_confirmed_participants(self, client, mock_db_with_user, user_auth_header):
        buddy_id = str(ObjectId())
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=FAKE_USER_ID)
        trip_doc["join_requests"] = [{"user_id": buddy_id, "status": "accepted"}]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        form_data = {"description": "Updated trip meeting location"}
        resp = await client.put(f"/api/v1/trips/{FAKE_TRIP_ID}", data=form_data, headers=user_auth_header)
        assert resp.status_code == 200
        assert mock_db_with_user["user_notifications"].insert_one.called
        notif_doc = mock_db_with_user["user_notifications"].insert_one.call_args[0][0]
        assert notif_doc["user_id"] == buddy_id
        assert notif_doc["type"] == "TRIP_UPDATED"

    async def test_cancel_or_leave_trip_notifies_host(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=other_owner)
        trip_doc["join_requests"] = [{"user_id": FAKE_USER_ID, "status": "accepted"}]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        resp = await client.delete(f"/api/v1/trips/{FAKE_TRIP_ID}/join-requests/me", headers=user_auth_header)
        assert resp.status_code == 200
        assert mock_db_with_user["user_notifications"].insert_one.called
        notif_doc = mock_db_with_user["user_notifications"].insert_one.call_args[0][0]
        assert notif_doc["user_id"] == other_owner
        assert notif_doc["type"] == "TRIP_MEMBER_LEFT"

    async def test_mark_trip_completed_notifies_participants(self, client, mock_db_with_user, user_auth_header):
        buddy_id = str(ObjectId())
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=FAKE_USER_ID)
        trip_doc["join_requests"] = [{"user_id": buddy_id, "status": "accepted"}]
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        resp = await client.patch(f"/api/v1/trips/{FAKE_TRIP_ID}/complete", headers=user_auth_header)
        assert resp.status_code == 200
        assert mock_db_with_user["user_notifications"].insert_one.called
        notif_doc = mock_db_with_user["user_notifications"].insert_one.call_args[0][0]
        assert notif_doc["user_id"] == buddy_id
        assert notif_doc["type"] == "TRIP_COMPLETED"

    async def test_create_trip_review_notifies_host(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=other_owner)
        trip_doc["status"] = "completed"
        trip_doc["join_requests"] = [{"user_id": FAKE_USER_ID, "status": "accepted"}]
        trip_doc["reviews"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        review_payload = {
            "rating": 5.0,
            "review_text": "Great trip with great company!",
        }
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/reviews", json=review_payload, headers=user_auth_header)
        assert resp.status_code == 201
        assert resp.json()["review_text"] == "Great trip with great company!"
        assert mock_db_with_user["user_notifications"].insert_one.called
        notif_doc = mock_db_with_user["user_notifications"].insert_one.call_args[0][0]
        assert notif_doc["user_id"] == other_owner
        assert notif_doc["type"] in ("SYSTEM", "TRIP_REVIEW")

    async def test_create_trip_review_optional_review_text(self, client, mock_db_with_user, user_auth_header):
        other_owner = str(ObjectId())
        trip_doc = make_trip_doc(trip_id=FAKE_TRIP_ID, owner_id=other_owner)
        trip_doc["status"] = "completed"
        trip_doc["join_requests"] = [{"user_id": FAKE_USER_ID, "status": "accepted"}]
        trip_doc["reviews"] = []
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trips"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_notifications"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )

        # 1. review_text omitted
        payload_omitted = {"rating": 5.0}
        resp = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/reviews", json=payload_omitted, headers=user_auth_header)
        assert resp.status_code == 201
        data = resp.json()
        assert data["rating"] == 5.0
        assert data["review_text"] is None

        # 2. review_text is None / null
        payload_null = {"rating": 4.5, "review_text": None}
        resp2 = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/reviews", json=payload_null, headers=user_auth_header)
        assert resp2.status_code == 201
        assert resp2.json()["review_text"] is None

        # 3. review_text is empty string
        payload_empty = {"rating": 4.0, "review_text": ""}
        resp3 = await client.post(f"/api/v1/trips/{FAKE_TRIP_ID}/reviews", json=payload_empty, headers=user_auth_header)
        assert resp3.status_code == 201
        assert resp3.json()["review_text"] is None


class TestTripRSVP1HourRule:
    async def test_create_trip_rsvp_less_than_1h_before_start(self, client, mock_db_with_user, user_auth_header):
        form_data = {
            "trip_name": "Lake Bass Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Fun weekend fishing trip",
            "date": "2027-08-20",
            "time": "10:00 AM",
            "rsvp_deadline": "2027-08-20T09:30:00Z",  # Only 30 minutes before start time
            "open_spots": 4,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 4",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            params={"timezone": "UTC"},
            headers=user_auth_header,
        )
        assert resp.status_code == 400
        assert "RSVP deadline must be at least 1 hour before the trip start date and time." in resp.json()["detail"]

    async def test_effective_rsvp_deadline_fallback_1h(self):
        from app.services.trip_datetime_service import get_effective_rsvp_deadline_dt
        trip_doc = {
            "date": "2027-08-20",
            "time": "10:00 AM",
            "timezone": "UTC",
            "start_datetime": "2027-08-20T10:00:00Z",
            "rsvp_deadline": None,
        }
        effective_deadline = get_effective_rsvp_deadline_dt(trip_doc)
        assert effective_deadline is not None
        assert effective_deadline.strftime("%Y-%m-%dT%H:%M:%SZ") == "2027-08-20T09:00:00Z"


class TestTripMaxOpenSlots:
    async def test_create_trip_with_more_than_6_spots_rejected(self, client, mock_db_with_user, user_auth_header):
        form_data = {
            "trip_name": "Overbooked Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Trip with too many spots",
            "date": "2027-08-20",
            "time": "10:00 AM",
            "open_spots": 7,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 4",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            params={"timezone": "UTC"},
            headers=user_auth_header,
        )
        assert resp.status_code == 422

    async def test_create_trip_with_0_spots_rejected(self, client, mock_db_with_user, user_auth_header):
        form_data = {
            "trip_name": "Zero Spots Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Trip with 0 spots",
            "date": "2027-08-20",
            "time": "10:00 AM",
            "open_spots": 0,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 4",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            params={"timezone": "UTC"},
            headers=user_auth_header,
        )
        assert resp.status_code == 422

    async def test_create_trip_with_max_6_spots_success(self, client, mock_db_with_user, user_auth_header):
        form_data = {
            "trip_name": "Max Slots Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Trip with exactly 6 spots",
            "date": "2027-08-20",
            "time": "10:00 AM",
            "open_spots": 6,
            "city": "Miami",
            "state": "Florida",
            "meeting_address": "Dock 4",
        }
        files = {"file": ("cover.jpg", b"fake image bytes", "image/jpeg")}

        resp = await client.post(
            "/api/v1/trips",
            data=form_data,
            files=files,
            params={"timezone": "UTC"},
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        assert resp.json()["open_spots"] == 6

    async def test_update_trip_with_more_than_6_spots_rejected(self, client, mock_db_with_user, user_auth_header):
        trip_id = "64f8a9e102f4a56c7d8e9f55"
        mock_trip = {
            "_id": ObjectId(trip_id),
            "owner_id": "64f8a9e102f4a56c7d8e9f01",
            "trip_name": "Test Trip",
            "water_type": "fresh",
            "fishing_from": "land",
            "required_skill_level": "beginner",
            "description": "Description",
            "date": "2027-08-20",
            "time": "10:00 AM",
            "timezone": "UTC",
            "open_spots": 4,
            "city": "Miami",
            "state": "FL",
            "meeting_address": "Dock",
            "status": "upcoming",
            "join_requests": [],
            "reviews": [],
            "deleted_for": [],
        }
        mock_db_with_user["trips"].find_one.return_value = mock_trip

        resp = await client.put(
            f"/api/v1/trips/{trip_id}",
            data={"open_spots": 8},
            headers=user_auth_header,
        )
        assert resp.status_code == 422


class TestTripRating:
    async def test_get_trips_feed_includes_trip_rating(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        mock_db_with_user["trips"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["trips"].find = MagicMock(return_value=make_mock_cursor([trip_doc]))
        mock_db_with_user["trip_reviews"].find = MagicMock(return_value=make_mock_cursor([
            {"trip_id": str(trip_doc["_id"]), "rating": 5.0, "review_type": "host"},
            {"trip_id": str(trip_doc["_id"]), "rating": 4.0, "review_type": "buddy"},
        ]))

        resp = await client.get("/api/v1/trips?filter_type=browse", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert "trip_rating" in data["items"][0]
        assert data["items"][0]["trip_rating"] == 4.5

    async def test_get_trip_by_id_includes_trip_rating_zero_when_no_reviews(self, client, mock_db_with_user, user_auth_header):
        trip_doc = make_trip_doc()
        mock_db_with_user["trips"].find_one = AsyncMock(return_value=trip_doc)
        mock_db_with_user["trip_reviews"].find = MagicMock(return_value=make_mock_cursor([]))

        resp = await client.get(f"/api/v1/trips/{str(trip_doc['_id'])}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "trip_rating" in data
        assert data["trip_rating"] == 0.0
