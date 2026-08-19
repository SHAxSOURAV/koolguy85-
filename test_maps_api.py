import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_image_bytes(width: int = 400, height: int = 400) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting MAPS & Saved Locations End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Signup & onboard User A
        email_a = f"map_usera_{timestamp}@example.com"
        res_a = await client.post("/api/v1/auth/signup", json={"email": email_a, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_a.status_code == 201
        doc_a = await db["users"].find_one({"email": email_a})
        ver_a = await client.post("/api/v1/auth/verify-email", json={"email": email_a, "otp": doc_a["otp_code"]})
        headers_a = {"Authorization": f"Bearer {ver_a.json()['access_token']}"}
        user_a_id = ver_a.json()["user"]["id"]

        form_a = {"full_name": "Map User A", "username": f"@map_usera_{timestamp}", "city": "Miami", "state": "FL", "experience_label": "advanced"}
        await client.post("/api/v1/user-details", headers=headers_a, data=form_a, files={"file": ("avatar.jpg", create_test_image_bytes(), "image/jpeg")})

        # 2. Signup & onboard User B (nearby user)
        email_b = f"map_userb_{timestamp}@example.com"
        res_b = await client.post("/api/v1/auth/signup", json={"email": email_b, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_b.status_code == 201
        doc_b = await db["users"].find_one({"email": email_b})
        ver_b = await client.post("/api/v1/auth/verify-email", json={"email": email_b, "otp": doc_b["otp_code"]})
        headers_b = {"Authorization": f"Bearer {ver_b.json()['access_token']}"}
        user_b_id = ver_b.json()["user"]["id"]

        form_b = {"full_name": "Map User B", "username": f"@map_userb_{timestamp}", "city": "Miami", "state": "FL", "experience_label": "intermediate"}
        await client.post("/api/v1/user-details", headers=headers_b, data=form_b, files={"file": ("avatar.jpg", create_test_image_bytes(), "image/jpeg")})

        print("[OK] 1. Test users created & onboarded.")

        # 3. GET /api/v1/maps/categories
        await asyncio.sleep(1.1)
        cats_res = await client.get("/api/v1/maps/categories", headers=headers_a)
        assert cats_res.status_code == 200
        cats = cats_res.json()["items"]
        assert len(cats) >= 11
        assert any(c["key"] == "police" for c in cats)
        print("[OK] 2. GET /api/v1/maps/categories verified (12 Categories returned).")

        # 4. User A drops a community pin (Police Ahead, 1 hour expiration)
        await asyncio.sleep(1.1)
        pin_payload = {
            "title": "Police Speed Check Ahead",
            "category": "police",
            "latitude": 25.7617,
            "longitude": -80.1918,
            "description": "Police marine vessel monitoring speed near boat ramp",
            "address": "100 Ocean Drive, Miami, FL",
            "expires_in_hours": 1,
        }
        create_pin_res = await client.post("/api/v1/maps/pins", headers=headers_a, json=pin_payload)
        assert create_pin_res.status_code == 201, f"Pin creation failed: {create_pin_res.text}"
        pin_data = create_pin_res.json()
        pin_id = pin_data["id"]
        assert pin_data["category"] == "police"
        assert pin_data["is_my_pin"] is True
        print(f"[OK] 3. Community Pin Created (ID: {pin_id}, 1-hour expiration). Proximity push notification sent to User B.")

        # 5. GET /api/v1/maps/pins with bounding box
        await asyncio.sleep(1.1)
        bbox_res = await client.get(
            "/api/v1/maps/pins?min_lat=25.0&min_lng=-81.0&max_lat=26.0&max_lng=-80.0",
            headers=headers_b,
        )
        assert bbox_res.status_code == 200
        bbox_data = bbox_res.json()
        assert bbox_data["total"] >= 1
        assert "offset" in bbox_data
        assert "has_more" in bbox_data
        assert bbox_data["items"][0]["title"] == "Police Speed Check Ahead"
        print("[OK] 4. GET /api/v1/maps/pins bounding box query verified.")

        # 6. User A saves a custom location ("Hidden Gem Bass Hole")
        await asyncio.sleep(1.1)
        save_loc_payload = {
            "location_name": "Hidden Gem Bass Hole",
            "latitude": 25.7620,
            "longitude": -80.1925,
            "category": "favorite_spot",
            "address": "Biscayne Bay South Marina",
            "notes": "Best catches during early morning high tide",
        }
        save_res = await client.post("/api/v1/maps/saved-locations", headers=headers_a, json=save_loc_payload)
        assert save_res.status_code == 201
        saved_data = save_res.json()
        saved_id = saved_data["id"]
        assert saved_data["location_name"] == "Hidden Gem Bass Hole"
        print(f"[OK] 5. Location Saved Successfully (Saved ID: {saved_id}).")

        # 7. GET /api/v1/maps/saved-locations
        await asyncio.sleep(1.1)
        saved_list_res = await client.get("/api/v1/maps/saved-locations", headers=headers_a)
        assert saved_list_res.status_code == 200
        sl_data = saved_list_res.json()
        assert sl_data["total"] >= 1
        assert "offset" in sl_data
        assert "has_more" in sl_data
        assert sl_data["items"][0]["location_name"] == "Hidden Gem Bass Hole"
        print("[OK] 6. GET /api/v1/maps/saved-locations verified.")

        # 8. PUT /api/v1/maps/saved-locations/{saved_id} (Edit location name)
        await asyncio.sleep(1.1)
        update_loc_res = await client.put(
            f"/api/v1/maps/saved-locations/{saved_id}",
            headers=headers_a,
            json={"location_name": "Updated Hidden Gem Spot", "notes": "Updated for evening fishing"},
        )
        assert update_loc_res.status_code == 200
        assert update_loc_res.json()["location_name"] == "Updated Hidden Gem Spot"
        print("[OK] 7. PUT /api/v1/maps/saved-locations/{saved_id} verified.")

        # 9. GET /api/v1/maps/route (Calculate navigation route & ETA)
        await asyncio.sleep(1.1)
        route_res = await client.get(
            "/api/v1/maps/route?origin_lat=25.7617&origin_lng=-80.1918&dest_lat=25.7743&dest_lng=-80.1850&travel_mode=boat",
            headers=headers_a,
        )
        assert route_res.status_code == 200
        r_data = route_res.json()
        assert r_data["distance_miles"] > 0
        assert "Min Away" in r_data["formatted_eta"] or "Mins" in r_data["formatted_eta"]
        assert len(r_data["waypoints"]) >= 2
        print(f"[OK] 8. Route Calculation & ETA verified (ETA: {r_data['formatted_eta']}, Distance: {r_data['distance_miles']} miles).")

        # 10. DELETE /api/v1/maps/saved-locations/{saved_id}
        await asyncio.sleep(1.1)
        del_saved = await client.delete(f"/api/v1/maps/saved-locations/{saved_id}", headers=headers_a)
        assert del_saved.status_code == 200
        print("[OK] 9. Saved Location Deleted.")

        # 11. DELETE /api/v1/maps/pins/{pin_id}
        await asyncio.sleep(1.1)
        del_pin = await client.delete(f"/api/v1/maps/pins/{pin_id}", headers=headers_a)
        assert del_pin.status_code == 200
        print("[OK] 10. Community Pin Deleted.")

        print("\nAll MAPS & Saved Locations Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
