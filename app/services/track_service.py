"""
Service layer for GPS Track Recording and breadcrumb path history.

Manages:
- ``user_tracks``: Session metadata, totals, and overview polyline.
- ``track_points``: Granular time-series GPS point entries.
"""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Tuple
from bson import ObjectId
from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core import geo_math as gm
from app.models.track import ActivityType, TrackStatus
from app.services.proximity_service import proximity_service

logger = logging.getLogger("marine.track_service")

TRACK_COLLECTION = "user_tracks"
POINTS_COLLECTION = "track_points"

# Maximum points kept in the lightweight overview preview polyline
MAX_PREVIEW_POINTS = 500


def format_duration(seconds: int) -> str:
    """Formats duration seconds into human-readable string: '1 hr 25 min' or '45 sec'."""
    sec = max(0, int(seconds))
    if sec < 60:
        return f"{sec} sec"
    minutes = sec // 60
    rem_sec = sec % 60
    if minutes < 60:
        return f"{minutes} min" if rem_sec == 0 else f"{minutes} min {rem_sec} sec"
    hours = minutes // 60
    rem_min = minutes % 60
    return f"{hours} hr" if rem_min == 0 else f"{hours} hr {rem_min} min"


class TrackService:
    """Manages GPS track recording sessions and point streams."""

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """Sets up required MongoDB indexes for tracks and points."""
        try:
            await db[TRACK_COLLECTION].create_index([("user_id", 1), ("created_at", -1)])
            await db[TRACK_COLLECTION].create_index([("user_id", 1), ("status", 1)])
            await db[POINTS_COLLECTION].create_index([("track_id", 1), ("sequence", 1)], unique=True)
            await db[POINTS_COLLECTION].create_index([("track_id", 1), ("recorded_at", 1)])
            await db[POINTS_COLLECTION].create_index([("user_id", 1), ("recorded_at", -1)])
        except Exception as exc:
            logger.warning("Track index creation notice: %s", exc)

    async def start_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        title: Optional[str] = None,
        activity_type: Optional[ActivityType] = None,
        vessel_profile_id: Optional[str] = None,
        notes: Optional[str] = None,
        replace_active: bool = False,
    ) -> Dict[str, Any]:
        """
        Starts a new GPS tracking session.
        If an active session already exists and replace_active is False, raises 409 Conflict.
        """
        await self.ensure_indexes(db)
        user_id = str(user["_id"])
        now = datetime.now(timezone.utc)

        # Check for active recording track
        existing = await db[TRACK_COLLECTION].find_one(
            {
                "user_id": user_id,
                "status": TrackStatus.RECORDING.value,
            },
            {"_id": 1, "title": 1, "started_at": 1},
        )
        if existing:
            if not replace_active:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "message": "A track recording is already active for this user.",
                        "active_track_id": str(existing["_id"]),
                        "title": existing.get("title"),
                        "started_at": existing.get("started_at").isoformat() if hasattr(existing.get("started_at"), "isoformat") else str(existing.get("started_at")),
                    },
                )
            # Gracefully complete the previous active track
            await self.stop_track(db=db, user=user, track_id=str(existing["_id"]), discard=False)

        # Generate default title if none provided
        clean_title = (title or "").strip()
        if not clean_title:
            clean_title = f"Track on {now.strftime('%b %d, %Y %I:%M %p')}"

        act_type = activity_type.value if isinstance(activity_type, ActivityType) else (activity_type or ActivityType.BOAT.value)

        track_doc: Dict[str, Any] = {
            "user_id": user_id,
            "title": clean_title,
            "activity_type": act_type,
            "status": TrackStatus.RECORDING.value,
            "vessel_profile_id": vessel_profile_id,
            "notes": (notes or "").strip() or None,
            "started_at": now,
            "ended_at": None,
            "duration_seconds": 0,
            "distance_meters": 0.0,
            "distance_miles": 0.0,
            "distance_nautical_miles": 0.0,
            "distance_km": 0.0,
            "point_count": 0,
            "max_speed_mph": 0.0,
            "avg_speed_mph": 0.0,
            "start_location": None,
            "end_location": None,
            "preview_polyline": [],
            "created_at": now,
            "updated_at": now,
        }

        result = await db[TRACK_COLLECTION].insert_one(track_doc)
        track_doc["_id"] = result.inserted_id

        return self._format_track_summary(track_doc)

    async def record_point(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
        track_id: str,
        latitude: float,
        longitude: float,
        speed_mph: Optional[float] = None,
        heading_degrees: Optional[float] = None,
        accuracy_meters: Optional[float] = None,
        altitude_meters: Optional[float] = None,
        recorded_at: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Appends a GPS point to the track stream and updates cumulative statistics.
        Also updates the user's live position in user_locations for hazard alerts.
        """
        # Validate coordinates
        if not gm.is_valid_latitude(latitude) or not gm.is_valid_longitude(longitude):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid coordinates: latitude={latitude}, longitude={longitude}",
            )

        track_obj_id = self._parse_object_id(track_id, "track_id")
        track = await db[TRACK_COLLECTION].find_one({"_id": track_obj_id, "user_id": str(user_id)})
        if not track:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Track recording session {track_id} not found.",
            )

        if track.get("status") != TrackStatus.RECORDING.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot append points to track in '{track.get('status')}' state.",
            )

        now = datetime.now(timezone.utc)
        fix_time = recorded_at if recorded_at and recorded_at <= now else now

        # Get current sequence count
        current_count = int(track.get("point_count", 0))
        next_seq = current_count + 1

        # Calculate incremental distance from last point
        last_loc = track.get("end_location")
        delta_meters = 0.0
        if last_loc and "latitude" in last_loc and "longitude" in last_loc:
            delta_meters = gm.haversine_meters(
                last_loc["latitude"],
                last_loc["longitude"],
                latitude,
                longitude,
            )

        # Update totals
        tot_meters = float(track.get("distance_meters", 0.0)) + delta_meters
        tot_miles = round(gm.meters_to_statute_miles(tot_meters), 3)
        tot_nm = round(gm.meters_to_nautical_miles(tot_meters), 3)
        tot_km = round(tot_meters / 1000.0, 3)

        # Update max speed
        curr_max_speed = float(track.get("max_speed_mph", 0.0))
        if speed_mph is not None and speed_mph > curr_max_speed:
            curr_max_speed = round(float(speed_mph), 1)

        # Calculate duration
        start_time = track.get("started_at", now)
        elapsed_sec = max(0, int((fix_time - start_time).total_seconds()))

        # Average speed (miles / hours)
        avg_speed = 0.0
        if elapsed_sec > 5 and tot_miles > 0.01:
            hours = elapsed_sec / 3600.0
            avg_speed = round(tot_miles / hours, 1)

        # Insert point into track_points collection
        point_doc: Dict[str, Any] = {
            "track_id": str(track_id),
            "user_id": str(user_id),
            "sequence": next_seq,
            "latitude": round(latitude, 6),
            "longitude": round(longitude, 6),
            "speed_mph": round(speed_mph, 1) if speed_mph is not None else None,
            "heading_degrees": round(heading_degrees, 1) if heading_degrees is not None else None,
            "accuracy_meters": round(accuracy_meters, 1) if accuracy_meters is not None else None,
            "altitude_meters": round(altitude_meters, 1) if altitude_meters is not None else None,
            "recorded_at": fix_time,
        }

        point_res = await db[POINTS_COLLECTION].insert_one(point_doc)
        point_doc["_id"] = point_res.inserted_id

        # Update preview polyline (sampled)
        preview_poly = track.get("preview_polyline") or []
        coord_pair = [round(latitude, 6), round(longitude, 6)]
        if len(preview_poly) < MAX_PREVIEW_POINTS:
            preview_poly.append(coord_pair)
        else:
            # Over capacity: decimate by taking every 2nd point to preserve full route span
            preview_poly = preview_poly[::2] + [coord_pair]

        current_location_dict = {"latitude": round(latitude, 6), "longitude": round(longitude, 6)}
        update_fields: Dict[str, Any] = {
            "point_count": next_seq,
            "distance_meters": round(tot_meters, 1),
            "distance_miles": tot_miles,
            "distance_nautical_miles": tot_nm,
            "distance_km": tot_km,
            "max_speed_mph": curr_max_speed,
            "avg_speed_mph": avg_speed,
            "duration_seconds": elapsed_sec,
            "end_location": current_location_dict,
            "preview_polyline": preview_poly,
            "updated_at": now,
        }

        if next_seq == 1 or not track.get("start_location"):
            update_fields["start_location"] = current_location_dict

        await db[TRACK_COLLECTION].update_one(
            {"_id": track_obj_id},
            {"$set": update_fields},
        )

        # Keep proximity engine updated in real time for hazard checks
        try:
            await proximity_service.update_user_location(
                db=db,
                user_id=str(user_id),
                latitude=latitude,
                longitude=longitude,
                speed_mph=speed_mph,
                heading_degrees=heading_degrees,
                accuracy_meters=accuracy_meters,
            )
        except Exception as prox_err:
            logger.debug("Proximity update notice during track point: %s", prox_err)

        return {
            "point": self._format_point(point_doc),
            "track_id": str(track_id),
            "sequence": next_seq,
            "total_distance_miles": tot_miles,
            "total_distance_nautical_miles": tot_nm,
            "total_distance_km": tot_km,
            "point_count": next_seq,
            "duration_seconds": elapsed_sec,
            "formatted_duration": format_duration(elapsed_sec),
            "max_speed_mph": curr_max_speed,
            "avg_speed_mph": avg_speed,
        }

    async def pause_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
    ) -> Dict[str, Any]:
        """Pauses recording on an active track."""
        track = await self._get_user_track_or_404(db, user, track_id)
        if track.get("status") != TrackStatus.RECORDING.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Track is currently '{track.get('status')}', only 'recording' tracks can be paused.",
            )

        now = datetime.now(timezone.utc)
        await db[TRACK_COLLECTION].update_one(
            {"_id": track["_id"]},
            {"$set": {"status": TrackStatus.PAUSED.value, "updated_at": now}},
        )
        track["status"] = TrackStatus.PAUSED.value
        track["updated_at"] = now
        return self._format_track_summary(track)

    async def resume_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
    ) -> Dict[str, Any]:
        """Resumes recording on a paused track."""
        track = await self._get_user_track_or_404(db, user, track_id)
        if track.get("status") != TrackStatus.PAUSED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Track is currently '{track.get('status')}', only 'paused' tracks can be resumed.",
            )

        now = datetime.now(timezone.utc)
        await db[TRACK_COLLECTION].update_one(
            {"_id": track["_id"]},
            {"$set": {"status": TrackStatus.RECORDING.value, "updated_at": now}},
        )
        track["status"] = TrackStatus.RECORDING.value
        track["updated_at"] = now
        return self._format_track_summary(track)

    async def stop_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
        title: Optional[str] = None,
        notes: Optional[str] = None,
        discard: bool = False,
    ) -> Dict[str, Any]:
        """Concludes or discards a tracking session and calculates final summary."""
        track = await self._get_user_track_or_404(db, user, track_id)

        now = datetime.now(timezone.utc)
        start_time = track.get("started_at", now)
        elapsed_sec = max(0, int((now - start_time).total_seconds()))

        tot_miles = float(track.get("distance_miles", 0.0))
        avg_speed = 0.0
        if elapsed_sec > 10 and tot_miles > 0.01:
            avg_speed = round(tot_miles / (elapsed_sec / 3600.0), 1)

        new_status = TrackStatus.DISCARDED.value if discard else TrackStatus.COMPLETED.value
        update_fields: Dict[str, Any] = {
            "status": new_status,
            "ended_at": now,
            "duration_seconds": elapsed_sec,
            "avg_speed_mph": avg_speed,
            "updated_at": now,
        }

        if title and title.strip():
            update_fields["title"] = title.strip()
        if notes and notes.strip():
            update_fields["notes"] = notes.strip()

        await db[TRACK_COLLECTION].update_one(
            {"_id": track["_id"]},
            {"$set": update_fields},
        )

        track.update(update_fields)
        return self._format_track_summary(track)

    async def get_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
        include_points: bool = True,
    ) -> Dict[str, Any]:
        """Retrieves a track by ID. If include_points is True, loads all GPS breadcrumbs."""
        track = await self._get_user_track_or_404(db, user, track_id)
        summary = self._format_track_summary(track)

        points: List[Dict[str, Any]] = []
        if include_points:
            cursor = db[POINTS_COLLECTION].find({"track_id": str(track_id)}).sort("sequence", 1).limit(50000)
            async for pt in cursor:
                points.append(self._format_point(pt))

        summary["points"] = points
        summary["websocket_url"] = f"/api/v1/ws/tracks/{track_id}"
        return summary

    async def get_track_points_chunked(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
        skip: int = 0,
        limit: int = 500,
    ) -> Dict[str, Any]:
        """Retrieves a chunk of sequential GPS breadcrumb points for a track session."""
        track = await self._get_user_track_or_404(db, user, track_id)
        clamped_limit = min(1000, max(1, int(limit)))
        clamped_skip = max(0, int(skip))

        total_points = await db[POINTS_COLLECTION].count_documents({"track_id": str(track_id)})
        cursor = (
            db[POINTS_COLLECTION]
            .find({"track_id": str(track_id)})
            .sort("sequence", 1)
            .skip(clamped_skip)
            .limit(clamped_limit)
        )

        points: List[Dict[str, Any]] = []
        async for pt in cursor:
            points.append(self._format_point(pt))

        has_more = (clamped_skip + len(points)) < total_points
        return {
            "track_id": str(track_id),
            "points": points,
            "total_points": total_points,
            "skip": clamped_skip,
            "limit": clamped_limit,
            "has_more": has_more,
        }

    async def list_tracks(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        status_filter: Optional[str] = None,
        activity_type: Optional[str] = None,
        limit: int = 50,
        skip: int = 0,
        include_polyline: bool = False,
    ) -> Dict[str, Any]:
        """Lists user's recorded tracks with pagination."""
        user_id = str(user["_id"])
        query: Dict[str, Any] = {"user_id": user_id}

        if status_filter:
            query["status"] = status_filter
        if activity_type:
            query["activity_type"] = activity_type

        projection = None if include_polyline else {"preview_polyline": 0}
        total_count = await db[TRACK_COLLECTION].count_documents(query)
        cursor = (
            db[TRACK_COLLECTION]
            .find(query, projection)
            .sort("created_at", -1)
            .skip(max(0, int(skip)))
            .limit(min(100, max(1, int(limit))))
        )

        tracks: List[Dict[str, Any]] = []
        async for doc in cursor:
            tracks.append(self._format_track_summary(doc))

        return {
            "tracks": tracks,
            "total_count": total_count,
        }

    async def delete_track(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
    ) -> bool:
        """Deletes a track and cascades deletion to all associated points."""
        track = await self._get_user_track_or_404(db, user, track_id)
        await db[POINTS_COLLECTION].delete_many({"track_id": str(track_id)})
        await db[TRACK_COLLECTION].delete_one({"_id": track["_id"]})
        return True

    async def _get_user_track_or_404(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        track_id: str,
    ) -> Dict[str, Any]:
        track_obj_id = self._parse_object_id(track_id, "track_id")
        user_id = str(user["_id"])
        track = await db[TRACK_COLLECTION].find_one({"_id": track_obj_id, "user_id": user_id})
        if not track:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Track recording session '{track_id}' not found.",
            )
        return track

    def _parse_object_id(self, val: str, field_name: str) -> ObjectId:
        try:
            return ObjectId(str(val))
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid {field_name} format: '{val}'.",
            )

    def _format_track_summary(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        dur = int(doc.get("duration_seconds", 0))
        return {
            "id": str(doc["_id"]),
            "user_id": str(doc.get("user_id")),
            "title": doc.get("title") or "My Track",
            "activity_type": doc.get("activity_type") or ActivityType.BOAT.value,
            "status": doc.get("status") or TrackStatus.RECORDING.value,
            "vessel_profile_id": doc.get("vessel_profile_id"),
            "notes": doc.get("notes"),
            "started_at": doc.get("started_at"),
            "ended_at": doc.get("ended_at"),
            "duration_seconds": dur,
            "formatted_duration": format_duration(dur),
            "distance_miles": float(doc.get("distance_miles", 0.0)),
            "distance_nautical_miles": float(doc.get("distance_nautical_miles", 0.0)),
            "distance_km": float(doc.get("distance_km", 0.0)),
            "point_count": int(doc.get("point_count", 0)),
            "max_speed_mph": float(doc.get("max_speed_mph", 0.0)),
            "avg_speed_mph": float(doc.get("avg_speed_mph", 0.0)),
            "start_location": doc.get("start_location"),
            "end_location": doc.get("end_location"),
            "preview_polyline": doc.get("preview_polyline") or [],
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        }

    def _format_point(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "track_id": str(doc.get("track_id")),
            "sequence": int(doc.get("sequence", 1)),
            "latitude": float(doc["latitude"]),
            "longitude": float(doc["longitude"]),
            "speed_mph": float(doc["speed_mph"]) if doc.get("speed_mph") is not None else None,
            "heading_degrees": float(doc["heading_degrees"]) if doc.get("heading_degrees") is not None else None,
            "accuracy_meters": float(doc["accuracy_meters"]) if doc.get("accuracy_meters") is not None else None,
            "altitude_meters": float(doc["altitude_meters"]) if doc.get("altitude_meters") is not None else None,
            "recorded_at": doc.get("recorded_at"),
        }


track_service = TrackService()
