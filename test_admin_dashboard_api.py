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
        print("\n--- Starting Admin Dashboard Backend End-to-End Tests ---\n")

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

        # 2. Setup User 1 (Emily Carter)
        email_1 = f"emily_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_1, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        u1_doc = await db["users"].find_one({"email": email_1})
        await client.post("/api/v1/auth/verify-email", json={"email": email_1, "otp": u1_doc["otp_code"]})
        login_1 = await client.post("/api/v1/auth/signin", json={"email": email_1, "password": "SecurePassword123!"})
        token_1 = login_1.json()["access_token"]
        headers_1 = {"Authorization": f"Bearer {token_1}"}
        user_1_id = str(u1_doc["_id"])

        await client.post(
            "/api/v1/user-details",
            headers=headers_1,
            data={"full_name": "Emily Carter", "username": f"@emily_{timestamp}", "city": "Austin", "state": "TX", "experience_label": "intermediate"},
            files={"file": ("emily.jpg", create_test_image(), "image/jpeg")},
        )

        await asyncio.sleep(1.05)

        # 3. Setup User 2 (Michael Smith)
        email_2 = f"michael_{timestamp}@example.com"
        await client.post(
            "/api/v1/auth/signup",
            json={"email": email_2, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True},
        )
        u2_doc = await db["users"].find_one({"email": email_2})
        await client.post("/api/v1/auth/verify-email", json={"email": email_2, "otp": u2_doc["otp_code"]})
        login_2 = await client.post("/api/v1/auth/signin", json={"email": email_2, "password": "SecurePassword123!"})
        token_2 = login_2.json()["access_token"]
        headers_2 = {"Authorization": f"Bearer {token_2}"}
        user_2_id = str(u2_doc["_id"])

        await client.post(
            "/api/v1/user-details",
            headers=headers_2,
            data={"full_name": "Michael Smith", "username": f"@michael_{timestamp}", "city": "Dallas", "state": "TX", "experience_label": "beginner"},
            files={"file": ("michael.jpg", create_test_image(), "image/jpeg")},
        )
        print("[OK] 2. Users (Emily Carter & Michael Smith) registered and onboarded.")

        await asyncio.sleep(1.05)

        # 4. User 1 creates post & User 2 reports it (Reported Posts metric & functionality)
        post_res = await client.post(
            "/api/v1/posts",
            headers=headers_1,
            data={"title": "Fishing spot with hazardous conditions"},
        )
        assert post_res.status_code == 201
        post_id = post_res.json()["id"]

        await asyncio.sleep(1.05)

        # User 1 tries to report own post -> Rejected
        own_rep = await client.post(
            f"/api/v1/posts/{post_id}/report",
            headers=headers_1,
            json={"reason": "Self report test"},
        )
        assert own_rep.status_code == 400
        print("[OK] 3a. Self-reporting own post blocked (400 Bad Request).")

        await asyncio.sleep(1.05)

        # User 2 reports post -> Succeeded
        rep_res = await client.post(
            f"/api/v1/posts/{post_id}/report",
            headers=headers_2,
            json={"reason": "Inappropriate Content", "description": "This location is on private property."},
        )
        assert rep_res.status_code == 201
        report_id = rep_res.json()["report_id"]
        print(f"[OK] 3b. Post reported successfully by User 2 (Report ID: {report_id}).")

        await asyncio.sleep(1.05)

        # User 2 tries to duplicate report -> Blocked
        dup_rep = await client.post(
            f"/api/v1/posts/{post_id}/report",
            headers=headers_2,
            json={"reason": "Inappropriate Content"},
        )
        assert dup_rep.status_code == 400
        print("[OK] 3c. Duplicate report prevented (400 Bad Request).")

        await asyncio.sleep(1.05)

        # Admin lists reported posts
        admin_reports_res = await client.get("/api/v1/admin/posts/reported?status=pending", headers=admin_headers)
        assert admin_reports_res.status_code == 200
        rep_json = admin_reports_res.json()
        assert rep_json["total"] >= 1
        assert "offset" in rep_json
        assert "has_more" in rep_json
        matching_rep = [r for r in rep_json["items"] if r["id"] == report_id]
        assert len(matching_rep) == 1
        assert matching_rep[0]["reason"] == "Inappropriate Content"
        print("[OK] 3d. Admin retrieved reported posts list.")

        await asyncio.sleep(1.05)

        # 5. Non-Admin Security Barrier Check
        forbidden_dash = await client.get("/api/v1/admin/dashboard/stats", headers=headers_1)
        assert forbidden_dash.status_code == 403
        print("[OK] 4. Non-admin user blocked from admin dashboard (403 Forbidden).")

        await asyncio.sleep(1.05)

        # 6. Admin GET /api/v1/admin/dashboard/stats (Top Metric Cards)
        stats_res = await client.get("/api/v1/admin/dashboard/stats", headers=admin_headers)
        assert stats_res.status_code == 200
        stats_json = stats_res.json()
        assert stats_json["total_users"] >= 2
        assert "verified_anglers" in stats_json
        assert "pending_verify" in stats_json
        assert stats_json["reported_posts"] >= 1
        assert "help_and_support" in stats_json
        print(f"[OK] 5. GET /api/v1/admin/dashboard/stats Verified: {stats_json}")

        await asyncio.sleep(1.05)

        # 7. Admin GET /api/v1/admin/dashboard/activities (Activity Analytics across periods)
        act_today = await client.get("/api/v1/admin/dashboard/activities?period=today", headers=admin_headers)
        assert act_today.status_code == 200
        act_json = act_today.json()
        assert act_json["period"] == "today"
        assert act_json["users_joined"]["count"] >= 2
        assert act_json["users_joined"]["trend"] in ["higher", "lower", "equal"]
        assert "comparison_text" in act_json["users_joined"]
        assert "new_verifications" in act_json
        assert "new_help_and_support" in act_json
        print(f"[OK] 6a. GET /api/v1/admin/dashboard/activities (today) Verified: {act_json['users_joined']['comparison_text']}")

        await asyncio.sleep(1.05)

        act_week = await client.get("/api/v1/admin/dashboard/activities?period=last_7_days", headers=admin_headers)
        assert act_week.status_code == 200
        assert act_week.json()["period"] == "last_7_days"
        print(f"[OK] 6b. GET /api/v1/admin/dashboard/activities (last_7_days) Verified.")

        await asyncio.sleep(1.05)

        # 8. Admin GET /api/v1/admin/dashboard/recent-users (Recently joined users table)
        rec_res = await client.get("/api/v1/admin/dashboard/recent-users?page=1&size=10", headers=admin_headers)
        assert rec_res.status_code == 200
        rec_json = rec_res.json()
        assert rec_json["total"] >= 2
        assert "offset" in rec_json
        assert "has_more" in rec_json

        # Check fields match screenshot requirements
        first_user = rec_json["items"][0]
        assert "user_name" in first_user
        assert "email" in first_user
        assert "joined_on" in first_user
        assert "status" in first_user
        assert first_user["status"] in ["Active", "Blocked", "Hidden", "Unverified"]
        print(f"[OK] 7. GET /api/v1/admin/dashboard/recent-users Verified ({rec_json['total']} total users, sample: {first_user['user_name']} - {first_user['status']}).")

        await asyncio.sleep(1.05)

        # 9. Admin Hide / Unhide User from Dashboard
        hide_res = await client.patch(
            f"/api/v1/admin/users/{user_1_id}/hide",
            headers=admin_headers,
            json={"is_hidden": True, "reason": "Test hiding from dashboard widget"},
        )
        assert hide_res.status_code == 200
        assert hide_res.json()["is_hidden"] is True
        print("[OK] 8a. User hidden from dashboard widget (PATCH /api/v1/admin/users/{id}/hide).")

        await asyncio.sleep(1.05)

        # Verify hidden user is in /api/v1/admin/users/hidden
        hidden_list_res = await client.get("/api/v1/admin/users/hidden", headers=admin_headers)
        assert hidden_list_res.status_code == 200
        hidden_items = hidden_list_res.json()["items"]
        assert any(u["id"] == user_1_id for u in hidden_items)
        print("[OK] 8b. GET /api/v1/admin/users/hidden verified.")

        await asyncio.sleep(1.05)

        # Unhide user
        unhide_res = await client.patch(
            f"/api/v1/admin/users/{user_1_id}/hide",
            headers=admin_headers,
            json={"is_hidden": False},
        )
        assert unhide_res.status_code == 200
        assert unhide_res.json()["is_hidden"] is False
        print("[OK] 8c. User unhidden successfully.")

        await asyncio.sleep(1.05)

        # 10. Admin Block / Unblock User (Slash/Ban icon Action) & Verify Blocked Reason on Signin
        block_res = await client.patch(
            f"/api/v1/admin/users/{user_2_id}/status",
            headers=admin_headers,
            json={"is_blocked": True, "reason": "Violation of community rules"},
        )
        assert block_res.status_code == 200
        assert block_res.json()["is_blocked"] is True
        assert block_res.json()["status"] == "Blocked"
        print("[OK] 9a. User blocked by Admin (PATCH /api/v1/admin/users/{id}/status).")

        await asyncio.sleep(1.05)

        # Blocked user tries to sign in -> 403 Forbidden with Reason returned in detail
        blocked_signin = await client.post(
            "/api/v1/auth/signin",
            json={"email": email_2, "password": "SecurePassword123!"},
        )
        assert blocked_signin.status_code == 403
        assert "Reason: Violation of community rules" in blocked_signin.json()["detail"]
        print(f"[OK] 9b. Blocked user prevented from signing in with reason shown: {blocked_signin.json()['detail']}")

        await asyncio.sleep(1.05)

        # Verify blocked user is in /api/v1/admin/users/blocked
        blocked_list_res = await client.get("/api/v1/admin/users/blocked", headers=admin_headers)
        assert blocked_list_res.status_code == 200
        assert any(u["id"] == user_2_id for u in blocked_list_res.json()["items"])
        print("[OK] 9c. GET /api/v1/admin/users/blocked verified.")

        await asyncio.sleep(1.05)

        # Admin unblocks Michael Smith
        unblock_res = await client.patch(
            f"/api/v1/admin/users/{user_2_id}/status",
            headers=admin_headers,
            json={"is_blocked": False},
        )
        assert unblock_res.status_code == 200
        assert unblock_res.json()["is_blocked"] is False
        assert unblock_res.json()["status"] == "Active"
        print("[OK] 9d. User unblocked by Admin.")

        await asyncio.sleep(1.05)

        # Unblocked user signs in successfully
        unblocked_signin = await client.post(
            "/api/v1/auth/signin",
            json={"email": email_2, "password": "SecurePassword123!"},
        )
        assert unblocked_signin.status_code == 200
        print("[OK] 9e. Unblocked user signs in successfully.")

        await asyncio.sleep(1.05)

        # 11. Admin Resolves Post Report
        resolve_res = await client.patch(
            f"/api/v1/admin/posts/reported/{report_id}/resolve",
            headers=admin_headers,
            json={"status": "resolved", "action_taken": "Reviewed and verified."},
        )
        assert resolve_res.status_code == 200
        assert resolve_res.json()["status"] == "resolved"
        print("[OK] 10. Admin resolved post report.")

        print("\nAll Admin Dashboard Backend End-to-End Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
