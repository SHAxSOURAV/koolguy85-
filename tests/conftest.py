"""
Shared test fixtures for the entire test suite.
Provides: mock database, user/admin FastAPI apps, authenticated HTTP clients,
and utility helpers for generating fake MongoDB documents.
"""
import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from bson import ObjectId
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token, hash_password
from app.models.user import UserRole


# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Fake user / admin document factories
# ---------------------------------------------------------------------------
FAKE_USER_ID = str(ObjectId())
FAKE_ADMIN_ID = str(ObjectId())
FAKE_USER_EMAIL = "testuser@example.com"
FAKE_ADMIN_EMAIL = "admin@example.com"
FAKE_PASSWORD_HASH = hash_password("Secure123@")

NOW = datetime.now(timezone.utc)


def make_user_doc(
    user_id: str = FAKE_USER_ID,
    email: str = FAKE_USER_EMAIL,
    role: str = UserRole.USER,
    is_verified: bool = True,
    is_identity_verified: bool = True,
    is_blocked: bool = False,
    is_active: bool = True,
    is_subscription_active: bool = True,
    subscription_status: str = "active",
) -> dict:
    """Return a dict that looks like a MongoDB user document."""
    return {
        "_id": ObjectId(user_id),
        "email": email,
        "hashed_password": FAKE_PASSWORD_HASH,
        "role": role,
        "is_verified": is_verified,
        "is_identity_verified": is_identity_verified,
        "is_onboarding_complete": True,
        "is_blocked": is_blocked,
        "blocked_reason": None,
        "blocked_until": None,
        "blocked_days": None,
        "is_hidden": False,
        "is_active": is_active,
        "is_subscription_active": is_subscription_active,
        "subscription_status": subscription_status,
        "subscription_tier": "monthly",
        "subscription_period_type": "normal",
        "subscription_expires_at": None,
        "subscription_cancel_at_period_end": False,
        "onesignal_id": None,
        "otp_code": None,
        "otp_expires_at": None,
        "reset_otp_code": None,
        "reset_otp_expires_at": None,
        "timezone": "UTC",
        "created_at": NOW,
        "updated_at": NOW,
    }


def make_user_details_doc(user_id: str = FAKE_USER_ID) -> dict:
    return {
        "_id": ObjectId(),
        "user_id": user_id,
        "full_name": "Test User",
        "username": "testuser",
        "profile_picture": "https://example.com/pic.jpg",
        "experience_label": "beginner",
        "favorite_fishing": ["Bass Fishing"],
        "bio": "Test bio",
        "city": "Dhaka",
        "state": "Dhaka",
        "zip_code": "1205",
        "country": "Bangladesh",
        "phone_number": "+8801700000000",
        "date_of_birth": "1995-01-01",
        "timezone": "UTC",
        "host_rating": 0.0,
        "host_reviews_count": 0,
        "buddy_rating": 0.0,
        "buddy_reviews_count": 0,
        "following_count": 0,
        "followers_count": 0,
        "posts_count": 0,
        "created_at": NOW,
        "updated_at": NOW,
    }


# ---------------------------------------------------------------------------
# JWT Token fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def user_token() -> str:
    """Valid JWT access token for a regular user."""
    return create_access_token(subject=FAKE_USER_ID, role=UserRole.USER)


@pytest.fixture
def admin_token() -> str:
    """Valid JWT access token for an admin user."""
    return create_access_token(subject=FAKE_ADMIN_ID, role=UserRole.ADMIN)


@pytest.fixture
def user_auth_header(user_token: str) -> dict:
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def admin_auth_header(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


# ---------------------------------------------------------------------------
# Mock MongoDB (per-test isolation)
# ---------------------------------------------------------------------------
def _build_mock_collection(docs: list | None = None):
    """Build an AsyncMock that behaves like a Motor collection."""
    col = AsyncMock()
    col.find_one = AsyncMock(return_value=None)
    col.insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))
    col.update_one = AsyncMock(return_value=MagicMock(modified_count=1))
    col.delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
    col.delete_many = AsyncMock(return_value=MagicMock(deleted_count=0))
    col.bulk_write = AsyncMock(return_value=MagicMock(upserted_count=1, modified_count=0))
    col.count_documents = AsyncMock(return_value=0)
    col.create_index = AsyncMock()

    # Mock cursor for find()
    cursor = MagicMock()
    cursor.skip = MagicMock(return_value=cursor)
    cursor.limit = MagicMock(return_value=cursor)
    cursor.sort = MagicMock(return_value=cursor)
    cursor.to_list = AsyncMock(return_value=docs or [])

    async def _cursor_aiter():
        for d in (docs or []):
            yield d

    cursor.__aiter__ = MagicMock(side_effect=_cursor_aiter)
    col.find = MagicMock(return_value=cursor)

    # aggregate
    agg_cursor = MagicMock()
    agg_cursor.to_list = AsyncMock(return_value=[])
    col.aggregate = MagicMock(return_value=agg_cursor)

    return col


def make_mock_cursor(items):
    cursor = MagicMock()
    cursor.skip = MagicMock(return_value=cursor)
    cursor.limit = MagicMock(return_value=cursor)
    cursor.sort = MagicMock(return_value=cursor)
    cursor.to_list = AsyncMock(return_value=items)

    async def _aiter():
        for item in items:
            yield item

    cursor.__aiter__ = MagicMock(side_effect=_aiter)
    return cursor


@pytest.fixture
def mock_db():
    """
    A mock AsyncIOMotorDatabase.  Subscript access (db["collection_name"])
    returns a fresh mock collection.  Override individual collections as needed
    in each test.
    """
    db = MagicMock()
    _collections: dict = {}

    def getitem(name: str):
        if name not in _collections:
            _collections[name] = _build_mock_collection()
        return _collections[name]

    db.__getitem__ = MagicMock(side_effect=getitem)
    db.list_collection_names = AsyncMock(return_value=[])
    return db


# ---------------------------------------------------------------------------
# FastAPI app factories (user mode & admin mode)
# ---------------------------------------------------------------------------
@pytest.fixture
def user_app(mock_db_with_user):
    """Create a FastAPI app in *user* mode with all external deps mocked."""
    from app.core.database import db_instance, get_db
    from app.core.rate_limiter import limiter
    from main import create_app

    old_db = db_instance.db
    db_instance.db = mock_db_with_user

    with patch("app.core.database.connect_to_mongo", new_callable=AsyncMock), \
         patch("app.core.database.close_mongo_connection", new_callable=AsyncMock), \
         patch("app.db.init_db.init_db", new_callable=AsyncMock), \
         patch("app.services.trip_lifecycle_service.run_trip_lifecycle_worker", new_callable=AsyncMock), \
         patch("app.services.verification_service.run_rejected_verifications_cleanup_worker", new_callable=AsyncMock), \
         patch("app.services.s3_service.S3Service.upload_file", return_value="https://s3.example.com/test.jpg"), \
         patch("app.services.s3_service.S3Service.delete_file", return_value=True), \
         patch("app.services.s3_service.S3Service.delete_file_by_url", return_value=True), \
         patch("app.services.email_service.email_service") as mock_email, \
         patch("app.services.onesignal_service.onesignal_service") as mock_onesignal:

        mock_email.generate_otp = MagicMock(return_value="123456")
        mock_email.send_otp_email = AsyncMock()
        mock_email.send_reset_password_otp = AsyncMock()
        mock_email._send_email_async = AsyncMock()

        limiter.enabled = False
        app = create_app(mode="user")
        app.state.limiter.enabled = False
        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            yield app
        finally:
            db_instance.db = old_db


@pytest.fixture
def admin_app(mock_db_with_user):
    """Create a FastAPI app in *admin* mode with all external deps mocked."""
    from app.core.database import db_instance, get_db
    from app.core.rate_limiter import limiter
    from main import create_app

    old_db = db_instance.db
    db_instance.db = mock_db_with_user

    with patch("app.core.database.connect_to_mongo", new_callable=AsyncMock), \
         patch("app.core.database.close_mongo_connection", new_callable=AsyncMock), \
         patch("app.db.init_db.init_db", new_callable=AsyncMock), \
         patch("app.services.trip_lifecycle_service.run_trip_lifecycle_worker", new_callable=AsyncMock), \
         patch("app.services.verification_service.run_rejected_verifications_cleanup_worker", new_callable=AsyncMock), \
         patch("app.services.s3_service.S3Service.upload_file", return_value="https://s3.example.com/test.jpg"), \
         patch("app.services.s3_service.S3Service.delete_file", return_value=True), \
         patch("app.services.s3_service.S3Service.delete_file_by_url", return_value=True), \
         patch("app.services.email_service.email_service") as mock_email, \
         patch("app.services.onesignal_service.onesignal_service") as mock_onesignal:

        mock_email.generate_otp = MagicMock(return_value="123456")
        mock_email.send_otp_email = AsyncMock()
        mock_email.send_reset_password_otp = AsyncMock()
        mock_email._send_email_async = AsyncMock()

        limiter.enabled = False
        app = create_app(mode="admin")
        app.state.limiter.enabled = False
        app.dependency_overrides[get_db] = lambda: mock_db_with_user
        try:
            yield app
        finally:
            db_instance.db = old_db


# ---------------------------------------------------------------------------
# Async HTTP clients
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def user_client(user_app, mock_db_with_user) -> AsyncGenerator:
    from app.core.database import get_db
    user_app.dependency_overrides[get_db] = lambda: mock_db_with_user
    transport = ASGITransport(app=user_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def client(user_client) -> AsyncGenerator:
    yield user_client


@pytest_asyncio.fixture
async def admin_client(admin_app, mock_db_with_user) -> AsyncGenerator:
    from app.core.database import get_db
    admin_app.dependency_overrides[get_db] = lambda: mock_db_with_user
    transport = ASGITransport(app=admin_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# Pre-configured mock_db with user lookup wired
# ---------------------------------------------------------------------------
@pytest.fixture
def mock_db_with_user(mock_db):
    """
    A mock_db where users.find_one and token_blacklist.find_one
    are pre-configured so that authenticated endpoints work.
    """
    user_doc = make_user_doc()
    admin_doc = make_user_doc(
        user_id=FAKE_ADMIN_ID,
        email=FAKE_ADMIN_EMAIL,
        role=UserRole.ADMIN,
    )

    async def users_find_one(query, *args, **kwargs):
        if isinstance(query, dict):
            qid = query.get("_id")
            qemail = query.get("email")
            if not qemail and "$or" in query and isinstance(query["$or"], list):
                for clause in query["$or"]:
                    if isinstance(clause, dict) and "email" in clause:
                        val = clause["email"]
                        if isinstance(val, str):
                            qemail = val
                            break
            if qid == ObjectId(FAKE_USER_ID):
                return user_doc
            if qid == ObjectId(FAKE_ADMIN_ID):
                return admin_doc
            if qemail == FAKE_USER_EMAIL:
                return user_doc
            if qemail == FAKE_ADMIN_EMAIL:
                return admin_doc
        return None

    mock_db["users"].find_one = AsyncMock(side_effect=users_find_one)
    mock_db["token_blacklist"].find_one = AsyncMock(return_value=None)

    # Pre-configure user_details for profile lookups
    details_doc = make_user_details_doc()

    async def details_find_one(query, *args, **kwargs):
        if isinstance(query, dict) and query.get("user_id") in (FAKE_USER_ID, FAKE_ADMIN_ID):
            return details_doc
        return None

    mock_db["user_details"].find_one = AsyncMock(side_effect=details_find_one)

    return mock_db
