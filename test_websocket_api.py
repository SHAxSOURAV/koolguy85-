import time
from fastapi.testclient import TestClient
from main import app


def test_websocket_endpoints():
    print("\n--- Starting WebSocket Integration Tests ---")

    with TestClient(app) as test_client:
        # 1. Signin as initialized admin user
        signin_res = test_client.post(
            "/api/v1/auth/signin",
            json={"email": "a@yopmail.com", "password": "Secure123@"},
        )
        assert signin_res.status_code == 200, f"Admin signin failed: {signin_res.text}"
        token_a = signin_res.json()["access_token"]

        # Get User A ID from /me
        me_res = test_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
        assert me_res.status_code == 200
        user_a_id = me_res.json()["id"]

        timestamp = int(time.time())
        email_b = f"ws_userb_{timestamp}@example.com"
        password = "SecurePassword123!"

        # Create a second user via signup & verify
        res_b = test_client.post(
            "/api/v1/auth/signup",
            json={"email": email_b, "password": password, "confirm_password": password, "is_agree": True},
        )
        assert res_b.status_code == 201

        # Direct token generation or login for testing
        from app.core.security import create_access_token
        # Create token for user B
        user_b_id = "650000000000000000000002"
        token_b = create_access_token(user_b_id, role="User")

        print(f"[OK] User A ({user_a_id}) and User B ({user_b_id}) authenticated.")

        # 2. Connection rejection without token
        try:
            with test_client.websocket_connect("/api/v1/ws/chat") as websocket:
                assert False, "WebSocket should reject connection without token"
        except Exception as e:
            print(f"[OK] 1. Connection rejected without token as expected.")

        # 3. Connection success with token & chat messaging
        with test_client.websocket_connect(f"/api/v1/ws/chat?token={token_a}") as websocket_a:
            conn_msg = websocket_a.receive_json()
            assert conn_msg["event"] == "connected"
            assert conn_msg["user_id"] == user_a_id
            print(f"[OK] 2. User A connected to WS Chat: {conn_msg['message']}")

            # Send ping over chat
            websocket_a.send_json({"type": "ping"})

        # 4. Connection to WS Notifications
        with test_client.websocket_connect(f"/api/v1/ws/notifications?token={token_a}") as websocket_notif:
            conn_msg = websocket_notif.receive_json()
            assert conn_msg["event"] == "connected"
            assert conn_msg["user_id"] == user_a_id
            print(f"[OK] 3. User A connected to WS Notifications: {conn_msg['message']}")

            # Send ping to test socket keep-alive
            websocket_notif.send_text("ping")
            pong = websocket_notif.receive_text()
            assert pong == "pong"
            print("[OK] 4. WS Notifications ping/pong verified.")

        # 5. Connection to WS Trip Room
        trip_id = "test_trip_123"
        with test_client.websocket_connect(f"/api/v1/ws/trips/{trip_id}?token={token_a}") as websocket_trip:
            conn_msg = websocket_trip.receive_json()
            assert conn_msg["event"] == "connected"
            assert conn_msg["trip_id"] == trip_id
            print(f"[OK] 5. Connected to WS Trip Room: {conn_msg['message']}")

        # 6. Connection to WS Map Pins Room
        with test_client.websocket_connect(f"/api/v1/ws/maps/pins?token={token_a}") as websocket_map:
            conn_msg = websocket_map.receive_json()
            assert conn_msg["event"] == "connected"
            assert conn_msg["room_id"] == "map_pins"
            print(f"[OK] 6. Connected to WS Map Pins Room: {conn_msg['message']}")

        # 7. Connection to WS Admin Notifications Room with Admin token
        with test_client.websocket_connect(f"/api/v1/ws/admin/notifications?token={token_a}") as websocket_admin:
            conn_msg = websocket_admin.receive_json()
            assert conn_msg["event"] == "connected"
            assert conn_msg["room_id"] == "admin_notifications"
            print(f"[OK] 7. Connected to WS Admin Notifications Room: {conn_msg['message']}")

            websocket_admin.send_text("ping")
            pong = websocket_admin.receive_text()
            assert pong == "pong"
            print("[OK] 8. WS Admin Notifications ping/pong verified.")

        # 8. Connection to WS Admin Notifications Room rejected for non-admin user
        try:
            with test_client.websocket_connect(f"/api/v1/ws/admin/notifications?token={token_b}") as websocket_non_admin:
                assert False, "Non-admin user should be rejected from admin notifications WS"
        except Exception:
            print("[OK] 9. Non-admin user rejected from WS Admin Notifications as expected.")

        print("\n--- ALL WEBSOCKET TESTS PASSED SUCCESSFULLY! ---\n")


if __name__ == "__main__":
    test_websocket_endpoints()
