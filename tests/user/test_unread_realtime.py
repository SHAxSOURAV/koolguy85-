"""
Comprehensive unit and integration tests for Unread Real-Time counters
(Notifications and Messages), covering service calculations, edge cases,
REST endpoints, and WebSocket event triggers.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

from tests.conftest import FAKE_USER_ID
from app.services.unread_realtime_service import UnreadRealtimeService, unread_realtime_service


class TestUnreadRealtimeServiceCalculations:
    @pytest.fixture
    def service(self):
        return UnreadRealtimeService()

    async def test_calculate_unread_notifications_positive(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=14)
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_notifications(mock_db, FAKE_USER_ID)
        assert res["have_unread_notifications"] is True
        assert res["unread_notification_count"] == 14
        mock_col.count_documents.assert_called_once_with({
            "user_id": FAKE_USER_ID,
            "is_read": False,
        })

    async def test_calculate_unread_notifications_zero(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=0)
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_notifications(mock_db, FAKE_USER_ID)
        assert res["have_unread_notifications"] is False
        assert res["unread_notification_count"] == 0

    async def test_calculate_unread_notifications_empty_or_none_user(self, service):
        mock_db = MagicMock()
        res_none = await service.calculate_unread_notifications(mock_db, None)
        assert res_none == {"have_unread_notifications": False, "unread_notification_count": 0}

        res_empty = await service.calculate_unread_notifications(mock_db, "   ")
        assert res_empty == {"have_unread_notifications": False, "unread_notification_count": 0}

    async def test_calculate_unread_notifications_db_exception(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(side_effect=Exception("Database failure"))
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_notifications(mock_db, FAKE_USER_ID)
        assert res == {"have_unread_notifications": False, "unread_notification_count": 0}

    async def test_calculate_unread_messages_positive(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=5)

        cursor_mock = MagicMock()
        cursor_mock.to_list = AsyncMock(return_value=[{"total_unread": 2}])
        mock_col.aggregate = MagicMock(return_value=cursor_mock)
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_messages(mock_db, FAKE_USER_ID)
        assert res["have_unread_messages"] is True
        assert res["unread_message_count"] == 5
        assert res["unread_conversations_count"] == 2

    async def test_calculate_unread_messages_zero(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=0)

        cursor_mock = MagicMock()
        cursor_mock.to_list = AsyncMock(return_value=[])
        mock_col.aggregate = MagicMock(return_value=cursor_mock)
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_messages(mock_db, FAKE_USER_ID)
        assert res["have_unread_messages"] is False
        assert res["unread_message_count"] == 0
        assert res["unread_conversations_count"] == 0

    async def test_calculate_unread_messages_empty_or_none_user(self, service):
        mock_db = MagicMock()
        res_none = await service.calculate_unread_messages(mock_db, None)
        assert res_none == {
            "have_unread_messages": False,
            "unread_message_count": 0,
            "unread_conversations_count": 0,
        }

        res_empty = await service.calculate_unread_messages(mock_db, "")
        assert res_empty == {
            "have_unread_messages": False,
            "unread_message_count": 0,
            "unread_conversations_count": 0,
        }

    async def test_calculate_unread_messages_db_exception(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(side_effect=Exception("DB down"))
        mock_db.__getitem__.return_value = mock_col

        res = await service.calculate_unread_messages(mock_db, FAKE_USER_ID)
        assert res == {
            "have_unread_messages": False,
            "unread_message_count": 0,
            "unread_conversations_count": 0,
        }


class TestUnreadRealtimeServicePush:
    @pytest.fixture
    def service(self):
        return UnreadRealtimeService()

    async def test_push_unread_notifications_count(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=3)
        mock_db.__getitem__.return_value = mock_col

        with patch("app.services.unread_realtime_service.ws_manager.send_personal_message", new_callable=AsyncMock) as mock_send:
            payload = await service.push_unread_notifications_count(mock_db, FAKE_USER_ID)
            assert payload["event"] == "unread_notifications_count"
            assert payload["have_unread_notifications"] is True
            assert payload["unread_notification_count"] == 3
            assert payload["data"]["unread_notification_count"] == 3
            mock_send.assert_called_once_with(payload, FAKE_USER_ID)

    async def test_push_unread_messages_count(self, service):
        mock_db = MagicMock()
        mock_col = MagicMock()
        mock_col.count_documents = AsyncMock(return_value=1)
        cursor_mock = MagicMock()
        cursor_mock.to_list = AsyncMock(return_value=[{"total_unread": 1}])
        mock_col.aggregate = MagicMock(return_value=cursor_mock)
        mock_db.__getitem__.return_value = mock_col

        with patch("app.services.unread_realtime_service.ws_manager.send_personal_message", new_callable=AsyncMock) as mock_send:
            payload = await service.push_unread_messages_count(mock_db, FAKE_USER_ID)
            assert payload["event"] == "unread_messages_count"
            assert payload["have_unread_messages"] is True
            assert payload["unread_message_count"] == 1
            assert payload["unread_conversations_count"] == 1
            assert payload["data"]["unread_message_count"] == 1
            mock_send.assert_called_once_with(payload, FAKE_USER_ID)

    async def test_push_all_unread_counts(self, service):
        mock_db = MagicMock()
        mock_notif_col = MagicMock()
        mock_notif_col.count_documents = AsyncMock(return_value=7)

        mock_msg_col = MagicMock()
        mock_msg_col.count_documents = AsyncMock(return_value=2)
        cursor_mock = MagicMock()
        cursor_mock.to_list = AsyncMock(return_value=[{"total_unread": 1}])
        mock_msg_col.aggregate = MagicMock(return_value=cursor_mock)

        def col_side_effect(name):
            if name == "user_notifications":
                return mock_notif_col
            return mock_msg_col

        mock_db.__getitem__.side_effect = col_side_effect

        with patch("app.services.unread_realtime_service.ws_manager.send_personal_message", new_callable=AsyncMock) as mock_send:
            payload = await service.push_all_unread_counts(mock_db, FAKE_USER_ID)
            assert payload["event"] == "unread_counts"
            assert payload["notifications"]["unread_notification_count"] == 7
            assert payload["messages"]["unread_message_count"] == 2
            # 3 messages sent: notif push, msg push, and combined push
            assert mock_send.call_count == 3


class TestUnreadProfileFlowRestEndpoints:
    async def test_rest_unread_notifications_count(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_notifications"].count_documents = AsyncMock(return_value=14)
        resp = await client.get("/api/v1/profile/unread-notifications-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_notifications"] is True
        assert data["unread_notification_count"] == 14

    async def test_rest_unread_messages_count(self, client, mock_db_with_user, user_auth_header):
        mock_db_with_user["user_messages"].count_documents = AsyncMock(return_value=1)
        cursor_mock = MagicMock()
        cursor_mock.to_list = AsyncMock(return_value=[{"total_unread": 1}])
        mock_db_with_user["user_messages"].aggregate = MagicMock(return_value=cursor_mock)

        resp = await client.get("/api/v1/profile/unread-messages-count", headers=user_auth_header)
        assert resp.status_code == 200
        data = resp.json()
        assert data["have_unread_messages"] is True
        assert data["unread_message_count"] == 1
        assert data["unread_conversations_count"] == 1
