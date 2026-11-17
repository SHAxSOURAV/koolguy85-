"""
Operator-side management of the coastline cache.

This is the third link in the data chain described in ``coastline_provider``:
geometry an operator uploads by hand. Imported tiles are stored with
``source="admin"`` and are **never** touched by an Overpass refresh, so a
curated or NOAA-derived chart permanently overrides whatever the public API
returns for that area.

Accepted GeoJSON geometry types, and how each is read:

* ``LineString`` / ``MultiLineString`` - taken as open shoreline, exactly like
  an OSM coastline way.
* ``Polygon`` / ``MultiPolygon`` - every ring (outer and holes alike) is closed
  and taken as shoreline. This is how you import a landmass, an exclusion zone,
  a shallow reef or a restricted area: the planner treats any closed ring as
  something to route around, and knows nothing about what it "means".
* ``GeometryCollection``, ``Feature``, ``FeatureCollection`` - unwrapped
  recursively.

Coordinates follow the GeoJSON standard: ``[longitude, latitude]``.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from pymongo import UpdateOne
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core import geo_math as gm
from app.models.marine import CoastlineSource
from app.services.marine.coastline_provider import (
    COASTLINE_COLLECTION,
    Segment,
    coastline_provider,
)

logger = logging.getLogger("marine.coastline.admin")

# Refuse absurd uploads outright rather than trying to store them.
MAX_IMPORT_SEGMENTS = 500000
MAX_NESTING_DEPTH = 8


class CoastlineAdminService:
    """Import, inspect and purge cached coastline geometry."""

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------

    async def import_geojson(
        self,
        db: AsyncIOMotorDatabase,
        geojson: Dict[str, Any],
        label: Optional[str] = None,
        replace_existing: bool = True,
    ) -> Dict[str, Any]:
        """
        Parses a GeoJSON document into coastline segments and writes them into
        the admin tier of the tile cache.

        ``replace_existing`` controls what happens to admin tiles that already
        hold geometry for a cell this upload touches: ``True`` overwrites them
        (the normal "here is the corrected chart" case), ``False`` merges the
        new segments into whatever is already there.
        """
        if not isinstance(geojson, dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Body must be a GeoJSON object.",
            )

        segments: List[Segment] = []
        rejected = 0
        try:
            rejected = self._collect_segments(geojson, segments, depth=0)
        except RecursionError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GeoJSON nesting is too deep to parse.",
            )

        if not segments:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "No usable geometry found. Supported types are LineString, MultiLineString, "
                    "Polygon, MultiPolygon, GeometryCollection, Feature and FeatureCollection, "
                    "with coordinates ordered [longitude, latitude]."
                ),
            )

        if len(segments) > MAX_IMPORT_SEGMENTS:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"Upload holds {len(segments)} segments, above the "
                    f"{MAX_IMPORT_SEGMENTS} limit. Split it into smaller regions."
                ),
            )

        await coastline_provider.ensure_indexes(db)

        # Group segments by the tiles they touch, so each cell is written once.
        by_tile: Dict[str, List[List[float]]] = {}
        tile_bounds: Dict[str, Dict[str, float]] = {}
        size = coastline_provider.tile_degrees

        for seg in segments:
            for lat_i, lon_i in coastline_provider._tiles_touched_by_segment(seg):
                key = coastline_provider._tile_key(lat_i, lon_i)
                by_tile.setdefault(key, []).append([seg[0], seg[1], seg[2], seg[3]])
                if key not in tile_bounds:
                    tile_bounds[key] = {
                        "min_lat": lat_i * size,
                        "min_lon": lon_i * size,
                        "max_lat": (lat_i + 1) * size,
                        "max_lon": (lon_i + 1) * size,
                    }

        now = datetime.now(timezone.utc)
        col = db[COASTLINE_COLLECTION]
        tiles_written = 0

        tile_items = list(by_tile.items())
        CHUNK_SIZE = 250
        for i in range(0, len(tile_items), CHUNK_SIZE):
            chunk = tile_items[i : i + CHUNK_SIZE]
            chunk_keys = [k for k, _ in chunk]

            existing_map: Dict[str, list] = {}
            if not replace_existing:
                cursor = col.find(
                    {"tile_key": {"$in": chunk_keys}, "source": CoastlineSource.ADMIN.value},
                    {"tile_key": 1, "segments": 1},
                )
                async for doc in cursor:
                    existing_map[doc["tile_key"]] = doc.get("segments") or []

            bulk_ops = []
            for key, quads in chunk:
                if not replace_existing and key in existing_map:
                    quads = existing_map[key] + quads

                bounds = tile_bounds[key]
                bulk_ops.append(
                    UpdateOne(
                        {"tile_key": key, "source": CoastlineSource.ADMIN.value},
                        {
                            "$set": {
                                "tile_key": key,
                                "source": CoastlineSource.ADMIN.value,
                                "tile_degrees": size,
                                "min_lat": bounds["min_lat"],
                                "min_lon": bounds["min_lon"],
                                "max_lat": bounds["max_lat"],
                                "max_lon": bounds["max_lon"],
                                "segments": quads,
                                "segment_count": len(quads),
                                "label": label.strip() if label else None,
                                "fetched_at": now,
                                "updated_at": now,
                            }
                        },
                        upsert=True,
                    )
                )

            if bulk_ops:
                try:
                    res = await col.bulk_write(bulk_ops, ordered=False)
                    upserted = getattr(res, "upserted_count", None)
                    if isinstance(upserted, int):
                        tiles_written += upserted + getattr(res, "modified_count", 0)
                    else:
                        tiles_written += len(bulk_ops)
                except Exception as exc:
                    logger.warning("Failed to bulk write coastline tiles chunk: %s", exc)

        if tiles_written == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Parsed the geometry but no tile could be written to the database.",
            )

        box = gm.bounding_box([(s[0], s[1]) for s in segments] + [(s[2], s[3]) for s in segments])
        return {
            "segments_imported": len(segments),
            "coordinates_rejected": rejected,
            "tiles_written": tiles_written,
            "label": label.strip() if label else None,
            "replace_existing": replace_existing,
            "bounds": {
                "min_latitude": round(box[0], 6),
                "min_longitude": round(gm.normalize_longitude(box[1]), 6),
                "max_latitude": round(box[2], 6),
                "max_longitude": round(gm.normalize_longitude(box[3]), 6),
            },
            "message": (
                f"Imported {len(segments)} coastline segments across {tiles_written} grid tiles. "
                "These override Overpass data for the areas they cover."
            ),
        }

    # ------------------------------------------------------------------
    # GeoJSON parsing
    # ------------------------------------------------------------------

    def _collect_segments(self, node: Any, out: List[Segment], depth: int) -> int:
        """
        Walks a GeoJSON tree, appending segments to ``out``.

        Returns the number of coordinate pairs skipped as invalid, which the
        caller reports back so a partly-malformed upload is visible rather than
        silently thinned.
        """
        if depth > MAX_NESTING_DEPTH or not isinstance(node, dict):
            return 0

        node_type = node.get("type")
        rejected = 0

        if node_type == "FeatureCollection":
            for feature in node.get("features") or []:
                rejected += self._collect_segments(feature, out, depth + 1)
            return rejected

        if node_type == "Feature":
            return self._collect_segments(node.get("geometry"), out, depth + 1)

        if node_type == "GeometryCollection":
            for geometry in node.get("geometries") or []:
                rejected += self._collect_segments(geometry, out, depth + 1)
            return rejected

        coordinates = node.get("coordinates")
        if coordinates is None:
            return rejected

        if node_type == "LineString":
            rejected += self._append_line(coordinates, out, close=False)
        elif node_type == "MultiLineString":
            for line in coordinates:
                rejected += self._append_line(line, out, close=False)
        elif node_type == "Polygon":
            for ring in coordinates:
                rejected += self._append_line(ring, out, close=True)
        elif node_type == "MultiPolygon":
            for polygon in coordinates:
                for ring in polygon:
                    rejected += self._append_line(ring, out, close=True)

        return rejected

    def _append_line(self, coordinates: Any, out: List[Segment], close: bool) -> int:
        """Converts one ``[[lng, lat], ...]`` list into segments."""
        if not isinstance(coordinates, (list, tuple)):
            return 0

        points: List[Tuple[float, float]] = []
        rejected = 0
        for pair in coordinates:
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                rejected += 1
                continue
            try:
                lon, lat = float(pair[0]), float(pair[1])
            except (TypeError, ValueError):
                rejected += 1
                continue
            if not (gm.is_valid_latitude(lat) and gm.is_valid_longitude(lon)):
                rejected += 1
                continue
            points.append((lat, lon))

        if len(points) < 2:
            return rejected

        # A GeoJSON ring is required to repeat its first point, but real-world
        # exports do not always honour that.
        if close and points[0] != points[-1]:
            points.append(points[0])

        for i in range(len(points) - 1):
            lat1, lon1 = points[i]
            lat2, lon2 = points[i + 1]
            if abs(lat1 - lat2) < 1e-9 and abs(lon1 - lon2) < 1e-9:
                continue
            out.append((lat1, lon1, lat2, lon2))
        return rejected

    # ------------------------------------------------------------------
    # Inspection and purge
    # ------------------------------------------------------------------

    async def get_cache_stats(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        """Coverage summary of the coastline cache, for an operator dashboard."""
        col = db[COASTLINE_COLLECTION]
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": "$source",
                        "tiles": {"$sum": 1},
                        "segments": {"$sum": "$segment_count"},
                        "empty_tiles": {
                            "$sum": {"$cond": [{"$eq": ["$segment_count", 0]}, 1, 0]}
                        },
                        "oldest_fetch": {"$min": "$fetched_at"},
                        "newest_fetch": {"$max": "$fetched_at"},
                    }
                }
            ]
            rows = [row async for row in col.aggregate(pipeline)]
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Could not read the coastline cache: {exc}",
            )

        by_source = [
            {
                "source": row.get("_id") or "unknown",
                "tile_count": row.get("tiles", 0),
                "segment_count": row.get("segments", 0),
                # Empty tiles are cached on purpose: they record verified open
                # water and stop repeat calls to the upstream API.
                "empty_tile_count": row.get("empty_tiles", 0),
                "oldest_fetched_at": row.get("oldest_fetch"),
                "newest_fetched_at": row.get("newest_fetch"),
            }
            for row in rows
        ]

        return {
            "tile_degrees": coastline_provider.tile_degrees,
            "total_tiles": sum(item["tile_count"] for item in by_source),
            "total_segments": sum(item["segment_count"] for item in by_source),
            "by_source": by_source,
        }

    async def purge_tiles(
        self,
        db: AsyncIOMotorDatabase,
        source: Optional[CoastlineSource] = None,
        min_lat: Optional[float] = None,
        min_lon: Optional[float] = None,
        max_lat: Optional[float] = None,
        max_lon: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Deletes cached tiles, optionally limited by source and/or bounding box.

        Purging Overpass tiles simply forces a re-fetch on the next route
        through that water. Purging admin tiles permanently discards an import,
        so the endpoint requires an explicit source to avoid wiping a curated
        chart by accident.
        """
        query: Dict[str, Any] = {}
        if source is not None:
            query["source"] = source.value

        box_given = [v for v in (min_lat, min_lon, max_lat, max_lon) if v is not None]
        if box_given:
            if len(box_given) != 4:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A bounding box needs all four of min_lat, min_lon, max_lat and max_lon.",
                )
            if min_lat >= max_lat or min_lon >= max_lon:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Bounding box minimums must be strictly below their maximums.",
                )
            # Overlap, not containment: a tile straddling the edge still counts.
            query["min_lat"] = {"$lt": max_lat}
            query["max_lat"] = {"$gt": min_lat}
            query["min_lon"] = {"$lt": max_lon}
            query["max_lon"] = {"$gt": min_lon}

        if not query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Refusing to purge the entire coastline cache. Pass a source "
                    "and/or a bounding box to say what should be removed."
                ),
            )

        try:
            result = await db[COASTLINE_COLLECTION].delete_many(query)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Purge failed: {exc}",
            )

        return {
            "deleted_tiles": result.deleted_count,
            "message": (
                f"Removed {result.deleted_count} cached coastline tile(s). "
                "Overpass tiles will be re-fetched on the next route through that area."
            ),
        }


coastline_admin_service = CoastlineAdminService()
