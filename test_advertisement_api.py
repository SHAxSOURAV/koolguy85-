import asyncio
import io
from datetime import datetime, timedelta, timezone
from PIL import Image
from httpx import ASGITransport, AsyncClient
from main import app
from app.core.database import get_db
from app.db.init_db import init_db


def create_test_banner(color: str = "red") -> io.BytesIO:
    img = Image.new("RGB", (728, 90), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


async def run_tests():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        print("\n--- Starting Advertisement Campaign Management & Feed Injection Tests ---\n")

        db = get_db()
        now = datetime.now(timezone.utc)

        # 1. Admin Signin
        admin_login = await client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "Secure123@"},
        )
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        print("[OK] 1. Admin authenticated.")

        await asyncio.sleep(1.05)

        # 2. Create Active Campaign (running now)
        start_active = (now - timedelta(days=2)).isoformat()
        end_active = (now + timedelta(days=10)).isoformat()
        res_active = await client.post(
            "/api/v1/admin/advertisements",
            headers=admin_headers,
            data={
                "redirect_url": "https://example.com/summer-sale",
                "start_date": start_active,
                "end_date": end_active,
                "title": "Summer Fishing Rods 40% Off",
            },
            files={"file": ("active_banner.jpg", create_test_banner("red"), "image/jpeg")},
        )
        assert res_active.status_code == 201, f"Create active ad failed: {res_active.text}"
        active_ad = res_active.json()
        active_id = active_ad["id"]
        assert active_ad["status"] == "Active"
        assert active_ad["serial_no"] is not None
        print(f"[OK] 2. Active Campaign Created (ID: {active_id}, Status: {active_ad['status']}, Serial: {active_ad['serial_no']}).")

        await asyncio.sleep(1.05)

        # 3. Create Scheduled Campaign (future)
        start_sched = (now + timedelta(days=5)).isoformat()
        end_sched = (now + timedelta(days=20)).isoformat()
        res_sched = await client.post(
            "/api/v1/admin/advertisements",
            headers=admin_headers,
            data={
                "redirect_url": "https://example.com/autumn-tournament",
                "start_date": start_sched,
                "end_date": end_sched,
                "title": "Autumn Angling Tournament",
            },
            files={"file": ("sched_banner.jpg", create_test_banner("orange"), "image/jpeg")},
        )
        assert res_sched.status_code == 201
        sched_ad = res_sched.json()
        sched_id = sched_ad["id"]
        assert sched_ad["status"] == "Scheduled"
        print(f"[OK] 3. Scheduled Campaign Created (ID: {sched_id}, Status: {sched_ad['status']}).")

        await asyncio.sleep(1.05)

        # 4. Create Expired Campaign (past)
        start_exp = (now - timedelta(days=30)).isoformat()
        end_exp = (now - timedelta(days=5)).isoformat()
        res_exp = await client.post(
            "/api/v1/admin/advertisements",
            headers=admin_headers,
            data={
                "redirect_url": "https://example.com/spring-clearance",
                "start_date": start_exp,
                "end_date": end_exp,
                "title": "Spring Clearance",
            },
            files={"file": ("exp_banner.jpg", create_test_banner("blue"), "image/jpeg")},
        )
        assert res_exp.status_code == 201
        exp_ad = res_exp.json()
        exp_id = exp_ad["id"]
        assert exp_ad["status"] == "Expired"
        print(f"[OK] 4. Expired Campaign Created (ID: {exp_id}, Status: {exp_ad['status']}).")

        await asyncio.sleep(1.05)

        # 5. Admin List Advertisements: GET /api/v1/admin/advertisements
        list_all = await client.get("/api/v1/admin/advertisements", headers=admin_headers)
        assert list_all.status_code == 200
        all_data = list_all.json()
        assert all_data["total"] >= 3
        assert len(all_data["items"]) >= 3
        print(f"[OK] 5a. Admin List Advertisements verified (Total: {all_data['total']}).")

        # Test Status Filters
        list_active_only = await client.get("/api/v1/admin/advertisements?status=Active", headers=admin_headers)
        assert list_active_only.status_code == 200
        for it in list_active_only.json()["items"]:
            assert it["status"] == "Active"
        print("[OK] 5b. Status Filter 'Active' verified.")

        list_sched_only = await client.get("/api/v1/admin/advertisements?status=Scheduled", headers=admin_headers)
        assert list_sched_only.status_code == 200
        for it in list_sched_only.json()["items"]:
            assert it["status"] == "Scheduled"
        print("[OK] 5c. Status Filter 'Scheduled' verified.")

        list_exp_only = await client.get("/api/v1/admin/advertisements?status=Expired", headers=admin_headers)
        assert list_exp_only.status_code == 200
        for it in list_exp_only.json()["items"]:
            assert it["status"] == "Expired"
        print("[OK] 5d. Status Filter 'Expired' verified.")

        await asyncio.sleep(1.05)

        # 6. Admin Single Advertisement Detail: GET /api/v1/admin/advertisements/{id}
        single_res = await client.get(f"/api/v1/admin/advertisements/{active_id}", headers=admin_headers)
        assert single_res.status_code == 200
        detail = single_res.json()
        assert detail["id"] == active_id
        assert detail["redirect_url"] == "https://example.com/summer-sale"
        assert "clicks_count" in detail
        assert "unique_clicks_count" in detail
        assert "impressions_count" in detail
        assert "ctr" in detail
        assert "ctr_display" in detail
        assert "days_total" in detail
        assert "days_remaining" in detail
        assert "recent_clicks" in detail
        print(f"[OK] 6. GET /api/v1/admin/advertisements/{id} verified (Clicks: {detail['clicks_count']}, Unique: {detail['unique_clicks_count']}, CTR: {detail['ctr_display']}, Days Total: {detail['days_total']}).")

        await asyncio.sleep(1.05)

        # 7. Admin Edit / Update Advertisement: PATCH /api/v1/admin/advertisements/{id}
        edit_res = await client.patch(
            f"/api/v1/admin/advertisements/{active_id}",
            headers=admin_headers,
            data={"redirect_url": "https://example.com/exclusive-summer-deal", "title": "Mega Summer Fishing Sale"},
        )
        assert edit_res.status_code == 200
        assert edit_res.json()["redirect_url"] == "https://example.com/exclusive-summer-deal"
        assert edit_res.json()["title"] == "Mega Summer Fishing Sale"
        print("[OK] 7. PATCH /api/v1/admin/advertisements/{id} update verified.")

        await asyncio.sleep(1.05)

        # 8. User Community Feed Injection: GET /api/v1/posts
        feed_res = await client.get("/api/v1/posts", headers=admin_headers)
        assert feed_res.status_code == 200
        feed_data = feed_res.json()
        assert "advertisement" in feed_data
        assert feed_data["advertisement"] is not None
        assert feed_data["advertisement"]["is_advertisement"] is True
        assert feed_data["advertisement"]["is_sponsored"] is True
        print(f"[OK] 8. Community Feed Ad Injection verified (Ad Banner: {feed_data['advertisement']['banner_url']}, Target: {feed_data['advertisement']['redirect_url']}).")

        await asyncio.sleep(1.05)

        # 9. User Random Active Ad Endpoint: GET /api/v1/advertisements/random
        rand_ad_res = await client.get("/api/v1/advertisements/random")
        rand_ad = rand_ad_res.json()
        assert "id" in rand_ad
        assert rand_ad["is_advertisement"] is True
        assert rand_ad["is_sponsored"] is True
        print(f"[OK] 9. User Random Advertisement endpoint verified (Ad ID: {rand_ad['id']}, Target: {rand_ad['redirect_url']}).")

        await asyncio.sleep(1.05)

        # 10. User Track Click: POST /api/v1/advertisements/{id}/click
        click_res = await client.post(f"/api/v1/advertisements/{active_id}/click")
        assert click_res.status_code == 200
        active_after_click = await client.get(f"/api/v1/admin/advertisements/{active_id}", headers=admin_headers)
        assert active_after_click.json()["clicks_count"] >= 1
        print(f"[OK] 10. Click tracking verified (Clicks: {active_after_click.json()['clicks_count']}).")

        await asyncio.sleep(1.05)

        # 11. Admin Delete Advertisement: DELETE /api/v1/admin/advertisements/{id}
        del_res = await client.delete(f"/api/v1/admin/advertisements/{exp_id}", headers=admin_headers)
        assert del_res.status_code == 200
        get_deleted = await client.get(f"/api/v1/admin/advertisements/{exp_id}", headers=admin_headers)
        assert get_deleted.status_code == 404
        print("[OK] 11. DELETE /api/v1/admin/advertisements/{id} verified.")

        print("\nAll Advertisement Management & Feed Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
