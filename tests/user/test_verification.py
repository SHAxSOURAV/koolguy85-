"""Tests for Verification endpoints (User API)."""
import io
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import FAKE_USER_ID, NOW

FAKE_VERIFICATION_ID = str(ObjectId())


def make_dummy_file_bytes() -> bytes:
    return b"%PDF-1.4 dummy file content or dummy image bytes"


def make_verification_doc(
    verif_id: str = FAKE_VERIFICATION_ID,
    user_id: str = FAKE_USER_ID,
    status: str = "draft",
    id_type: str = "nid",
) -> dict:
    return {
        "_id": ObjectId(verif_id),
        "id": verif_id,
        "user_id": user_id,
        "id_type": id_type,
        "id_front_url": "https://s3.example.com/front.jpg",
        "id_back_url": "https://s3.example.com/back.jpg",
        "selfie_url": "https://s3.example.com/selfie.jpg",
        "is_agree_accurate": True,
        "status": status,
        "rejection_reason": None,
        "is_hidden": False,
        "hidden_reason": None,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestSubmitIdDocument:
    async def test_submit_id_document_success(self, client, mock_db_with_user, user_auth_header):
        verif_doc = make_verification_doc(status="draft")
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=verif_doc)

        files = {"front": ("front.jpg", make_dummy_file_bytes(), "image/jpeg")}
        data = {
            "id_type": "nid",
            "is_agree_accurate": "true",
        }
        resp = await client.post(
            "/api/v1/verifications/id-document",
            files=files,
            data=data,
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["id_type"] == "nid"
        assert data["status"] == "draft"

    async def test_submit_id_document_with_optional_back(self, client, mock_db_with_user, user_auth_header):
        verif_doc = make_verification_doc(status="draft")
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=verif_doc)

        files = {
            "front": ("front.jpg", make_dummy_file_bytes(), "image/jpeg"),
            "back": ("back.jpg", make_dummy_file_bytes(), "image/jpeg"),
        }
        data = {
            "id_type": "nid",
            "is_agree_accurate": "true",
        }
        resp = await client.post(
            "/api/v1/verifications/id-document",
            files=files,
            data=data,
            headers=user_auth_header,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["id_type"] == "nid"
        assert data["status"] == "draft"
        assert data["id_back_url"] is not None

    async def test_submit_id_document_invalid_type(self, client, mock_db_with_user, user_auth_header):
        files = {"front": ("front.jpg", make_dummy_file_bytes(), "image/jpeg")}
        data = {
            "id_type": "invalid_type",
            "is_agree_accurate": "true",
        }
        resp = await client.post(
            "/api/v1/verifications/id-document",
            files=files,
            data=data,
            headers=user_auth_header,
        )
        assert resp.status_code == 422

    async def test_submit_id_document_unauthenticated(self, client):
        files = {"front": ("front.jpg", make_dummy_file_bytes(), "image/jpeg")}
        data = {"id_type": "nid", "is_agree_accurate": "true"}
        resp = await client.post("/api/v1/verifications/id-document", files=files, data=data)
        assert resp.status_code in (401, 403)


class TestSubmitSelfie:
    async def test_submit_selfie_success(self, client, mock_db_with_user, user_auth_header):
        verif_doc = make_verification_doc(status="draft")
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=verif_doc)
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"full_name": "Test User", "username": "@testuser"})

        files = {"selfie": ("selfie.jpg", make_dummy_file_bytes(), "image/jpeg")}
        resp = await client.post(
            f"/api/v1/verifications/{FAKE_VERIFICATION_ID}/selfie",
            files=files,
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "pending_admin_approval"

    async def test_submit_selfie_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        files = {"selfie": ("selfie.jpg", make_dummy_file_bytes(), "image/jpeg")}
        resp = await client.post(
            f"/api/v1/verifications/{FAKE_VERIFICATION_ID}/selfie",
            files=files,
            headers=user_auth_header,
        )
        assert resp.status_code == 404

    async def test_submit_selfie_invalid_id(self, client, mock_db_with_user, user_auth_header):
        files = {"selfie": ("selfie.jpg", make_dummy_file_bytes(), "image/jpeg")}
        resp = await client.post(
            "/api/v1/verifications/invalid_object_id/selfie",
            files=files,
            headers=user_auth_header,
        )
        assert resp.status_code == 400


class TestGetVerificationStatus:
    async def test_get_status(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(
            return_value=make_verification_doc(status="pending_admin_approval")
        )
        resp = await client.get("/api/v1/verifications/me", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "pending_admin_approval"
        assert data["user_id"] == FAKE_USER_ID

    async def test_get_status_none(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/verifications/me", headers=user_auth_header)
        assert resp.status_code == 404

    async def test_get_status_unauthenticated(self, client):
        resp = await client.get("/api/v1/verifications/me")
        assert resp.status_code in (401, 403)


class TestUpdateVerification:
    async def test_update_verification_success(self, client, mock_db_with_user, user_auth_header):
        verif_doc = make_verification_doc(status="draft")
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=verif_doc)
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        resp = await client.put(
            "/api/v1/verifications/me",
            data={"id_type": "passport"},
            headers=user_auth_header,
        )
        assert resp.status_code == 200
        assert resp.json()["id_type"] == "passport"

    async def test_update_verification_not_found(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        resp = await client.put(
            "/api/v1/verifications/me",
            data={"id_type": "passport"},
            headers=user_auth_header,
        )
        assert resp.status_code == 404


class TestDeleteVerification:
    async def test_delete_verification(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_verifications"].delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
        resp = await client.delete("/api/v1/verifications/me", headers=user_auth_header)
        assert resp.status_code == 200
        assert "deleted successfully" in resp.json()["message"]

    async def test_delete_verification_unauthenticated(self, client):
        resp = await client.delete("/api/v1/verifications/me")
        assert resp.status_code in (401, 403)
