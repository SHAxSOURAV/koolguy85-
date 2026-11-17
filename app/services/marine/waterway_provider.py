"""
Navigable waterway geometry provider for coastal channels, rivers, canals and fairways.

Caches waterway ways in MongoDB ('marine_waterway_tiles') on a fixed grid,
fetching missing or stale tiles from the OpenStreetMap Overpass API.
"""

import asyncio
import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import UpdateOne

from app.core.config import settings

logger = logging.getLogger("marine.waterway")

WATERWAY_COLLECTION = "marine_waterway_tiles"

BBox = Tuple[float, float, float, float]  # (min_lat, min_lon, max_lat, max_lon)


class WaterwayProvider:
    """Loads, caches and fetches navigable waterway centerlines and channels."""

    def __init__(self) -> None:
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._inflight: Dict[str, asyncio.Lock] = {}
        self._indexes_ready = False

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            limit = max(1, int(settings.OVERPASS_MAX_CONCURRENCY))
            self._semaphore = asyncio.Semaphore(limit)
        return self._semaphore

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        if self._indexes_ready or db is None:
            return
        try:
            col = db[WATERWAY_COLLECTION]
            await col.create_index([("tile_key", 1)], unique=True)
            await col.create_index([("fetched_at", 1)])
            self._indexes_ready = True
        except Exception as exc:
            logger.warning("Waterway index creation notice: %s", exc)

    @property
    def tile_degrees(self) -> float:
        size = float(settings.MARINE_COASTLINE_TILE_DEGREES)
        return size if size > 0.0 else 0.5

    def _tile_key(self, lat_index: int, lon_index: int) -> str:
        return f"waterway:{self.tile_degrees:g}:{lat_index}:{lon_index}"

    def tiles_for_bbox(self, box: BBox) -> List[Dict[str, Any]]:
        size = self.tile_degrees
        min_lat, min_lon, max_lat, max_lon = box

        lat_start = int(math.floor(max(-90.0, min_lat) / size))
        lat_end = int(math.floor(min(90.0, max_lat) / size))
        lon_start = int(math.floor(min_lon / size))
        lon_end = int(math.floor(max_lon / size))

        lon_period = int(round(360.0 / size))
        tiles: List[Dict[str, Any]] = []
        seen: set = set()

        for lat_i in range(lat_start, lat_end + 1):
            for lon_i in range(lon_start, lon_end + 1):
                canonical_lon_i = ((lon_i + lon_period // 2) % lon_period) - lon_period // 2
                key = self._tile_key(lat_i, canonical_lon_i)
                if key in seen:
                    continue
                seen.add(key)
                tiles.append(
                    {
                        "tile_key": key,
                        "tile_degrees": size,
                        "min_lat": lat_i * size,
                        "min_lon": canonical_lon_i * size,
                        "max_lat": (lat_i + 1) * size,
                        "max_lon": (canonical_lon_i + 1) * size,
                    }
                )
        return tiles

    async def get_waterways_for_bbox(
        self,
        db: Optional[AsyncIOMotorDatabase],
        box: BBox,
        allow_fetch: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Returns all navigable waterway ways overlapping ``box``.
        """
        if db is None:
            return []

        await self.ensure_indexes(db)
        tiles = self.tiles_for_bbox(box)
        if not tiles:
            return []

        max_tiles = max(1, int(settings.MARINE_MAX_TILES_PER_ROUTE))
        if len(tiles) > max_tiles:
            logger.info("Waterway area exceeds max tiles (%d > %d), skipping", len(tiles), max_tiles)
            return []

        tile_keys = [t["tile_key"] for t in tiles]
        cached = await self._load_cached_tiles(db, tile_keys)

        stale_before = datetime.now(timezone.utc) - timedelta(
            days=max(1, int(settings.MARINE_COASTLINE_CACHE_DAYS))
        )
        missing = [
            t for t in tiles
            if not self._tile_is_fresh(cached.get(t["tile_key"]), stale_before)
        ]

        if missing and allow_fetch and settings.MARINE_ENABLE_OVERPASS:
            try:
                await self._fetch_and_store_tiles(db, missing)
                refreshed = await self._load_cached_tiles(db, [t["tile_key"] for t in missing])
                cached.update(refreshed)
            except Exception as exc:
                logger.warning("Overpass waterway fetch failed for %s: %s", box, exc)

        # Merge ways across tiles, deduplicating by way ID
        seen_ids = set()
        waterways: List[Dict[str, Any]] = []
        for doc in cached.values():
            for w in doc.get("waterways") or []:
                wid = w.get("id")
                if wid and wid in seen_ids:
                    continue
                if wid:
                    seen_ids.add(wid)
                waterways.append(w)

        return waterways

    def _tile_is_fresh(self, doc: Optional[Dict[str, Any]], stale_before: datetime) -> bool:
        if not doc:
            return False
        fetched_at = doc.get("fetched_at")
        if not isinstance(fetched_at, datetime):
            return False
        if fetched_at.tzinfo is None:
            fetched_at = fetched_at.replace(tzinfo=timezone.utc)
        return fetched_at >= stale_before

    async def _load_cached_tiles(
        self, db: AsyncIOMotorDatabase, tile_keys: Sequence[str]
    ) -> Dict[str, Dict[str, Any]]:
        if not tile_keys:
            return {}
        out: Dict[str, Dict[str, Any]] = {}
        cursor = db[WATERWAY_COLLECTION].find({"tile_key": {"$in": list(tile_keys)}})
        async for doc in cursor:
            out[doc["tile_key"]] = doc
        return out

    async def _fetch_and_store_tiles(
        self, db: AsyncIOMotorDatabase, missing_tiles: List[Dict[str, Any]]
    ) -> int:
        fetch_key = "|".join(sorted(t["tile_key"] for t in missing_tiles))
        lock = self._inflight.setdefault(fetch_key, asyncio.Lock())

        async with lock:
            try:
                min_lat = min(t["min_lat"] for t in missing_tiles)
                min_lon = min(t["min_lon"] for t in missing_tiles)
                max_lat = max(t["max_lat"] for t in missing_tiles)
                max_lon = max(t["max_lon"] for t in missing_tiles)

                query = (
                    f"[out:json][timeout:{int(settings.OVERPASS_TIMEOUT_SECONDS)}];"
                    f'('
                    f'way["waterway"~"canal|river|fairway"]({min_lat:.6f},{min_lon:.6f},{max_lat:.6f},{max_lon:.6f});'
                    f'way["seamark:type"~"fairway|recommended_track"]({min_lat:.6f},{min_lon:.6f},{max_lat:.6f},{max_lon:.6f});'
                    f');'
                    f'out geom tags;'
                )

                elements = await self._overpass_fetch(query)
                ways = self._parse_elements(elements)

                now = datetime.now(timezone.utc)
                bulk_ops = []
                for t in missing_tiles:
                    # Filter ways touching this tile's bbox
                    t_min_lat, t_min_lon = t["min_lat"], t["min_lon"]
                    t_max_lat, t_max_lon = t["max_lat"], t["max_lon"]
                    tile_ways = []
                    for w in ways:
                        geom = w.get("geometry") or []
                        if any(t_min_lat <= p[0] <= t_max_lat and t_min_lon <= p[1] <= t_max_lon for p in geom):
                            tile_ways.append(w)

                    bulk_ops.append(
                        UpdateOne(
                            {"tile_key": t["tile_key"]},
                            {
                                "$set": {
                                    "tile_key": t["tile_key"],
                                    "tile_degrees": t["tile_degrees"],
                                    "fetched_at": now,
                                    "source": "overpass",
                                    "waterways": tile_ways,
                                }
                            },
                            upsert=True,
                        )
                    )

                if bulk_ops:
                    await db[WATERWAY_COLLECTION].bulk_write(bulk_ops, ordered=False)
                return len(missing_tiles)
            finally:
                self._inflight.pop(fetch_key, None)

    def _parse_elements(self, elements: List[dict]) -> List[Dict[str, Any]]:
        ways = []
        for el in elements:
            geom_raw = el.get("geometry", [])
            if len(geom_raw) < 2:
                continue
            tags = el.get("tags", {})
            coords = [[round(p["lat"], 6), round(p["lon"], 6)] for p in geom_raw if "lat" in p and "lon" in p]
            if len(coords) < 2:
                continue
            ways.append({
                "id": el.get("id"),
                "name": tags.get("name"),
                "waterway": tags.get("waterway") or tags.get("seamark:type"),
                "depth": tags.get("depth") or tags.get("seamark:depth"),
                "geometry": coords,
            })
        return ways

    def _overpass_urls(self) -> List[str]:
        raw = settings.OVERPASS_API_URLS or ""
        urls = [u.strip() for u in raw.split(",") if u.strip()]
        return urls or ["https://overpass-api.de/api/interpreter"]

    async def _overpass_fetch(self, query: str) -> List[dict]:
        urls = self._overpass_urls()
        attempts = max(1, int(settings.OVERPASS_MAX_ATTEMPTS))
        timeout = httpx.Timeout(float(settings.OVERPASS_TIMEOUT_SECONDS), connect=15.0)
        headers = {
            "User-Agent": settings.OVERPASS_USER_AGENT,
            "Accept": "*/*",
        }

        last_error = None
        async with self._get_semaphore():
            for attempt in range(attempts):
                url = urls[attempt % len(urls)]
                try:
                    async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
                        response = await client.post(url, data={"data": query})

                    if response.status_code == 200:
                        data = response.json()
                        return data.get("elements", [])

                    last_error = f"HTTP {response.status_code} from {url}"
                    if response.status_code in (403, 406, 429, 502, 503, 504):
                        await asyncio.sleep(min(1.0 * (attempt + 1), 3.0))
                        continue
                    if response.status_code == 400:
                        break
                except (httpx.HTTPError, ValueError) as exc:
                    last_error = f"{type(exc).__name__} from {url}: {exc}"
                    await asyncio.sleep(min(1.0 * (attempt + 1), 3.0))

        logger.warning("Overpass waterway query failed: %s", last_error)
        return []


waterway_provider = WaterwayProvider()
