"""Tests for Fish ID endpoints (scan, history, regulations)."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW, make_mock_cursor

FAKE_SCAN_ID = str(ObjectId())


def make_fish_scan_doc(scan_id: str = FAKE_SCAN_ID, user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(scan_id),
        "user_id": user_id,
        "image_url": "https://s3.example.com/fish.jpg",
        "species_name": "Largemouth Bass",
        "scientific_name": "Micropterus salmoides",
        "confidence_score": 0.95,
        "confidence_display": "95%",
        "edibility": "Excellent",
        "description": "Popular North American game fish.",
        "state": "Florida",
        "is_restricted": False,
        "local_water": {
            "jurisdiction": "Local Water",
            "size_limit": "14 in Minimum Length",
            "bag_limit": "5 Fish",
            "vessel_limit": "10 Fish",
            "aggregate_limit": "15 Fish",
            "season": "Open",
        },
        "federal_water": {
            "jurisdiction": "US Federal Waters",
            "size_limit": "14 in Minimum Length",
            "bag_limit": "5 Fish",
            "vessel_limit": "10 Fish",
            "aggregate_limit": "15 Fish",
            "season": "Open",
        },
        "state_rules": {
            "jurisdiction": "Florida State Waters",
            "size_limit": "14 in Minimum Length",
            "bag_limit": "5 Fish",
            "vessel_limit": "10 Fish",
            "aggregate_limit": "15 Fish",
            "season": "Open All Year",
        },
        "federal_rules": {
            "jurisdiction": "US Federal Waters",
            "size_limit": "14 in Minimum Length",
            "bag_limit": "5 Fish",
            "vessel_limit": "10 Fish",
            "aggregate_limit": "15 Fish",
            "season": "Open",
        },
        "scanned_at": NOW,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestFishIdHistory:
    async def test_get_history_empty(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["fish_scans_history"].count_documents = AsyncMock(return_value=0)
        mock_db_with_user["fish_scans_history"].find = MagicMock(return_value=make_mock_cursor([]))
        resp = await client.get("/api/v1/fish-id/history", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data

    async def test_get_history_with_items(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_fish_scan_doc()
        mock_db_with_user["fish_scans_history"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["fish_scans_history"].find = MagicMock(return_value=make_mock_cursor([sdoc]))
        resp = await client.get("/api/v1/fish-id/history", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1

    async def test_get_history_unauthenticated(self, client):
        resp = await client.get("/api/v1/fish-id/history")
        assert resp.status_code in (401, 403)


class TestFishIdHistoryDetail:
    async def test_get_scan_detail(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_fish_scan_doc()
        mock_db_with_user["fish_scans_history"].find_one = AsyncMock(return_value=sdoc)
        resp = await client.get(f"/api/v1/fish-id/history/{FAKE_SCAN_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == FAKE_SCAN_ID
        assert data["species_name"] == "Largemouth Bass"

    async def test_get_scan_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["fish_scans_history"].find_one = AsyncMock(return_value=None)
        resp = await client.get(f"/api/v1/fish-id/history/{str(ObjectId())}", headers=user_auth_header)
        assert resp.status_code == 404


class TestDeleteScan:
    async def test_delete_scan(self, client, mock_db_with_user, user_auth_header):
        sdoc = make_fish_scan_doc()
        mock_db_with_user["fish_scans_history"].find_one = AsyncMock(return_value=sdoc)
        mock_db_with_user["fish_scans_history"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete(f"/api/v1/fish-id/history/{FAKE_SCAN_ID}", headers=user_auth_header)
        assert resp.status_code == 200
        assert "message" in resp.json()


class TestFishRegulations:
    async def test_get_regulations(self, client, mock_db_with_user):
        mock_db_with_user["fish_regulations_library"].count_documents = AsyncMock(return_value=1)
        reg_doc = {
            "_id": ObjectId(),
            "species_name": "Largemouth Bass",
            "scientific_name": "Micropterus salmoides",
            "state": "Florida",
            "edibility": "Excellent",
            "description": "Popular sport fish.",
            "state_rules": {
                "jurisdiction": "Florida State Waters",
                "size_limit": "14 in Minimum",
                "bag_limit": "5 Fish",
                "vessel_limit": "10 Fish",
                "aggregate_limit": "15 Fish",
                "season": "Open All Year",
            },
            "federal_rules": {
                "jurisdiction": "US Federal Waters",
                "size_limit": "14 in Minimum",
                "bag_limit": "5 Fish",
                "vessel_limit": "10 Fish",
                "aggregate_limit": "15 Fish",
                "season": "Open",
            },
        }
        mock_db_with_user["fish_regulations_library"].find = MagicMock(return_value=make_mock_cursor([reg_doc]))

        resp = await client.get("/api/v1/fish-id/regulations", params={
            "search": "Largemouth Bass", "state": "Florida"
        })
        assert resp.status_code == 200
        assert "items" in resp.json()
        assert resp.status_code == 200
        assert "items" in resp.json()
