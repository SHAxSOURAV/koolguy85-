import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width: int = 1000, height: int = 700) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="green")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting User & Admin Identity Verification Flow End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Signup and login regular user
        user_email = f"verify_user_{timestamp}@example.com"
        res_u = await client.post("/api/v1/auth/signup", json={"email": user_email, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_u.status_code == 201
        doc_u = await db["users"].find_one({"email": user_email})
        ver_u = await client.post("/api/v1/auth/verify-email", json={"email": user_email, "otp": doc_u["otp_code"]})
        user_headers = {"Authorization": f"Bearer {ver_u.json()['access_token']}"}

        # Onboard user
        img = create_test_image_bytes()
        form_data = {"full_name": "Verification User", "username": f"@v_user_{timestamp}", "city": "Dallas", "state": "TX", "experience_label": "beginner"}
        await client.post("/api/v1/user-details", headers=user_headers, data=form_data, files={"file": ("profile.jpg", img, "image/jpeg")})

        # 2. Login Admin user
        admin_login = await client.post("/api/v1/auth/signin", json={"email": "a@yopmail.com", "password": "Secure123@"})
        assert admin_login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        print("[OK] 1. User & Admin authenticated.")

        # 3. Check GET /api/v1/auth/me initially has is_identity_verified = False
        me_initial = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_initial.status_code == 200
        assert me_initial.json()["is_identity_verified"] is False
        print("[OK] 2. GET /api/v1/auth/me initial is_identity_verified is False.")

        # 4. Step 1: Submit ID Document (POST /api/v1/verifications/id-document)
        front_img = create_test_image_bytes()
        back_img = create_test_image_bytes()
        step1_res = await client.post(
            "/api/v1/verifications/id-document",
            headers=user_headers,
            data={"id_type": "nid", "is_agree_accurate": "true"},
            files={"front": ("front.jpg", front_img, "image/jpeg"), "back": ("back.jpg", back_img, "image/jpeg")},
        )
        assert step1_res.status_code == 201, f"Step 1 failed: {step1_res.text}"
        ver_doc = step1_res.json()
        verification_id = ver_doc["id"]
        assert ver_doc["status"] == "draft"
        assert ver_doc["id_type"] == "nid"
        assert ver_doc["id_front_url"] is not None
        print(f"[OK] 3. Step 1 ID Document upload succeeded (Unique Verification ID: {verification_id}).")

        # 5. Step 2: Attach Selfie & Submit for Admin Review (POST /api/v1/verifications/{id}/selfie)
        selfie_img = create_test_image_bytes()
        step2_res = await client.post(
            f"/api/v1/verifications/{verification_id}/selfie",
            headers=user_headers,
            files={"selfie": ("selfie.jpg", selfie_img, "image/jpeg")},
        )
        assert step2_res.status_code == 200, f"Step 2 failed: {step2_res.text}"
        step2_doc = step2_res.json()
        assert step2_doc["status"] == "pending_admin_approval"
        assert step2_doc["selfie_url"] is not None
        print("[OK] 4. Step 2 Selfie upload succeeded & status set to pending_admin_approval.")

        # 6. User GET /api/v1/verifications/me
        my_ver = await client.get("/api/v1/verifications/me", headers=user_headers)
        assert my_ver.status_code == 200
        assert my_ver.json()["status"] == "pending_admin_approval"
        print("[OK] 5. GET /api/v1/verifications/me verified.")

        # 7. Admin GET /api/v1/admin/verifications (Paginated with mapped user details)
        await asyncio.sleep(1.05)
        admin_list = await client.get("/api/v1/admin/verifications?status=pending_admin_approval", headers=admin_headers)
        assert admin_list.status_code == 200
        admin_json = admin_list.json()
        assert "offset" in admin_json
        assert "has_more" in admin_json
        items = admin_json["items"]
        matching = [item for item in items if item["id"] == verification_id]
        assert len(matching) == 1
        assert matching[0]["user_details"]["full_name"] == "Verification User"
        assert matching[0]["user_details"]["email"] == user_email
        print("[OK] 6. Admin GET /api/v1/admin/verifications verified with mapped user profile details.")

        # 8. Admin GET single verification by ID
        await asyncio.sleep(1.05)
        admin_single = await client.get(f"/api/v1/admin/verifications/{verification_id}", headers=admin_headers)
        assert admin_single.status_code == 200
        assert admin_single.json()["user_details"]["username"] == f"@v_user_{timestamp}"
        print("[OK] 7. Admin GET /api/v1/admin/verifications/{id} verified.")

        # 9. Admin Approve Verification (PATCH /api/v1/admin/verifications/{id}/status)
        await asyncio.sleep(1.05)
        approve_res = await client.patch(
            f"/api/v1/admin/verifications/{verification_id}/status",
            headers=admin_headers,
            json={"status": "approved"},
        )
        assert approve_res.status_code == 200
        assert approve_res.json()["status"] == "approved"
        print("[OK] 8. Admin approved identity verification request.")

        # 10. Verify GET /api/v1/auth/me now returns is_identity_verified = True
        await asyncio.sleep(1.05)
        me_after_approve = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_after_approve.status_code == 200
        assert me_after_approve.json()["is_identity_verified"] is True
        print("[OK] 9. GET /api/v1/auth/me returns is_identity_verified = True!")

        # 11. Admin Reject Verification Test
        await asyncio.sleep(1.05)
        reject_res = await client.patch(
            f"/api/v1/admin/verifications/{verification_id}/status",
            headers=admin_headers,
            json={"status": "rejected", "rejection_reason": "Selfie image blurry. Please re-upload."},
        )
        assert reject_res.status_code == 200
        assert reject_res.json()["status"] == "rejected"
        assert reject_res.json()["rejection_reason"] == "Selfie image blurry. Please re-upload."

        await asyncio.sleep(1.05)
        me_after_reject = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_after_reject.json()["is_identity_verified"] is False
        print("[OK] 10. Admin rejection & status reset verified.")

        print("\nAll User & Admin Verification Flow Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
