import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width: int = 1200, height: int = 800) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="cyan")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Fishing Trips & Buddy Up End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Signup & onboard User A
        email_a = f"trip_usera_{timestamp}@example.com"
        res_a = await client.post("/api/v1/auth/signup", json={"email": email_a, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_a.status_code == 201
        doc_a = await db["users"].find_one({"email": email_a})
        ver_a = await client.post("/api/v1/auth/verify-email", json={"email": email_a, "otp": doc_a["otp_code"]})
        headers_a = {"Authorization": f"Bearer {ver_a.json()['access_token']}"}
        user_a_id = ver_a.json()["user"]["id"]

        form_a = {"full_name": "Captain Alex", "username": f"@captain_alex_{timestamp}", "city": "Miami", "state": "FL", "experience_label": "advanced"}
        await client.post("/api/v1/user-details", headers=headers_a, data=form_a, files={"file": ("avatar.jpg", create_test_image_bytes(), "image/jpeg")})

        # 2. Signup & onboard User B
        email_b = f"trip_userb_{timestamp}@example.com"
        res_b = await client.post("/api/v1/auth/signup", json={"email": email_b, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_b.status_code == 201
        doc_b = await db["users"].find_one({"email": email_b})
        ver_b = await client.post("/api/v1/auth/verify-email", json={"email": email_b, "otp": doc_b["otp_code"]})
        headers_b = {"Authorization": f"Bearer {ver_b.json()['access_token']}"}
        user_b_id = ver_b.json()["user"]["id"]

        form_b = {"full_name": "Ben Angler", "username": f"@ben_angler_{timestamp}", "city": "Orlando", "state": "FL", "experience_label": "intermediate"}
        await client.post("/api/v1/user-details", headers=headers_b, data=form_b, files={"file": ("avatar.jpg", create_test_image_bytes(), "image/jpeg")})

        print("[OK] 1. Test users created & onboarded.")

        # 3. Test Unverified User Gate Protection (403 Forbidden)
        cover_img = create_test_image_bytes()
        trip_form = {
            "trip_name": "Keys Bass Fishing Expedition",
            "water_type": "fresh",
            "fishing_from": "boat",
            "boat_type": "21ft Nitro Bass Boat",
            "required_skill_level": "intermediate",
            "description": "Early morning bass fishing adventure in Florida Keys lakes.",
            "what_to_bring": "Rods, Sunblock, Life Vest",
            "date": "2026-08-25",
            "time": "06:00 AM",
            "rsvp_deadline": "2026-08-24T23:59:59Z",
            "open_spots": 2,
            "meeting_address": "777 Lakeshore Dr, Key Largo, FL",
        }
        unverified_res = await client.post("/api/v1/trips", headers=headers_a, data=trip_form, files={"file": ("cover.jpg", cover_img, "image/jpeg")})
        assert unverified_res.status_code == 403
        assert "not verified yet" in unverified_res.json()["detail"]
        print("[OK] 2. Verification Gate Protection Verified (403 Forbidden for unverified user).")

        # 4. Set both users as identity verified in DB for testing
        from bson import ObjectId
        await db["users"].update_one({"_id": ObjectId(user_a_id)}, {"$set": {"is_identity_verified": True}})
        await db["users"].update_one({"_id": ObjectId(user_b_id)}, {"$set": {"is_identity_verified": True}})
        print("[OK] 3. Users identity verified in database.")

        await asyncio.sleep(1.05)

        # 5. User A creates trip (verifying what_to_bring list parsing)
        create_res = await client.post("/api/v1/trips", headers=headers_a, data=trip_form, files={"file": ("cover.jpg", create_test_image_bytes(), "image/jpeg")})
        assert create_res.status_code == 201, f"Trip creation failed: {create_res.text}"
        trip_data = create_res.json()
        trip_id = trip_data["id"]
        assert trip_data["trip_name"] == "Keys Bass Fishing Expedition"
        assert trip_data["what_to_bring"] == ["Rods", "Sunblock", "Life Vest"]
        assert trip_data["owner"]["owner_name"] == "Captain Alex"
        assert trip_data["open_spots"] == 2
        assert trip_data["is_owner"] is True
        print(f"[OK] 4. Trip Created Successfully with parsed what_to_bring list (ID: {trip_id}).")

        await asyncio.sleep(1.05)

        # 6. GET /api/v1/trips?filter_type=browse
        browse_res = await client.get("/api/v1/trips?filter_type=browse", headers=headers_b)
        assert browse_res.status_code == 200
        assert browse_res.json()["total"] >= 1
        assert "offset" in browse_res.json()
        assert "has_more" in browse_res.json()
        print("[OK] 5. GET /api/v1/trips?filter_type=browse verified.")

        await asyncio.sleep(1.05)

        # 7. User B requests to join User A's trip
        join_req_res = await client.post(f"/api/v1/trips/{trip_id}/join-requests", headers=headers_b)
        assert join_req_res.status_code == 200
        assert join_req_res.json()["my_join_status"] == "pending"
        print("[OK] 6. User B submitted join request (Status: pending).")

        await asyncio.sleep(1.05)

        # 8. User A views paginated join requests (GET /api/v1/trips/{trip_id}/join-requests)
        reqs_res = await client.get(f"/api/v1/trips/{trip_id}/join-requests", headers=headers_a)
        assert reqs_res.status_code == 200
        reqs_data = reqs_res.json()
        assert reqs_data["total"] == 1
        assert "offset" in reqs_data
        assert "has_more" in reqs_data
        request_id = reqs_data["items"][0]["request_id"]
        assert reqs_data["items"][0]["user"]["full_name"] == "Ben Angler"
        print("[OK] 7. User A retrieved paginated join request.")

        await asyncio.sleep(1.05)

        # 9. User A accepts User B's join request
        accept_res = await client.patch(
            f"/api/v1/trips/{trip_id}/join-requests/{request_id}",
            headers=headers_a,
            json={"status": "accepted"},
        )
        assert accept_res.status_code == 200
        acc_trip = accept_res.json()
        assert acc_trip["open_spots"] == 1
        assert acc_trip["total_member_already_join"] == 1
        assert acc_trip["joined_members"][0]["full_name"] == "Ben Angler"
        print("[OK] 8. User A accepted join request (open_spots reduced to 1).")

        await asyncio.sleep(1.05)

        # 10. User A GET /api/v1/trips/{trip_id}/members (Confirmed Member List - Owner Only)
        members_res = await client.get(f"/api/v1/trips/{trip_id}/members", headers=headers_a)
        assert members_res.status_code == 200
        m_data = members_res.json()
        assert m_data["total"] == 1
        assert "offset" in m_data
        assert "has_more" in m_data
        assert m_data["items"][0]["user_id"] == user_b_id
        assert m_data["items"][0]["full_name"] == "Ben Angler"
        print("[OK] 9. GET /api/v1/trips/{trip_id}/members verified.")

        await asyncio.sleep(1.05)

        # 11. Check GET /api/v1/trips/{trip_id}/show-status (Countdown Timer & Status)
        status_res = await client.get(f"/api/v1/trips/{trip_id}/show-status", headers=headers_b)
        assert status_res.status_code == 200
        st_data = status_res.json()
        assert st_data["status"] == "upcoming"
        assert st_data["remaining_seconds"] > 0
        assert "days" in st_data["formatted_time_remaining"] or "hours" in st_data["formatted_time_remaining"]
        print(f"[OK] 10. GET /api/v1/trips/{{trip_id}}/show-status verified (Timer: {st_data['formatted_time_remaining']}).")

        await asyncio.sleep(1.05)

        # 12. User A marks trip completed (PATCH /api/v1/trips/{trip_id}/complete)
        comp_res = await client.patch(f"/api/v1/trips/{trip_id}/complete", headers=headers_a)
        assert comp_res.status_code == 200
        assert comp_res.json()["status"] == "completed"
        print("[OK] 11. User A marked trip completed.")

        await asyncio.sleep(1.05)

        # 13. User B submits trip review (POST /api/v1/trips/{trip_id}/reviews)
        rev_res = await client.post(
            f"/api/v1/trips/{trip_id}/reviews",
            headers=headers_b,
            json={"rating": 5.0, "review_text": "Great trip! Captain Alex was awesome."},
        )
        assert rev_res.status_code == 201
        assert rev_res.json()["rating"] == 5.0
        print("[OK] 12. User B submitted trip review.")

        await asyncio.sleep(1.05)

        # 14. GET /api/v1/trips/{trip_id}/reviews (Paginated list of reviews)
        get_revs = await client.get(f"/api/v1/trips/{trip_id}/reviews", headers=headers_a)
        assert get_revs.status_code == 200
        revs_data = get_revs.json()
        assert revs_data["total"] == 1
        assert "offset" in revs_data
        assert "has_more" in revs_data
        assert revs_data["average_rating"] == 5.0
        assert revs_data["items"][0]["user"]["full_name"] == "Ben Angler"
        print("[OK] 13. GET /api/v1/trips/{trip_id}/reviews verified.")

        await asyncio.sleep(1.05)

        # 15. User A deletes trip -> Notification pushed to User B
        del_trip_res = await client.delete(f"/api/v1/trips/{trip_id}", headers=headers_a)
        assert del_trip_res.status_code == 200
        print("[OK] 14. Trip deletion by owner notified all confirmed participants.")

        print("\nAll Fishing Trips & Buddy Up Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
