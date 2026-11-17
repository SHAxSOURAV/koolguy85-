"""
Vessel profile management.

A vessel profile is what turns a generic distance into a real answer: the ETA
comes from *this boat's* cruising speed in knots, the shore clearance from its
draft, and the fuel estimate from its burn rate. Without one the routing engine
falls back to a generic 15-knot assumption, which is fine for a rough figure and
wrong for planning a passage.

Every user may hold several boats and exactly one of them is the **default**,
used whenever a request does not name a vessel. The invariant maintained here is
that a user with at least one vessel always has exactly one default - never zero,
never two.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.models.marine import VesselType

logger = logging.getLogger("marine.vessel")

VESSEL_COLLECTION = "vessel_profiles"


class VesselService:
    """CRUD over ``vessel_profiles``, plus default-vessel resolution."""

    def __init__(self) -> None:
        self._indexes_ready = False

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        if self._indexes_ready:
            return
        try:
            col = db[VESSEL_COLLECTION]
            await col.create_index([("user_id", 1), ("created_at", -1)])
            await col.create_index([("user_id", 1), ("is_default", 1)])
            await col.create_index([("user_id", 1), ("is_default", -1), ("created_at", -1)])
            self._indexes_ready = True
        except Exception as exc:
            logger.warning("Vessel index creation notice: %s", exc)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _object_id(self, vessel_id: str) -> ObjectId:
        try:
            return ObjectId(vessel_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid vessel profile ID format.",
            )

    def _format(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """Shapes a stored document into the API response form."""
        return {
            "id": str(doc["_id"]),
            "user_id": str(doc.get("user_id")),
            "name": doc.get("name"),
            "vessel_type": doc.get("vessel_type"),
            "cruise_speed_knots": doc.get("cruise_speed_knots"),
            "cruise_speed_mph": (
                round(float(doc["cruise_speed_knots"]) * 1.150779448, 2)
                if isinstance(doc.get("cruise_speed_knots"), (int, float))
                else None
            ),
            "max_speed_knots": doc.get("max_speed_knots"),
            "draft_feet": doc.get("draft_feet"),
            "beam_feet": doc.get("beam_feet"),
            "length_feet": doc.get("length_feet"),
            "fuel_capacity_gallons": doc.get("fuel_capacity_gallons"),
            "fuel_burn_gph": doc.get("fuel_burn_gph"),
            "estimated_range_nautical_miles": self._estimate_range(doc),
            "is_default": bool(doc.get("is_default", False)),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        }

    def _estimate_range(self, doc: Dict[str, Any]) -> Optional[float]:
        """
        Full-tank range in nautical miles at cruise.

        Returns ``None`` unless both capacity and burn rate are known - a range
        figure guessed from one of them would be actively dangerous.
        """
        capacity = doc.get("fuel_capacity_gallons")
        burn = doc.get("fuel_burn_gph")
        speed = doc.get("cruise_speed_knots")
        if not all(isinstance(v, (int, float)) and v > 0 for v in (capacity, burn, speed)):
            return None
        return round((float(capacity) / float(burn)) * float(speed), 1)

    async def _clear_other_defaults(
        self, db: AsyncIOMotorDatabase, user_id: str, keep_id: Optional[ObjectId] = None
    ) -> None:
        query: Dict[str, Any] = {"user_id": user_id, "is_default": True}
        if keep_id is not None:
            query["_id"] = {"$ne": keep_id}
        await db[VESSEL_COLLECTION].update_many(query, {"$set": {"is_default": False}})

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    async def create_vessel(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        name: str,
        cruise_speed_knots: float,
        vessel_type: VesselType = VesselType.CENTER_CONSOLE,
        max_speed_knots: Optional[float] = None,
        draft_feet: Optional[float] = None,
        beam_feet: Optional[float] = None,
        length_feet: Optional[float] = None,
        fuel_capacity_gallons: Optional[float] = None,
        fuel_burn_gph: Optional[float] = None,
        is_default: bool = False,
    ) -> Dict[str, Any]:
        await self.ensure_indexes(db)
        user_id = str(user["_id"])
        col = db[VESSEL_COLLECTION]

        clean_name = (name or "").strip()
        if len(clean_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Vessel name must be at least 2 characters.",
            )

        if max_speed_knots is not None and max_speed_knots < cruise_speed_knots:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="'max_speed_knots' cannot be lower than 'cruise_speed_knots'.",
            )

        existing_count = await col.count_documents({"user_id": user_id})
        limit = int(settings.MARINE_MAX_VESSELS_PER_USER)
        if existing_count >= limit:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You already have the maximum of {limit} vessel profiles. Delete one first.",
            )

        # The first boat a user adds is automatically their default.
        make_default = bool(is_default) or existing_count == 0
        now = datetime.now(timezone.utc)

        document = {
            "user_id": user_id,
            "name": clean_name,
            "vessel_type": vessel_type.value if isinstance(vessel_type, VesselType) else str(vessel_type),
            "cruise_speed_knots": float(cruise_speed_knots),
            "max_speed_knots": float(max_speed_knots) if max_speed_knots is not None else None,
            "draft_feet": float(draft_feet) if draft_feet is not None else None,
            "beam_feet": float(beam_feet) if beam_feet is not None else None,
            "length_feet": float(length_feet) if length_feet is not None else None,
            "fuel_capacity_gallons": (
                float(fuel_capacity_gallons) if fuel_capacity_gallons is not None else None
            ),
            "fuel_burn_gph": float(fuel_burn_gph) if fuel_burn_gph is not None else None,
            "is_default": make_default,
            "created_at": now,
            "updated_at": now,
        }

        result = await col.insert_one(document)
        if make_default:
            await self._clear_other_defaults(db, user_id, keep_id=result.inserted_id)

        document["_id"] = result.inserted_id
        return self._format(document)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def list_vessels(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        search: Optional[str] = None,
        page: int = 1,
        size: int = 20,
        offset: Optional[int] = None,
    ) -> Dict[str, Any]:
        await self.ensure_indexes(db)
        user_id = str(user["_id"])
        col = db[VESSEL_COLLECTION]

        query: Dict[str, Any] = {"user_id": user_id}
        if search and search.strip():
            query["name"] = {"$regex": re.escape(search.strip()), "$options": "i"}

        total = await col.count_documents(query)

        size = max(1, min(100, size))
        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        # Default boat first, then newest.
        cursor = col.find(query).sort([("is_default", -1), ("created_at", -1)]).skip(skip).limit(size)
        items = [self._format(doc) async for doc in cursor]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": (skip + len(items)) < total,
        }

    async def get_vessel(self, db: AsyncIOMotorDatabase, user: dict, vessel_id: str) -> Dict[str, Any]:
        doc = await self._load_owned(db, user, vessel_id)
        return self._format(doc)

    async def _load_owned(self, db: AsyncIOMotorDatabase, user: dict, vessel_id: str) -> Dict[str, Any]:
        """Loads a vessel, enforcing ownership."""
        doc = await db[VESSEL_COLLECTION].find_one({"_id": self._object_id(vessel_id)})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Vessel profile not found."
            )
        if str(doc.get("user_id")) != str(user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This vessel profile belongs to another user.",
            )
        return doc

    async def resolve_vessel(
        self, db: AsyncIOMotorDatabase, user: dict, vessel_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Picks the vessel a route should be planned for.

        A named vessel must exist and belong to the caller - a bad ID is an
        error, not a silent fall back to the default, because quietly planning
        against the wrong boat produces a wrong ETA nobody notices.
        """
        if vessel_id:
            return self._format(await self._load_owned(db, user, vessel_id))

        doc = await db[VESSEL_COLLECTION].find_one(
            {"user_id": str(user["_id"]), "is_default": True}
        )
        return self._format(doc) if doc else None

    # ------------------------------------------------------------------
    # Update / delete
    # ------------------------------------------------------------------

    async def update_vessel(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        vessel_id: str,
        **fields: Any,
    ) -> Dict[str, Any]:
        """
        Partial update. Only keys present (and not ``None``) are written, so a
        client can send just the field it changed.
        """
        doc = await self._load_owned(db, user, vessel_id)
        user_id = str(user["_id"])

        updates: Dict[str, Any] = {}

        name = fields.get("name")
        if name is not None:
            clean = str(name).strip()
            if len(clean) < 2:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Vessel name must be at least 2 characters.",
                )
            updates["name"] = clean

        vessel_type = fields.get("vessel_type")
        if vessel_type is not None:
            updates["vessel_type"] = (
                vessel_type.value if isinstance(vessel_type, VesselType) else str(vessel_type)
            )

        for key in (
            "cruise_speed_knots", "max_speed_knots", "draft_feet", "beam_feet",
            "length_feet", "fuel_capacity_gallons", "fuel_burn_gph",
        ):
            if fields.get(key) is not None:
                updates[key] = float(fields[key])

        # Validate the speed relationship against the merged result, not just
        # whichever half of the pair this request happened to carry.
        cruise = updates.get("cruise_speed_knots", doc.get("cruise_speed_knots"))
        top = updates.get("max_speed_knots", doc.get("max_speed_knots"))
        if (
            isinstance(cruise, (int, float))
            and isinstance(top, (int, float))
            and top < cruise
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="'max_speed_knots' cannot be lower than 'cruise_speed_knots'.",
            )

        is_default = fields.get("is_default")
        if is_default is True:
            updates["is_default"] = True
        elif is_default is False and doc.get("is_default"):
            # Refuse to leave the user with no default at all.
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Cannot unset the default vessel directly. "
                    "Make a different vessel the default instead."
                ),
            )

        if not updates:
            return self._format(doc)

        updates["updated_at"] = datetime.now(timezone.utc)
        await db[VESSEL_COLLECTION].update_one({"_id": doc["_id"]}, {"$set": updates})

        if updates.get("is_default"):
            await self._clear_other_defaults(db, user_id, keep_id=doc["_id"])

        doc.update(updates)
        return self._format(doc)

    async def set_default_vessel(
        self, db: AsyncIOMotorDatabase, user: dict, vessel_id: str
    ) -> Dict[str, Any]:
        doc = await self._load_owned(db, user, vessel_id)
        now = datetime.now(timezone.utc)
        await db[VESSEL_COLLECTION].update_one(
            {"_id": doc["_id"]}, {"$set": {"is_default": True, "updated_at": now}}
        )
        await self._clear_other_defaults(db, str(user["_id"]), keep_id=doc["_id"])
        doc["is_default"] = True
        doc["updated_at"] = now
        return self._format(doc)

    async def delete_vessel(
        self, db: AsyncIOMotorDatabase, user: dict, vessel_id: str
    ) -> Dict[str, str]:
        """
        Deletes a vessel. If it was the default, the most recently created
        remaining boat is promoted so the "exactly one default" invariant holds.
        """
        doc = await self._load_owned(db, user, vessel_id)
        user_id = str(user["_id"])
        col = db[VESSEL_COLLECTION]

        await col.delete_one({"_id": doc["_id"]})

        promoted_name: Optional[str] = None
        if doc.get("is_default"):
            replacement = await col.find_one({"user_id": user_id}, sort=[("created_at", -1)])
            if replacement:
                await col.update_one(
                    {"_id": replacement["_id"]},
                    {"$set": {"is_default": True, "updated_at": datetime.now(timezone.utc)}},
                )
                promoted_name = replacement.get("name")

        message = f"Vessel profile '{doc.get('name')}' deleted successfully."
        if promoted_name:
            message += f" '{promoted_name}' is now your default vessel."
        return {"message": message}


vessel_service = VesselService()
