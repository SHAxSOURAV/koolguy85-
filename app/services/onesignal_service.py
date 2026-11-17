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

        import uuid
        uuid_pids = []
        external_pids = []
        for pid in player_ids:
            clean = str(pid).strip()
            if not clean:
                continue
            try:
                uuid.UUID(clean)
                uuid_pids.append(clean)
            except (ValueError, AttributeError):
                external_pids.append(clean)

        if not uuid_pids and not external_pids:
            return False

        url = "https://onesignal.com/api/v1/notifications"
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Basic {settings.ONESIGNAL_REST_API_KEY}",
        }
        payload = {
            "app_id": settings.ONESIGNAL_APP_ID,
            "headings": {"en": title},
            "contents": {"en": message},
        }
        if uuid_pids:
            payload["include_player_ids"] = uuid_pids
        if external_pids:
            payload["target_channel"] = "push"
            payload["include_aliases"] = {"external_id": external_pids}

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

    @staticmethod
    async def send_broadcast(
        title: str,
        message: str,
        segments: Optional[List[str]] = None,
        data: Optional[dict] = None,
    ) -> bool:
        """Send push notification to all subscribed devices or specified segments via OneSignal REST API."""
        if not settings.ONESIGNAL_APP_ID or not settings.ONESIGNAL_REST_API_KEY:
            logger.warning("OneSignal credentials not configured. Push notification skipped.")
            return False

        url = "https://onesignal.com/api/v1/notifications"
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Basic {settings.ONESIGNAL_REST_API_KEY}",
        }
        payload = {
            "app_id": settings.ONESIGNAL_APP_ID,
            "headings": {"en": title},
            "contents": {"en": message},
            "included_segments": segments or ["Total Subscriptions"],
        }
        if data:
            payload["data"] = data

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    logger.info(f"OneSignal broadcast sent successfully: {response.text}")
                    return True
                else:
                    logger.error(f"OneSignal broadcast error ({response.status_code}): {response.text}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send OneSignal broadcast push notification: {e}")
            return False


onesignal_service = OneSignalService()

