import logging
from typing import List, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger("onesignal_service")


class OneSignalService:
    @staticmethod
    async def send_notification(
        player_ids: List[str],
        title: str,
        message: str,
        data: Optional[dict] = None,
    ) -> bool:
        """Send push notification via OneSignal REST API."""
        if not settings.ONESIGNAL_APP_ID or not settings.ONESIGNAL_REST_API_KEY:
            logger.warning("OneSignal credentials not configured. Push notification skipped.")
            return False

        if not player_ids:
            return False

        url = "https://onesignal.com/api/v1/notifications"
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Basic {settings.ONESIGNAL_REST_API_KEY}",
        }
        payload = {
            "app_id": settings.ONESIGNAL_APP_ID,
            "include_player_ids": player_ids,
            "headings": {"en": title},
            "contents": {"en": message},
        }
        if data:
            payload["data"] = data

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    logger.info(f"OneSignal notification sent successfully to player_ids: {player_ids}")
                    return True
                else:
                    logger.error(f"OneSignal error ({response.status_code}): {response.text}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send OneSignal push notification: {e}")
            return False


onesignal_service = OneSignalService()
