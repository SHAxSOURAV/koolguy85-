import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.map import GeoJsonPoint, PinCategory, UserLocationModel

logger = logging.getLogger("proximity_service")

# Exact Constants
EARTH_RADIUS_MILES = 3958.7613
QUARTER_MILE_MILES = 0.25
QUARTER_MILE_METERS = 402.336  # 0.25 miles * 1609.344 meters/mile


def haversine_distance_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS coordinates in miles."""
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_MILES * c


# In-memory recent alerts suppression cache: "user_id:pin_id" -> timestamp
_RECENT_USER_PIN_ALERTS: Dict[str, datetime] = {}


class ProximityService:
    """
    Modular Geospatial Proximity & User GPS Tracking Engine:
    1. Real-time GPS location ingestion via HTTP and WebSocket.
    2. MongoDB 2dsphere spherical geospatial querying for nearby anglers.
    3. Low-latency quarter-mile (402.3m) hazard alert dispatching via WebSockets & Push Notifications.
    """

    async def ensure_location_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """Ensures 2dsphere and TTL indexes are established on user_locations."""
        try:
            loc_col = db["user_locations"]
            await loc_col.create_index([("location", "2dsphere")])
            await loc_col.create_index([("user_id", 1)], unique=True)
            await loc_col.create_index([("updated_at", 1)], expireAfterSeconds=86400 * 7)  # Auto-expire after 7 days
        except Exception as e:
            logger.warning(f"User location index notice: {e}")

    async def update_user_location(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        latitude: float,
        longitude: float,
        speed_mph: Optional[float] = None,
        heading_degrees: Optional[float] = None,
        accuracy_meters: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Records or updates an angler's latest GPS position in MongoDB with 2dsphere indexing.
        Also scans for any active pins within a quarter-mile radius and alerts the user if entering.
        """
        await self.ensure_location_indexes(db)

        # Validate coordinate boundaries
        lat_clean = max(-90.0, min(90.0, float(latitude)))
        lng_clean = max(-180.0, min(180.0, float(longitude)))
        now = datetime.now(timezone.utc)

        loc_doc = {
            "user_id": str(user_id),
            "latitude": lat_clean,
            "longitude": lng_clean,
            "location": {
                "type": "Point",
                "coordinates": [lng_clean, lat_clean],  # GeoJSON: [longitude, latitude]
            },
            "speed_mph": round(speed_mph, 1) if speed_mph is not None else None,
            "heading_degrees": round(heading_degrees, 1) if heading_degrees is not None else None,
            "accuracy_meters": round(accuracy_meters, 1) if accuracy_meters is not None else None,
            "updated_at": now,
        }

        loc_col = db["user_locations"]
        await loc_col.update_one(
            {"user_id": str(user_id)},
            {"$set": loc_doc},
            upsert=True,
        )
        print(f"📍 [PROXIMITY] GPS saved user={user_id} lat={lat_clean:.6f} lng={lng_clean:.6f} speed={loc_doc['speed_mph']} heading={loc_doc['heading_degrees']}")

        # Scan for existing active pins within quarter-mile radius that this moving user just approached
        try:
            await self.check_and_alert_nearby_pins_for_user(
                db=db,
                user_id=str(user_id),
                latitude=lat_clean,
                longitude=lng_clean,
            )
        except Exception as scan_err:
            logger.warning(f"Error scanning nearby pins for user {user_id}: {scan_err}")

        return {
            "user_id": str(user_id),
            "latitude": lat_clean,
            "longitude": lng_clean,
            "speed_mph": loc_doc["speed_mph"],
            "heading_degrees": loc_doc["heading_degrees"],
            "accuracy_meters": loc_doc["accuracy_meters"],
            "updated_at": now,
            "message": "Location updated successfully.",
        }

    async def check_and_alert_nearby_pins_for_user(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        latitude: float,
        longitude: float,
        radius_meters: float = QUARTER_MILE_METERS,
    ) -> int:
        """
        When a user updates their GPS position, finds all active community pins within quarter-mile (402.3m).
        If the user has not been alerted for that pin in the last 15 minutes, dispatches:
        1. WebSocket 'hazard_proximity_alert' frame if connected.
        2. Push Notification via OneSignal/FCM if in background/offline.
        """
        pins_col = db["community_map_pins"]
        now = datetime.now(timezone.utc)

        # Purge stale suppression cache entries older than 1 hour
        cutoff_cleanup = now - timedelta(hours=1)
        for k in list(_RECENT_USER_PIN_ALERTS.keys()):
            if _RECENT_USER_PIN_ALERTS[k] < cutoff_cleanup:
                _RECENT_USER_PIN_ALERTS.pop(k, None)

        # Geospatial query for active pins within quarter-mile
        query = {
            "location": {
                "$nearSphere": {
                    "$geometry": {
                        "type": "Point",
                        "coordinates": [longitude, latitude],
                    },
                    "$maxDistance": radius_meters,
                }
            },
            "expires_at": {"$gt": now},
            "user_id": {"$ne": str(user_id)},
        }

        cursor = pins_col.find(query).limit(10)
        alerts_sent = 0

        from app.core.websocket import ws_manager
        from app.services.notification_service import notification_service

        is_online = ws_manager.is_user_connected(str(user_id))

        async for pin in cursor:
            pin_id = str(pin["_id"])
            alert_key = f"{user_id}:{pin_id}"

            # 15-minute suppression window to prevent alert spamming on every GPS tick
            last_alerted = _RECENT_USER_PIN_ALERTS.get(alert_key)
            if last_alerted and (now - last_alerted) < timedelta(minutes=15):
                continue

            pin_lat = pin.get("latitude")
            pin_lng = pin.get("longitude")
            if pin_lat is None or pin_lng is None:
                continue

            dist_miles = haversine_distance_miles(latitude, longitude, pin_lat, pin_lng)
            dist_meters = dist_miles * 1609.344

            if dist_miles > (QUARTER_MILE_MILES + 0.01):
                continue

            _RECENT_USER_PIN_ALERTS[alert_key] = now
            print(f"⚠️  [PROXIMITY] User {user_id} is {dist_miles:.3f}mi ({dist_meters:.0f}m) from pin '{pin.get('title')}' (pin_id={pin_id}, cat={category})")

            category = str(pin.get("category") or "hazard")
            category_label = category.replace("_", " ").title()
            alert_title = f"⚠️ {category_label} Alert Ahead!"
            pin_title = pin.get("title") or "Report"

            formatted_pin = {
                "id": pin_id,
                "user_id": str(pin.get("user_id")),
                "title": pin_title,
                "category": category,
                "description": pin.get("description"),
                "latitude": pin_lat,
                "longitude": pin_lng,
                "address": pin.get("address"),
                "expires_at": pin.get("expires_at").isoformat() if hasattr(pin.get("expires_at"), "isoformat") else str(pin.get("expires_at")),
                "is_my_pin": False,
                "created_at": pin.get("created_at").isoformat() if hasattr(pin.get("created_at"), "isoformat") else str(pin.get("created_at")),
            }

            # 1. Real-time WebSocket delivery
            if is_online:
                alert_frame = {
                    "event": "hazard_proximity_alert",
                    "distance_miles": round(dist_miles, 2),
                    "distance_meters": round(dist_meters, 0),
                    "pin": formatted_pin,
                }
                await ws_manager.send_personal_message(alert_frame, str(user_id))
                print(f"🚨 [PROXIMITY] Sent 'hazard_proximity_alert' WS → user={user_id} for pin_id={pin_id} ({dist_meters:.0f}m away)")
                alerts_sent += 1

            # 2. Push Notification fallback / companion
            try:
                dist_str = f"{round(dist_miles, 2)} mi" if dist_miles >= 0.1 else f"{int(round(dist_meters, 0))}m"
                msg_body = f"Caution: '{pin_title}' is {dist_str} ahead of your current location."
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=str(user_id),
                    notification_type="HAZARD_ALERT",
                    title=alert_title,
                    message=msg_body,
                    target_id=pin_id,
                    sender_id=str(pin.get("user_id")),
                )
                if not is_online:
                    alerts_sent += 1
            except Exception as notify_err:
                logger.warning(f"Push notification error for user {user_id}: {notify_err}")

        if alerts_sent > 0:
            print(f"📊 [PROXIMITY] Total {alerts_sent} alert(s) sent to user={user_id} for nearby pins")
        return alerts_sent

    async def get_user_location(self, db: AsyncIOMotorDatabase, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves last known GPS coordinate for a user."""
        loc_col = db["user_locations"]
        doc = await loc_col.find_one({"user_id": str(user_id)})
        if not doc:
            return None
        return {
            "user_id": str(doc["user_id"]),
            "latitude": doc.get("latitude"),
            "longitude": doc.get("longitude"),
            "speed_mph": doc.get("speed_mph"),
            "heading_degrees": doc.get("heading_degrees"),
            "accuracy_meters": doc.get("accuracy_meters"),
            "updated_at": doc.get("updated_at"),
        }

    async def dispatch_hazard_proximity_alerts(
        self,
        db: AsyncIOMotorDatabase,
        pin_id: str,
        reporter_user_id: str,
        title: str,
        category: str,
        latitude: float,
        longitude: float,
        description: Optional[str] = None,
        address: Optional[str] = None,
        expires_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        radius_meters: float = QUARTER_MILE_METERS,
    ) -> int:
        """
        Identifies active users within exact quarter-mile (402.3m) radius and dispatches:
        1. Live WebSocket 'hazard_proximity_alert' event to online users.
        2. Push Notifications via OneSignal/FCM to background/offline users.
        """
        await self.ensure_location_indexes(db)

        loc_col = db["user_locations"]
        now = datetime.now(timezone.utc)
        active_cutoff = now - timedelta(hours=3)  # Active in the last 3 hours

        # MongoDB $near spherical query over 2dsphere index
        query = {
            "location": {
                "$near": {
                    "$geometry": {
                        "type": "Point",
                        "coordinates": [longitude, latitude],
                    },
                    "$maxDistance": radius_meters,
                }
            },
            "user_id": {"$ne": str(reporter_user_id)},
            "updated_at": {"$gte": active_cutoff},
        }

        nearby_cursor = loc_col.find(query).limit(100)
        nearby_locations = [doc async for doc in nearby_cursor]

        if not nearby_locations:
            print(f"📡 [PROXIMITY DISPATCH] No users within {radius_meters:.0f}m of new pin '{title}' at ({latitude}, {longitude})")
            return 0

        print(f"📡 [PROXIMITY DISPATCH] Found {len(nearby_locations)} user(s) within {radius_meters:.0f}m of new pin '{title}' (pin_id={pin_id})")

        from app.core.websocket import ws_manager
        from app.services.notification_service import notification_service

        category_label = category.replace("_", " ").title()
        alert_title = f"⚠️ {category_label} Alert Ahead!"
        formatted_pin = {
            "id": pin_id,
            "user_id": str(reporter_user_id),
            "title": title.strip(),
            "category": category,
            "description": description.strip() if description else None,
            "latitude": latitude,
            "longitude": longitude,
            "address": address.strip() if address else None,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "is_my_pin": False,
            "created_at": created_at.isoformat() if created_at else now.isoformat(),
        }

        alerts_sent = 0
        for user_loc in nearby_locations:
            target_uid = str(user_loc["user_id"])
            u_lat = user_loc.get("latitude")
            u_lng = user_loc.get("longitude")

            if u_lat is None or u_lng is None:
                continue

            dist_miles = haversine_distance_miles(latitude, longitude, u_lat, u_lng)
            dist_meters = dist_miles * 1609.344

            # Verify mathematically within quarter mile
            if dist_miles > (QUARTER_MILE_MILES + 0.01):
                continue

            is_online = ws_manager.is_user_connected(target_uid)

            # 1. Real-time WebSocket delivery
            if is_online:
                alert_frame = {
                    "event": "hazard_proximity_alert",
                    "distance_miles": round(dist_miles, 2),
                    "distance_meters": round(dist_meters, 0),
                    "pin": formatted_pin,
                }
                await ws_manager.send_personal_message(alert_frame, target_uid)
                print(f"🚨 [PROXIMITY DISPATCH] Sent 'hazard_proximity_alert' WS → user={target_uid} ({dist_meters:.0f}m away, online)")
                alerts_sent += 1

            # 2. Push Notification fallback / companion
            try:
                dist_str = f"{round(dist_miles, 2)} mi" if dist_miles >= 0.1 else f"{int(round(dist_meters, 0))}m"
                msg_body = f"A '{title}' report was dropped {dist_str} from your location."
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=target_uid,
                    notification_type="HAZARD_ALERT",
                    title=alert_title,
                    message=msg_body,
                    target_id=pin_id,
                    sender_id=str(reporter_user_id),
                )
                if not is_online:
                    alerts_sent += 1
            except Exception as notify_err:
                logger.warning(f"Push notification dispatch error for user {target_uid}: {notify_err}")

        if alerts_sent > 0:
            print(f"📊 [PROXIMITY DISPATCH] Total {alerts_sent} alert(s) dispatched for pin_id={pin_id}")
        return alerts_sent


proximity_service = ProximityService()
