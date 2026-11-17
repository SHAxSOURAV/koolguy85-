"""Tests for Advertisement endpoints (User-side ad display)."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor


class TestUserAdFeed:
    """User-side ads are interleaved into the post feed, and also accessible via random/click endpoints."""

    async def test_post_feed_with_ad_settings(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value={
            "ad_feed_interval": 12, "is_ad_enabled": True, "max_ads_per_page": None,
        })
        mock_db_with_user["advertisements"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/posts", headers=user_auth_header)
        assert resp.status_code == 200

    async def test_post_feed_ads_disabled(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["posts"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["posts"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["advertisement_settings"].find_one = AsyncMock(return_value={
            "ad_feed_interval": 12, "is_ad_enabled": False,
        })
        resp = await client.get("/api/v1/posts", headers=user_auth_header)
        assert resp.status_code == 200

    async def test_get_random_advertisement(self, client, mock_db_with_user):
        ad_doc = {
            "_id": ObjectId(),
            "title": "Sale",
            "banner_url": "https://s3.example.com/banner.jpg",
            "redirect_url": "https://example.com",
            "start_date": NOW,
            "end_date": NOW,
            "is_active": True,
            "impressions_count": 0,
        }
        mock_db_with_user["advertisements"].find = MagicMock(return_value=make_mock_cursor([ad_doc]))
        mock_db_with_user["advertisements"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.get("/api/v1/advertisements/random")
        assert resp.status_code == 200

    async def test_track_advertisement_click(self, client, mock_db_with_user):
        ad_id = str(ObjectId())
        ad_doc = {
            "_id": ObjectId(ad_id),
            "title": "Sale",
            "banner_url": "https://s3.example.com/banner.jpg",
            "redirect_url": "https://example.com",
            "is_active": True,
            "clicks_count": 0,
            "unique_clicks_count": 0,
        }
        mock_db_with_user["advertisements"].find_one = AsyncMock(return_value=ad_doc)
        mock_db_with_user["advertisements"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["ad_clicks"].insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))
        mock_db_with_user["ad_clicks"].find_one = AsyncMock(return_value=None)

        resp = await client.post(f"/api/v1/advertisements/{ad_id}/click")
        assert resp.status_code == 200
        assert "message" in resp.json()
