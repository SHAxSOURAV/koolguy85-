"""Tests for User Profile Flow endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from tests.conftest import FAKE_USER_ID, make_user_details_doc, NOW, make_mock_cursor





class TestProfilePosts:
    async def test_get_my_posts(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].find().sort().skip().limit().to_list = AsyncMock(return_value=[])
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        resp = await client.get("/api/v1/profile/posts", headers=user_auth_header)
        assert resp.status_code == 200


class TestProfileReviews:
    async def test_get_my_reviews(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["trip_reviews"].find().sort().skip().limit().to_list = AsyncMock(return_value=[])
        mock_db_with_user["trip_reviews"].count_documents = AsyncMock(return_value=0)
        resp = await client.get("/api/v1/profile/reviews", headers=user_auth_header)
        assert resp.status_code == 200


class TestProfileViewCount:
    async def test_get_view_count(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["profile_views"].count_documents = AsyncMock(return_value=42)
        resp = await client.get("/api/v1/profile/user-profile-view-count", headers=user_auth_header)
        assert resp.status_code == 200


class TestProfileUnreadMessages:
    async def test_get_unread_messages_count_with_messages(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=7)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[{"total_unread": 3}])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=agg_cursor)

        resp = await client.get("/api/v1/profile/unread-messages-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_messages"] is True
        assert data["unread_message_count"] == 7
        assert data["unread_conversations_count"] == 3

        resp_alias = await client.get("/api/v1/profile/unread-messages", headers=user_auth_header)
        assert resp_alias.status_code == 200
        assert resp_alias.json() == data

    async def test_get_unread_messages_count_zero(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=0)
        agg_cursor = MagicMock()
        agg_cursor.to_list = AsyncMock(return_value=[])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=agg_cursor)

        resp = await client.get("/api/v1/profile/unread-messages-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_messages"] is False
        assert data["unread_message_count"] == 0
        assert data["unread_conversations_count"] == 0


class TestProfileUnreadNotifications:
    async def test_get_unread_notifications_count_with_notifications(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=14)

        resp = await client.get("/api/v1/profile/unread-notifications-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_notifications"] is True
        assert data["unread_notification_count"] == 14

        resp_alias = await client.get("/api/v1/profile/unread-notifications", headers=user_auth_header)
        assert resp_alias.status_code == 200
        assert resp_alias.json() == data

    async def test_get_unread_notifications_count_zero(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=0)

        resp = await client.get("/api/v1/profile/unread-notifications-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_notifications"] is False
        assert data["unread_notification_count"] == 0

    async def test_get_unread_notifications_count_unauthenticated(self, client):
        resp = await client.get("/api/v1/profile/unread-notifications-count")
        assert resp.status_code == 401

    async def test_get_unread_messages_count_unauthenticated(self, client):
        resp = await client.get("/api/v1/profile/unread-messages-count")
        assert resp.status_code == 401



class TestHelpAndSupport:
    async def test_get_faqs(self, client, mock_db_with_user, user_auth_header):
        from app.services.cms_service import cms_service
        cms_service._invalidate_cache()
        cms_service._seeded = True

        legal_doc = {
            "page_key": "legal_company_info",
            "contact_email": "support@example.com",
            "official_website": "https://www.example.com",
        }
        faq_doc = {
            "_id": ObjectId(),
            "question": "How do I create a trip?",
            "answer": "Go to trips tab.",
            "order": 1,
            "created_at": NOW,
            "updated_at": NOW,
        }
        mock_db_with_user["cms_content"].find_one = AsyncMock(return_value=legal_doc)
        mock_db_with_user["cms_faqs"].find = MagicMock(return_value=make_mock_cursor([faq_doc]))

        resp = await client.get("/api/v1/profile/help-and-support", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "faqs" in data

    async def test_contact_support(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["support_tickets"].insert_one = AsyncMock(
            return_value=MagicMock(inserted_id=ObjectId())
        )
        resp = await client.post("/api/v1/profile/help-and-support/contact", json={
            "reason_for_contact": "Help needed",
            "description": "I can't access my account.",
        }, headers=user_auth_header)
        assert resp.status_code in (200, 201)

    async def test_get_my_tickets(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["support_tickets"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["support_tickets"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/profile/help-and-support/my-tickets", headers=user_auth_header)
        assert resp.status_code == 200


class TestLegalPages:
    async def test_get_terms(self, client, mock_db_with_user, user_auth_header):
        from app.services.cms_service import cms_service
        cms_service._invalidate_cache()
        cms_service._seeded = True

        mock_db_with_user["cms_content"].find_one = AsyncMock(return_value={
            "page_key": "terms_and_conditions",
            "title": "Terms",
            "last_updated": "14 March 2026",
            "content": "Terms...",
        })
        resp = await client.get("/api/v1/profile/terms-and-conditions", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["title"] == "Terms"

    async def test_get_privacy(self, client, mock_db_with_user, user_auth_header):
        from app.services.cms_service import cms_service
        cms_service._invalidate_cache()
        cms_service._seeded = True

        mock_db_with_user["cms_content"].find_one = AsyncMock(return_value={
            "page_key": "privacy_policy",
            "title": "Privacy",
            "last_updated": "14 March 2026",
            "content": "Privacy...",
        })
        resp = await client.get("/api/v1/profile/privacy-policy", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["title"] == "Privacy"

    async def test_get_legal(self, client, mock_db_with_user, user_auth_header):
        from app.services.cms_service import cms_service
        cms_service._invalidate_cache()
        cms_service._seeded = True

        mock_db_with_user["cms_content"].find_one = AsyncMock(return_value={
            "page_key": "legal_company_info",
            "company_name": "Marine Social Navigation Inc.",
            "business_type": "Fishing App",
            "registered_address": "123 Ocean St",
            "jurisdiction": "Delaware",
            "contact_email": "support@example.com",
            "official_website": "https://www.example.com",
        })
        resp = await client.get("/api/v1/profile/legal-company-info", headers=user_auth_header)
        assert resp.status_code == 200
        assert resp.json()["company_name"] == "Marine Social Navigation Inc."
