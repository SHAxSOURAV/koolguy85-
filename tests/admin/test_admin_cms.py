"""Tests for Admin CMS endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, make_mock_cursor
from app.services.cms_service import cms_service

FAKE_FAQ_ID = str(ObjectId())
FAKE_TICKET_ID = str(ObjectId())

CMS_DOCS = {
    "terms_and_conditions": {
        "page_key": "terms_and_conditions",
        "title": "Terms & Conditions",
        "last_updated": "14 March 2026",
        "content": "Terms content here...",
    },
    "privacy_policy": {
        "page_key": "privacy_policy",
        "title": "Privacy Policy",
        "last_updated": "14 March 2026",
        "content": "Privacy Policy content here...",
    },
    "legal_company_info": {
        "page_key": "legal_company_info",
        "company_name": "Marine Social Navigation Inc.",
        "business_type": "Fishing Platform",
        "registered_address": "123 Ocean Blvd",
        "jurisdiction": "Delaware",
        "contact_email": "support@example.com",
        "official_website": "https://www.example.com",
    },
}


@pytest.fixture(autouse=True)
def setup_cms(mock_db_with_user):
    cms_service._invalidate_cache()
    cms_service._seeded = False

    async def cms_find_one(query, *args, **kwargs):
        if isinstance(query, dict):
            key = query.get("page_key")
            if key in CMS_DOCS:
                return dict(CMS_DOCS[key])
        return None

    mock_db_with_user["cms_content"].find_one = AsyncMock(side_effect=cms_find_one)
    mock_db_with_user["cms_content"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
    yield
    cms_service._invalidate_cache()


class TestAdminCMSTerms:
    async def test_get_terms(self, admin_client, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/cms/terms-and-conditions", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "content" in data

    async def test_update_terms(self, admin_client, admin_auth_header):
        CMS_DOCS["terms_and_conditions"]["title"] = "Updated Terms"
        resp = await admin_client.put(
            "/api/v1/admin/cms/terms-and-conditions",
            json={"title": "Updated Terms", "content": "Updated Terms content here..."},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Terms"

    async def test_get_terms_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/cms/terms-and-conditions")
        assert resp.status_code in (401, 403)


class TestAdminCMSPrivacy:
    async def test_get_privacy(self, admin_client, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/cms/privacy-policy", headers=admin_auth_header)
        assert resp.status_code == 200
        assert "content" in resp.json()

    async def test_update_privacy(self, admin_client, admin_auth_header):
        CMS_DOCS["privacy_policy"]["title"] = "Updated Privacy"
        resp = await admin_client.put(
            "/api/v1/admin/cms/privacy-policy",
            json={"title": "Updated Privacy", "content": "Updated privacy policy text..."},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200


class TestAdminCMSLegalCompanyInfo:
    async def test_get_legal_info(self, admin_client, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/cms/legal-company-info", headers=admin_auth_header)
        assert resp.status_code == 200
        assert resp.json()["company_name"] == "Marine Social Navigation Inc."

    async def test_update_legal_info(self, admin_client, admin_auth_header):
        CMS_DOCS["legal_company_info"]["company_name"] = "Marine Social Navigation LLC"
        resp = await admin_client.put(
            "/api/v1/admin/cms/legal-company-info",
            json={"company_name": "Marine Social Navigation LLC"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200


class TestAdminCMSFAQs:
    async def test_get_faqs(self, admin_client, mock_db_with_user, admin_auth_header):
        faq_doc = {
            "_id": ObjectId(FAKE_FAQ_ID),
            "question": "How to create a trip?",
            "answer": "Go to trips and tap Create.",
            "order": 1,
            "created_at": NOW,
            "updated_at": NOW,
        }
        mock_db_with_user["cms_faqs"].find = MagicMock(return_value=make_mock_cursor([faq_doc]))

        resp = await admin_client.get("/api/v1/admin/cms/faqs", headers=admin_auth_header)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_create_faq(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["cms_faqs"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId(FAKE_FAQ_ID)))
        mock_db_with_user["cms_faqs"].find_one = AsyncMock(return_value={
            "_id": ObjectId(FAKE_FAQ_ID),
            "question": "What gear should I bring?",
            "answer": "Rods, reels, and bait.",
            "order": 1,
            "created_at": NOW,
            "updated_at": NOW,
        })
        resp = await admin_client.post(
            "/api/v1/admin/cms/faqs",
            json={"question": "What gear should I bring?", "answer": "Rods, reels, and bait.", "order": 1},
            headers=admin_auth_header,
        )
        assert resp.status_code == 201

    async def test_update_faq(self, admin_client, mock_db_with_user, admin_auth_header):
        faq_doc = {
            "_id": ObjectId(FAKE_FAQ_ID),
            "question": "Updated question?",
            "answer": "Updated answer.",
            "order": 2,
            "created_at": NOW,
            "updated_at": NOW,
        }
        mock_db_with_user["cms_faqs"].find_one = AsyncMock(return_value=faq_doc)
        mock_db_with_user["cms_faqs"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.put(
            f"/api/v1/admin/cms/faqs/{FAKE_FAQ_ID}",
            json={"question": "Updated question?", "answer": "Updated answer."},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200

    async def test_delete_faq(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["cms_faqs"].find_one = AsyncMock(return_value={"_id": ObjectId(FAKE_FAQ_ID)})
        mock_db_with_user["cms_faqs"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await admin_client.delete(f"/api/v1/admin/cms/faqs/{FAKE_FAQ_ID}", headers=admin_auth_header)
        assert resp.status_code == 200


class TestAdminCMSSupportTickets:
    async def test_get_support_tickets(self, admin_client, mock_db_with_user, admin_auth_header):
        ticket_doc = {
            "_id": ObjectId(FAKE_TICKET_ID),
            "user_id": str(ObjectId()),
            "reason_for_contact": "Cannot create trip",
            "description": "Getting an error when saving...",
            "status": "open",
            "admin_reply": None,
            "created_at": NOW,
        }
        mock_db_with_user["support_tickets"].find = MagicMock(return_value=make_mock_cursor([ticket_doc]))
        mock_db_with_user["support_tickets"].count_documents = AsyncMock(return_value=1)

        resp = await admin_client.get("/api/v1/admin/cms/support-tickets?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1

    async def test_reply_support_ticket(self, admin_client, mock_db_with_user, admin_auth_header):
        ticket_doc = {
            "_id": ObjectId(FAKE_TICKET_ID),
            "user_id": str(ObjectId()),
            "reason_for_contact": "Cannot create trip",
            "description": "Getting an error when saving...",
            "status": "resolved",
            "admin_reply": "Thank you for reporting. This is now resolved.",
            "created_at": NOW,
        }
        mock_db_with_user["support_tickets"].find_one = AsyncMock(return_value=ticket_doc)
        mock_db_with_user["support_tickets"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.post(
            f"/api/v1/admin/cms/support-tickets/{FAKE_TICKET_ID}/reply",
            json={"admin_reply": "Thank you for reporting. This is now resolved.", "status": "resolved"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "resolved"
