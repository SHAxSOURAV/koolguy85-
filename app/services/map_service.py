import math
import re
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
    {"key": PinCategory.HAZARD.value, "label": "Hazard", "icon_name": "hazard_icon", "description": "Navigation hazard or obstruction in water/road"},
    {"key": PinCategory.DEBRIS.value, "label": "Debris", "icon_name": "debris_icon", "description": "Floating debris, logs, or trash in the water"},
    {"key": PinCategory.SHALLOW_WATER.value, "label": "Shallow Water", "icon_name": "shallow_water_icon", "description": "Low depth, sandbars, or shallow water hazard"},
    {"key": PinCategory.DISABLED_BOAT.value, "label": "Disabled Boat", "icon_name": "disabled_boat_icon", "description": "Vessel in distress, broken down, or adrift"},
    {"key": PinCategory.ACCIDENT.value, "label": "Accident", "icon_name": "accident_icon", "description": "Boating accident or collision reported"},
    {"key": PinCategory.DIVER_DOWN.value, "label": "Diver Down", "icon_name": "diver_down_icon", "description": "Divers or swimmers in the water nearby"},
    {"key": PinCategory.DRINKING_WATER.value, "label": "Drinking Water", "icon_name": "water_icon", "description": "Fresh drinking water refill station"},
    {"key": PinCategory.PARKING_FULL.value, "label": "Parking Full", "icon_name": "parking_icon", "description": "Boat ramp or marina vehicle/trailer parking full"},
    {"key": PinCategory.BAIT_FISHING.value, "label": "Bait & Fishing", "icon_name": "bait_fishing_icon", "description": "Live bait spot or active fishing hotspot"},
    {"key": PinCategory.WILDLIFE_OFFICER.value, "label": "Wildlife Officer", "icon_name": "wildlife_officer_icon", "description": "Wildlife officer or fish & game patrol in area"},
    {"key": PinCategory.POLICE.value, "label": "Police", "icon_name": "police_icon", "description": "Marine police patrol or speed enforcement"},
    {"key": PinCategory.COAST_GUARD.value, "label": "Coast Guard", "icon_name": "coast_guard_icon", "description": "Coast Guard vessel, station, or inspection"},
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
    def __init__(self) -> None:
        self._indexes_ready = False

    async def ensure_map_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """
        Ensures 2DSphere and TTL indexes are created on MongoDB collections once per server lifecycle.
        """
        if self._indexes_ready:
            return
        try:
            pins_col = db["community_map_pins"]
            await pins_col.create_index([("location", "2dsphere")])
            await pins_col.create_index([("expires_at", 1)], expireAfterSeconds=0)

            saved_col = db["saved_locations"]
            await saved_col.create_index([("location", "2dsphere")])
            self._indexes_ready = True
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

        # Real-time Proximity Hazard Alert Dispatch (0.25 mile / 402.3m radius)
        try:
            from app.services.proximity_service import proximity_service
            cat_str = category.value if isinstance(category, PinCategory) else str(category)
            await proximity_service.dispatch_hazard_proximity_alerts(
                db=db,
                pin_id=pin_id,
                reporter_user_id=user_id_str,
                title=title,
                category=cat_str,
                latitude=latitude,
                longitude=longitude,
                description=description,
                address=address,
                expires_at=expires_at,
                created_at=now,
            )
        except Exception as e:
            print(f"[Warning] Failed proximity alert dispatch: {str(e)}")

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
            "correct_votes_count": 0,
            "incorrect_votes_count": 0,
            "comments_count": 0,
            "user_vote": None,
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
            c_votes = doc.get("correct_votes") or []
            inc_votes = doc.get("incorrect_votes") or []
            u_vote = None
            if user_id_str in c_votes:
                u_vote = True
            elif user_id_str in inc_votes:
                u_vote = False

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
                "correct_votes_count": len(c_votes),
                "incorrect_votes_count": len(inc_votes),
                "comments_count": int(doc.get("comments_count") or 0),
                "user_vote": u_vote,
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
        c_votes = pin.get("correct_votes") or []
        inc_votes = pin.get("incorrect_votes") or []
        u_vote = None
        if user_id_str in c_votes:
            u_vote = True
        elif user_id_str in inc_votes:
            u_vote = False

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
            "correct_votes_count": len(c_votes),
            "incorrect_votes_count": len(inc_votes),
            "comments_count": int(pin.get("comments_count") or 0),
            "user_vote": u_vote,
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

    async def add_pin_comment_verification(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        pin_id: str,
        is_correct: bool,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Allows any authenticated user to comment and verify whether a map pin is correct or false.
        - Records user vote: true (correct) or false (incorrect).
        - If three distinct users report 'is_correct = false', the pin is automatically removed from the database
          and a 'pin_deleted' WebSocket event is broadcast to the map_pins room.
        """
        user_id_str = str(user["_id"])
        pins_col = db["community_map_pins"]
        comments_col = db["map_pin_comments"]

        try:
            obj_id = ObjectId(pin_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid pin ID format.")

        pin = await pins_col.find_one({"_id": obj_id})
        if not pin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map pin not found.")

        # Get commenter details
        user_details = await db["user_details"].find_one({"user_id": user_id_str})
        username = (user_details.get("username") if user_details else None) or user.get("username") or f"@{user.get('name', 'user')}"
        profile_picture = user_details.get("profile_picture") if user_details else None

        clean_comment = comment.strip() if (comment and comment.strip()) else None

        now = datetime.now(timezone.utc)
        comment_doc = {
            "pin_id": pin_id,
            "user_id": user_id_str,
            "username": username,
            "profile_picture": profile_picture,
            "is_correct": is_correct,
            "comment": clean_comment,
            "created_at": now,
            "updated_at": now,
        }
        await comments_col.insert_one(comment_doc)

        # Update votes on the pin atomically:
        # If is_correct == True: add to correct_votes, remove from incorrect_votes
        # If is_correct == False: add to incorrect_votes, remove from correct_votes
        if is_correct:
            await pins_col.update_one(
                {"_id": obj_id},
                {
                    "$addToSet": {"correct_votes": user_id_str},
                    "$pull": {"incorrect_votes": user_id_str},
                    "$inc": {"comments_count": 1},
                    "$set": {"updated_at": now},
                },
            )
        else:
            await pins_col.update_one(
                {"_id": obj_id},
                {
                    "$addToSet": {"incorrect_votes": user_id_str},
                    "$pull": {"correct_votes": user_id_str},
                    "$inc": {"comments_count": 1},
                    "$set": {"updated_at": now},
                },
            )

        updated_pin = await pins_col.find_one({"_id": obj_id})
        if not updated_pin:
            return {
                "pin_id": pin_id,
                "user_id": user_id_str,
                "username": username,
                "is_correct": is_correct,
                "comment": clean_comment,
                "correct_votes_count": 0,
                "incorrect_votes_count": 3,
                "pin_removed": True,
                "message": "Verification submitted. Pin received 3 false reports and has been removed from the map.",
            }

        correct_votes = updated_pin.get("correct_votes") or []
        incorrect_votes = updated_pin.get("incorrect_votes") or []
        false_count = len(incorrect_votes)
        true_count = len(correct_votes)

        # Auto-removal trigger: if three distinct users add false, the pin is removed from database
        if false_count >= 3:
            await pins_col.delete_one({"_id": obj_id})

            # Broadcast pin_deleted event to map_pins WebSocket room
            try:
                from app.core.websocket import ws_manager
                await ws_manager.broadcast_to_room(
                    {
                        "event": "pin_deleted",
                        "pin_id": pin_id,
                        "reason": "removed_by_community_reports",
                    },
                    "map_pins",
                )
            except Exception:
                pass

            return {
                "pin_id": pin_id,
                "user_id": user_id_str,
                "username": username,
                "is_correct": is_correct,
                "comment": clean_comment,
                "correct_votes_count": true_count,
                "incorrect_votes_count": false_count,
                "pin_removed": True,
                "message": "Verification submitted. The pin received 3 false reports and has been removed from the map.",
            }

        return {
            "pin_id": pin_id,
            "user_id": user_id_str,
            "username": username,
            "is_correct": is_correct,
            "comment": clean_comment,
            "correct_votes_count": true_count,
            "incorrect_votes_count": false_count,
            "pin_removed": False,
            "message": "Verification submitted successfully.",
        }

    async def get_pin_comments(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        pin_id: str,
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        """
        Retrieves paginated comments and verification history for a map pin.
        """
        comments_col = db["map_pin_comments"]
        pins_col = db["community_map_pins"]

        try:
            obj_id = ObjectId(pin_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid pin ID format.")

        pin = await pins_col.find_one({"_id": obj_id})
        pin_removed = (pin is None)

        correct_votes_count = len(pin.get("correct_votes") or []) if pin else 0
        incorrect_votes_count = len(pin.get("incorrect_votes") or []) if pin else 0

        query = {"pin_id": pin_id}
        total = await comments_col.count_documents(query)

        page = max(1, page)
        size = max(1, min(100, size))
        skip = (page - 1) * size

        cursor = comments_col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = []
        async for doc in cursor:
            items.append({
                "id": str(doc["_id"]),
                "pin_id": doc.get("pin_id"),
                "user_id": doc.get("user_id"),
                "username": doc.get("username"),
                "profile_picture": doc.get("profile_picture"),
                "is_correct": doc.get("is_correct"),
                "comment": doc.get("comment"),
                "created_at": doc.get("created_at"),
            })

        return {
            "items": items,
            "total": total,
            "correct_votes_count": correct_votes_count,
            "incorrect_votes_count": incorrect_votes_count,
            "pin_removed": pin_removed,
        }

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
        db: Optional[AsyncIOMotorDatabase] = None,
        origin_lat: float = 0.0,
        origin_lng: float = 0.0,
        dest_lat: float = 0.0,
        dest_lng: float = 0.0,
        travel_mode: TravelMode = TravelMode.BOAT,
        vessel_profile: Optional[Dict[str, Any]] = None,
        cruise_speed_knots: Optional[float] = None,
        avoid_land: Optional[bool] = None,
        include_hazards: bool = True,
    ) -> Dict[str, Any]:
        """
        Legacy entry point for ``GET /api/v1/maps/route``.

        The real work now lives in ``marine_route_service``, which does proper
        nautical geodesy and routes around land. This wrapper keeps every field
        the original response had - so existing mobile builds keep working - and
        adds the marine fields alongside them.
        """
        from app.services.marine_route_service import marine_route_service

        result = await marine_route_service.calculate_route(
            db=db,
            origin_lat=origin_lat,
            origin_lng=origin_lng,
            dest_lat=dest_lat,
            dest_lng=dest_lng,
            travel_mode=travel_mode,
            vessel_profile=vessel_profile,
            cruise_speed_knots=cruise_speed_knots,
            avoid_land=avoid_land,
            include_hazards=include_hazards,
        )

        # The land-avoidance status is an enum internally; the legacy response
        # is a flat JSON shape, so flatten it here.
        avoidance = result["land_avoidance"]
        result["land_avoidance_status"] = avoidance["status"].value
        result["land_avoidance_verified"] = avoidance["verified"]
        result["land_avoidance_message"] = avoidance["status_message"]
        result["land_avoidance_warnings"] = avoidance["warnings"]
        return result


map_service = MapService()
