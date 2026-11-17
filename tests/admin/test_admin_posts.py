"""Tests for Admin Post Moderation endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, FAKE_USER_ID, make_mock_cursor

FAKE_REPORT_ID = str(ObjectId())
FAKE_POST_ID = str(ObjectId())
FAKE_AUTHOR_ID = FAKE_USER_ID


def make_report_doc(
    report_id: str = FAKE_REPORT_ID,
    post_id: str = FAKE_POST_ID,
    reporter_id: str = FAKE_USER_ID,
    owner_id: str = FAKE_USER_ID,
    status: str = "pending",
) -> dict:
    return {
        "_id": ObjectId(report_id),
        "post_id": post_id,
        "reporter_user_id": reporter_id,
        "post_owner_id": owner_id,
        "reason": "Inappropriate Content",
        "description": "Contains bad language",
        "status": status,
        "action_taken": None,
        "moderated_by": None,
        "moderated_at": None,
        "created_at": NOW,
        "updated_at": NOW,
    }


def make_post_doc(post_id: str = FAKE_POST_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(post_id),
        "user_id": user_id,
        "title": "My Fishing Post",
        "description": "Caught a huge bass today!",
        "images": ["https://s3.example.com/fish.jpg"],
        "is_hidden": False,
        "is_deleted": False,
        "is_reported": True,
        "report_count": 1,
        "likes_count": 10,
        "comments_count": 2,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestAdminPostModeration:
    async def test_get_reported_posts(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        pdoc = make_post_doc()

        mock_db_with_user["post_reports"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["post_reports"].find = MagicMock(return_value=make_mock_cursor([rdoc]))
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([pdoc]))
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([{"user_id": FAKE_USER_ID, "full_name": "Author Guy"}]))

        resp = await admin_client.get("/api/v1/admin/posts/reported?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1
        assert data["items"][0]["id"] == FAKE_REPORT_ID

    async def test_get_reported_post_detail(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        pdoc = make_post_doc()

        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["posts"].find_one = AsyncMock(return_value=pdoc)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "full_name": "Author Guy"})

        resp = await admin_client.get(f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["report"]["id"] == FAKE_REPORT_ID
        assert data["report"]["post_id"] == FAKE_POST_ID

    async def test_get_reported_post_detail_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=None)
        resp = await admin_client.get(f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}", headers=admin_auth_header)
        assert resp.status_code == 404

    async def test_ban_user_from_report(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["post_reports"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}/ban-user",
            json={"reason": "Violation of community rules", "days": 7},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_delete_post_from_report(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["posts"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["post_reports"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}/delete-post",
            json={"reason": "Inappropriate post content"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_hide_post_from_report(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["posts"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["post_reports"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}/hide-post",
            json={"is_hidden": True, "reason": "Hide from public feed"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_resolve_report(self, admin_client, mock_db_with_user, admin_auth_header):
        rdoc = make_report_doc()
        mock_db_with_user["post_reports"].find_one = AsyncMock(return_value=rdoc)
        mock_db_with_user["post_reports"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/posts/reported/{FAKE_REPORT_ID}/resolve",
            json={"status": "resolved", "action_notes": "Reviewed and handled"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert "message" in resp.json()

    async def test_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/posts/reported")
        assert resp.status_code in (401, 403)
