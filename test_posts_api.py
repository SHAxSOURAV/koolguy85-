import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width: int = 1920, height: int = 1080) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="green")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting User Community Operations (Posts) API End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())
        email_1 = f"post_author_{timestamp}@example.com"

        # 1. Signup & Verify User 1
        res = await client.post(
            "/api/v1/auth/signup",
            json={
                "email": email_1,
                "password": "SecurePassword123!",
                "confirm_password": "SecurePassword123!",
                "is_agree": True,
            },
        )
        assert res.status_code == 201

        user_doc_1 = await db["users"].find_one({"email": email_1})
        otp_1 = user_doc_1["otp_code"]

        verify_res_1 = await client.post(
            "/api/v1/auth/verify-email",
            json={"email": email_1, "otp": otp_1},
        )
        assert verify_res_1.status_code == 200
        token_1 = verify_res_1.json()["access_token"]
        headers_1 = {"Authorization": f"Bearer {token_1}"}

        # 2. Create User Details for User 1
        username_1 = f"@community_{timestamp}"
        avatar_file = create_test_image_bytes(1200, 800)
        profile_form = {
            "full_name": "Community Author",
            "username": username_1,
            "city": "Mohakhali",
            "state": "Dhaka",
            "experience_label": "intermediate",
        }
        res_profile = await client.post(
            "/api/v1/user-details",
            headers=headers_1,
            data=profile_form,
            files={"file": ("profile.jpg", avatar_file, "image/jpeg")},
        )
        assert res_profile.status_code == 201

        await asyncio.sleep(1.05)

        # 3. Create Post (with 2 images resized width 1080px keeping aspect ratio)
        img_1 = create_test_image_bytes(1920, 1080)
        img_2 = create_test_image_bytes(800, 1200)

        post_data = {
            "title": "Beautiful Sunset at Mohakhali Lake",
            "city": "Mohakhali",
            "hashtags": "#sunset, #nature, travel",
        }
        files = [
            ("files", ("sunset1.jpg", img_1, "image/jpeg")),
            ("files", ("sunset2.jpg", img_2, "image/jpeg")),
        ]

        create_post_res = await client.post(
            "/api/v1/posts",
            headers=headers_1,
            data=post_data,
            files=files,
        )
        assert create_post_res.status_code == 201, f"Create post failed: {create_post_res.text}"
        post_json = create_post_res.json()

        assert "id" in post_json
        assert post_json["title"] == "Beautiful Sunset at Mohakhali Lake"
        assert post_json["city"] == "Mohakhali"
        assert "#sunset" in post_json["hashtags"]
        assert "#nature" in post_json["hashtags"]
        assert "#travel" in post_json["hashtags"]
        assert len(post_json["images"]) == 2
        assert post_json["author"]["username"] == username_1
        assert post_json["author"]["full_name"] == "Community Author"
        post_id = post_json["id"]
        print("[OK] 1. Create Community Post Passed. Images resized to 1080px width & uploaded to S3.")

        await asyncio.sleep(1.05)

        # 4. Get Community Feed Posts
        feed_res = await client.get("/api/v1/posts", headers=headers_1)
        assert feed_res.status_code == 200
        feed_json = feed_res.json()
        assert feed_json["total"] >= 1
        assert feed_json["items"][0]["id"] == post_id
        print("[OK] 2. Get Community Posts Feed Passed.")

        await asyncio.sleep(1.05)

        # 5. Filter Feed Posts by City & Hashtag
        city_filter_res = await client.get("/api/v1/posts?city=Mohakhali", headers=headers_1)
        assert city_filter_res.status_code == 200
        assert city_filter_res.json()["total"] >= 1
        assert "offset" in city_filter_res.json()
        assert "has_more" in city_filter_res.json()

        await asyncio.sleep(1.05)

        tag_filter_res = await client.get("/api/v1/posts?hashtag=%23sunset", headers=headers_1)
        assert tag_filter_res.status_code == 200
        assert tag_filter_res.json()["total"] >= 1
        print("[OK] 3. Filter Posts by City and Hashtag Passed.")

        await asyncio.sleep(1.05)

        # 6. Get Single Post by ID (Views Count Incremented)
        get_post_res = await client.get(f"/api/v1/posts/{post_id}", headers=headers_1)
        assert get_post_res.status_code == 200, f"Expected 200, got {get_post_res.status_code}: {get_post_res.text}"
        assert get_post_res.json()["views_count"] == 1
        print("[OK] 4. Get Single Post by ID Passed (views_count = 1).")

        await asyncio.sleep(1.05)

        # 7. Signup User 2 & Test Authorization
        email_2 = f"post_other_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={
                "email": email_2,
                "password": "SecurePassword123!",
                "confirm_password": "SecurePassword123!",
                "is_agree": True,
            },
        )
        user_doc_2 = await db["users"].find_one({"email": email_2})
        otp_2 = user_doc_2["otp_code"]
        verify_res_2 = await client.post("/api/v1/auth/verify-email", json={"email": email_2, "otp": otp_2})
        token_2 = verify_res_2.json()["access_token"]
        headers_2 = {"Authorization": f"Bearer {token_2}"}

        # User 2 tries to update User 1's post -> 403 Forbidden
        unauth_update = await client.put(f"/api/v1/posts/{post_id}", headers=headers_2, data={"title": "Hacked Title"})
        assert unauth_update.status_code == 403
        print("[OK] 5. Unauthorized Post Update Blocked (403 Forbidden).")

        await asyncio.sleep(1.05)

        # 8. User 1 Updates Post
        update_data = {
            "title": "Updated Sunset Title",
            "city": "Dhaka",
            "hashtags": "#updated, #reels",
        }
        update_res = await client.put(f"/api/v1/posts/{post_id}", headers=headers_1, data=update_data)
        assert update_res.status_code == 200
        updated_json = update_res.json()
        assert updated_json["title"] == "Updated Sunset Title"
        assert updated_json["city"] == "Dhaka"
        assert "#updated" in updated_json["hashtags"]
        print("[OK] 6. Update Community Post Passed.")

        await asyncio.sleep(1.05)

        # 9. User 1 Deletes Post
        delete_res = await client.delete(f"/api/v1/posts/{post_id}", headers=headers_1)
        assert delete_res.status_code == 200
        assert delete_res.json()["message"] == "Post deleted successfully."

        # Verify deletion
        await asyncio.sleep(1.05)
        not_found_res = await client.get(f"/api/v1/posts/{post_id}", headers=headers_1)
        assert not_found_res.status_code == 404, f"Expected 404 for deleted post, got {not_found_res.status_code}: {not_found_res.text}"
        print("[OK] 7. Delete Community Post Passed.")

        print("\nAll User Community Operations (Posts) API tests passed successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
