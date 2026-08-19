import asyncio
from httpx import ASGITransport, AsyncClient
from main import create_app
from app.db.init_db import init_db


async def run_tests():
    await init_db()
    print("\n--- Starting Multi-Mode Server (User / Admin / All) Architecture Tests ---\n")

    # -------------------------------------------------------------
    # 1. USER MODE TESTS (Port 7777 - Admin endpoints hidden)
    # -------------------------------------------------------------
    user_app = create_app(mode="user")
    transport_user = ASGITransport(app=user_app)
    async with AsyncClient(transport=transport_user, base_url="http://test") as client:
        # Check root health
        root_res = await client.get("/")
        assert root_res.status_code == 200
        root_json = root_res.json()
        assert root_json["mode"] == "user"
        assert "user mode" in root_json["message"]

        # Check OpenAPI Schema
        openapi_res = await client.get("/openapi.json")
        assert openapi_res.status_code == 200
        openapi = openapi_res.json()
        paths = openapi.get("paths", {})

        # Verify User routes ARE present
        assert "/api/v1/auth/signup" in paths
        assert "/api/v1/auth/verify-email" in paths
        assert "/api/v1/auth/signin" in paths
        assert "/api/v1/auth/me" in paths
        assert "/api/v1/posts" in paths
        assert "/api/v1/trips" in paths
        assert "/api/v1/maps/pins" in paths
        assert "/api/v1/fish-id/history" in paths
        assert "/api/v1/messages" in paths
        assert "/api/v1/notifications" in paths

        # Verify Admin routes are NOT present (hidden from user docs)
        assert "/api/v1/admin/verifications" not in paths
        assert "/api/v1/admin/notifications" not in paths
        assert "/api/v1/admin/cms/terms-and-conditions" not in paths
        assert "/api/v1/auth/admin/create-admin" not in paths

        # Verify hitting admin route on user app returns 404
        admin_req = await client.get("/api/v1/admin/verifications")
        assert admin_req.status_code == 404

        print("[OK] 1. User Mode (Port 7777) Verified: Only User APIs present, all Admin APIs hidden.")

    await asyncio.sleep(1.05)

    # -------------------------------------------------------------
    # 2. ADMIN MODE TESTS (Port 7778 - Admin Dashboard API)
    # -------------------------------------------------------------
    admin_app = create_app(mode="admin")
    transport_admin = ASGITransport(app=admin_app)
    async with AsyncClient(transport=transport_admin, base_url="http://test") as client:
        # Check root health
        root_res = await client.get("/")
        assert root_res.status_code == 200
        root_json = root_res.json()
        assert root_json["mode"] == "admin"
        assert "admin mode" in root_json["message"]

        # Check OpenAPI Schema
        openapi_res = await client.get("/openapi.json")
        assert openapi_res.status_code == 200
        openapi = openapi_res.json()
        paths = openapi.get("paths", {})

        # Verify Admin routes ARE present
        assert "/api/v1/admin/verifications" in paths
        assert "/api/v1/admin/notifications" in paths
        assert "/api/v1/admin/cms/terms-and-conditions" in paths
        assert "/api/v1/auth/admin/create-admin" in paths
        assert "/api/v1/auth/signin" in paths
        assert "/api/v1/auth/me" in paths

        # Verify User routes are NOT present
        assert "/api/v1/auth/signup" not in paths
        assert "/api/v1/auth/verify-email" not in paths
        assert "/api/v1/posts" not in paths
        assert "/api/v1/trips" not in paths
        assert "/api/v1/maps/pins" not in paths
        assert "/api/v1/fish-id/history" not in paths

        # Verify hitting user route on admin app returns 404
        user_req = await client.get("/api/v1/posts")
        assert user_req.status_code == 404

        print("[OK] 2. Admin Mode (Port 7778) Verified: Only Admin APIs present, User APIs hidden.")

    await asyncio.sleep(1.05)

    # -------------------------------------------------------------
    # 3. ALL SECTIONS MODE TESTS (Port 7776 - Complete API)
    # -------------------------------------------------------------
    all_app = create_app(mode="all")
    transport_all = ASGITransport(app=all_app)
    async with AsyncClient(transport=transport_all, base_url="http://test") as client:
        # Check root health
        root_res = await client.get("/")
        assert root_res.status_code == 200
        root_json = root_res.json()
        assert root_json["mode"] == "all"
        assert "all mode" in root_json["message"]

        # Check OpenAPI Schema
        openapi_res = await client.get("/openapi.json")
        assert openapi_res.status_code == 200
        openapi = openapi_res.json()
        paths = openapi.get("paths", {})

        # Verify BOTH User and Admin routes ARE present
        assert "/api/v1/auth/signup" in paths
        assert "/api/v1/posts" in paths
        assert "/api/v1/trips" in paths
        assert "/api/v1/admin/verifications" in paths
        assert "/api/v1/admin/notifications" in paths
        assert "/api/v1/admin/cms/terms-and-conditions" in paths
        assert "/api/v1/auth/admin/create-admin" in paths

        print("[OK] 3. All Sections Mode (Port 7776) Verified: Both User and Admin APIs present.")

    print("\nAll Multi-Mode Server Architecture Tests Completed Successfully!\n")


if __name__ == "__main__":
    asyncio.run(run_tests())
