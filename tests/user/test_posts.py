"""Tests for Posts endpoints (User Community Operations API)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_POST_ID = str(ObjectId())
FAKE_COMMENT_ID = str(ObjectId())


def make_post_doc(user_id: str = FAKE_USER_ID, post_id: str = FAKE_POST_ID) -> dict:
    return {
        "_id": ObjectId(post_id),
        "user_id": user_id,
        "title": "Great catch today!",
        "caption": "Great catch today!",
        "images": ["https://s3.example.com/post.jpg"],
        "hashtags": ["#fishing", "#bass"],
        "city": "Miami",
        "likes_count": 0,
        "dislikes_count": 0,
        "comments_count": 0,
        "shares_count": 0,
        "views_count": 0,
        "reaction_counts": {"like": 0, "dislike": 0, "love": 0, "fire": 0, "haha": 0},
        "is_hidden": False,
        "is_deleted": False,
        "is_pinned": False,
        "is_archived": False,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestGetPostsFeed:
    async def test_get_posts_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/posts", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data

    async def test_get_posts_unauthenticated(self, client):
        resp = await client.get("/api/v1/posts")
        assert resp.status_code in (401, 403)

    async def test_get_posts_feed_resolves_updated_author(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc(user_id=FAKE_USER_ID, post_id=FAKE_POST_ID)
        post_doc["author"] = {
            "user_id": FAKE_USER_ID,
            "full_name": "Old Name",
            "username": "@oldname",
            "profile_picture": "https://s3.example.com/old.jpg",
        }
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([post_doc]))
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["post_likes"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["saved_posts"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["post_shares"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_hidden_posts"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_blocks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_follows"].find = MagicMock(return_value=make_mock_cursor([]))

        ud_cursor = MagicMock()
        ud_cursor.to_list = AsyncMock(return_value=[{
            "user_id": FAKE_USER_ID,
            "full_name": "New Full Name",
            "username": "@newusername",
            "profile_picture": "https://s3.example.com/new_pic.jpg",
        }])
        mock_db_with_user["user_details"].find = MagicMock(return_value=ud_cursor)

        resp = await client.get("/api/v1/posts", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        author = data["items"][0]["author"]
        assert author["profile_picture"] == "https://s3.example.com/new_pic.jpg"
        assert author["full_name"] == "New Full Name"
        assert author["username"] == "@newusername"


class TestGetSinglePost:
    async def test_get_post_success(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc()
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        mock_db_with_user["post_likes"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["saved_posts"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/posts/{FAKE_POST_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == FAKE_POST_ID

    async def test_get_single_post_resolves_updated_author(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc()
        post_doc["author"] = {
            "user_id": FAKE_USER_ID,
            "full_name": "Old Name",
            "username": "@oldname",
            "profile_picture": "https://s3.example.com/old.jpg",
        }
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        mock_db_with_user["post_likes"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["saved_posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["post_shares"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_hidden_posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_blocks"].find_one = AsyncMock(return_value=None)

        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={
            "user_id": FAKE_USER_ID,
            "full_name": "New Full Name",
            "username": "@newusername",
            "profile_picture": "https://s3.example.com/new_pic.jpg",
        })

        resp = await client.get(f"/api/v1/posts/{FAKE_POST_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        author = data["author"]
        assert author["profile_picture"] == "https://s3.example.com/new_pic.jpg"
        assert author["full_name"] == "New Full Name"
        assert author["username"] == "@newusername"

    async def test_get_post_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/posts/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404


class TestDeletePost:
    async def test_delete_own_post(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc(user_id=FAKE_USER_ID)
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        mock_db_with_user["posts"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        mock_db_with_user["post_comments"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_notifications"].delete_many = AsyncMock()
        resp = await client.delete(f"/api/v1/posts/{FAKE_POST_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_delete_others_post(self, client, mock_db_with_user, user_auth_header):
        other_user_id = str(ObjectId())
        post_doc = make_post_doc(user_id=other_user_id)
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        resp = await client.delete(f"/api/v1/posts/{FAKE_POST_ID}", headers=user_auth_header)
        assert resp.status_code == 403


class TestPostReactions:
    async def test_react_to_post(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc()
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        mock_db_with_user["post_likes"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["post_likes"].insert_one = AsyncMock()
        mock_db_with_user["post_likes"].count_documents = AsyncMock(return_value=1)
        resp = await client.post(
            f"/api/v1/posts/{FAKE_POST_ID}/react",
            json={"reaction_type": "like"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_liked"] is True

    async def test_get_reactions(self, client, mock_db_with_user, user_auth_header):
        post_doc = make_post_doc()
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=post_doc)
        mock_db_with_user["post_likes"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["post_likes"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get(f"/api/v1/posts/{FAKE_POST_ID}/reactions", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "reactors" in data or "items" in data or "total" in data


class TestPostComments:
    async def test_get_comments(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["post_comments"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["post_comments"].count_documents = AsyncMock(return_value=0)
        resp = await client.get(f"/api/v1/posts/{FAKE_POST_ID}/comments", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_create_comment(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["post_comments"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId(FAKE_COMMENT_ID))
        )
        mock_db_with_user["post_comments"].count_documents = AsyncMock(return_value=1)
        resp = await client.post(
            f"/api/v1/posts/{FAKE_POST_ID}/comments",
            json={"content": "Nice catch!"},
            headers=user_auth_header,
        )
        assert resp.status_code in (200, 201)
        assert resp.json()["content"] == "Nice catch!"


class TestPostSave:
    async def test_save_post(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["saved_posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["saved_posts"].insert_one = AsyncMock()
        resp = await client.post(f"/api/v1/posts/{FAKE_POST_ID}/save", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_saved"] is True

    async def test_unsave_post(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["saved_posts"].find_one = AsyncMock(return_value={
            "_id": ObjectId(), "user_id": FAKE_USER_ID, "post_id": FAKE_POST_ID
        })
        mock_db_with_user["saved_posts"].delete_one = AsyncMock()
        resp = await client.delete(f"/api/v1/posts/{FAKE_POST_ID}/save", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_saved"] is False

    async def test_get_saved_posts(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["saved_posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["saved_posts"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/posts/saved", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestPostHide:
    async def test_hide_post(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["user_hidden_posts"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_hidden_posts"].insert_one = AsyncMock()
        resp = await client.post(f"/api/v1/posts/{FAKE_POST_ID}/hide", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_hidden"] is True

    async def test_unhide_post(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["user_hidden_posts"].find_one = AsyncMock(return_value={
            "_id": ObjectId(), "user_id": FAKE_USER_ID, "post_id": FAKE_POST_ID
        })
        mock_db_with_user["user_hidden_posts"].delete_one = AsyncMock()
        resp = await client.delete(f"/api/v1/posts/{FAKE_POST_ID}/hide", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["is_hidden"] is False

    async def test_get_hidden_posts(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_hidden_posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["user_hidden_posts"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/posts/hidden", headers=user_auth_header)
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestPostReport:
    async def test_report_post(self, client, mock_db_with_user, user_auth_header):
        other_user_id = str(ObjectId())
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc(user_id=other_user_id))
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["post_reports"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )
        resp = await client.post(
            f"/api/v1/posts/{FAKE_POST_ID}/report",
            json={
                "reason": "Spam",
                "description": "This is spam content",
            },
            headers=user_auth_header,
        )
        assert resp.status_code == 201


class TestTrendingHashtags:
    async def test_get_trending_hashtags(self, client, mock_db_with_user):
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[{"_id": "#fishing", "posts_count": 10, "user_ids": []}])
        mock_db_with_user["posts"].aggregate = MagicMock(return_value=agg_cursor)
        resp = await client.get("/api/v1/posts/hashtags/trending")
        assert resp.status_code == 200
        assert "items" in resp.json()


class TestPostShare:
    async def test_share_post(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=make_post_doc())
        mock_db_with_user["post_shares"].insert_one = AsyncMock()
        mock_db_with_user["posts"].update_one = AsyncMock()
        resp = await client.post(f"/api/v1/posts/{FAKE_POST_ID}/share", headers=user_auth_header)
        assert resp.status_code == 200
