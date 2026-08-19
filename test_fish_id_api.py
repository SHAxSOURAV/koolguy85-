import asyncio
import io
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_fish_image_bytes(width: int = 800, height: int = 600) -> io.BytesIO:
    img = Image.new("RGB", (width, height), color="green")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Fish ID & US Regulations End-to-End Tests ---\n")

        db = get_db()
        timestamp = int(asyncio.get_event_loop().time())

        # 1. Signup & onboard User A
        email = f"fish_user_{timestamp}@example.com"
        res_signup = await client.post("/api/v1/auth/signup", json={"email": email, "password": "SecurePassword123!", "confirm_password": "SecurePassword123!", "is_agree": True})
        assert res_signup.status_code == 201
        doc_user = await db["users"].find_one({"email": email})
        ver_user = await client.post("/api/v1/auth/verify-email", json={"email": email, "otp": doc_user["otp_code"]})
        headers = {"Authorization": f"Bearer {ver_user.json()['access_token']}"}

        form_data = {"full_name": "Angler Sam", "username": f"@angler_sam_{timestamp}", "city": "Miami", "state": "FL", "experience_label": "advanced"}
        await client.post("/api/v1/user-details", headers=headers, data=form_data, files={"file": ("avatar.jpg", create_test_fish_image_bytes(), "image/jpeg")})
        print("[OK] 1. Test user authenticated & onboarded.")

        # 2. POST /api/v1/fish-id/scan (Upload fish photo & scan)
        await asyncio.sleep(1.1)
        scan_res = await client.post(
            "/api/v1/fish-id/scan",
            headers=headers,
            data={"us_state": "Florida"},
            files={"file": ("bass_capture.jpg", create_test_fish_image_bytes(), "image/jpeg")},
        )
        assert scan_res.status_code == 201, f"Fish ID scan failed: {scan_res.text}"
        scan_data = scan_res.json()
        scan_id = scan_data["id"]
        assert scan_data["species_name"] == "Largemouth Bass"
        assert scan_data["scientific_name"] == "Micropterus salmoides"
        assert scan_data["confidence_score"] > 0.90
        assert scan_data["state_rules"]["bag_limit"] == "5 Fish"
        assert scan_data["federal_rules"]["jurisdiction"] == "US Federal Waters"
        print(f"[OK] 2. Fish Photo Scanned & Identified Successfully (Scan ID: {scan_id}, Species: {scan_data['species_name']}).")

        # 3. GET /api/v1/fish-id/history (Paginated User Scan History)
        await asyncio.sleep(1.1)
        hist_res = await client.get("/api/v1/fish-id/history", headers=headers)
        assert hist_res.status_code == 200
        hist_data = hist_res.json()
        assert hist_data["total"] >= 1
        assert "offset" in hist_data
        assert "has_more" in hist_data
        assert hist_data["items"][0]["species_name"] == "Largemouth Bass"
        print("[OK] 3. GET /api/v1/fish-id/history verified.")

        # 4. GET /api/v1/fish-id/history/{scan_id} (Single Scan Details)
        await asyncio.sleep(1.1)
        single_res = await client.get(f"/api/v1/fish-id/history/{scan_id}", headers=headers)
        assert single_res.status_code == 200
        assert single_res.json()["id"] == scan_id
        print("[OK] 4. GET /api/v1/fish-id/history/{scan_id} verified.")

        # 5. GET /api/v1/fish-id/regulations?search=Bass (Search Regulations Library)
        await asyncio.sleep(1.1)
        regs_res = await client.get("/api/v1/fish-id/regulations?search=Bass")
        assert regs_res.status_code == 200
        r_list = regs_res.json()
        assert r_list["total"] >= 1
        assert "offset" in r_list
        assert "has_more" in r_list
        assert "Bass" in r_list["items"][0]["species_name"]
        print("[OK] 5. GET /api/v1/fish-id/regulations library search verified.")

        # 6. DELETE /api/v1/fish-id/history/{scan_id} (Delete History Record)
        await asyncio.sleep(1.1)
        del_res = await client.delete(f"/api/v1/fish-id/history/{scan_id}", headers=headers)
        assert del_res.status_code == 200
        print("[OK] 6. DELETE /api/v1/fish-id/history/{scan_id} verified.")

        print("\nAll Fish ID & US Regulations Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
