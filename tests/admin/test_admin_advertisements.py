"""Tests for Admin Advertisement endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from datetime import datetime, timedelta, timezone

from tests.conftest import NOW, FAKE_ADMIN_ID, make_mock_cursor

FAKE_AD_ID = str(ObjectId())
START_TIME = NOW
END_TIME = NOW + timedelta(days=30)


def make_ad_doc(ad_id: str = FAKE_AD_ID) -> dict:
    return {
        "_id": ObjectId(ad_id),
        "title": "Summer Fishing Sale",
        "banner_url": "https://s3.example.com/banner.jpg",
        "redirect_url": "https://example.com/sale",
        "start_date": START_TIME,
        "end_date": END_TIME,
        "is_active": True,
        "impressions_count": 100,
        "clicks_count": 10,
        "unique_clicks_count": 8,
        "created_by_admin_id": FAKE_ADMIN_ID,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestAdminAdvertisements:
    async def test_create_advertisement(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["advertisements"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId(FAKE_AD_ID)))
        mock_db_with_user["advertisements"].find_one = AsyncMock(return_value=make_ad_doc())

        files = {"file": ("banner.jpg", b"fake_image_bytes", "image/jpeg")}
        data = {
            "redirect_url": "https://example.com/sale",
            "start_date": START_TIME.isoformat(),
            "end_date": END_TIME.isoformat(),
            "title": "Summer Fishing Sale",
        }

        resp = await admin_client.post(
            "/api/v1/admin/advertisements",
            files=files,
            data=data,
            headers=admin_auth_header,
        )
        assert resp.status_code == 201
        res = resp.json()
        assert res["title"] == "Summer Fishing Sale"
        assert res["redirect_url"] == "https://example.com/sale"

    async def test_get_advertisements_list(self, admin_client, mock_db_with_user, admin_auth_header):
        adoc = make_ad_doc()
        mock_db_with_user["advertisements"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["advertisements"].find = MagicMock(return_value=make_mock_cursor([adoc]))

        resp = await admin_client.get("/api/v1/admin/advertisements?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1
        assert data["items"][0]["id"] == FAKE_AD_ID

    async def test_get_advertisement_by_id(self, admin_client, mock_db_with_user, admin_auth_header):
        adoc = make_ad_doc()
        mock_db_with_user["advertisements"].find_one = AsyncMock(return_value=adoc)
        mock_db_with_user["ad_clicks"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["ad_clicks"].count_documents = AsyncMock(return_value=10)
        mock_db_with_user["ad_clicks"].distinct = AsyncMock(return_value=["user1", "user2"])

        resp = await admin_client.get(f"/api/v1/admin/advertisements/{FAKE_AD_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == FAKE_AD_ID
        assert data["title"] == "Summer Fishing Sale"

    async def test_get_advertisement_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["advertisements"].find_one = AsyncMock(return_value=None)
        resp = await admin_client.get(f"/api/v1/admin/advertisements/{FAKE_AD_ID}", headers=admin_auth_header)
        assert resp.status_code == 404

    async def test_update_advertisement(self, admin_client, mock_db_with_user, admin_auth_header):
        adoc = make_ad_doc()
        adoc_updated = make_ad_doc()
        adoc_updated["title"] = "Updated Sale Title"

        mock_db_with_user["advertisements"].find_one = AsyncMock(side_effect=[adoc, adoc_updated])
        mock_db_with_user["advertisements"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await admin_client.patch(
            f"/api/v1/admin/advertisements/{FAKE_AD_ID}",
            data={"title": "Updated Sale Title", "is_active": "true"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Updated Sale Title"

    async def test_delete_advertisement(self, admin_client, mock_db_with_user, admin_auth_header):
        adoc = make_ad_doc()
        mock_db_with_user["advertisements"].find_one = AsyncMock(return_value=adoc)
        mock_db_with_user["advertisements"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))

        resp = await admin_client.delete(f"/api/v1/admin/advertisements/{FAKE_AD_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "message" in data

    async def test_get_ad_settings(self, admin_client, mock_db_with_user, admin_auth_header):
        settings_doc = {
            "ad_feed_interval": 12,
            "is_ad_enabled": True,
            "max_ads_per_page": 5,
            "updated_at": NOW,
        }
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value=settings_doc)

        resp = await admin_client.get("/api/v1/admin/advertisements/settings", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["ad_feed_interval"] == 12
        assert data["is_ad_enabled"] is True

    async def test_update_ad_settings(self, admin_client, mock_db_with_user, admin_auth_header):
        settings_doc = {
            "ad_feed_interval": 15,
            "is_ad_enabled": True,
            "max_ads_per_page": 8,
            "updated_at": NOW,
        }
        mock_db_with_user["advertisement_settings"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value=settings_doc)

        resp = await admin_client.put(
            "/api/v1/admin/advertisements/settings",
            json={"ad_feed_interval": 15, "is_ad_enabled": True, "max_ads_per_page": 8},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["ad_feed_interval"] == 15

    async def test_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/advertisements")
        assert resp.status_code in (401, 403)
