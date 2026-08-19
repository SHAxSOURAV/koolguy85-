import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes() -> io.BytesIO:
    img = Image.new("RGB", (400, 400), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Admin Notifications API End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Admin Signin (a@yopmail.com)
        admin_signin = await client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "Secure123@"},
        )
        assert admin_signin.status_code == 200
        admin_token = admin_signin.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        print("[OK] 1. Admin Signin Passed.")

        await asyncio.sleep(1.05)

        # 2. Standard User Signup & Email Verification
        user_email = f"onboarded_user_{timestamp}@example.com"
        signup_res = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": user_email,
                "password": "SecurePassword123!",
                "confirm_password": "SecurePassword123!",
                "is_agree": True,
            },
        )
        assert signup_res.status_code == 201

        user_doc = await db["users"].find_one({"email": user_email})
        otp = user_doc["otp_code"]

        verify_res = await client.post(
            "/api/v1/auth/verify-email",
            json={"email": user_email, "otp": otp},
        )
        assert verify_res.status_code == 200
        user_token = verify_res.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}

        await asyncio.sleep(1.05)

        # 3. Non-Admin Authorization Guard Check
        forbidden_res = await client.get("/api/v1/admin/notifications", headers=user_headers)
        assert forbidden_res.status_code == 403
        print("[OK] 2. Non-Admin Access Blocked (403 Forbidden).")

        await asyncio.sleep(1.05)

        # 4. User Completes Onboarding -> Triggers Admin Notification
        username = f"@onboard_{timestamp}"
        avatar_img = create_test_image_bytes()
        form_data = {
            "full_name": "Onboarded User",
            "username": username,
            "city": "Mohakhali",
            "state": "Dhaka",
            "experience_label": "beginner",
        }
        create_res = await client.post(
            "/api/v1/user-details",
            headers=user_headers,
            data=form_data,
            files={"file": ("avatar.jpg", avatar_img, "image/jpeg")},
        )
        assert create_res.status_code == 201
        print("[OK] 3. User Onboarding Completed via POST /api/v1/user-details.")

        await asyncio.sleep(1.05)

        # 5. Admin Gets Notifications Feed
        notif_res = await client.get("/api/v1/admin/notifications", headers=admin_headers)
        assert notif_res.status_code == 200
        notif_json = notif_res.json()

        assert notif_json["total"] >= 1
        assert "offset" in notif_json
        assert "has_more" in notif_json
        found_notif = None
        for item in notif_json["items"]:
            if item.get("user_id") == str(user_doc["_id"]):
                found_notif = item
                break

        assert found_notif is not None, "Notification for onboarded user not found in admin list."
        assert found_notif["type"] == "USER_ONBOARDED"
        assert found_notif["is_read"] is False
        assert found_notif["user_details"] is not None, "user_details should be populated in notification list response"
        assert "profile_picture" in found_notif["user_details"]
        notif_id = found_notif["id"]
        print("[OK] 4. Admin Notification Fired & Retrieved Successfully (with populated profile_picture).")

        await asyncio.sleep(1.05)

        # 6. Admin Clicks/Views Notification Details (Returns User Details + Marks as Read)
        detail_res = await client.get(f"/api/v1/admin/notifications/{notif_id}", headers=admin_headers)
        assert detail_res.status_code == 200
        detail_json = detail_res.json()

        assert detail_json["is_read"] is True
        assert detail_json["user_details"] is not None
        assert detail_json["user_details"]["username"] == username
        assert detail_json["user_details"]["full_name"] == "Onboarded User"
        print("[OK] 5. Admin Notification Clicked -> Embedded User Details Returned & Marked as Read.")

        await asyncio.sleep(1.05)

        # 7. Admin Marks All as Read
        read_all_res = await client.patch("/api/v1/admin/notifications/read-all", headers=admin_headers)
        assert read_all_res.status_code == 200
        print("[OK] 6. Mark All Admin Notifications as Read Passed.")

        await asyncio.sleep(1.05)

        # 8. Admin Deletes Notification
        delete_res = await client.delete(f"/api/v1/admin/notifications/{notif_id}", headers=admin_headers)
        assert delete_res.status_code == 200
        assert delete_res.json()["message"] == "Admin notification deleted successfully."

        await asyncio.sleep(1.05)

        # Verify deletion
        not_found_res = await client.get(f"/api/v1/admin/notifications/{notif_id}", headers=admin_headers)
        assert not_found_res.status_code == 404
        print("[OK] 7. Delete Admin Notification Passed.")

        print("\nAll Admin Notifications API tests completed successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
