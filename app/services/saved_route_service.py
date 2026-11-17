"""
Saved marine routes.

A saved route is a planned passage the skipper keeps: "Home Marina to the
Sandbar", with the waypoints that were worked out to get around the point.
Saving it means the boat does not re-plan, and re-fetch coastline, every time it
runs a familiar trip.

Because a saved route is a **frozen snapshot**, it can go out of date - a new
sandbar, a changed channel, a corrected chart. ``recalculate_route`` re-runs the
planner against current coastline data and tells the caller what changed.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core import geo_math as gm
from app.core.config import settings
from app.models.map import TravelMode
from app.models.marine import LandAvoidanceStatus, RoutingStrategy
from app.services.marine_route_service import marine_route_service
from app.services.vessel_service import vessel_service

logger = logging.getLogger("marine.saved_route")

SAVED_ROUTE_COLLECTION = "saved_routes"

# A hand-built route with more turns than this is almost certainly a GPS track
# log being posted to the wrong endpoint.
MAX_MANUAL_WAYPOINTS = 100


class SavedRouteService:
    """CRUD over ``saved_routes``, with planning delegated to the route service."""

    def __init__(self) -> None:
        self._indexes_ready = False

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        if self._indexes_ready:
            return
        try:
            col = db[SAVED_ROUTE_COLLECTION]
            await col.create_index([("user_id", 1), ("created_at", -1)])
            await col.create_index([("user_id", 1), ("name", 1)])
            await col.create_index([("location", "2dsphere")])
            self._indexes_ready = True
        except Exception as exc:
            logger.warning("Saved route index creation notice: %s", exc)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _object_id(self, route_id: str) -> ObjectId:
        try:
            return ObjectId(route_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid route ID format."
            )

    async def _load_owned(self, db: AsyncIOMotorDatabase, user: dict, route_id: str) -> Dict[str, Any]:
        doc = await db[SAVED_ROUTE_COLLECTION].find_one({"_id": self._object_id(route_id)})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved route not found.")
        if str(doc.get("user_id")) != str(user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This route belongs to another user.",
            )
        return doc

    def _format(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        waypoints = doc.get("waypoints") or []
        return {
            "id": str(doc["_id"]),
            "user_id": str(doc.get("user_id")),
            "name": doc.get("name"),
            "notes": doc.get("notes"),
            "origin_latitude": doc.get("origin_latitude"),
            "origin_longitude": doc.get("origin_longitude"),
            "origin_label": doc.get("origin_label"),
            "dest_latitude": doc.get("dest_latitude"),
            "dest_longitude": doc.get("dest_longitude"),
            "dest_label": doc.get("dest_label"),
            "waypoints": waypoints,
            "waypoint_count": len(waypoints),
            "vessel_profile_id": doc.get("vessel_profile_id"),
            "routing_strategy": doc.get("routing_strategy", RoutingStrategy.RHUMB_LINE.value),
            "land_avoidance_status": doc.get("land_avoidance_status", LandAvoidanceStatus.NO_DATA.value),
            "land_avoidance_verified": bool(doc.get("land_avoidance_verified", False)),
            "distance_nautical_miles": doc.get("distance_nautical_miles", 0.0),
            "distance_miles": doc.get("distance_miles", 0.0),
            "estimated_duration_seconds": doc.get("estimated_duration_seconds", 0),
            "formatted_eta": doc.get("formatted_eta"),
            "bearing_degrees": doc.get("bearing_degrees"),
            "bearing_cardinal": doc.get("bearing_cardinal"),
            "cruise_speed_knots": doc.get("cruise_speed_knots"),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
            "last_used_at": doc.get("last_used_at"),
        }

    def _validate_manual_waypoints(
        self, waypoints: Optional[Sequence[Any]]
    ) -> Optional[List[Tuple[float, float]]]:
        """
        Validates a caller-supplied waypoint list.

        Accepts either ``[[lat, lng], ...]`` or ``[{"latitude":..,"longitude":..}, ...]``
        so the mobile client can post back exactly what a plan response gave it.
        """
        if waypoints is None:
            return None

        if len(waypoints) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A manual route needs at least 2 waypoints (origin and destination).",
            )
        if len(waypoints) > MAX_MANUAL_WAYPOINTS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"A route cannot hold more than {MAX_MANUAL_WAYPOINTS} waypoints.",
            )

        parsed: List[Tuple[float, float]] = []
        for index, point in enumerate(waypoints):
            if isinstance(point, dict):
                lat, lon = point.get("latitude"), point.get("longitude")
            elif isinstance(point, (list, tuple)) and len(point) >= 2:
                lat, lon = point[0], point[1]
            else:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Waypoint {index} must be [lat, lng] or an object with latitude/longitude.",
                )

            if not gm.is_valid_latitude(lat) or not gm.is_valid_longitude(lon):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        f"Waypoint {index} has invalid coordinates "
                        f"(latitude {lat!r}, longitude {lon!r})."
                    ),
                )
            parsed.append((float(lat), gm.normalize_longitude(lon)))
        return parsed

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    async def create_route(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        name: str,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
        origin_label: Optional[str] = None,
        dest_label: Optional[str] = None,
        notes: Optional[str] = None,
        vessel_profile_id: Optional[str] = None,
        waypoints: Optional[Sequence[Any]] = None,
        avoid_land: bool = True,
        routing_strategy: RoutingStrategy = RoutingStrategy.RHUMB_LINE,
        safety_margin_meters: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Saves a route.

        With ``waypoints`` supplied, the track is taken exactly as given (the
        skipper's own turns are respected and never second-guessed) and only
        measured. Without them, the planner works out the track first.
        """
        await self.ensure_indexes(db)
        user_id = str(user["_id"])
        col = db[SAVED_ROUTE_COLLECTION]

        clean_name = (name or "").strip()
        if len(clean_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Route name must be at least 2 characters.",
            )

        limit = int(settings.MARINE_MAX_SAVED_ROUTES_PER_USER)
        if await col.count_documents({"user_id": user_id}) >= limit:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You already have the maximum of {limit} saved routes. Delete one first.",
            )

        vessel = await vessel_service.resolve_vessel(db, user, vessel_profile_id)
        manual = self._validate_manual_waypoints(waypoints)

        if manual:
            # Honour the caller's own track; the endpoints come from it.
            origin = manual[0]
            destination = manual[-1]
            calculated = await self._measure_manual_track(db, manual, vessel, routing_strategy)
        else:
            origin = (float(origin_lat), gm.normalize_longitude(origin_lng))
            destination = (float(dest_lat), gm.normalize_longitude(dest_lng))
            calculated = await marine_route_service.calculate_route(
                db=db,
                origin_lat=origin[0],
                origin_lng=origin[1],
                dest_lat=destination[0],
                dest_lng=destination[1],
                travel_mode=TravelMode.BOAT,
                vessel_profile=vessel,
                avoid_land=avoid_land,
                safety_margin_meters=safety_margin_meters,
                routing_strategy=routing_strategy,
                include_hazards=False,
                origin_label=origin_label,
                dest_label=dest_label,
            )

        now = datetime.now(timezone.utc)
        document = {
            "user_id": user_id,
            "name": clean_name,
            "notes": notes.strip() if notes else None,
            "origin_latitude": origin[0],
            "origin_longitude": origin[1],
            "origin_label": origin_label.strip() if origin_label else None,
            "dest_latitude": destination[0],
            "dest_longitude": destination[1],
            "dest_label": dest_label.strip() if dest_label else None,
            "waypoints": calculated["waypoint_details"],
            "location": {"type": "Point", "coordinates": [origin[1], origin[0]]},
            "vessel_profile_id": (vessel or {}).get("id"),
            "routing_strategy": routing_strategy.value,
            "land_avoidance_status": calculated["land_avoidance"]["status"].value,
            "land_avoidance_verified": calculated["land_avoidance"]["verified"],
            "distance_nautical_miles": calculated["distance_nautical_miles"],
            "distance_miles": calculated["distance_miles"],
            "estimated_duration_seconds": calculated["estimated_duration_seconds"],
            "formatted_eta": calculated["formatted_eta"],
            "bearing_degrees": calculated["bearing_degrees"],
            "bearing_cardinal": calculated["bearing_cardinal"],
            "cruise_speed_knots": calculated["cruise_speed_knots"],
            "created_at": now,
            "updated_at": now,
            "last_used_at": None,
        }

        result = await col.insert_one(document)
        document["_id"] = result.inserted_id

        formatted = self._format(document)
        formatted["land_avoidance"] = calculated["land_avoidance"]
        return formatted

    async def _measure_manual_track(
        self,
        db: AsyncIOMotorDatabase,
        waypoints: List[Tuple[float, float]],
        vessel: Optional[Dict[str, Any]],
        routing_strategy: RoutingStrategy,
    ) -> Dict[str, Any]:
        """
        Measures a caller-supplied track without re-planning it.

        Distance, bearing and ETA are computed leg by leg exactly as the route
        service would, but the turns stay where the skipper put them.
        """
        speed_knots = marine_route_service._resolve_speed_knots(TravelMode.BOAT, None, vessel)
        legs = marine_route_service._build_legs(waypoints, speed_knots, routing_strategy)
        total_meters = sum(leg["distance_meters"] for leg in legs)
        total_seconds = sum(leg["duration_seconds"] for leg in legs)

        report = marine_route_service._avoidance_report(LandAvoidanceStatus.SKIPPED_DISABLED)
        report["status_message"] = (
            "This route uses waypoints supplied by the skipper and was not checked against land."
        )

        return {
            "waypoint_details": marine_route_service._describe_waypoints(waypoints, None, None),
            "land_avoidance": report,
            "distance_nautical_miles": round(gm.meters_to_nautical_miles(total_meters), 3),
            "distance_miles": round(gm.meters_to_statute_miles(total_meters), 2),
            "estimated_duration_seconds": int(total_seconds),
            "formatted_eta": gm.format_duration(total_seconds),
            "bearing_degrees": legs[0]["bearing_degrees"] if legs else 0.0,
            "bearing_cardinal": legs[0]["bearing_cardinal"] if legs else "N",
            "cruise_speed_knots": round(speed_knots, 2),
        }

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def list_routes(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        search: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        await self.ensure_indexes(db)
        col = db[SAVED_ROUTE_COLLECTION]

        query: Dict[str, Any] = {"user_id": str(user["_id"])}
        if search and search.strip():
            pattern = {"$regex": re.escape(search.strip()), "$options": "i"}
            query["$or"] = [
                {"name": pattern},
                {"notes": pattern},
                {"origin_label": pattern},
                {"dest_label": pattern},
            ]

        total = await col.count_documents(query)

        size = max(1, min(100, size))
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        cursor = col.find(query).sort("created_at", -1).skip(skip).limit(size)
        items = [self._format(doc) async for doc in cursor]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": (skip + len(items)) < total,
        }

    async def get_route(self, db: AsyncIOMotorDatabase, user: dict, route_id: str) -> Dict[str, Any]:
        return self._format(await self._load_owned(db, user, route_id))

    # ------------------------------------------------------------------
    # Update / delete / recalculate
    # ------------------------------------------------------------------

    async def update_route(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        route_id: str,
        name: Optional[str] = None,
        notes: Optional[str] = None,
        origin_label: Optional[str] = None,
        dest_label: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Renames or re-annotates a route.

        Geometry is deliberately not editable here: changing an endpoint would
        invalidate the stored waypoints and the land-avoidance verdict attached
        to them. Use ``recalculate_route`` for that.
        """
        doc = await self._load_owned(db, user, route_id)
        updates: Dict[str, Any] = {}

        if name is not None:
            clean = name.strip()
            if len(clean) < 2:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Route name must be at least 2 characters.",
                )
            updates["name"] = clean
        if notes is not None:
            updates["notes"] = notes.strip() or None
        if origin_label is not None:
            updates["origin_label"] = origin_label.strip() or None
        if dest_label is not None:
            updates["dest_label"] = dest_label.strip() or None

        if not updates:
            return self._format(doc)

        updates["updated_at"] = datetime.now(timezone.utc)
        await db[SAVED_ROUTE_COLLECTION].update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)
        return self._format(doc)

    async def recalculate_route(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        route_id: str,
        vessel_profile_id: Optional[str] = None,
        avoid_land: bool = True,
        safety_margin_meters: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Re-plans a saved route against current coastline data and the current
        vessel, then overwrites the stored track.

        The response carries a ``changes`` block so the client can tell the
        skipper what moved rather than silently swapping the track under them.
        """
        doc = await self._load_owned(db, user, route_id)
        vessel = await vessel_service.resolve_vessel(
            db, user, vessel_profile_id or doc.get("vessel_profile_id")
        )

        strategy_value = doc.get("routing_strategy", RoutingStrategy.RHUMB_LINE.value)
        try:
            strategy = RoutingStrategy(strategy_value)
        except ValueError:
            strategy = RoutingStrategy.RHUMB_LINE

        calculated = await marine_route_service.calculate_route(
            db=db,
            origin_lat=doc["origin_latitude"],
            origin_lng=doc["origin_longitude"],
            dest_lat=doc["dest_latitude"],
            dest_lng=doc["dest_longitude"],
            travel_mode=TravelMode.BOAT,
            vessel_profile=vessel,
            avoid_land=avoid_land,
            safety_margin_meters=safety_margin_meters,
            routing_strategy=strategy,
            include_hazards=False,
            origin_label=doc.get("origin_label"),
            dest_label=doc.get("dest_label"),
        )

        previous_distance = doc.get("distance_nautical_miles", 0.0) or 0.0
        previous_waypoints = len(doc.get("waypoints") or [])

        now = datetime.now(timezone.utc)
        updates = {
            "waypoints": calculated["waypoint_details"],
            "vessel_profile_id": (vessel or {}).get("id"),
            "land_avoidance_status": calculated["land_avoidance"]["status"].value,
            "land_avoidance_verified": calculated["land_avoidance"]["verified"],
            "distance_nautical_miles": calculated["distance_nautical_miles"],
            "distance_miles": calculated["distance_miles"],
            "estimated_duration_seconds": calculated["estimated_duration_seconds"],
            "formatted_eta": calculated["formatted_eta"],
            "bearing_degrees": calculated["bearing_degrees"],
            "bearing_cardinal": calculated["bearing_cardinal"],
            "cruise_speed_knots": calculated["cruise_speed_knots"],
            "updated_at": now,
        }
        await db[SAVED_ROUTE_COLLECTION].update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)

        formatted = self._format(doc)
        formatted["land_avoidance"] = calculated["land_avoidance"]
        formatted["changes"] = {
            "previous_distance_nautical_miles": round(previous_distance, 3),
            "new_distance_nautical_miles": calculated["distance_nautical_miles"],
            "distance_delta_nautical_miles": round(
                calculated["distance_nautical_miles"] - previous_distance, 3
            ),
            "previous_waypoint_count": previous_waypoints,
            "new_waypoint_count": len(calculated["waypoint_details"]),
        }
        return formatted

    async def mark_used(self, db: AsyncIOMotorDatabase, route_id: ObjectId) -> None:
        """Stamps ``last_used_at`` when a navigation session starts on this route."""
        try:
            await db[SAVED_ROUTE_COLLECTION].update_one(
                {"_id": route_id}, {"$set": {"last_used_at": datetime.now(timezone.utc)}}
            )
        except Exception as exc:
            logger.warning("Could not stamp last_used_at on route %s: %s", route_id, exc)

    async def delete_route(
        self, db: AsyncIOMotorDatabase, user: dict, route_id: str
    ) -> Dict[str, str]:
        doc = await self._load_owned(db, user, route_id)

        # An active session holds its own frozen copy of the waypoints, so
        # deleting the saved route cannot strand a boat mid-passage.
        await db[SAVED_ROUTE_COLLECTION].delete_one({"_id": doc["_id"]})
        return {"message": f"Saved route '{doc.get('name')}' deleted successfully."}


saved_route_service = SavedRouteService()
