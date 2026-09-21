"""Tests for Admin Verification endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, FAKE_USER_ID, make_mock_cursor
from app.models.verification import IDType, VerificationStatus

FAKE_VERIFICATION_ID = str(ObjectId())


def make_verification_doc(
    verif_id: str = FAKE_VERIFICATION_ID,
    user_id: str = FAKE_USER_ID,
    status: str = VerificationStatus.PENDING_ADMIN_APPROVAL.value,
    is_hidden: bool = False,
) -> dict:
    return {
        "_id": ObjectId(verif_id),
        "user_id": user_id,
        "id_type": IDType.DRIVING_LICENSE.value,
        "id_front_url": "https://s3.example.com/front.jpg",
        "id_back_url": "https://s3.example.com/back.jpg",
        "selfie_url": "https://s3.example.com/selfie.jpg",
        "is_agree_accurate": True,
        "status": status,
        "rejection_reason": None,
        "is_hidden": is_hidden,
        "hidden_reason": None,
        "created_at": NOW,
        "updated_at": NOW,
    }


class TestAdminVerification:
    async def test_get_admin_verifications_list(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        mock_db_with_user["user_verifications"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["user_verifications"].find = MagicMock(return_value=make_mock_cursor([vdoc]))
        mock_db_with_user["users"].find = MagicMock(return_value=make_mock_cursor([{"_id": ObjectId(FAKE_USER_ID), "email": "user@test.com", "is_blocked": False}]))
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([{"user_id": FAKE_USER_ID, "full_name": "Test User", "username": "testuser"}]))

        resp = await admin_client.get("/api/v1/admin/verifications?page=1&size=10", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["id"] == FAKE_VERIFICATION_ID

    async def test_get_hidden_admin_verifications(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc(is_hidden=True)
        mock_db_with_user["user_verifications"].count_documents = AsyncMock(return_value=1)
        mock_db_with_user["user_verifications"].find = MagicMock(return_value=make_mock_cursor([vdoc]))
        mock_db_with_user["users"].find = MagicMock(return_value=make_mock_cursor([]))
        mock_db_with_user["user_details"].find = MagicMock(return_value=make_mock_cursor([]))

        resp = await admin_client.get("/api/v1/admin/verifications/hidden", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1

    async def test_get_admin_verification_by_id(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=vdoc)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "full_name": "Test User"})

        resp = await admin_client.get(f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == FAKE_VERIFICATION_ID

    async def test_get_admin_verification_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        resp = await admin_client.get(f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}", headers=admin_auth_header)
        assert resp.status_code == 404

    async def test_approve_verification(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        vdoc_approved = make_verification_doc(status=VerificationStatus.APPROVED.value)

        # find_one will be called multiple times (lookup, then by_id fetch)
        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_approved])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.patch(f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/approve", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == VerificationStatus.APPROVED.value

    async def test_reject_verification(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        vdoc_rejected = make_verification_doc(status=VerificationStatus.REJECTED.value)
        vdoc_rejected["rejection_reason"] = "Blurry photo"

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_rejected])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.patch(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/reject",
            json={"rejection_reason": "Blurry photo"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == VerificationStatus.REJECTED.value

    async def test_reject_verification_empty_reason(self, admin_client, admin_auth_header):
        resp = await admin_client.patch(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/reject",
            json={"rejection_reason": ""},
            headers=admin_auth_header,
        )
        assert resp.status_code in (400, 422)

    async def test_hide_verification(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        vdoc_hidden = make_verification_doc(is_hidden=True)
        vdoc_hidden["hidden_reason"] = "Suspicious duplicate"

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_hidden])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.patch(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/hide",
            json={"is_hidden": True, "reason": "Suspicious duplicate"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_hidden"] is True

    async def test_ban_user_from_verification(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        vdoc_banned = make_verification_doc(status=VerificationStatus.REJECTED.value)

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_banned])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.patch(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/ban",
            json={"reason": "Fraudulent documents submitted"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == VerificationStatus.REJECTED.value

    async def test_update_verification_status(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc()
        vdoc_approved = make_verification_doc(status=VerificationStatus.APPROVED.value)

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_approved])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["users"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.patch(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/status",
            json={"status": "approved"},
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == VerificationStatus.APPROVED.value

    async def test_unauthenticated_forbidden(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/verifications")
        assert resp.status_code in (401, 403)
