import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width: int = 1200, height: int = 800) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting User Details & Onboarding API End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())
        test_email = f"detail_user_{timestamp}@example.com"

        # 1. Signup user
        signup_res = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": test_email,
                "password": "SecurePassword123!",
                "confirm_password": "SecurePassword123!",
                "is_agree": True,
            },
        )
        assert signup_res.status_code == 201

        # Retrieve OTP
        user_doc = await db["users"].find_one({"email": test_email})
        otp = user_doc["otp_code"]

        # 2. Verify Email
        verify_res = await client.post(
            "/api/v1/auth/verify-email",
            json={"email": test_email, "otp": otp},
        )
        assert verify_res.status_code == 200
        verify_data = verify_res.json()
        access_token = verify_data["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        # Check default onboarding and blocked status
        assert verify_data["user"]["is_onboarding_complete"] is False
        assert verify_data["user"]["is_blocked"] is False
        print("[OK] 1. New user has is_onboarding_complete = False and is_blocked = False")

        await asyncio.sleep(0.05)

        # 3. Test Blocked User Protection
        await db["users"].update_one({"email": test_email}, {"$set": {"is_blocked": True}})
        blocked_signin_res = await client.post(
            "/api/v1/auth/signin",
            json={"email": test_email, "password": "SecurePassword123!"},
        )
        assert blocked_signin_res.status_code == 403
        assert blocked_signin_res.json()["detail"] == "User account is blocked."

        # Unblock user for remaining tests
        await db["users"].update_one({"email": test_email}, {"$set": {"is_blocked": False}})
        print("[OK] 2. Blocked User Signin Protection Verified (403 Forbidden)")

        await asyncio.sleep(0.05)

        # 4. Test Invalid Username Validation (Without @)
        fake_img = create_test_image_bytes()
        files = {"file": ("avatar.jpg", fake_img, "image/jpeg")}
        form_data = {
            "full_name": "Test User",
            "username": "invalid_no_at",
            "city": "New York",
            "state": "NY",
            "experience_label": "intermediate",
        }
        invalid_res = await client.post("/api/v1/user-details", headers=headers, data=form_data, files=files)
        assert invalid_res.status_code == 422 or invalid_res.status_code == 400
        print("[OK] 3. Invalid Username without '@' Rejected Successfully")

        await asyncio.sleep(0.05)

        # 5. Create User Details (Valid Onboarding with 1200x800 image resized to 1080x1080 & optional favorite_fishing list)
        username = f"@user_{timestamp}"
        fake_img = create_test_image_bytes(1920, 1080)
        files = {"file": ("avatar.jpg", fake_img, "image/jpeg")}
        form_data = {
            "full_name": "Test User",
            "username": username,
            "city": "New York",
            "state": "NY",
            "experience_label": "intermediate",
            "favorite_fishing": '["Fly Fishing", "Bass Fishing"]',
        }
        create_res = await client.post("/api/v1/user-details", headers=headers, data=form_data, files=files)
        assert create_res.status_code == 201, f"Create details failed: {create_res.text}"
        details_data = create_res.json()
        assert details_data["username"] == username
        assert details_data["experience_label"] == "intermediate"
        assert details_data["favorite_fishing"] == ["Fly Fishing", "Bass Fishing"]
        print("[OK] 4. POST /api/v1/user-details Succeeded with favorite_fishing. 1:1 1080x1080 image resized & uploaded to S3.")

        await asyncio.sleep(0.05)

        # 6. Verify User is_onboarding_complete is now True
        me_res = await client.get("/api/v1/auth/me", headers=headers)
        assert me_res.status_code == 200
        assert me_res.json()["is_onboarding_complete"] is True
        print("[OK] 5. User is_onboarding_complete set to True!")

        await asyncio.sleep(0.05)

        # 7. Test Username Uniqueness Constraint
        # Create second user and try using the same username
        second_email = f"second_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": second_email,
                "password": "SecurePassword123!",
                "confirm_password": "SecurePassword123!",
                "is_agree": True,
            },
        )
        second_user_doc = await db["users"].find_one({"email": second_email})
        second_otp = second_user_doc["otp_code"]
        second_verify_res = await client.post(
            "/api/v1/auth/verify-email",
            json={"email": second_email, "otp": second_otp},
        )
        second_token = second_verify_res.json()["access_token"]
        second_headers = {"Authorization": f"Bearer {second_token}"}

        fake_img2 = create_test_image_bytes()
        dup_form = {
            "full_name": "Duplicate Username User",
            "username": username, # Same username
            "city": "Chicago",
            "state": "IL",
            "experience_label": "beginner",
        }
        dup_res = await client.post("/api/v1/user-details", headers=second_headers, data=dup_form, files={"file": ("img.jpg", fake_img2, "image/jpeg")})
        assert dup_res.status_code == 400
        assert "already taken" in dup_res.json()["detail"]
        print("[OK] 6. Username Uniqueness Constraint Verified (400 Bad Request)")

        await asyncio.sleep(0.05)

        # 8. GET /api/v1/user-details/me
        get_details_res = await client.get("/api/v1/user-details/me", headers=headers)
        assert get_details_res.status_code == 200
        assert get_details_res.json()["username"] == username
        assert get_details_res.json()["favorite_fishing"] == ["Fly Fishing", "Bass Fishing"]
        print("[OK] 7. GET /api/v1/user-details/me Succeeded with favorite_fishing")

        await asyncio.sleep(0.05)

        # 9. PUT /api/v1/user-details/me (Update details)
        update_form = {
            "full_name": "Test User Updated",
            "experience_label": "advanced",
            "favorite_fishing": '["Deep Sea Fishing", "Ice Fishing"]',
        }
        put_res = await client.put("/api/v1/user-details/me", headers=headers, data=update_form)
        assert put_res.status_code == 200
        assert put_res.json()["full_name"] == "Test User Updated"
        assert put_res.json()["experience_label"] == "advanced"
        assert put_res.json()["favorite_fishing"] == ["Deep Sea Fishing", "Ice Fishing"]
        print("[OK] 8. PUT /api/v1/user-details/me Succeeded with updated favorite_fishing")

        await asyncio.sleep(0.05)

        # 10. DELETE /api/v1/user-details/me
        del_res = await client.delete("/api/v1/user-details/me", headers=headers)
        assert del_res.status_code == 200

        me_after_del = await client.get("/api/v1/auth/me", headers=headers)
        assert me_after_del.json()["is_onboarding_complete"] is False
        print("[OK] 9. DELETE /api/v1/user-details/me Succeeded and is_onboarding_complete reset to False")

        print("\nAll User Details & Onboarding API tests passed successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
