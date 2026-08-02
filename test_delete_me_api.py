import asyncio
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Delete Me Password Verification End-to-End Test ---")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())
        email = f"deleteuser_{timestamp}@example.com"
        password = "SecurePassword123!"

        # 1. Signup & Signin
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": password, "confirm_password": password, "is_agree": True},
        )
        user_doc = await db["users"].find_one({"email": email})
        await client.post("/api/v1/auth/verify-email", json={"email": email, "otp": user_doc["otp_code"]})
        
        login_res = await client.post("/api/v1/auth/signin", json={"email": email, "password": password})
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[OK] User registered and logged in.")

        await asyncio.sleep(1.05)

        # 2. Try deleting account with WRONG password
        wrong_del_res = await client.request(
            "DELETE",
            "/api/v1/auth/me",
            headers=headers,
            json={"password": "WrongPassword999!"},
        )
        assert wrong_del_res.status_code == 400, f"Expected 400 for wrong password, got {wrong_del_res.status_code}: {wrong_del_res.text}"
        assert "Incorrect password" in wrong_del_res.text
        print("[OK] DELETE /api/v1/auth/me rejected wrong password (HTTP 400).")

        await asyncio.sleep(1.05)

        # 3. Delete account with CORRECT password
        correct_del_res = await client.request(
            "DELETE",
            "/api/v1/auth/me",
            headers=headers,
            json={"password": password},
        )
        assert correct_del_res.status_code == 200, f"Expected 200 for correct password, got {correct_del_res.status_code}: {correct_del_res.text}"
        assert "deleted successfully" in correct_del_res.text
        print("[OK] DELETE /api/v1/auth/me verified correct password and deleted account successfully.")

        # 4. Verify user is removed from db
        deleted_user = await db["users"].find_one({"email": email})
        assert deleted_user is None
        print("[OK] Database verification confirmed user was permanently deleted.")

        print("\nAll Delete Me Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
