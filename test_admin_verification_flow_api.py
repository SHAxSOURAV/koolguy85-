import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image() -> io.BytesIO:
    img = Image.new("RGB", (300, 300), color="green")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Admin Verification Flow Enhanced End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Admin Signin
        admin_login = await client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "Secure123@"},
        )
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        print("[OK] 1. Admin logged in successfully.")

        await asyncio.sleep(1.05)

        # 2. Setup Applicant User 1 (For Approve Test)
        email_1 = f"applicant_appr_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_1, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        u1_doc = await db["users"].find_one({"email": email_1})
        await client.post("/api/v1/auth/verify-email", json={"email": email_1, "otp": u1_doc["otp_code"]})
        login_1 = await client.post("/api/v1/auth/signin", json={"email": email_1, "password": "SecurePassword123!"})
        token_1 = login_1.json()["access_token"]
        headers_1 = {"Authorization": f"Bearer {token_1}"}

        # Submit ID Document & Selfie
        doc_step1 = await client.post(
            "/api/v1/verifications/id-document",
            headers=headers_1,
            data={"id_type": "nid", "is_agree_accurate": "true"},
            files={"front": ("nid_front.jpg", create_test_image(), "image/jpeg")},
        )
        assert doc_step1.status_code == 201
        ver_id_1 = doc_step1.json()["id"]

        await asyncio.sleep(1.05)

        doc_step2 = await client.post(
            f"/api/v1/verifications/{ver_id_1}/selfie",
            headers=headers_1,
            files={"selfie": ("selfie.jpg", create_test_image(), "image/jpeg")},
        )
        assert doc_step2.status_code == 200
        print(f"[OK] 2. Applicant 1 submitted verification request (ID: {ver_id_1}).")

        await asyncio.sleep(1.05)

        # 3. Test Separate Approve API (PATCH /api/v1/admin/verifications/{id}/approve)
        approve_res = await client.patch(
            f"/api/v1/admin/verifications/{ver_id_1}/approve",
            headers=admin_headers,
        )
        assert approve_res.status_code == 200
        appr_json = approve_res.json()
        assert appr_json["status"] == "approved"

        # Verify user's is_identity_verified in DB
        u1_updated = await db["users"].find_one({"_id": u1_doc["_id"]})
        assert u1_updated.get("is_identity_verified") is True
        print("[OK] 3. Verification Approved via dedicated PATCH /approve and user is_identity_verified=True verified.")

        await asyncio.sleep(1.05)

        # 4. Setup Applicant User 2 (For Reject & Hide Test)
        email_2 = f"applicant_rej_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_2, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        u2_doc = await db["users"].find_one({"email": email_2})
        await client.post("/api/v1/auth/verify-email", json={"email": email_2, "otp": u2_doc["otp_code"]})
        login_2 = await client.post("/api/v1/auth/signin", json={"email": email_2, "password": "SecurePassword123!"})
        headers_2 = {"Authorization": f"Bearer {login_2.json()['access_token']}"}

        doc2_step1 = await client.post(
            "/api/v1/verifications/id-document",
            headers=headers_2,
            data={"id_type": "passport", "is_agree_accurate": "true"},
            files={"front": ("passport.jpg", create_test_image(), "image/jpeg")},
        )
        assert doc2_step1.status_code == 201
        ver_id_2 = doc2_step1.json()["id"]

        await asyncio.sleep(1.05)

        await client.post(
            f"/api/v1/verifications/{ver_id_2}/selfie",
            headers=headers_2,
            files={"selfie": ("selfie2.jpg", create_test_image(), "image/jpeg")},
        )
        print(f"[OK] 4. Applicant 2 submitted verification request (ID: {ver_id_2}).")

        await asyncio.sleep(1.05)

        # 5. Test Separate Reject API (PATCH /api/v1/admin/verifications/{id}/reject)
        reject_res = await client.patch(
            f"/api/v1/admin/verifications/{ver_id_2}/reject",
            headers=admin_headers,
            json={"rejection_reason": "Passport photo is blurred and expiration date is unreadable."},
        )
        assert reject_res.status_code == 200
        rej_json = reject_res.json()
        assert rej_json["status"] == "rejected"
        assert rej_json["rejection_reason"] == "Passport photo is blurred and expiration date is unreadable."

        u2_updated = await db["users"].find_one({"_id": u2_doc["_id"]})
        assert u2_updated.get("is_identity_verified") is False
        print("[OK] 5. Verification Rejected via dedicated PATCH /reject with reason verified.")

        await asyncio.sleep(1.05)

        # 6. Test Hide / Unhide Verification (PATCH /api/v1/admin/verifications/{id}/hide)
        hide_res = await client.patch(
            f"/api/v1/admin/verifications/{ver_id_2}/hide",
            headers=admin_headers,
            json={"is_hidden": True, "reason": "Already handled, archiving from main queue"},
        )
        assert hide_res.status_code == 200
        assert hide_res.json()["is_hidden"] is True
        assert hide_res.json()["hidden_reason"] == "Already handled, archiving from main queue"
        print("[OK] 6a. Verification hidden from main queue.")

        await asyncio.sleep(1.05)

        # Check in hidden list endpoint (GET /api/v1/admin/verifications/hidden)
        hidden_list = await client.get("/api/v1/admin/verifications/hidden", headers=admin_headers)
        assert hidden_list.status_code == 200
        assert any(v["id"] == ver_id_2 for v in hidden_list.json()["items"])
        print("[OK] 6b. Verification found in GET /api/v1/admin/verifications/hidden.")

        await asyncio.sleep(1.05)

        # Unhide
        unhide_res = await client.patch(
            f"/api/v1/admin/verifications/{ver_id_2}/hide",
            headers=admin_headers,
            json={"is_hidden": False},
        )
        assert unhide_res.status_code == 200
        assert unhide_res.json()["is_hidden"] is False
        print("[OK] 6c. Verification unhidden successfully.")

        await asyncio.sleep(1.05)

        # 7. Setup Applicant User 3 (For Ban Test)
        email_3 = f"applicant_ban_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_3, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        u3_doc = await db["users"].find_one({"email": email_3})
        await client.post("/api/v1/auth/verify-email", json={"email": email_3, "otp": u3_doc["otp_code"]})
        login_3 = await client.post("/api/v1/auth/signin", json={"email": email_3, "password": "SecurePassword123!"})
        headers_3 = {"Authorization": f"Bearer {login_3.json()['access_token']}"}

        doc3_step1 = await client.post(
            "/api/v1/verifications/id-document",
            headers=headers_3,
            data={"id_type": "driving_license", "is_agree_accurate": "true"},
            files={"front": ("license.jpg", create_test_image(), "image/jpeg")},
        )
        assert doc3_step1.status_code == 201
        ver_id_3 = doc3_step1.json()["id"]

        await asyncio.sleep(1.05)

        await client.post(
            f"/api/v1/verifications/{ver_id_3}/selfie",
            headers=headers_3,
            files={"selfie": ("selfie3.jpg", create_test_image(), "image/jpeg")},
        )
        print(f"[OK] 7. Applicant 3 submitted verification request (ID: {ver_id_3}).")

        await asyncio.sleep(1.05)

        # 8. Test Ban User from Verification (PATCH /api/v1/admin/verifications/{id}/ban)
        ban_res = await client.patch(
            f"/api/v1/admin/verifications/{ver_id_3}/ban",
            headers=admin_headers,
            json={"reason": "Uploaded forged driver license document."},
        )
        assert ban_res.status_code == 200
        ban_json = ban_res.json()
        assert ban_json["status"] == "rejected"
        assert "Account blocked" in ban_json["rejection_reason"]
        assert ban_json["user_details"]["is_blocked"] is True

        # Verify applicant is blocked from signing in
        blocked_signin = await client.post(
            "/api/v1/auth/signin",
            json={"email": email_3, "password": "SecurePassword123!"},
        )
        assert blocked_signin.status_code == 403
        assert "Uploaded forged driver license document" in blocked_signin.json()["detail"]
        print(f"[OK] 8. User banned from verification review, signin rejected with reason: {blocked_signin.json()['detail']}")

        await asyncio.sleep(1.05)

        # 9. Test Single Details Endpoint (GET /api/v1/admin/verifications/{id})
        detail_res = await client.get(f"/api/v1/admin/verifications/{ver_id_3}", headers=admin_headers)
        assert detail_res.status_code == 200
        assert detail_res.json()["user_details"]["is_blocked"] is True
        print("[OK] 9. GET /api/v1/admin/verifications/{id} single details verified.")

        print("\nAll Admin Verification Flow Enhanced End-to-End Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
