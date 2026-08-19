import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image() -> io.BytesIO:
    img = Image.new("RGB", (800, 600), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting User Profile Flow End-to-End Tests ---")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())
        email = f"profileuser_{timestamp}@example.com"

        # 1. Signup & Signin
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        user_doc = await db["users"].find_one({"email": email})
        await client.post("/api/v1/auth/verify-email", json={"email": email, "otp": user_doc["otp_code"]})
        
        login_res = await client.post("/api/v1/auth/signin", json={"email": email, "password": "SecurePassword123!"})
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[OK] User registered and logged in successfully.")

        # Onboard user details
        username = f"@puser_{timestamp}"
        img_buf = create_test_image()
        onboard_res = await client.post(
            "/api/v1/user-details",
            headers=headers,
            data={
                "full_name": "Profile Flow Tester",
                "username": username,
                "city": "Dhaka",
                "state": "Dhaka",
                "experience_label": "intermediate",
            },
            files={"file": ("profile.jpg", img_buf.getvalue(), "image/jpeg")},
        )
        assert onboard_res.status_code == 201, f"Onboarding failed: {onboard_res.text}"
        print("[OK] User onboarding completed.")

        await asyncio.sleep(1.05)

        # 2. GET /api/v1/profile/user-profile-view-count
        prof_res = await client.get("/api/v1/profile/user-profile-view-count", headers=headers)
        assert prof_res.status_code == 200, f"Profile view count failed: {prof_res.text}"
        p_json = prof_res.json()
        print(f"DEBUG p_json: {p_json}, expected username: {username}")
        assert p_json["username"] == username
        assert p_json["full_name"] == "Profile Flow Tester"
        assert "profile_picture" in p_json
        assert "followers_count" in p_json
        assert "total_post_count" in p_json
        assert "total_reaction_count" in p_json
        print(f"[OK] 1. GET /api/v1/profile/user-profile-view-count Verified: {p_json}")

        await asyncio.sleep(1.05)

        # 3. Create Community Post via POST /api/v1/posts
        post_img = create_test_image()
        create_res = await client.post(
            "/api/v1/posts",
            headers=headers,
            data={
                "title": "My Profile Flow Test Post",
                "city": "Dhaka",
                "hashtags": "#flow, #profile",
            },
            files=[("files", ("fish.jpg", post_img.getvalue(), "image/jpeg"))],
        )
        assert create_res.status_code == 201, f"Create post failed: {create_res.text}"
        post_id = create_res.json()["id"]
        print(f"[OK] 2. POST /api/v1/posts (Create Community Post) Verified (ID: {post_id}).")

        await asyncio.sleep(1.05)

        # React & Share post to verify stats calculation
        await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=love", headers=headers)
        await client.post(f"/api/v1/posts/{post_id}/share")

        await asyncio.sleep(1.05)

        # 4. GET /api/v1/profile/posts (Paginated)
        get_posts_res = await client.get("/api/v1/profile/posts?page=1&size=10", headers=headers)
        assert get_posts_res.status_code == 200, f"Get posts failed: {get_posts_res.text}"
        gp_json = get_posts_res.json()
        assert gp_json["total"] >= 1
        assert "offset" in gp_json
        assert "has_more" in gp_json
        first_item = gp_json["items"][0]
        assert "reaction_count" in first_item
        assert "top_3_reactions" in first_item
        assert "comment_count" in first_item
        assert "share_count" in first_item
        assert first_item["share_count"] >= 1
        assert "love" in first_item["top_3_reactions"]
        print(f"[OK] 3. GET /api/v1/profile/posts Paginated Verified (top_3_reactions={first_item['top_3_reactions']}, reaction_count={first_item['reaction_count']}).")

        await asyncio.sleep(1.05)

        # 5. PUT /api/v1/posts/{post_id} (Update Community Post)
        update_res = await client.put(
            f"/api/v1/posts/{post_id}",
            headers=headers,
            data={"title": "Updated Title for Profile Flow Post"},
        )
        assert update_res.status_code == 200, f"Update post failed: {update_res.text}"
        assert update_res.json()["title"] == "Updated Title for Profile Flow Post"
        print("[OK] 4. PUT /api/v1/posts/{post_id} Verified.")

        await asyncio.sleep(1.05)

        # 6. DELETE /api/v1/posts/{post_id} (Delete Community Post)
        del_res = await client.delete(f"/api/v1/posts/{post_id}", headers=headers)
        assert del_res.status_code == 200, f"Delete post failed: {del_res.text}"
        print("[OK] 5. DELETE /api/v1/posts/{post_id} Verified.")

        print("\nAll User Profile Flow Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
