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
        print("\n--- Starting User Buddy Operation Flow End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # Signup User A
        email_a = f"buddy_usera_{timestamp}@example.com"
        res_a = await client.post("/api/v1/auth/signup", json={"email": email_a, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_a.status_code == 201
        doc_a = await db["users"].find_one({"email": email_a})
        ver_a = await client.post("/api/v1/auth/verify-email", json={"email": email_a, "otp": doc_a["otp_code"]})
        headers_a = {"Authorization": f"Bearer {ver_a.json()['access_token']}"}
        user_a_id = ver_a.json()["user"]["id"]

        # Signup User B
        email_b = f"buddy_userb_{timestamp}@example.com"
        res_b = await client.post("/api/v1/auth/signup", json={"email": email_b, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_b.status_code == 201
        doc_b = await db["users"].find_one({"email": email_b})
        ver_b = await client.post("/api/v1/auth/verify-email", json={"email": email_b, "otp": doc_b["otp_code"]})
        headers_b = {"Authorization": f"Bearer {ver_b.json()['access_token']}"}
        user_b_id = ver_b.json()["user"]["id"]

        # Onboard User B
        img_b = create_test_image_bytes()
        form_b = {"full_name": "Buddy User B", "username": f"@buddy_b_{timestamp}", "city": "Miami", "state": "FL", "experience_label": "advanced"}
        await client.post("/api/v1/user-details", headers=headers_b, data=form_b, files={"file": ("avatar.jpg", img_b, "image/jpeg")})

        print("[OK] 1. Test users created & onboarded.")

        # 2. User A follows User B & User B follows User A (Mutual Follow -> Buddy Sync)
        await asyncio.sleep(1.05)
        follow_res_a = await client.post(f"/api/v1/users/{user_b_id}/follow", headers=headers_a)
        assert follow_res_a.status_code == 200
        assert follow_res_a.json()["is_following"] is True

        await asyncio.sleep(1.05)
        follow_res_b = await client.post(f"/api/v1/users/{user_a_id}/follow", headers=headers_b)
        assert follow_res_b.status_code == 200
        assert follow_res_b.json()["is_following"] is True
        print("[OK] 2. User A and User B mutually followed each other.")

        # 3. Check GET /api/v1/buddies/me for User A
        await asyncio.sleep(1.05)
        buddies_res = await client.get("/api/v1/buddies/me", headers=headers_a)
        assert buddies_res.status_code == 200
        buddies_data = buddies_res.json()
        assert buddies_data["total"] == 1
        assert "offset" in buddies_data
        assert "has_more" in buddies_data
        assert buddies_data["items"][0]["user_id"] == user_b_id
        assert buddies_data["items"][0]["full_name"] == "Buddy User B"
        print("[OK] 3. GET /api/v1/buddies/me verified (User B present with mapped details).")

        # 4. Check GET /api/v1/buddies/check/{target_user_id}
        await asyncio.sleep(1.05)
        check_res = await client.get(f"/api/v1/buddies/check/{user_b_id}", headers=headers_a)
        assert check_res.status_code == 200
        assert check_res.json()["is_buddy"] is True
        print("[OK] 4. GET /api/v1/buddies/check/{user_b_id} verified.")

        # 5. Delete buddy / Remove buddy via DELETE /api/v1/buddies/{user_b_id}
        await asyncio.sleep(1.05)
        del_buddy_res = await client.delete(f"/api/v1/buddies/{user_b_id}", headers=headers_a)
        assert del_buddy_res.status_code == 200
        print("[OK] 5. DELETE /api/v1/buddies/{user_b_id} executed.")

        # Verify buddy list is now empty
        await asyncio.sleep(1.05)
        buddies_after_del = await client.get("/api/v1/buddies/me", headers=headers_a)
        assert buddies_after_del.json()["total"] == 0
        print("[OK] 6. Buddy list empty after removal.")

        # 6. Re-follow & test block buddy removal
        await asyncio.sleep(1.05)
        await client.post(f"/api/v1/users/{user_b_id}/follow", headers=headers_a)
        await asyncio.sleep(1.05)
        buddies_re_follow = await client.get("/api/v1/buddies/me", headers=headers_a)
        assert buddies_re_follow.json()["total"] == 1

        # User A blocks User B
        await asyncio.sleep(1.05)
        block_res = await client.post(f"/api/v1/users/{user_b_id}/block", headers=headers_a)
        assert block_res.status_code == 200
        assert block_res.json()["is_blocked"] is True

        await asyncio.sleep(1.05)
        buddies_after_block = await client.get("/api/v1/buddies/me", headers=headers_a)
        assert buddies_after_block.json()["total"] == 0
        print("[OK] 7. User block automatically cleared buddy link.")

        print("\nAll User Buddy Operation Flow Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
