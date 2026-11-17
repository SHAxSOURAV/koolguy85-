"""Tests for the health check root endpoint."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
def health_app(mock_db):
    with patch("app.core.database.connect_to_mongo", new_callable=AsyncMock), \
         patch("app.core.database.close_mongo_connection", new_callable=AsyncMock), \
         patch("app.db.init_db.init_db", new_callable=AsyncMock), \
         patch("app.services.trip_lifecycle_service.run_trip_lifecycle_worker", new_callable=AsyncMock), \
         patch("app.core.database.get_db", return_value=mock_db):
        from main import create_app
        app = create_app(mode="user")
        app.state.limiter._enabled = False
        yield app


@pytest.mark.asyncio
async def test_health_check_returns_200(health_app):
    transport = ASGITransport(app=health_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "mode" in data


@pytest.mark.asyncio
async def test_health_check_default_timezone_utc(health_app):
    transport = ASGITransport(app=health_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/")
    assert resp.json()["client_timezone"] == "UTC"


@pytest.mark.asyncio
async def test_health_check_with_timezone_param(health_app):
    transport = ASGITransport(app=health_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/", params={"timezone": "Asia/Dhaka"})
    assert resp.json()["client_timezone"] == "Asia/Dhaka"
