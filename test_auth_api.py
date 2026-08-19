import asyncio
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


async def run_tests():
    # Force refresh DB indexes and admin user
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Reel Circle API End-to-End Tests ---\n")

        # Test 1: Health Check
        res = await client.get("/")
        assert res.status_code == 200
        health_data = res.json()
        assert health_data["message"] == "Reel Circle api is running"
        print("[OK] Health Check Passed:", health_data)

        test_email = f"mongo_user_{int(asyncio.get_event_loop().time())}@example.com"
        db = get_db()

        # Test 1.5: POST /api/v1/auth/signup validation (is_agree=False and missing fields)
        res_disagree = await client.post("/api/v1/auth/signup", json={"email": test_email, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": False})
        assert res_disagree.status_code in [400, 422], f"Expected validation failure for is_agree=False: {res_disagree.text}"

        res_missing_email = await client.post("/api/v1/auth/signup", json={"password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_missing_email.status_code == 422, f"Expected 422 for missing email: {res_missing_email.text}"

        res_missing_agree = await client.post("/api/v1/auth/signup", json={"email": test_email, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!"})
        assert res_missing_agree.status_code == 422, f"Expected 422 for missing is_agree: {res_missing_agree.text}"

        # Test 2: POST /api/v1/auth/signup (Standard User Signup)
        signup_payload = {
            "email": test_email,
            "password": "SecurePassword123!",
            "confirm_password": "SecurePassword123!",
            "is_agree": True,
        }
        res = await client.post("/api/v1/auth/signup", json=signup_payload)
        assert res.status_code == 201, f"Signup failed: {res.text}"
        signup_data = res.json()
        assert signup_data["data"]["email"] == test_email
        print("[OK] 1. Signup & Validation Checks Passed. Response:", signup_data)

        await asyncio.sleep(0.05)

        # Test 3: POST /api/v1/auth/signup (Unverified User Re-Signup)
        resignup_payload = {
            "email": test_email,
            "password": "NewSecurePassword123!",
            "confirm_password": "NewSecurePassword123!",
            "is_agree": True,
        }
        res = await client.post("/api/v1/auth/signup", json=resignup_payload)
        assert res.status_code == 201, f"Re-signup failed: {res.text}"
        resignup_data = res.json()
        assert resignup_data["data"]["email"] == test_email
        print("[OK] 2. Unverified Re-signup Passed. Response:", resignup_data)

        await asyncio.sleep(0.05)

        # Test 4: POST /api/v1/auth/resend-otp
        res = await client.post("/api/v1/auth/resend-otp", json={"email": test_email})
        assert res.status_code == 200, f"Resend OTP failed: {res.text}"
        resend_data = res.json()
        assert resend_data["data"]["email"] == test_email

        # Fetch generated OTP from DB for test verification
        user_doc = await db["users"].find_one({"email": test_email})
        otp3 = user_doc.get("otp_code")
        print("[OK] 3. Resend OTP Passed. OTP code retrieved from DB:", otp3)

        await asyncio.sleep(0.05)

        # Test 5: POST /api/v1/auth/verify-email (With optional OneSignal ID)
        verify_payload = {
            "email": test_email,
            "otp": otp3,
            "onesignal_id": "0e2ccbfa-6ff5-4de4-b7b8-cc00013f4148",
        }
        res = await client.post("/api/v1/auth/verify-email", json=verify_payload)
        assert res.status_code == 200, f"Verify email failed: {res.text}"
        tokens = res.json()
        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]
        assert tokens["user"]["onesignal_id"] == "0e2ccbfa-6ff5-4de4-b7b8-cc00013f4148"
        assert tokens["user"]["is_verified"] is True
        print("[OK] 4. Verify Email Passed. Access Token obtained.")

        await asyncio.sleep(0.05)

        # Test 6: POST /api/v1/auth/signin (With optional OneSignal ID)
        signin_payload = {
            "email": test_email,
            "password": "NewSecurePassword123!",
            "onesignal_id": "onesignal-updated-player-id",
        }
        res = await client.post("/api/v1/auth/signin", json=signin_payload)
        assert res.status_code == 200, f"Signin failed: {res.text}"
        tokens = res.json()
        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]
        assert tokens["user"]["onesignal_id"] == "onesignal-updated-player-id"
        print("[OK] 5. Signin Passed. Verified OneSignal ID updated.")

        await asyncio.sleep(0.05)

        # Test 7: GET /api/v1/auth/me
        headers = {"Authorization": f"Bearer {access_token}"}
        res = await client.get("/api/v1/auth/me", headers=headers)
        assert res.status_code == 200, f"Get me failed: {res.text}"
        user_info = res.json()
        assert user_info["email"] == test_email
        print("[OK] 6. GET /api/v1/auth/me Passed:", user_info["email"])

        await asyncio.sleep(0.05)

        # Test 8: POST /api/v1/auth/change-password
        change_pwd_payload = {
            "old_password": "NewSecurePassword123!",
            "new_password": "ChangedPassword123!",
            "confirm_new_password": "ChangedPassword123!",
        }
        res = await client.post("/api/v1/auth/change-password", json=change_pwd_payload, headers=headers)
        assert res.status_code == 200, f"Change password failed: {res.text}"
        print("[OK] 7. Change Password Passed.")

        await asyncio.sleep(0.05)

        # Test 9: Signin with new password
        signin_payload["password"] = "ChangedPassword123!"
        res = await client.post("/api/v1/auth/signin", json=signin_payload)
        assert res.status_code == 200, f"Signin with new password failed: {res.text}"
        access_token = res.json()["access_token"]
        refresh_token = res.json()["refresh_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        await asyncio.sleep(0.05)

        # Test 10: POST /api/v1/auth/refresh
        res = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert res.status_code == 200, f"Refresh token failed: {res.text}"
        new_tokens = res.json()
        new_access_token = new_tokens["access_token"]
        new_refresh_token = new_tokens["refresh_token"]
        print("[OK] 8. POST /api/v1/auth/refresh Passed.")

        await asyncio.sleep(0.05)

        # Test 11: POST /api/v1/auth/signout
        res = await client.post("/api/v1/auth/signout", headers={"Authorization": f"Bearer {new_access_token}"})
        assert res.status_code == 200, f"Signout failed: {res.text}"

        await asyncio.sleep(0.05)

        # Ensure revoked token fails
        res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access_token}"})
        assert res.status_code == 401
        print("[OK] 9. Signout & Token Revocation Passed.")

        await asyncio.sleep(0.05)

        # Test 12: POST /api/v1/auth/forgot-password & POST /api/v1/auth/reset-password
        res_forgot_nonexistent = await client.post("/api/v1/auth/forgot-password", json={"email": "nonexistent_email_12345@yopmail.com"})
        assert res_forgot_nonexistent.status_code == 404
        assert "Account not found" in res_forgot_nonexistent.json()["detail"]

        res_forgot = await client.post("/api/v1/auth/forgot-password", json={"email": test_email})
        assert res_forgot.status_code == 200

        user_doc = await db["users"].find_one({"email": test_email})
        reset_otp = user_doc.get("reset_otp_code")

        await asyncio.sleep(0.05)

        reset_payload = {
            "email": test_email,
            "otp": reset_otp,
            "new_password": "ResetPassword123!",
            "confirm_new_password": "ResetPassword123!",
        }
        res_reset = await client.post("/api/v1/auth/reset-password", json=reset_payload)
        assert res_reset.status_code == 200, f"Reset password failed: {res_reset.text}"
        reset_tokens = res_reset.json()
        assert "access_token" in reset_tokens
        assert "refresh_token" in reset_tokens
        assert reset_tokens["user"]["email"] == test_email
        print("[OK] 10. Forgot Password & Reset Password (Tokens Returned) Passed.")

        await asyncio.sleep(0.05)

        # Test 13: Admin Authentication & Admin Creation (with a@yopmail.com / Secure123@)
        res = await client.post("/api/v1/auth/signin", json={"email": "a@yopmail.com", "password": "Secure123@"})
        assert res.status_code == 200, f"Admin signin failed: {res.text}"
        admin_token = res.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        await asyncio.sleep(0.05)

        new_admin_email = f"admin_{int(asyncio.get_event_loop().time())}@example.com"
        create_admin_payload = {
            "email": new_admin_email,
            "password": "SuperAdminPass123!",
            "confirm_password": "SuperAdminPass123!",
        }
        res = await client.post("/api/v1/auth/admin/create-admin", json=create_admin_payload, headers=admin_headers)
        assert res.status_code == 201, f"Create admin failed: {res.text}"
        print("[OK] 11. Admin Creation by Admin (a@yopmail.com) Passed.")

        await asyncio.sleep(0.05)

        # Test 14: DELETE /api/v1/auth/me
        res = await client.post("/api/v1/auth/signin", json={"email": test_email, "password": "ResetPassword123!"})
        assert res.status_code == 200
        user_access_token = res.json()["access_token"]

        await asyncio.sleep(1.05)

        res = await client.request("DELETE", "/api/v1/auth/me", headers={"Authorization": f"Bearer {user_access_token}"}, json={"password": "ResetPassword123!"})
        assert res.status_code == 200, f"Delete me failed: {res.text}"
        print("[OK] 12. DELETE /api/v1/auth/me Passed.")

        print("\nAll Reel Circle API tests completed successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
