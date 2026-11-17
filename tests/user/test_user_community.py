"""Tests for User Community endpoints (follow, block, followers/following, reviews)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, make_user_doc, make_user_details_doc, make_mock_cursor

TARGET_USER_ID = str(ObjectId())


@pytest.fixture(autouse=True)
def setup_target_user(mock_db_with_user):
    orig_find_one = mock_db_with_user["users"].find_one

    async def find_user(query, *args, **kwargs):
        res = await orig_find_one(query, *args, **kwargs)
        if res is not None:
            return res
        if isinstance(query, dict) and query.get("_id") == ObjectId(TARGET_USER_ID):
            return make_user_doc(user_id=TARGET_USER_ID, email="target@example.com")
        return None

    mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_user)

    orig_details_find_one = mock_db_with_user["user_details"].find_one

    async def find_details(query, *args, **kwargs):
        res = await orig_details_find_one(query, *args, **kwargs)
        if res is not None:
            return res
        if isinstance(query, dict) and query.get("user_id") == TARGET_USER_ID:
            return make_user_details_doc(user_id=TARGET_USER_ID)
        return None

    mock_db_with_user["user_details"].find_one = AsyncMock(side_effect=find_details)


class TestFollowUser:
    async def test_follow_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].insert_one = AsyncMock()
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=1)
        resp = await client.post(f"/api/v1/users/{TARGET_USER_ID}/follow", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_following"] is True

    async def test_follow_self(self, client, mock_db_with_user, user_auth_header):
        resp = await client.post(f"/api/v1/users/{FAKE_USER_ID}/follow", headers=user_auth_header)
        assert resp.status_code == 400


class TestBlockUser:
    async def test_block_success(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_blocks"].insert_one = AsyncMock()
        mock_db_with_user["user_follows"].delete_many = AsyncMock()
        resp = await client.post(f"/api/v1/users/{TARGET_USER_ID}/block", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_blocked"] is True

    async def test_block_self(self, client, mock_db_with_user, user_auth_header):
        resp = await client.post(f"/api/v1/users/{FAKE_USER_ID}/block", headers=user_auth_header)
        assert resp.status_code == 400


class TestGetFollowers:
    async def test_get_my_followers(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_follows"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/users/followers", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_get_user_followers(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_follows"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/followers", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestGetFollowing:
    async def test_get_my_following(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_follows"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/users/following", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_get_user_following(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_follows"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/following", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestGetBlockedUsers:
    async def test_get_blocked(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/users/blocked", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestGetUserProfile:
    async def test_get_profile(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[5, 8])
        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == TARGET_USER_ID
        assert data["favorite_fishing"] == ["Bass Fishing"]
        assert data["hosted_trips_count"] == 5
        assert data["joined_trip_count"] == 8
        assert "joined_trips_count" not in data
        assert "hosted_trip_count" not in data

    async def test_get_profile_custom_favorite_fishing(self, client, mock_db_with_user, user_auth_header):
        details = make_user_details_doc(TARGET_USER_ID)
        details["favorite_fishing"] = ["land-based", "fly-fishing"]
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=details)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[0, 0])

        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["favorite_fishing"] == ["land-based", "fly-fishing"]

    async def test_get_profile_null_favorite_fishing_defaults_to_empty_list(self, client, mock_db_with_user, user_auth_header):
        details = make_user_details_doc(TARGET_USER_ID)
        details["favorite_fishing"] = None
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=details)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[0, 0])

        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["favorite_fishing"] == []

    async def test_get_profile_unread_messages_present(self, client, mock_db_with_user, user_auth_header):
        details = make_user_details_doc(TARGET_USER_ID)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=details)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[0, 0])
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=4)

        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_messages"] is True
        assert data["unread_message_count"] == 4

    async def test_get_profile_unread_messages_zero(self, client, mock_db_with_user, user_auth_header):
        details = make_user_details_doc(TARGET_USER_ID)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=details)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[0, 0])
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=0)

        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_messages"] is False
        assert data["unread_message_count"] == 0

    async def test_get_profile_own_profile_unread_messages_zero(self, client, mock_db_with_user, user_auth_header):
        from tests.conftest import FAKE_USER_ID
        details = make_user_details_doc(FAKE_USER_ID)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=details)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_follows"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trips"].count_documents = AsyncMock(side_effect=[0, 0])

        resp = await client.get(f"/api/v1/users/{FAKE_USER_ID}/profile", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == FAKE_USER_ID
        assert data["have_unread_messages"] is False
        assert data["unread_message_count"] == 0

    async def test_get_user_posts(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/posts", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_get_user_posts_returns_updated_author_profile_picture(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=1)
        post_doc = {
            "_id": ObjectId(),
            "user_id": TARGET_USER_ID,
            "title": "Test Post",
            "images": ["https://s3.amazonaws.com/old_post.jpg"],
            "author": {
                "user_id": TARGET_USER_ID,
                "full_name": "Old Full Name",
                "username": "@oldusername",
                "profile_picture": "https://s3.amazonaws.com/old_profile_pic.jpg",
            },
            "likes_count": 0,
            "comments_count": 0,
            "views_count": 0,
            "shares_count": 0,
            "created_at": None,
            "updated_at": None,
        }
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([post_doc]))
        mock_db_with_user["post_likes"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["saved_posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["post_shares"].find_one = AsyncMock(return_value=None)

        fresh_details = make_user_details_doc(user_id=TARGET_USER_ID)
        fresh_details["full_name"] = "Fresh Full Name"
        fresh_details["username"] = "@freshusername"
        fresh_details["profile_picture"] = "https://s3.amazonaws.com/fresh_profile_pic.jpg"
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=fresh_details)

        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/posts", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        item_author = data["items"][0]["author"]
        assert item_author["profile_picture"] == "https://s3.amazonaws.com/fresh_profile_pic.jpg"
        assert item_author["full_name"] == "Fresh Full Name"
        assert item_author["username"] == "@freshusername"

    async def test_get_user_reviews(self, client, mock_db_with_user, user_auth_header):
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["trip_reviews"].aggregate = MagicMock(return_value=agg_cursor)
        mock_db_with_user["trip_reviews"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["trip_reviews"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get(f"/api/v1/users/{TARGET_USER_ID}/reviews", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data or "host_summary" in data or "reviews" in data
