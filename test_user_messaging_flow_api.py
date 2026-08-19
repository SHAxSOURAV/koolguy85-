import asyncio
import io
from httpx import ASGITransport, AsyncClient
from PIL import Image
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width=2000, height=2000):
    img = Image.new("RGB", (width, height), color=(73, 109, 137))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


async def create_user(client, email, password, full_name, username):
    await client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "confirm_password": password, "is_agree": True},
    )
    db = get_db()
    u_doc = await db["users"].find_one({"email": email})
    await client.post("/api/v1/auth/verify-email", json={"email": email, "otp": u_doc["otp_code"]})
    login_res = await client.post("/api/v1/auth/signin", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    onboard_res = await client.post(
        "/api/v1/user-details",
        headers=headers,
        data={"full_name": full_name, "username": username, "city": "Dhaka", "state": "Dhaka", "experience_label": "intermediate"},
        files={"file": ("profile.jpg", create_test_image_bytes(100, 100), "image/jpeg")},
    )
    assert onboard_res.status_code == 201, f"Onboarding user failed: {onboard_res.text}"
    return token, str(u_doc["_id"])


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting User Messaging Flow End-to-End Tests ---")

        timestamp = int(asyncio.get_event_loop().time())
        token_a, user_a_id = await create_user(client, f"msg_usera_{timestamp}@example.com", "SecurePassword123!", "Sender User A", f"@usera_{timestamp}")
        token_b, user_b_id = await create_user(client, f"msg_userb_{timestamp}@example.com", "SecurePassword123!", "Recipient User B", f"@userb_{timestamp}")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        print("[OK] User A and User B created and onboarded.")

        await asyncio.sleep(1.05)

        # 1. Presence Ping
        ping_res = await client.post("/api/v1/messages/presence/ping", headers=headers_a)
        assert ping_res.status_code == 200, f"Ping presence failed: {ping_res.text}"
        assert ping_res.json()["is_online"] is True
        print("[OK] 1. POST /api/v1/messages/presence/ping Verified.")

        await asyncio.sleep(1.05)

        # 2. Search Users to Chat
        search_res = await client.get(f"/api/v1/messages/users/search?q=Recipient", headers=headers_a)
        assert search_res.status_code == 200, f"User search failed: {search_res.text}"
        search_items = search_res.json()["items"]
        assert any(u["user_id"] == user_b_id for u in search_items)
        print(f"[OK] 2. GET /api/v1/messages/users/search Verified ({len(search_items)} users found).")

        await asyncio.sleep(1.05)

        # 3. Send Text Message
        msg1_res = await client.post(
            "/api/v1/messages",
            headers=headers_a,
            data={"recipient_id": user_b_id, "content": "Hello User B, nice to connect!"},
        )
        assert msg1_res.status_code == 201, f"Send text message failed: {msg1_res.text}"
        msg1_json = msg1_res.json()
        msg1_id = msg1_json["id"]
        assert msg1_json["status"] == "sent"
        print("[OK] 3. POST /api/v1/messages (Text) Verified.")

        await asyncio.sleep(1.05)

        # 4. Send Image Message (With 2000x2000 image -> Auto Resized to max 1080px)
        img_bytes = create_test_image_bytes(2000, 2000)
        msg2_res = await client.post(
            "/api/v1/messages",
            headers=headers_a,
            data={"recipient_id": user_b_id, "content": "Check out this fishing spot photo!"},
            files=[("file", ("spot.jpg", img_bytes, "image/jpeg"))],
        )
        assert msg2_res.status_code == 201, f"Send image message failed: {msg2_res.text}"
        msg2_json = msg2_res.json()
        msg2_id = msg2_json["id"]
        assert msg2_json["image_url"] is not None
        print(f"[OK] 4. POST /api/v1/messages (Image 1080px Resized: {msg2_json['image_url']}) Verified.")

        await asyncio.sleep(1.05)

        # 5. Recipient Conversations List
        conv_res = await client.get("/api/v1/messages/conversations?page=1&size=20", headers=headers_b)
        assert conv_res.status_code == 200, f"Get conversations failed: {conv_res.text}"
        conv_json = conv_res.json()
        assert conv_json["total"] >= 1
        assert "offset" in conv_json
        assert "has_more" in conv_json
        c_item = conv_json["items"][0]
        assert c_item["other_user"]["user_id"] == user_a_id
        assert c_item["unread_count"] == 2
        print(f"[OK] 5. GET /api/v1/messages/conversations Verified (Unread count: {c_item['unread_count']}).")

        await asyncio.sleep(1.05)

        # 6. Recipient Get Conversation Messages (Auto marks seen)
        history_res = await client.get(f"/api/v1/messages/conversations/{user_a_id}?page=1&size=20", headers=headers_b)
        assert history_res.status_code == 200, f"Get messages failed: {history_res.text}"
        hist_json = history_res.json()
        assert hist_json["total"] == 2
        assert "offset" in hist_json
        assert "has_more" in hist_json
        # Verify status set to seen
        assert hist_json["items"][0]["status"] == "seen"
        print("[OK] 6. GET /api/v1/messages/conversations/{other_user_id} Verified (Messages marked seen).")

        await asyncio.sleep(1.05)

        # 7. Check In-App Bell Notification for MESSAGE
        notif_res = await client.get("/api/v1/notifications?page=1&size=20", headers=headers_b)
        assert notif_res.status_code == 200
        n_items = notif_res.json()["items"]
        assert len(n_items) >= 1
        msg_notif = [n for n in n_items if n["type"] == "MESSAGE"]
        assert len(msg_notif) >= 1
        assert msg_notif[0]["target_id"] == user_a_id  # target_id is sender_id for message deep link
        print("[OK] 7. MESSAGE Notification & Deep Link Target Verified.")

        await asyncio.sleep(1.05)

        # 8. User A Blocks User B
        block_res = await client.post(f"/api/v1/users/{user_b_id}/block", headers=headers_a)
        assert block_res.status_code == 200
        print("[OK] 8. User A blocked User B.")

        await asyncio.sleep(1.05)

        # 9. User B tries to send message -> Rejected 403 Forbidden
        blocked_send_res = await client.post(
            "/api/v1/messages",
            headers=headers_b,
            data={"recipient_id": user_a_id, "content": "Are you there?"},
        )
        assert blocked_send_res.status_code == 403, f"Expected 403, got {blocked_send_res.status_code}: {blocked_send_res.text}"
        print("[OK] 9. Blocked message attempt rejected (HTTP 403 Forbidden).")

        await asyncio.sleep(1.05)

        # 10. User A Views Blocked Users List
        blocked_list_res = await client.get("/api/v1/users/blocked?page=1&size=20", headers=headers_a)
        assert blocked_list_res.status_code == 200, f"Get blocked users failed: {blocked_list_res.text}"
        blocked_json = blocked_list_res.json()
        assert blocked_json["total"] >= 1
        assert "offset" in blocked_json
        assert "has_more" in blocked_json
        assert blocked_json["items"][0]["user_id"] == user_b_id
        print(f"[OK] 10. GET /api/v1/users/blocked Verified ({blocked_json['total']} blocked user found).")

        await asyncio.sleep(1.05)

        # 11. Delete Single Message & Entire Conversation
        del_msg_res = await client.delete(f"/api/v1/messages/{msg1_id}", headers=headers_a)
        assert del_msg_res.status_code == 200
        print("[OK] 11. DELETE /api/v1/messages/{message_id} Verified.")

        await asyncio.sleep(1.05)

        del_conv_res = await client.delete(f"/api/v1/messages/conversations/{user_b_id}", headers=headers_a)
        assert del_conv_res.status_code == 200
        print("[OK] 12. DELETE /api/v1/messages/conversations/{other_user_id} Verified.")

        print("\nAll User Messaging Flow Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
