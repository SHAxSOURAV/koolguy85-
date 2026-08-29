import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_avatar() -> io.BytesIO:
    img = Image.new("RGB", (200, 200), color="purple")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Admin Profile Management End-to-End Tests ---\n")

        db = get_db()

        # 1. Admin Signin
        admin_login = await client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "Secure123@"},
        )
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        print("[OK] 1. Admin authenticated.")

        await asyncio.sleep(1.05)

        # 2. Get Admin Profile: GET /api/v1/admin/profile
        profile_res = await client.get("/api/v1/admin/profile", headers=admin_headers)
        assert profile_res.status_code == 200
        profile = profile_res.json()
        assert profile["email"] == "a@yopmail.com"
        assert profile["role"] == "Admin"
        assert "initials" in profile
        print(f"[OK] 2. GET /api/v1/admin/profile verified (Name: {profile['full_name']}, Email: {profile['email']}, Initials: {profile['initials']}).")

        await asyncio.sleep(1.05)

        # 3. Update Admin Profile: PATCH /api/v1/admin/profile
        update_res = await client.patch(
            "/api/v1/admin/profile",
            headers=admin_headers,
            data={
                "full_name": "Roberts Junior",
                "phone_number": "+1 919 555 0194",
            },
            files={"file": ("roberts_avatar.jpg", create_test_avatar(), "image/jpeg")},
        )
        assert update_res.status_code == 200
        updated = update_res.json()
        assert updated["full_name"] == "Roberts Junior"
        assert updated["phone_number"] == "+1 919 555 0194"
        assert updated["initials"] == "RJ"
        assert updated["profile_picture"] is not None
        print(f"[OK] 3. PATCH /api/v1/admin/profile verified (Full Name: {updated['full_name']}, Phone: {updated['phone_number']}, Initials: {updated['initials']}).")

        await asyncio.sleep(1.05)

        # 4. Update Password (Validation failures)
        bad_cur_res = await client.patch(
            "/api/v1/admin/profile/password",
            headers=admin_headers,
            json={
                "current_password": "WrongPassword123!",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "NewSecurePassword123!",
            },
        )
        assert bad_cur_res.status_code == 400
        assert "Current password is incorrect" in bad_cur_res.json()["detail"]
        print("[OK] 4a. Verified: Rejection on incorrect current password.")

        mismatch_res = await client.patch(
            "/api/v1/admin/profile/password",
            headers=admin_headers,
            json={
                "current_password": "Secure123@",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "DifferentPassword123!",
            },
        )
        assert mismatch_res.status_code == 422
        print("[OK] 4b. Verified: Validation error on password mismatch.")

        await asyncio.sleep(1.05)

        # 5. Successful Password Update: PATCH /api/v1/admin/profile/password
        success_pwd_res = await client.patch(
            "/api/v1/admin/profile/password",
            headers=admin_headers,
            json={
                "current_password": "Secure123@",
                "new_password": "NewAdminPassword123!",
                "confirm_password": "NewAdminPassword123!",
            },
        )
        assert success_pwd_res.status_code == 200
        assert "Password updated successfully" in success_pwd_res.json()["message"]
        print("[OK] 5a. Password updated successfully.")

        await asyncio.sleep(1.05)

        # Verify signin with new password
        new_login = await client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "NewAdminPassword123!"},
        )
        assert new_login.status_code == 200
        new_admin_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
        print("[OK] 5b. Verified: Signed in with new password successfully.")

        await asyncio.sleep(1.05)

        # Restore original password for test consistency
        restore_res = await client.patch(
            "/api/v1/admin/profile/password",
            headers=new_admin_headers,
            json={
                "current_password": "NewAdminPassword123!",
                "new_password": "Secure123@",
                "confirm_password": "Secure123@",
            },
        )
        assert restore_res.status_code == 200
        print("[OK] 6. Original password restored.")

        print("\nAll Admin Profile Management Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
