import asyncio
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting CMS & Admin Content Management End-to-End Tests ---")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())
        user_email = f"ticket_user_{timestamp}@example.com"
        password = "SecurePassword123!"

        # 1. User Register & Login
        await client.post(
            "/api/v1/auth/signup",
            json={"email": user_email, "password": password, "confirm_password": password, "is_agree": True},
        )
        u_doc = await db["users"].find_one({"email": user_email})
        await client.post("/api/v1/auth/verify-email", json={"email": user_email, "otp": u_doc["otp_code"]})
        u_login = await client.post("/api/v1/auth/signin", json={"email": user_email, "password": password})
        user_token = u_login.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}
        print("[OK] User registered and logged in.")

        await asyncio.sleep(1.05)

        # 2. Test Public User Profile Flow GET APIs
        terms_res = await client.get("/api/v1/profile/terms-and-conditions")
        assert terms_res.status_code == 200, f"Get terms failed: {terms_res.text}"
        terms_json = terms_res.json()
        assert "content" in terms_json
        assert "title" in terms_json
        print("[OK] 1. GET /api/v1/profile/terms-and-conditions Verified.")

        privacy_res = await client.get("/api/v1/profile/privacy-policy")
        assert privacy_res.status_code == 200, f"Get privacy failed: {privacy_res.text}"
        privacy_json = privacy_res.json()
        assert "content" in privacy_json
        print("[OK] 2. GET /api/v1/profile/privacy-policy Verified.")

        legal_res = await client.get("/api/v1/profile/legal-company-info")
        assert legal_res.status_code == 200, f"Get legal info failed: {legal_res.text}"
        legal_json = legal_res.json()
        assert legal_json["company_name"] == "ReelCircle"
        print("[OK] 3. GET /api/v1/profile/legal-company-info Verified.")

        help_res = await client.get("/api/v1/profile/help-and-support")
        assert help_res.status_code == 200, f"Get help & support failed: {help_res.text}"
        help_json = help_res.json()
        assert len(help_json["faqs"]) >= 1
        print(f"[OK] 4. GET /api/v1/profile/help-and-support Verified ({len(help_json['faqs'])} FAQs).")

        # Submit Support Contact Message by User
        contact_res = await client.post(
            "/api/v1/profile/help-and-support/contact",
            headers=user_headers,
            json={
                "reason_for_contact": "Question about fishing spots",
                "description": "How do I report an incorrect fishing spot location on the map?",
            },
        )
        assert contact_res.status_code == 200, f"Contact support failed: {contact_res.text}"
        print("[OK] 5. POST /api/v1/profile/help-and-support/contact Verified.")

        await asyncio.sleep(1.05)

        # 3. Admin Login
        admin_login = await client.post("/api/v1/auth/signin", json={"email": "a@yopmail.com", "password": "Secure123@"})
        assert admin_login.status_code == 200, f"Admin login failed: {admin_login.text}"
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        print("[OK] Admin logged in successfully.")

        await asyncio.sleep(1.05)

        # 4. Admin Update Terms & Conditions (Auto-generated last_updated date)
        update_terms_res = await client.put(
            "/api/v1/admin/cms/terms-and-conditions",
            headers=admin_headers,
            json={"title": "Updated Terms & Conditions", "content": "Updated terms content for testing..."},
        )
        assert update_terms_res.status_code == 200, f"Update terms failed: {update_terms_res.text}"
        terms_res_json = update_terms_res.json()
        assert terms_res_json["title"] == "Updated Terms & Conditions"
        assert terms_res_json["last_updated"] != ""  # Auto date set from backend
        print(f"[OK] 6. PUT /api/v1/admin/cms/terms-and-conditions Verified (Auto Date: {terms_res_json['last_updated']}).")

        await asyncio.sleep(1.05)

        # 5. Admin Update Privacy Policy (Auto-generated last_updated date)
        update_priv_res = await client.put(
            "/api/v1/admin/cms/privacy-policy",
            headers=admin_headers,
            json={"title": "Updated Privacy Policy", "content": "Updated privacy policy text..."},
        )
        assert update_priv_res.status_code == 200
        privacy_res_json = update_priv_res.json()
        assert privacy_res_json["title"] == "Updated Privacy Policy"
        assert privacy_res_json["last_updated"] != ""  # Auto date set from backend
        print(f"[OK] 7. PUT /api/v1/admin/cms/privacy-policy Verified (Auto Date: {privacy_res_json['last_updated']}).")

        await asyncio.sleep(1.05)

        # 6. Admin Update Legal Info
        update_legal_res = await client.put(
            "/api/v1/admin/cms/legal-company-info",
            headers=admin_headers,
            json={"registered_address": "Dhaka, Bangladesh", "jurisdiction": "Bangladesh"},
        )
        assert update_legal_res.status_code == 200
        assert update_legal_res.json()["registered_address"] == "Dhaka, Bangladesh"
        print("[OK] 8. PUT /api/v1/admin/cms/legal-company-info Verified.")

        await asyncio.sleep(1.05)

        # 7. Admin CRUD for FAQs
        create_faq_res = await client.post(
            "/api/v1/admin/cms/faqs",
            headers=admin_headers,
            json={"question": "Test Admin FAQ?", "answer": "Test Admin Answer", "order": 99},
        )
        assert create_faq_res.status_code == 201
        faq_id = create_faq_res.json()["id"]
        print(f"[OK] 9. POST /api/v1/admin/cms/faqs Verified (ID: {faq_id}).")

        await asyncio.sleep(1.05)

        update_faq_res = await client.put(
            f"/api/v1/admin/cms/faqs/{faq_id}",
            headers=admin_headers,
            json={"question": "Updated Admin FAQ Question?"},
        )
        assert update_faq_res.status_code == 200
        assert update_faq_res.json()["question"] == "Updated Admin FAQ Question?"
        print("[OK] 10. PUT /api/v1/admin/cms/faqs/{faq_id} Verified.")

        await asyncio.sleep(1.05)

        del_faq_res = await client.delete(f"/api/v1/admin/cms/faqs/{faq_id}", headers=admin_headers)
        assert del_faq_res.status_code == 200
        print("[OK] 11. DELETE /api/v1/admin/cms/faqs/{faq_id} Verified.")

        await asyncio.sleep(1.05)

        # 8. Admin View Support Tickets & Reply to Ticket
        tickets_res = await client.get("/api/v1/admin/cms/support-tickets?page=1&size=20", headers=admin_headers)
        assert tickets_res.status_code == 200
        tickets_json = tickets_res.json()
        assert tickets_json["total"] >= 1
        assert "offset" in tickets_json
        assert "has_more" in tickets_json
        ticket_id = tickets_json["items"][0]["id"]
        print(f"[OK] 12. GET /api/v1/admin/cms/support-tickets Verified (ID: {ticket_id}).")

        await asyncio.sleep(1.05)

        reply_res = await client.post(
            f"/api/v1/admin/cms/support-tickets/{ticket_id}/reply",
            headers=admin_headers,
            json={"admin_reply": "Thank you for reaching out! You can report incorrect spots via the options menu.", "status": "resolved"},
        )
        assert reply_res.status_code == 200, f"Admin reply failed: {reply_res.text}"
        reply_json = reply_res.json()
        assert reply_json["status"] == "resolved"
        assert "report incorrect spots" in reply_json["admin_reply"]
        print("[OK] 13. POST /api/v1/admin/cms/support-tickets/{ticket_id}/reply Verified.")

        await asyncio.sleep(1.05)

        # 9. User View My Tickets & Admin Replies
        user_tickets_res = await client.get("/api/v1/profile/help-and-support/my-tickets?page=1&size=10", headers=user_headers)
        assert user_tickets_res.status_code == 200, f"User view tickets failed: {user_tickets_res.text}"
        u_tickets_json = user_tickets_res.json()
        assert u_tickets_json["total"] >= 1
        assert "offset" in u_tickets_json
        assert "has_more" in u_tickets_json
        my_ticket = u_tickets_json["items"][0]
        assert my_ticket["status"] == "resolved"
        assert my_ticket["admin_reply"] is not None
        print(f"[OK] 14. GET /api/v1/profile/help-and-support/my-tickets Verified (Reply received: '{my_ticket['admin_reply']}').")

        print("\nAll Support Ticket & Auto Date CMS Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
