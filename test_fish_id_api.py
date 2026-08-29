import asyncio
import io
import time
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db
from app.services.gemini_fish_service import gemini_fish_service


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
        print("\n--- Starting Fish ID & Gemini Regulations End-to-End Tests ---\n")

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

        # 2. Test Gemini Regulations & Restriction Checker Engine directly
        t0 = time.time()
        reg_florida = await gemini_fish_service.get_location_regulations(
            db=db,
            species_name="Snook",
            us_state="Florida",
            latitude=25.7617,
            longitude=-80.1918,
        )
        t_first = time.time() - t0
        assert reg_florida is not None
        assert "species_name" in reg_florida
        assert "state_rules" in reg_florida
        assert "federal_rules" in reg_florida
        print(f"[OK] 2a. Gemini Regulations Engine tested for Snook in Florida (Time: {t_first:.3f}s, Restricted: {reg_florida.get('is_restricted')}).")

        # Test Tier-1/Tier-2 Caching Speed (should be < 10ms)
        t0 = time.time()
        reg_cached = await gemini_fish_service.get_location_regulations(
            db=db,
            species_name="Snook",
            us_state="Florida",
        )
        t_cached = time.time() - t0
        assert reg_cached is not None
        assert t_cached < 0.05
        print(f"[OK] 2b. High-Speed Regulations Caching verified: Instant response in {t_cached*1000:.2f}ms.")

        await asyncio.sleep(1.05)

        # 3. POST /api/v1/fish-id/scan (Upload fish photo & scan with AI Vision + Gemini Regulations)
        scan_res = await client.post(
            "/api/v1/fish-id/scan",
            headers=headers,
            data={"us_state": "Florida", "latitude": "25.7617", "longitude": "-80.1918"},
            files={"file": ("bass_capture.jpg", create_test_fish_image_bytes(), "image/jpeg")},
        )
        assert scan_res.status_code == 201, f"Fish ID scan failed: {scan_res.text}"
        scan_data = scan_res.json()
        scan_id = scan_data["id"]
        assert "species_name" in scan_data
        assert "scientific_name" in scan_data
        assert "confidence_display" in scan_data
        assert "local_water" in scan_data
        assert "federal_water" in scan_data
        assert "disclaimer" in scan_data

        # Check Local Water card fields matching screenshot
        lw = scan_data["local_water"]
        assert lw["jurisdiction"] == "Local Water"
        assert "size_limit" in lw
        assert lw["size_limit_subtitle"] in ["Minimum Size", "Slot Limit", "Harvest Rule"]
        assert lw["measurement_type"] in ["FORK LENGTH", "TOTAL LENGTH"]
        assert lw["measurement_subtitle"] == "How To Measure"
        assert "how_to_measure" in lw
        assert "bag_limit" in lw
        assert lw["bag_limit_subtitle"] == "Per Person"
        assert "vessel_limit" in lw
        assert lw["vessel_limit_subtitle"] == "Per Vessel"
        assert "aggregate_limit" in lw
        assert lw["season"] in ["Open", "Closed", "Restricted"]
        assert lw["season_subtitle"] == "Seasons Vary By Region"
        assert "season_duration" in lw
        assert "edibility" in lw

        # Check Federal Water card fields matching screenshot
        fw = scan_data["federal_water"]
        assert fw["jurisdiction"] == "Federal Water"
        assert "size_limit" in fw
        assert "bag_limit" in fw
        assert "season" in fw

        print(f"[OK] 3. Fish Photo Scanned & UI Cards Verified (Species: {scan_data['species_name']}, Match: {scan_data['confidence_display']}, Local Size: {lw['size_limit']} {lw['size_limit_subtitle']}, Bag: {lw['bag_limit']}).")

        await asyncio.sleep(1.05)

        # 4. GET /api/v1/fish-id/history (Paginated Lightweight User Scan History)
        hist_res = await client.get("/api/v1/fish-id/history", headers=headers)
        assert hist_res.status_code == 200
        hist_data = hist_res.json()
        assert hist_data["total"] >= 1
        assert "offset" in hist_data
        assert "has_more" in hist_data
        first_item = hist_data["items"][0]
        assert "id" in first_item
        assert "image_url" in first_item
        assert "species_name" in first_item
        assert "is_restricted" in first_item
        assert "is_restricted_local" in first_item
        assert "is_restricted_federal" in first_item
        # History summary list must not contain heavy nested cards
        assert "local_water" not in first_item
        assert "federal_water" not in first_item
        print(f"[OK] 4. GET /api/v1/fish-id/history verified lightweight summary format (ID: {first_item['id']}, Species: {first_item['species_name']}, Restricted: {first_item['is_restricted']}).")

        await asyncio.sleep(1.05)

        # 5. GET /api/v1/fish-id/history/{scan_id} (Single Scan Full Details)
        single_res = await client.get(f"/api/v1/fish-id/history/{scan_id}", headers=headers)
        assert single_res.status_code == 200
        single_data = single_res.json()
        assert single_data["id"] == scan_id
        assert "local_water" in single_data
        assert "federal_water" in single_data
        assert "disclaimer" in single_data
        print(f"[OK] 5. GET /api/v1/fish-id/history/{scan_id} verified full details with Local & Federal cards.")

        await asyncio.sleep(1.05)

        # 6. GET /api/v1/fish-id/regulations?search=Snook (Dynamic Gemini Search Regulations Library)
        regs_res = await client.get("/api/v1/fish-id/regulations?search=Snook&state=Florida")
        assert regs_res.status_code == 200
        r_list = regs_res.json()
        assert r_list["total"] >= 1
        assert "Snook" in r_list["items"][0]["species_name"]
        print(f"[OK] 6. GET /api/v1/fish-id/regulations dynamic search verified for Snook.")

        await asyncio.sleep(1.05)

        # 7. DELETE /api/v1/fish-id/history/{scan_id} (Delete History Record)
        del_res = await client.delete(f"/api/v1/fish-id/history/{scan_id}", headers=headers)
        assert del_res.status_code == 200
        print("[OK] 7. DELETE /api/v1/fish-id/history/{scan_id} verified.")

        print("\nAll Fish ID & Gemini Regulations Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
