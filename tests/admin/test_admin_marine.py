"""Tests for Admin Marine Coastline endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock

from tests.conftest import NOW, make_mock_cursor
from app.services.marine.coastline_provider import COASTLINE_COLLECTION


class TestAdminMarine:
    async def test_get_coastline_stats(self, admin_client, mock_db_with_user, admin_auth_header):
        agg_result = [
            {
                "_id": "overpass",
                "tiles": 10,
                "segments": 100,
                "empty_tiles": 2,
                "oldest_fetch": NOW,
                "newest_fetch": NOW,
            }
        ]
        cursor = make_mock_cursor(agg_result)
        mock_db_with_user[COASTLINE_COLLECTION].aggregate = MagicMock(return_value=cursor)

        resp = await admin_client.get("/api/v1/admin/marine/coastline/stats", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "total_tiles" in data
        assert data["total_tiles"] == 10
        assert data["total_segments"] == 100
        assert len(data["by_source"]) == 1

    async def test_import_coastline_geojson(self, admin_client, mock_db_with_user, admin_auth_header):
        geojson_payload = {
            "type": "LineString",
            "coordinates": [[-80.1, 25.7], [-80.2, 25.8]],
        }
        mock_db_with_user[COASTLINE_COLLECTION].update_one = AsyncMock(return_value=MagicMock(modified_count=1, upserted_id=None))
        mock_db_with_user[COASTLINE_COLLECTION].find_one = AsyncMock(return_value=None)

        resp = await admin_client.post(
            "/api/v1/admin/marine/coastline/import",
            json={
                "geojson": geojson_payload,
                "label": "Test Shoreline",
                "replace_existing": True,
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["segments_imported"] >= 1
        assert data["label"] == "Test Shoreline"

    async def test_import_coastline_empty_geometry(self, admin_client, admin_auth_header):
        resp = await admin_client.post(
            "/api/v1/admin/marine/coastline/import",
            json={
                "geojson": {"type": "FeatureCollection", "features": []},
            },
            headers=admin_auth_header,
        )
        assert resp.status_code == 400

    async def test_purge_coastline_tiles_by_source(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user[COASTLINE_COLLECTION].delete_many = AsyncMock(return_value=MagicMock(deleted_count=5))

        resp = await admin_client.delete(
            "/api/v1/admin/marine/coastline?source=overpass",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["deleted_tiles"] == 5

    async def test_purge_coastline_tiles_no_filter_rejected(self, admin_client, admin_auth_header):
        resp = await admin_client.delete(
            "/api/v1/admin/marine/coastline",
            headers=admin_auth_header,
        )
        assert resp.status_code == 400

    async def test_unauthenticated(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/marine/coastline/stats")
        assert resp.status_code in (401, 403)
