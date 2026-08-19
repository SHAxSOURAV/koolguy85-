import asyncio
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


async def create_user(client, email, password):
    await client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "confirm_password": password, "is_agree": True},
    )
    db = get_db()
    u_doc = await db["users"].find_one({"email": email})
    await client.post("/api/v1/auth/verify-email", json={"email": email, "otp": u_doc["otp_code"]})
    login_res = await client.post("/api/v1/auth/signin", json={"email": email, "password": password})
    return login_res.json()["access_token"], str(u_doc["_id"])


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting In-App & Push Notifications Deep-Link End-to-End Tests ---")

        timestamp = int(asyncio.get_event_loop().time())
        token_a, user_a_id = await create_user(client, f"notif_usera_{timestamp}@example.com", "SecurePassword123!")
        token_b, user_b_id = await create_user(client, f"notif_userb_{timestamp}@example.com", "SecurePassword123!")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # Setup User Details for B
        await client.post(
            "/api/v1/user-details",
            headers=headers_b,
            data={"full_name": "User B Tester", "username": f"@userb_{timestamp}", "city": "Dhaka", "state": "Dhaka", "experience_label": "intermediate"},
        )
        print("[OK] User A and User B created and logged in.")

        await asyncio.sleep(1.05)

        # 1. Trigger FOLLOW Notification (User B follows User A)
        follow_res = await client.post(f"/api/v1/users/{user_a_id}/follow", headers=headers_b)
        assert follow_res.status_code == 200, f"Follow failed: {follow_res.text}"
        print("[OK] 1. FOLLOW action triggered.")

        await asyncio.sleep(1.05)

        # User A creates a post
        post_res = await client.post(
            "/api/v1/posts",
            headers=headers_a,
            data={"title": "User A Test Post for Notifications"},
        )
        assert post_res.status_code == 201
        post_id = post_res.json()["id"]

        await asyncio.sleep(1.05)

        # 2. Trigger REACTION Notification (User B reacts to User A's post)
        react_res = await client.post(f"/api/v1/posts/{post_id}/react?reaction_type=fire", headers=headers_b)
        assert react_res.status_code == 200
        print("[OK] 2. REACTION action triggered.")

        await asyncio.sleep(1.05)

        # 3. Trigger COMMENT Notification (User B comments on User A's post)
        comment_res = await client.post(
            f"/api/v1/posts/{post_id}/comments",
            headers=headers_b,
            json={"content": "Great catch on your post!"},
        )
        assert comment_res.status_code == 201
        print("[OK] 3. COMMENT action triggered.")

        await asyncio.sleep(1.05)

        # 4. Trigger SUPPORT_TICKET Notification (Admin replies to User A's ticket)
        ticket_res = await client.post(
            "/api/v1/profile/help-and-support/contact",
            headers=headers_a,
            json={"reason_for_contact": "Bug Report", "description": "Issue with notification sounds."},
        )
        assert ticket_res.status_code == 200

        db = get_db()
        ticket_doc = await db["support_tickets"].find_one({"user_id": user_a_id})
        ticket_id = str(ticket_doc["_id"])

        admin_login = await client.post("/api/v1/auth/signin", json={"email": "a@yopmail.com", "password": "Secure123@"})
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        reply_res = await client.post(
            f"/api/v1/admin/cms/support-tickets/{ticket_id}/reply",
            headers=admin_headers,
            json={"admin_reply": "We have investigated and resolved the notification sound issue.", "status": "resolved"},
        )
        assert reply_res.status_code == 200
        print("[OK] 4. SUPPORT_TICKET reply action triggered.")

        await asyncio.sleep(1.05)

        # 5. User A Fetches In-App Bell Notifications
        notif_res = await client.get("/api/v1/notifications?page=1&size=20", headers=headers_a)
        assert notif_res.status_code == 200
        notif_json = notif_res.json()
        items = notif_json["items"]
        assert notif_json["unread_count"] == 4, f"Expected 4 unread notifications, got {notif_json['unread_count']}"
        assert "offset" in notif_json
        assert "has_more" in notif_json
        assert len(items) == 4

        # Verify deep link data structures
        types_received = {item["type"]: item for item in items}
        assert "FOLLOW" in types_received
        assert "REACTION" in types_received
        assert "COMMENT" in types_received
        assert "SUPPORT_TICKET" in types_received

        # Verify deep link target IDs
        assert types_received["FOLLOW"]["target_id"] == user_b_id  # follower profile ID
        assert types_received["REACTION"]["target_id"] == post_id   # post ID
        assert types_received["COMMENT"]["target_id"] == post_id    # post ID
        assert types_received["SUPPORT_TICKET"]["target_id"] == ticket_id  # ticket ID
        print("[OK] 5. GET /api/v1/notifications Verified (All 4 Deep-Link Notifications present).")

        await asyncio.sleep(1.05)

        # 6. Mark single notification as read
        notif_id_to_read = items[0]["id"]
        read_res = await client.put(f"/api/v1/notifications/{notif_id_to_read}/read", headers=headers_a)
        assert read_res.status_code == 200
        
        notif_res_2 = await client.get("/api/v1/notifications?page=1&size=20", headers=headers_a)
        assert notif_res_2.json()["unread_count"] == 3
        print("[OK] 6. PUT /api/v1/notifications/{id}/read Verified (unread_count reduced to 3).")

        await asyncio.sleep(1.05)

        # 7. Mark all notifications as read
        read_all_res = await client.put("/api/v1/notifications/read-all", headers=headers_a)
        assert read_all_res.status_code == 200
        
        notif_res_3 = await client.get("/api/v1/notifications?page=1&size=20", headers=headers_a)
        assert notif_res_3.json()["unread_count"] == 0
        print("[OK] 7. PUT /api/v1/notifications/read-all Verified (unread_count = 0).")

        print("\nAll User Notification & Deep Link Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
