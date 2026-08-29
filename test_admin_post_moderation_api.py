import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image() -> io.BytesIO:
    img = Image.new("RGB", (300, 300), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Admin Post Moderation End-to-End Tests ---\n")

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

        # 2. Setup User A (Post Author: Emily Carter)
        email_a = f"author_emily_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_a, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        ua_doc = await db["users"].find_one({"email": email_a})
        await client.post("/api/v1/auth/verify-email", json={"email": email_a, "otp": ua_doc["otp_code"]})
        login_a = await client.post("/api/v1/auth/signin", json={"email": email_a, "password": "SecurePassword123!"})
        headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}
        author_id = str(ua_doc["_id"])

        await client.post(
            "/api/v1/user-details",
            headers=headers_a,
            data={"full_name": "Emily Carter", "username": f"@emily_{timestamp}", "city": "Austin", "state": "TX", "experience_label": "intermediate"},
            files={"file": ("emily.jpg", create_test_image(), "image/jpeg")},
        )

        await asyncio.sleep(1.05)

        # 3. Setup User B (Reporter: Aline Miller)
        email_b = f"reporter_aline_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_b, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        ub_doc = await db["users"].find_one({"email": email_b})
        await client.post("/api/v1/auth/verify-email", json={"email": email_b, "otp": ub_doc["otp_code"]})
        login_b = await client.post("/api/v1/auth/signin", json={"email": email_b, "password": "SecurePassword123!"})
        headers_b = {"Authorization": f"Bearer {login_b.json()['access_token']}"}

        await client.post(
            "/api/v1/user-details",
            headers=headers_b,
            data={"full_name": "Aline Miller", "username": f"@aline_{timestamp}", "city": "Dallas", "state": "TX", "experience_label": "beginner"},
            files={"file": ("aline.jpg", create_test_image(), "image/jpeg")},
        )
        print("[OK] 2. User A (Author: Emily Carter) and User B (Reporter: Aline Miller) registered.")

        await asyncio.sleep(1.05)

        # 4. User A creates a post
        post_res = await client.post(
            "/api/v1/posts",
            headers=headers_a,
            data={"title": "It's a perfect day to spend time here! The sky is clear, the breeze is gentle..."},
            files={"images": ("lake.jpg", create_test_image(), "image/jpeg")},
        )
        assert post_res.status_code == 201
        post_id = post_res.json()["id"]
        print(f"[OK] 3. Post created by Author (ID: {post_id}).")

        await asyncio.sleep(1.05)

        # 5. User B reports the post
        report_res = await client.post(
            f"/api/v1/posts/{post_id}/report",
            headers=headers_b,
            json={
                "reason": "Inappropriate Content",
                "description": "Contains guideline-violating content on the public lake.",
            },
        )
        assert report_res.status_code == 201
        report_id = report_res.json()["report_id"]
        print(f"[OK] 4. Post reported by User B (Report ID: {report_id}).")

        await asyncio.sleep(1.05)

        # 6. Admin GET /api/v1/admin/posts/reported (List Reported Posts)
        rep_list_res = await client.get("/api/v1/admin/posts/reported?status=pending", headers=admin_headers)
        assert rep_list_res.status_code == 200
        rep_list = rep_list_res.json()
        assert rep_list["total"] >= 1
        assert "offset" in rep_list
        assert "has_more" in rep_list

        matching = [item for item in rep_list["items"] if item["id"] == report_id]
        assert len(matching) == 1
        rep_item = matching[0]
        assert rep_item["report_type"] == "Inappropriate Content"
        assert rep_item["reporter_name"] == "Aline Miller"
        assert rep_item["post_owner_name"] == "Emily Carter"
        assert rep_item["status"] == "Pending"
        assert "reported_on" in rep_item
        print(f"[OK] 5. GET /api/v1/admin/posts/reported verified (Columns: {rep_item['post_title'][:30]}..., Reporter: {rep_item['reporter_name']}, Type: {rep_item['report_type']}, Status: {rep_item['status']}).")

        await asyncio.sleep(1.05)

        # 7. Admin GET /api/v1/admin/posts/reported/{id} (Eye Button Details)
        rep_detail_res = await client.get(f"/api/v1/admin/posts/reported/{report_id}", headers=admin_headers)
        assert rep_detail_res.status_code == 200
        detail_json = rep_detail_res.json()
        assert detail_json["report"]["id"] == report_id
        assert detail_json["post_details"]["id"] == post_id
        print("[OK] 6. GET /api/v1/admin/posts/reported/{id} single details verified.")

        await asyncio.sleep(1.05)

        # 8. Admin Hides Post: PATCH /api/v1/admin/posts/reported/{report_id}/hide-post
        hide_res = await client.patch(
            f"/api/v1/admin/posts/reported/{report_id}/hide-post",
            headers=admin_headers,
            json={"is_hidden": True, "reason": "Hidden during investigation"},
        )
        assert hide_res.status_code == 200
        assert hide_res.json()["is_hidden"] is True
        print("[OK] 7a. Post hidden by admin (PATCH /hide-post).")

        await asyncio.sleep(1.05)

        # Test Visibility: Author User A CAN see it in their feed
        feed_a = await client.get("/api/v1/posts", headers=headers_a)
        assert feed_a.status_code == 200
        assert any(p["id"] == post_id for p in feed_a.json()["items"])
        print("[OK] 7b. Verified: Author (User A) CAN still see their own hidden post in their feed.")

        await asyncio.sleep(1.05)

        # Test Visibility: Other User B CANNOT see it in their feed
        feed_b = await client.get("/api/v1/posts", headers=headers_b)
        assert feed_b.status_code == 200
        assert not any(p["id"] == post_id for p in feed_b.json()["items"])
        print("[OK] 7c. Verified: Other users (User B) CANNOT see the hidden post in their feed.")

        await asyncio.sleep(1.05)

        # 9. Admin Bans Author for 7 Days: PATCH /api/v1/admin/posts/reported/{report_id}/ban-user
        ban_res = await client.patch(
            f"/api/v1/admin/posts/reported/{report_id}/ban-user",
            headers=admin_headers,
            json={"days": 7, "reason": "Repeated inappropriate content violation"},
        )
        assert ban_res.status_code == 200
        assert ban_res.json()["is_blocked"] is True
        assert ban_res.json()["blocked_days"] == 7
        print("[OK] 8a. Post author banned for 7 days by admin.")

        await asyncio.sleep(1.05)

        # Blocked author tries to sign in -> 403 Forbidden with suspension duration & reason
        blocked_signin = await client.post(
            "/api/v1/auth/signin",
            json={"email": email_a, "password": "SecurePassword123!"},
        )
        assert blocked_signin.status_code == 403
        assert "suspended until" in blocked_signin.json()["detail"]
        assert "Repeated inappropriate content violation" in blocked_signin.json()["detail"]
        print(f"[OK] 8b. Blocked author signin rejected with detail: {blocked_signin.json()['detail']}")

        await asyncio.sleep(1.05)

        # 10. Admin Deletes Post: PATCH /api/v1/admin/posts/reported/{report_id}/delete-post
        del_res = await client.patch(
            f"/api/v1/admin/posts/reported/{report_id}/delete-post",
            headers=admin_headers,
            json={"reason": "Content violates safety policy"},
        )
        assert del_res.status_code == 200
        assert del_res.json()["is_deleted"] is True
        print("[OK] 9a. Post deleted by admin (PATCH /delete-post).")

        await asyncio.sleep(1.05)

        # Verify deleted post is completely gone from all feeds
        feed_after_del = await client.get("/api/v1/posts", headers=headers_b)
        assert feed_after_del.status_code == 200
        assert not any(p["id"] == post_id for p in feed_after_del.json()["items"])

        post_lookup = await client.get(f"/api/v1/posts/{post_id}", headers=headers_b)
        assert post_lookup.status_code == 404
        print("[OK] 9b. Deleted post excluded from all feeds & returns 404.")

        await asyncio.sleep(1.05)

        # 11. Admin Resolves Report Directly: PATCH /api/v1/admin/posts/reported/{report_id}/status
        resolve_res = await client.patch(
            f"/api/v1/admin/posts/reported/{report_id}/status",
            headers=admin_headers,
            json={"status": "resolved", "action_taken": "Investigation closed."},
        )
        assert resolve_res.status_code == 200
        assert resolve_res.json()["status"] == "Resolved"
        print("[OK] 10. Admin resolved report status.")

        print("\nAll Admin Post Moderation End-to-End Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
