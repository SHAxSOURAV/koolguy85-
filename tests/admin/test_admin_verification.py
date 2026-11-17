"""Tests for Admin Verification endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from tests.conftest import NOW, FAKE_USER_ID, FAKE_ADMIN_ID, FAKE_ADMIN_EMAIL, make_user_doc, make_mock_cursor
from app.models.user import UserRole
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

    async def test_get_user_verification_found(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)
        user_doc = make_user_doc(user_id=FAKE_USER_ID, email="user@test.com", is_identity_verified=False)
        vdoc = make_verification_doc()

        async def find_one_user(query, *args, **kwargs):
            if isinstance(query, dict):
                qid = query.get("_id")
                if qid == ObjectId(FAKE_ADMIN_ID):
                    return admin_doc
                if qid == ObjectId(FAKE_USER_ID):
                    return user_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_one_user)
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=vdoc)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "full_name": "Test User", "username": "testuser"})

        resp = await admin_client.get(f"/api/v1/admin/users/{FAKE_USER_ID}/verification", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["has_verification"] is True
        assert data["user_id"] == FAKE_USER_ID
        assert data["verification"]["id"] == FAKE_VERIFICATION_ID
        assert data["verification"]["id_type"] == "driving_license"

        # Also test alias route /api/v1/admin/verifications/user/{user_id}
        resp2 = await admin_client.get(f"/api/v1/admin/verifications/user/{FAKE_USER_ID}", headers=admin_auth_header)
        assert resp2.status_code == 200
        assert resp2.json()["has_verification"] is True

    async def test_get_user_verification_not_submitted(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)
        user_doc = make_user_doc(user_id=FAKE_USER_ID, email="user@test.com", is_identity_verified=False)

        async def find_one_user(query, *args, **kwargs):
            if isinstance(query, dict):
                qid = query.get("_id")
                if qid == ObjectId(FAKE_ADMIN_ID):
                    return admin_doc
                if qid == ObjectId(FAKE_USER_ID):
                    return user_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_one_user)
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["identity_verifications"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID, "full_name": "Test User"})

        resp = await admin_client.get(f"/api/v1/admin/users/{FAKE_USER_ID}/verification", headers=admin_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["has_verification"] is False
        assert data["verification"] is None
        assert data["is_identity_verified"] is False

    async def test_get_user_verification_invalid_user_id(self, admin_client, mock_db_with_user, admin_auth_header):
        resp = await admin_client.get("/api/v1/admin/users/invalid-id-123/verification", headers=admin_auth_header)
        assert resp.status_code == 400
        assert "Invalid user ID format" in resp.json()["detail"]

    async def test_get_user_verification_user_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        admin_doc = make_user_doc(user_id=FAKE_ADMIN_ID, email=FAKE_ADMIN_EMAIL, role=UserRole.ADMIN)

        async def find_one_user(query, *args, **kwargs):
            if isinstance(query, dict):
                qid = query.get("_id")
                if qid == ObjectId(FAKE_ADMIN_ID):
                    return admin_doc
            return None

        mock_db_with_user["users"].find_one = AsyncMock(side_effect=find_one_user)
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value=None)

        resp = await admin_client.get(f"/api/v1/admin/users/{FAKE_USER_ID}/verification", headers=admin_auth_header)
        assert resp.status_code == 404
        assert "User not found" in resp.json()["detail"]

    async def test_unauthenticated_forbidden(self, admin_client):
        resp = await admin_client.get("/api/v1/admin/verifications")
        assert resp.status_code in (401, 403)

    async def test_delete_verification_documents_success(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc(status=VerificationStatus.APPROVED.value)
        vdoc_purged = make_verification_doc(status=VerificationStatus.APPROVED.value)
        vdoc_purged["id_front_url"] = None
        vdoc_purged["id_back_url"] = None
        vdoc_purged["selfie_url"] = None
        vdoc_purged["files_purged"] = True

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_purged])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.delete(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/id-documents",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id_front_url"] is None
        assert data["id_back_url"] is None
        assert data["selfie_url"] is None
        assert data["files_purged"] is True
        assert data["status"] == VerificationStatus.APPROVED.value

    async def test_delete_verification_documents_alias_nid_data(self, admin_client, mock_db_with_user, admin_auth_header):
        vdoc = make_verification_doc(status=VerificationStatus.APPROVED.value)
        vdoc_purged = make_verification_doc(status=VerificationStatus.APPROVED.value)
        vdoc_purged["id_front_url"] = None
        vdoc_purged["id_back_url"] = None
        vdoc_purged["selfie_url"] = None
        vdoc_purged["files_purged"] = True

        mock_db_with_user["user_verifications"].find_one = AsyncMock(side_effect=[vdoc, vdoc_purged])
        mock_db_with_user["user_verifications"].update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        mock_db_with_user["user_details"].find_one = AsyncMock(return_value={"user_id": FAKE_USER_ID})

        resp = await admin_client.delete(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/nid-data",
            headers=admin_auth_header,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["files_purged"] is True
        assert data["status"] == VerificationStatus.APPROVED.value

    async def test_delete_verification_documents_not_found(self, admin_client, mock_db_with_user, admin_auth_header):
        mock_db_with_user["user_verifications"].find_one = AsyncMock(return_value=None)
        resp = await admin_client.delete(
            f"/api/v1/admin/verifications/{FAKE_VERIFICATION_ID}/id-documents",
            headers=admin_auth_header,
        )
        assert resp.status_code == 404

    async def test_cleanup_rejected_verifications_after_3_days(self, mock_db_with_user):
        from app.services.verification_service import verification_service
        from datetime import datetime, timezone, timedelta

        old_rejected_time = datetime.now(timezone.utc) - timedelta(days=4)
        doc1 = {
            "_id": ObjectId(),
            "user_id": FAKE_USER_ID,
            "status": VerificationStatus.REJECTED.value,
            "id_front_url": "https://s3.example.com/front1.jpg",
            "id_back_url": "https://s3.example.com/back1.jpg",
            "selfie_url": "https://s3.example.com/selfie1.jpg",
            "rejected_at": old_rejected_time,
            "files_purged": False,
        }

        mock_db_with_user["user_verifications"].find = MagicMock(return_value=make_mock_cursor([doc1]))
        mock_db_with_user["user_verifications"].update_many = AsyncMock(return_value=MagicMock(modified_count=1))

        purged = await verification_service.cleanup_rejected_verifications_after_3_days(mock_db_with_user)
        assert purged == 1
        assert mock_db_with_user["user_verifications"].update_many.called


