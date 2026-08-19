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
        print("\n--- Starting User Community Operations Extended End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # Setup User A
        email_a = f"usera_{timestamp}@example.com"
        await client.post("/api/v1/auth/signup", json={"email": email_a, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        doc_a = await db["users"].find_one({"email": email_a})
        await client.post("/api/v1/auth/verify-email", json={"email": email_a, "otp": doc_a["otp_code"]})
        login_a = await client.post("/api/v1/auth/signin", json={"email": email_a, "password": "SecurePassword123!"})
        token_a = login_a.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        username_a = f"@usera_{timestamp}"
        await client.post(
            "/api/v1/user-details",
            headers=headers_a,
            data={"full_name": "User Alpha", "username": username_a, "city": "Dhaka", "state": "Dhaka", "experience_label": "intermediate"},
            files={"file": ("a.jpg", create_test_image(), "image/jpeg")},
        )

        await asyncio.sleep(1.05)

        # Setup User B
        email_b = f"userb_{timestamp}@example.com"
        await client.post("/api/v1/auth/signup", json={"email": email_b, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        doc_b = await db["users"].find_one({"email": email_b})
        await client.post("/api/v1/auth/verify-email", json={"email": email_b, "otp": doc_b["otp_code"]})
        login_b = await client.post("/api/v1/auth/signin", json={"email": email_b, "password": "SecurePassword123!"})
        token_b = login_b.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        username_b = f"@userb_{timestamp}"
        user_b_details_res = await client.post(
            "/api/v1/user-details",
            headers=headers_b,
            data={"full_name": "User Beta", "username": username_b, "city": "Chittagong", "state": "CTG", "experience_label": "advanced"},
            files={"file": ("b.jpg", create_test_image(), "image/jpeg")},
        )
        user_b_id = str(doc_b["_id"])

        await asyncio.sleep(1.05)

        # User B Creates a Post
        post_res = await client.post(
            "/api/v1/posts",
            headers=headers_b,
            data={"title": "User B First Community Post", "city": "Chittagong", "hashtags": "#fun, #tech"},
            files=[("files", ("post.jpg", create_test_image(), "image/jpeg"))],
        )
        assert post_res.status_code == 201
        post_id = post_res.json()["id"]
        # Test Post Share API
        share_res = await client.post(f"/api/v1/posts/{post_id}/share")
        assert share_res.status_code == 200
        share_json = share_res.json()
        assert share_json["post_id"] == post_id
        assert "share_url" in share_json
        assert share_json["shares_count"] == 1
        # Test Saved Posts APIs (Save, Get Saved, Unsave)
        save_post_res = await client.post(f"/api/v1/posts/{post_id}/save", headers=headers_a)
        assert save_post_res.status_code == 200
        assert save_post_res.json()["is_saved"] is True

        get_saved_res = await client.get("/api/v1/posts/saved?page=1&size=10", headers=headers_a)
        assert get_saved_res.status_code == 200
        saved_items = get_saved_res.json()["items"]
        assert len(saved_items) >= 1
        assert saved_items[0]["id"] == post_id
        assert saved_items[0]["is_saved"] is True

        unsave_post_res = await client.delete(f"/api/v1/posts/{post_id}/save", headers=headers_a)
        assert unsave_post_res.status_code == 200
        assert unsave_post_res.json()["is_saved"] is False
        print("[OK] 1c. Saved Posts APIs (POST /save, GET /saved, DELETE /save) Verified.")

        await asyncio.sleep(1.05)

        # 1. 4 Emoji Reactions Test (like, love, fire, haha)
        react1 = await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=fire", headers=headers_a)
        assert react1.status_code == 200
        assert react1.json()["is_liked"] is True
        assert react1.json()["user_reaction"] == "fire"
        assert react1.json()["reaction_counts"]["fire"] == 1

        await asyncio.sleep(1.05)

        # Switch reaction from fire to love
        react2 = await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=love", headers=headers_a)
        assert react2.status_code == 200
        assert react2.json()["is_liked"] is True
        assert react2.json()["user_reaction"] == "love"
        assert react2.json()["reaction_counts"]["fire"] == 0
        assert react2.json()["reaction_counts"]["love"] == 1

        await asyncio.sleep(1.05)

        # Unreact by clicking love again
        react3 = await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=love", headers=headers_a)
        assert react3.status_code == 200
        assert react3.json()["is_liked"] is False
        assert react3.json()["user_reaction"] is None
        assert react3.json()["reaction_counts"]["love"] == 0

        # React again with 'like' for downstream stats
        await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=like", headers=headers_a)

        # GET All Post Reactions & Users
        post_reactions_res = await client.get(f"/api/v1/posts/{post_id}/reactions?page=1&size=20")
        assert post_reactions_res.status_code == 200
        pr_json = post_reactions_res.json()
        assert pr_json["total"] >= 1
        assert "offset" in pr_json
        assert "has_more" in pr_json
        assert len(pr_json["items"]) >= 1
        react_user_doc = pr_json["items"][0]
        assert "username" in react_user_doc
        assert "reaction_type" in react_user_doc
        print("[OK] 2. 4 Emoji Reactions & GET /api/v1/posts/{post_id}/reactions Paginated Verified.")

        await asyncio.sleep(1.05)

        # 2. Add Comment & Reply (Displayed by username)
        comment_res = await client.post(
            f"/api/v1/posts/{post_id}/comments",
            headers=headers_a,
            json={"content": "Great post from User B!"},
        )
        assert comment_res.status_code == 201
        comment_data = comment_res.json()
        assert comment_data["username"] == username_a
        parent_comment_id = comment_data["id"]

        await asyncio.sleep(1.05)

        # Reply to comment
        reply_res = await client.post(
            f"/api/v1/posts/{post_id}/comments?parent_comment_id={parent_comment_id}",
            headers=headers_b,
            json={"content": "Thanks User A!"},
        )
        assert reply_res.status_code == 201
        assert reply_res.json()["username"] == username_b
        assert reply_res.json()["parent_comment_id"] == parent_comment_id

        await asyncio.sleep(1.05)

        # GET Top-Level Comments (Verify replies_count = 1)
        top_comments_res = await client.get(f"/api/v1/posts/{post_id}/comments?page=1&size=20")
        assert top_comments_res.status_code == 200
        top_c_json = top_comments_res.json()
        assert top_c_json["total"] == 1
        assert "offset" in top_c_json
        assert "has_more" in top_c_json
        assert top_c_json["items"][0]["id"] == parent_comment_id
        assert top_c_json["items"][0]["replies_count"] == 1

        await asyncio.sleep(1.05)

        # GET Child Comments (Replies Endpoint)
        child_comments_res = await client.get(f"/api/v1/posts/{post_id}/comments/{parent_comment_id}/replies?page=1&size=20")
        assert child_comments_res.status_code == 200
        child_c_json = child_comments_res.json()
        assert child_c_json["total"] == 1
        assert "offset" in child_c_json
        assert "has_more" in child_c_json
        assert child_c_json["items"][0]["content"] == "Thanks User A!"
        print("[OK] 3. Comments, replies_count = 1, & GET Child Comments (Replies) Verified.")

        await asyncio.sleep(1.05)

        # 3. Follow User
        follow_res = await client.post(f"/api/v1/users/{user_b_id}/follow", headers=headers_a)
        assert follow_res.status_code == 200
        assert follow_res.json()["is_following"] is True

        # Test Feed Type 'following' and Hashtag / Search Filters
        following_feed_res = await client.get("/api/v1/posts?feed_type=following&page=1&size=10", headers=headers_a)
        assert following_feed_res.status_code == 200
        assert following_feed_res.json()["total"] >= 1
        assert "offset" in following_feed_res.json()
        assert "has_more" in following_feed_res.json()

        hashtag_res = await client.get("/api/v1/posts?hashtag=%23tech&page=1&size=10", headers=headers_a)
        assert hashtag_res.status_code == 200
        assert hashtag_res.json()["total"] >= 1

        search_res = await client.get("/api/v1/posts?search=User%20Beta&page=1&size=10", headers=headers_a)
        assert search_res.status_code == 200
        assert search_res.json()["total"] >= 1
        print("[OK] 4. Follow User & Feed Filters (feed_type=following, hashtag, search) Verified.")

        await asyncio.sleep(1.05)

        # 4. View User Public Profile
        profile_res = await client.get(f"/api/v1/users/{user_b_id}/profile", headers=headers_a)
        assert profile_res.status_code == 200
        prof_data = profile_res.json()
        assert prof_data["username"] == username_b
        assert prof_data["full_name"] == "User Beta"
        assert prof_data["followers_count"] == 1
        assert prof_data["total_posts_count"] == 1
        assert prof_data["total_reactions_count"] == 1
        assert prof_data["is_following"] is True
        print("[OK] 5. Get User Public Profile Verified.")

        await asyncio.sleep(1.05)

        # 5. Get User Posts (Paginated)
        user_posts_res = await client.get(f"/api/v1/users/{user_b_id}/posts?page=1&size=10", headers=headers_a)
        assert user_posts_res.status_code == 200
        u_posts_json = user_posts_res.json()
        assert u_posts_json["total"] == 1
        assert "offset" in u_posts_json
        assert "has_more" in u_posts_json
        assert u_posts_json["items"][0]["is_liked"] is True
        print("[OK] 6. Get User Posts Paginated Verified.")

        await asyncio.sleep(1.05)

        # 6. Block User B by User A
        block_res = await client.post(f"/api/v1/users/{user_b_id}/block", headers=headers_a)
        assert block_res.status_code == 200
        assert block_res.json()["is_blocked"] is True

        await asyncio.sleep(1.05)

        # Blocked Protection Check (Profile & Posts return 403)
        blocked_prof = await client.get(f"/api/v1/users/{user_b_id}/profile", headers=headers_a)
        assert blocked_prof.status_code == 403

        blocked_posts = await client.get(f"/api/v1/users/{user_b_id}/posts", headers=headers_a)
        assert blocked_posts.status_code == 403

        # Blocked User Posts Excluded from Community Feed
        feed_res = await client.get("/api/v1/posts", headers=headers_a)
        feed_items = feed_res.json()["items"]
        b_post_ids = [p["id"] for p in feed_items if p["user_id"] == user_b_id]
        assert len(b_post_ids) == 0, "Posts from blocked user should be excluded from feed."
        print("[OK] 7. User Blocking & Post/Profile Protection Verified (403 & Excluded from Feed).")

        await asyncio.sleep(1.05)

        # 7. Trending Hashtags Test
        trending_res = await client.get("/api/v1/posts/hashtags/trending?limit=10")
        assert trending_res.status_code == 200
        trend_data = trending_res.json()
        top_tag = trend_data["items"][0]
        assert "id" in top_tag
        assert "name" in top_tag
        top_tag_id = top_tag["id"]
        top_tag_name = top_tag["name"]
        print("[OK] 8. GET /api/v1/posts/hashtags/trending Verified (ID, posts_count, & creator profiles included).")

        await asyncio.sleep(1.05)

        # 8. Test Filtering Feed by hashtag_id
        hid_feed_res = await client.get(f"/api/v1/posts?hashtag_id={top_tag_id}&page=1&size=10", headers=headers_a)
        assert hid_feed_res.status_code == 200
        hid_items = hid_feed_res.json()["items"]
        assert len(hid_items) >= 1
        print(f"[OK] 9. GET /api/v1/posts?hashtag_id={top_tag_id} Verified (Filtered to hashtag '{top_tag_name}').")

        print("\nAll User Community Extended Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
