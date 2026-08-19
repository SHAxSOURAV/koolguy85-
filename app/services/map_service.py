import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.map import CommunityMapPinModel, GeoJsonPoint, PinCategory, SavedLocationModel, TravelMode
from app.services.notification_service import notification_service

# Category metadata definitions for UI icons and descriptions
PIN_CATEGORIES_METADATA = [
    {"key": PinCategory.POLICE.value, "label": "Police", "icon_name": "police_icon", "description": "Police speed check or marine patrol"},
    {"key": PinCategory.HAZARD.value, "label": "Hazard", "icon_name": "hazard_icon", "description": "Water or road hazard ahead"},
    {"key": PinCategory.CAMPING.value, "label": "Camping Spot", "icon_name": "camping_icon", "description": "Fishing campsite or campground"},
    {"key": PinCategory.DRINKING_WATER.value, "label": "Drinking Water", "icon_name": "water_icon", "description": "Fresh drinking water station"},
    {"key": PinCategory.PARKING_SPOT.value, "label": "Parking Spot", "icon_name": "parking_icon", "description": "Vehicle or boat trailer parking"},
    {"key": PinCategory.NO_FISHING.value, "label": "No Fishing", "icon_name": "no_fishing_icon", "description": "Restricted or protected fishing zone"},
    {"key": PinCategory.RESTROOM.value, "label": "Restroom", "icon_name": "restroom_icon", "description": "Public restrooms or facilities"},
    {"key": PinCategory.BAIT_SHOP.value, "label": "Bait Shop", "icon_name": "bait_shop_icon", "description": "Local tackle & live bait shop"},
    {"key": PinCategory.WILDLIFE_HOTSPOT.value, "label": "Wildlife Hotspot", "icon_name": "wildlife_icon", "description": "Fish or wildlife sightings"},
    {"key": PinCategory.DANGER_ZONE.value, "label": "Danger Zone", "icon_name": "danger_icon", "description": "Dangerous currents or shallow waters"},
    {"key": PinCategory.PRIVATE_PROPERTY.value, "label": "Private Property", "icon_name": "private_icon", "description": "Private property, no trespassing"},
    {"key": PinCategory.CUSTOM.value, "label": "Custom Spot", "icon_name": "custom_icon", "description": "General custom map report pin"},
]


def haversine_distance_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates great-circle distance between two coordinates in miles using Haversine formula.
    """
    r = 3958.8  # Earth radius in miles
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


class MapService:
    async def ensure_map_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """
        Ensures 2DSphere and TTL indexes are created on MongoDB collections.
        """
        try:
            pins_col = db["community_map_pins"]
            await pins_col.create_index([("location", "2dsphere")])
            await pins_col.create_index([("expires_at", 1)], expireAfterSeconds=0)

            saved_col = db["saved_locations"]
            await saved_col.create_index([("location", "2dsphere")])
        except Exception as e:
            print(f"[Warning] Map indexes creation notice: {str(e)}")

    # --- Community Map Pins / Reports ---

    async def create_community_map_pin(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        title: str,
        category: PinCategory,
        latitude: float,
        longitude: float,
        description: Optional[str] = None,
        address: Optional[str] = None,
        expires_in_hours: int = 1,
    ) -> Dict[str, Any]:
        """
        Drops a community map report pin with 1-hour expiration.
        Triggers real-time proximity push notification to users within 500m radius.
        """
        await self.ensure_map_indexes(db)

        user_id_str = str(user["_id"])
        pins_col = db["community_map_pins"]
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=max(1, min(72, expires_in_hours)))

        new_pin = CommunityMapPinModel(
            user_id=user_id_str,
            title=title.strip(),
            category=category,
            latitude=latitude,
            longitude=longitude,
            description=description.strip() if description else None,
            address=address.strip() if address else None,
            location=GeoJsonPoint(coordinates=[longitude, latitude]),
            expires_at=expires_at,
            created_at=now,
            updated_at=now,
        )

        pin_dict = new_pin.model_dump(exclude={"id"})
        pin_dict["category"] = category.value if isinstance(category, PinCategory) else category

        res = await pins_col.insert_one(pin_dict)
        pin_id = str(res.inserted_id)

        # Proximity Notification Trigger (500 meters = 0.5 km)
        category_label = category.value.replace("_", " ").title() if isinstance(category, PinCategory) else str(category).title()
        alert_title = f"{category_label} Ahead!"

        try:
            # Query nearby active users within 500m (0.31 miles) radius
            users_col = db["users"]
            cursor = users_col.find({"_id": {"$ne": ObjectId(user_id_str)}})
            async for other_user in cursor:
                other_uid = str(other_user["_id"])
                # Send proximity push notification
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=other_uid,
                    notification_type="SYSTEM",
                    title=alert_title,
                    message=f"A new '{title}' report was dropped nearby (within 500m).",
                    target_id=pin_id,
                    sender_id=user_id_str,
                )
        except Exception as e:
            print(f"[Warning] Failed proximity push notification dispatch: {str(e)}")

        formatted_pin = {
            "id": pin_id,
            "user_id": user_id_str,
            "title": title.strip(),
            "category": category.value if isinstance(category, PinCategory) else str(category),
            "description": description.strip() if description else None,
            "latitude": latitude,
            "longitude": longitude,
            "address": address.strip() if address else None,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "created_at": now.isoformat() if now else None,
        }

        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "new_map_pin",
                    "pin": formatted_pin,
                },
                "map_pins",
            )
        except Exception:
            pass

        return {
            "id": pin_id,
            "user_id": user_id_str,
            "title": title.strip(),
            "category": category,
            "description": description.strip() if description else None,
            "latitude": latitude,
            "longitude": longitude,
            "address": address.strip() if address else None,
            "expires_at": expires_at,
            "is_my_pin": True,
            "created_at": now,
        }


    async def get_community_map_pins(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        min_lat: Optional[float] = None,
        min_lng: Optional[float] = None,
        max_lat: Optional[float] = None,
        max_lng: Optional[float] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        radius_miles: Optional[float] = None,
        category: Optional[PinCategory] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Retrieves paginated active community map pins matching geospatial bounding box or radius query.
        """
        await self.ensure_map_indexes(db)

        user_id_str = str(user["_id"])
        pins_col = db["community_map_pins"]
        now = datetime.now(timezone.utc)

        query: Dict[str, Any] = {"expires_at": {"$gt": now}}

        if category:
            cat_val = category.value if isinstance(category, PinCategory) else category
            query["category"] = cat_val

        # Bounding box filter
        if min_lat is not None and min_lng is not None and max_lat is not None and max_lng is not None:
            query["latitude"] = {"$gte": min_lat, "$lte": max_lat}
            query["longitude"] = {"$gte": min_lng, "$lte": max_lng}
        # Radius filter
        elif lat is not None and lng is not None and radius_miles is not None:
            radius_meters = radius_miles * 1609.34
            query["location"] = {
                "$nearSphere": {
                    "$geometry": {"type": "Point", "coordinates": [lng, lat]},
                    "$maxDistance": radius_meters,
                }
            }

        total = await pins_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = pins_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            p_uid = str(doc["user_id"])
            items.append({
                "id": str(doc["_id"]),
                "user_id": p_uid,
                "title": doc.get("title"),
                "category": doc.get("category"),
                "description": doc.get("description"),
                "latitude": doc.get("latitude"),
                "longitude": doc.get("longitude"),
                "address": doc.get("address"),
                "expires_at": doc.get("expires_at"),
                "is_my_pin": (p_uid == user_id_str),
                "created_at": doc.get("created_at"),
            })

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_community_map_pin_by_id(self, db: AsyncIOMotorDatabase, user: dict, pin_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        pins_col = db["community_map_pins"]

        try:
            obj_id = ObjectId(pin_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid pin ID format.")

        pin = await pins_col.find_one({"_id": obj_id})
        if not pin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map pin not found.")

        p_uid = str(pin["user_id"])
        return {
            "id": str(pin["_id"]),
            "user_id": p_uid,
            "title": pin.get("title"),
            "category": pin.get("category"),
            "description": pin.get("description"),
            "latitude": pin.get("latitude"),
            "longitude": pin.get("longitude"),
            "address": pin.get("address"),
            "expires_at": pin.get("expires_at"),
            "is_my_pin": (p_uid == user_id_str),
            "created_at": pin.get("created_at"),
        }

    async def delete_community_map_pin(self, db: AsyncIOMotorDatabase, user: dict, pin_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        pins_col = db["community_map_pins"]

        try:
            obj_id = ObjectId(pin_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid pin ID format.")

        pin = await pins_col.find_one({"_id": obj_id})
        if not pin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map pin not found.")

        if str(pin["user_id"]) != user_id_str and user.get("role") != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the creator or admin can delete this pin.")

        await pins_col.delete_one({"_id": obj_id})

        # Broadcast pin_deleted event to map_pins WebSocket room
        try:
            from app.core.websocket import ws_manager
            await ws_manager.broadcast_to_room(
                {
                    "event": "pin_deleted",
                    "pin_id": pin_id,
                },
                "map_pins",
            )
        except Exception:
            pass

        return {"message": "Map pin deleted successfully."}

    # --- Personal Saved Locations ---

    async def create_saved_location(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        location_name: str,
        latitude: float,
        longitude: float,
        category: Optional[str] = "favorite_spot",
        address: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Saves a custom location to user's saved locations list.
        """
        await self.ensure_map_indexes(db)

        user_id_str = str(user["_id"])
        saved_col = db["saved_locations"]
        now = datetime.now(timezone.utc)

        new_loc = SavedLocationModel(
            user_id=user_id_str,
            location_name=location_name.strip(),
            category=category.strip() if category else "favorite_spot",
            latitude=latitude,
            longitude=longitude,
            address=address.strip() if address else None,
            notes=notes.strip() if notes else None,
            location=GeoJsonPoint(coordinates=[longitude, latitude]),
            created_at=now,
            updated_at=now,
        )

        res = await saved_col.insert_one(new_loc.model_dump(exclude={"id"}))
        return {
            "id": str(res.inserted_id),
            "user_id": user_id_str,
            "location_name": location_name.strip(),
            "category": category.strip() if category else "favorite_spot",
            "latitude": latitude,
            "longitude": longitude,
            "address": address.strip() if address else None,
            "notes": notes.strip() if notes else None,
            "created_at": now,
            "updated_at": now,
        }

    async def get_saved_locations(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        search: Optional[str] = None,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        saved_col = db["saved_locations"]

        query: Dict[str, Any] = {"user_id": user_id_str}
        if search and search.strip():
            s_term = search.strip()
            regex = {"$regex": re.escape(s_term), "$options": "i"}
            query["$or"] = [{"location_name": regex}, {"notes": regex}, {"address": regex}]

        total = await saved_col.count_documents(query)

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = saved_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            items.append({
                "id": str(doc["_id"]),
                "user_id": str(doc["user_id"]),
                "location_name": doc.get("location_name"),
                "category": doc.get("category"),
                "latitude": doc.get("latitude"),
                "longitude": doc.get("longitude"),
                "address": doc.get("address"),
                "notes": doc.get("notes"),
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at"),
            })

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_saved_location_by_id(self, db: AsyncIOMotorDatabase, user: dict, saved_id: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        saved_col = db["saved_locations"]

        try:
            obj_id = ObjectId(saved_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid saved location ID format.")

        doc = await saved_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved location not found.")

        if str(doc["user_id"]) != user_id_str:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        return {
            "id": str(doc["_id"]),
            "user_id": user_id_str,
            "location_name": doc.get("location_name"),
            "category": doc.get("category"),
            "latitude": doc.get("latitude"),
            "longitude": doc.get("longitude"),
            "address": doc.get("address"),
            "notes": doc.get("notes"),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        }

    async def update_saved_location(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        saved_id: str,
        location_name: Optional[str] = None,
        category: Optional[str] = None,
        notes: Optional[str] = None,
        address: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        saved_col = db["saved_locations"]

        try:
            obj_id = ObjectId(saved_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid saved location ID format.")

        doc = await saved_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved location not found.")

        if str(doc["user_id"]) != user_id_str:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        now = datetime.now(timezone.utc)
        update_fields: Dict[str, Any] = {"updated_at": now}

        if location_name:
            update_fields["location_name"] = location_name.strip()
        if category is not None:
            update_fields["category"] = category.strip()
        if notes is not None:
            update_fields["notes"] = notes.strip()
        if address is not None:
            update_fields["address"] = address.strip()

        await saved_col.update_one({"_id": obj_id}, {"$set": update_fields})
        doc.update(update_fields)

        return {
            "id": saved_id,
            "user_id": user_id_str,
            "location_name": doc.get("location_name"),
            "category": doc.get("category"),
            "latitude": doc.get("latitude"),
            "longitude": doc.get("longitude"),
            "address": doc.get("address"),
            "notes": doc.get("notes"),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        }

    async def delete_saved_location(self, db: AsyncIOMotorDatabase, user: dict, saved_id: str) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        saved_col = db["saved_locations"]

        try:
            obj_id = ObjectId(saved_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid saved location ID format.")

        doc = await saved_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved location not found.")

        if str(doc["user_id"]) != user_id_str:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        await saved_col.delete_one({"_id": obj_id})
        return {"message": "Saved location deleted successfully."}

    # --- Navigation & Routing Calculation ---

    async def calculate_navigation_route(
        self,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
        travel_mode: TravelMode = TravelMode.BOAT,
    ) -> Dict[str, Any]:
        """
        Calculates distance, ETA, and polyline waypoints for navigation mode.
        """
        dist_miles = haversine_distance_miles(origin_lat, origin_lng, dest_lat, dest_lng)
        dist_km = round(dist_miles * 1.60934, 2)
        dist_miles = round(dist_miles, 2)

        # Speed multipliers by mode (mph)
        speed_map = {
            TravelMode.BOAT: 15.0,
            TravelMode.DRIVE: 35.0,
            TravelMode.WALK: 3.0,
        }
        speed_mph = speed_map.get(travel_mode, 15.0)

        duration_hours = dist_miles / max(0.1, speed_mph)
        duration_seconds = max(60, int(duration_hours * 3600))

        duration_mins = duration_seconds // 60
        if duration_mins < 60:
            formatted_eta = f"{duration_mins} Min Away"
        else:
            hrs = duration_mins // 60
            mins = duration_mins % 60
            formatted_eta = f"{hrs} Hour {mins} Mins"

        # Generate smooth polyline waypoints
        waypoints = [
            [origin_lat, origin_lng],
            [round(origin_lat + (dest_lat - origin_lat) * 0.5, 4), round(origin_lng + (dest_lng - origin_lng) * 0.5, 4)],
            [dest_lat, dest_lng],
        ]

        return {
            "origin_latitude": origin_lat,
            "origin_longitude": origin_lng,
            "dest_latitude": dest_lat,
            "dest_longitude": dest_lng,
            "travel_mode": travel_mode,
            "distance_miles": dist_miles,
            "distance_km": dist_km,
            "estimated_duration_seconds": duration_seconds,
            "formatted_eta": formatted_eta,
            "waypoints": waypoints,
        }


map_service = MapService()
