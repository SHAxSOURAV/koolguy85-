"""
Coastline geometry provider for the ocean routing engine.

Source chain, in priority order:

1. **MongoDB tile cache** (``marine_coastline_tiles``) - always consulted first,
   costs one indexed query, and is where every answer ultimately lives.
2. **OpenStreetMap Overpass API** - free, requires no API key, queried only for
   grid cells that are missing or stale. Results are written straight back into
   the cache, so a given stretch of coast is fetched at most once per
   ``MARINE_COASTLINE_CACHE_DAYS``.
3. **Operator import** - GeoJSON uploaded through the admin endpoint. Stored
   with ``source="admin"`` and never overwritten by a refresh, so a hand-curated
   or NOAA-derived chart always beats whatever the public API says.

The unit of caching is a fixed lat/lon grid cell ("tile"). Caching an **empty**
tile is as important as caching a full one: it records "we asked, there is no
coastline here", which is what stops open-ocean routes from re-querying the
upstream API on every single request.

Geometry is stored as flat ``[lat1, lng1, lat2, lng2]`` segment quads. The
planner only ever needs to ask "does this leg cross the shore?", which is a
segment-intersection test - so raw coastline segments are sufficient and we
never have to assemble OSM ways into closed land polygons.
"""

import asyncio
import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import UpdateOne

from app.core import geo_math as gm
from app.core.config import settings
from app.models.marine import CoastlineSource

logger = logging.getLogger("marine.coastline")

COASTLINE_COLLECTION = "marine_coastline_tiles"

# Ways are thinned to this tolerance before being stored. 25 m keeps every
# headland, inlet and jetty that matters to a boat while discarding the
# sub-metre vertex noise that dominates raw OSM coastline data.
WAY_SIMPLIFY_TOLERANCE_METERS = 25.0

BBox = Tuple[float, float, float, float]  # (min_lat, min_lon, max_lat, max_lon)
Segment = Tuple[float, float, float, float]  # (lat1, lng1, lat2, lng2)


class CoastlineProvider:
    """Loads, caches and imports coastline geometry. Instantiated once below."""

    def __init__(self) -> None:
        self._semaphore: Optional[asyncio.Semaphore] = None
        # Guards against a fetch stampede: two simultaneous route requests over
        # the same uncached water must not both call the upstream API.
        self._inflight: Dict[str, asyncio.Lock] = {}
        self._indexes_ready = False

    # ------------------------------------------------------------------
    # Infrastructure
    # ------------------------------------------------------------------

    def _get_semaphore(self) -> asyncio.Semaphore:
        """Lazily built so it binds to the running event loop, not import time."""
        if self._semaphore is None:
            limit = max(1, int(settings.OVERPASS_MAX_CONCURRENCY))
            self._semaphore = asyncio.Semaphore(limit)
        return self._semaphore

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """Creates the tile lookup index. Safe to call repeatedly."""
        if self._indexes_ready:
            return
        try:
            col = db[COASTLINE_COLLECTION]
            await col.create_index([("tile_key", 1), ("source", 1)], unique=True)
            await col.create_index([("fetched_at", 1)])
            self._indexes_ready = True
        except Exception as exc:
            logger.warning("Coastline index creation notice: %s", exc)

    # ------------------------------------------------------------------
    # Tile grid arithmetic
    # ------------------------------------------------------------------

    @property
    def tile_degrees(self) -> float:
        size = float(settings.MARINE_COASTLINE_TILE_DEGREES)
        return size if size > 0.0 else 0.5

    def _tile_key(self, lat_index: int, lon_index: int) -> str:
        return f"{self.tile_degrees:g}:{lat_index}:{lon_index}"

    def tiles_for_bbox(self, box: BBox) -> List[Dict[str, Any]]:
        """
        Enumerates every grid cell touched by ``box``.

        ``box`` may carry unwrapped longitudes (outside +/-180) when it spans the
        antimeridian; the returned tiles always carry canonical, normalised
        longitudes so a given patch of ocean has exactly one stable tile key no
        matter which direction a route approached it from.
        """
        size = self.tile_degrees
        min_lat, min_lon, max_lat, max_lon = box

        lat_start = int(math.floor(max(-90.0, min_lat) / size))
        lat_end = int(math.floor(min(90.0, max_lat) / size))
        lon_start = int(math.floor(min_lon / size))
        lon_end = int(math.floor(max_lon / size))

        # Total cells in a full circle of longitude, used to fold an unwrapped
        # index back into its canonical equivalent.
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

    def _tiles_touched_by_segment(self, seg: Segment) -> List[Tuple[int, int]]:
        """Grid indices whose cell the segment's bounding box overlaps."""
        size = self.tile_degrees
        lat1, lon1, lat2, lon2 = seg
        lon_period = int(round(360.0 / size))

        lat_lo = int(math.floor(min(lat1, lat2) / size))
        lat_hi = int(math.floor(max(lat1, lat2) / size))
        lon_lo = int(math.floor(min(lon1, lon2) / size))
        lon_hi = int(math.floor(max(lon1, lon2) / size))

        # A segment straddling the antimeridian would otherwise sweep the whole
        # globe; clamp it to its two real end cells instead.
        if lon_hi - lon_lo > lon_period // 2:
            lon_cells = [lon_lo, lon_hi]
        else:
            lon_cells = list(range(lon_lo, lon_hi + 1))

        out: List[Tuple[int, int]] = []
        for lat_i in range(lat_lo, lat_hi + 1):
            for lon_i in lon_cells:
                out.append((lat_i, ((lon_i + lon_period // 2) % lon_period) - lon_period // 2))
        return out

    # ------------------------------------------------------------------
    # Public read path
    # ------------------------------------------------------------------

    async def get_segments_for_bbox(
        self,
        db: AsyncIOMotorDatabase,
        box: BBox,
        allow_fetch: bool = True,
    ) -> Tuple[List[Segment], Dict[str, Any]]:
        """
        Returns every coastline segment near ``box``, plus a metadata dict
        describing where the data came from and anything that went wrong.

        This never raises on an upstream failure. If Overpass is down, whatever
        is already cached is returned and ``meta["fetch_error"]`` explains the
        gap - the caller then decides whether to report the route as verified.
        """
        meta: Dict[str, Any] = {
            "tile_count": 0,
            "tiles_cached": 0,
            "tiles_fetched": 0,
            "segment_count": 0,
            "source": None,
            "fetch_error": None,
            "truncated": False,
        }

        tiles = self.tiles_for_bbox(box)
        meta["tile_count"] = len(tiles)

        max_tiles = max(1, int(settings.MARINE_MAX_TILES_PER_ROUTE))
        if len(tiles) > max_tiles:
            meta["truncated"] = True
            meta["fetch_error"] = (
                f"Search area covers {len(tiles)} grid tiles, above the "
                f"{max_tiles}-tile limit."
            )
            return [], meta

        await self.ensure_indexes(db)

        tile_keys = [t["tile_key"] for t in tiles]
        cached = await self._load_cached_tiles(db, tile_keys)

        stale_before = datetime.now(timezone.utc) - timedelta(
            days=max(1, int(settings.MARINE_COASTLINE_CACHE_DAYS))
        )
        missing = [
            t for t in tiles
            if not self._tile_is_fresh(cached.get((t["tile_key"], CoastlineSource.OVERPASS.value)), stale_before)
        ]
        meta["tiles_cached"] = len(tiles) - len(missing)

        if missing and allow_fetch and settings.MARINE_ENABLE_OVERPASS:
            try:
                fetched = await self._fetch_and_store_tiles(db, missing)
                meta["tiles_fetched"] = fetched
                if fetched:
                    refreshed = await self._load_cached_tiles(db, [t["tile_key"] for t in missing])
                    cached.update(refreshed)
            except Exception as exc:
                # Serve stale/partial data rather than failing the route.
                meta["fetch_error"] = f"Coastline fetch failed: {exc}"
                logger.warning("Overpass coastline fetch failed for %s: %s", box, exc)
        elif missing and not settings.MARINE_ENABLE_OVERPASS:
            meta["fetch_error"] = "Overpass coastline fetching is disabled (MARINE_ENABLE_OVERPASS=false)."
        elif missing and not allow_fetch:
            meta["fetch_error"] = "Live coastline fetching was not permitted for this request."

        segments = self._merge_tile_segments(cached.values())
        meta["segment_count"] = len(segments)

        sources = sorted({doc.get("source") for doc in cached.values() if doc.get("source")})
        meta["source"] = "+".join(sources) if sources else None
        return segments, meta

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
    ) -> Dict[Tuple[str, str], Dict[str, Any]]:
        """Loads every stored tile (both sources) for the given keys."""
        if not tile_keys:
            return {}
        out: Dict[Tuple[str, str], Dict[str, Any]] = {}
        cursor = db[COASTLINE_COLLECTION].find({"tile_key": {"$in": list(tile_keys)}})
        async for doc in cursor:
            out[(doc["tile_key"], doc.get("source", CoastlineSource.OVERPASS.value))] = doc
        return out

    def _merge_tile_segments(self, docs: Iterable[Dict[str, Any]]) -> List[Segment]:
        """
        Flattens tiles into one segment list, dropping duplicates.

        A segment that straddles a tile boundary is deliberately written into
        both tiles so no crossing test can miss it; this is where those copies
        get collapsed again.
        """
        seen: set = set()
        merged: List[Segment] = []
        for doc in docs:
            for quad in doc.get("segments") or []:
                if not isinstance(quad, (list, tuple)) or len(quad) != 4:
                    continue
                try:
                    seg = (float(quad[0]), float(quad[1]), float(quad[2]), float(quad[3]))
                except (TypeError, ValueError):
                    continue
                if not all(math.isfinite(v) for v in seg):
                    continue
                fingerprint = (round(seg[0], 6), round(seg[1], 6), round(seg[2], 6), round(seg[3], 6))
                if fingerprint in seen:
                    continue
                seen.add(fingerprint)
                merged.append(seg)
        return merged

    # ------------------------------------------------------------------
    # Overpass fetch path
    # ------------------------------------------------------------------

    async def _fetch_and_store_tiles(
        self, db: AsyncIOMotorDatabase, missing_tiles: List[Dict[str, Any]]
    ) -> int:
        """
        Fetches every missing tile in as few upstream calls as possible and
        writes the result back to Mongo. Returns the number of tiles stored.
        """
        fetch_key = "|".join(sorted(t["tile_key"] for t in missing_tiles))
        lock = self._inflight.setdefault(fetch_key, asyncio.Lock())

        async with lock:
            try:
                # Query bounds are the union of the missing cells, split at the
                # antimeridian because Overpass rejects a wrapped bbox.
                query_boxes = self._union_query_boxes(missing_tiles)

                ways: List[List[Tuple[float, float]]] = []
                for qbox in query_boxes:
                    ways.extend(await self._overpass_fetch_coastline(qbox))

                segments = self._ways_to_segments(ways)
                await self._store_tiles(db, missing_tiles, segments, CoastlineSource.OVERPASS)
                return len(missing_tiles)
            finally:
                self._inflight.pop(fetch_key, None)

    def _union_query_boxes(self, tiles: List[Dict[str, Any]]) -> List[BBox]:
        """
        Union bounding box of the tiles, split into antimeridian-safe pieces.

        Coastline is sparse enough that one bbox query for the whole corridor is
        far cheaper on the public API than one query per cell.
        """
        if not tiles:
            return []

        min_lat = min(t["min_lat"] for t in tiles)
        max_lat = max(t["max_lat"] for t in tiles)

        # Detect a wrap by checking whether the tiles cluster near both edges.
        lons = sorted({t["min_lon"] for t in tiles})
        wraps = lons and (lons[0] < -90.0 and lons[-1] > 90.0)

        if wraps:
            west = [t for t in tiles if t["min_lon"] < 0.0]
            east = [t for t in tiles if t["min_lon"] >= 0.0]
            boxes: List[BBox] = []
            if east:
                boxes.append((min_lat, min(t["min_lon"] for t in east), max_lat, 180.0))
            if west:
                boxes.append((min_lat, -180.0, max_lat, max(t["max_lon"] for t in west)))
            return boxes

        return [(min_lat, min(t["min_lon"] for t in tiles), max_lat, max(t["max_lon"] for t in tiles))]

    def _overpass_urls(self) -> List[str]:
        raw = settings.OVERPASS_API_URLS or ""
        urls = [u.strip() for u in raw.split(",") if u.strip()]
        return urls or ["https://overpass-api.de/api/interpreter"]

    def _build_overpass_query(self, box: BBox) -> str:
        """
        Overpass QL for every coastline way inside the bbox.

        ``natural=coastline`` is the OSM tag for the mean-high-water line of
        every ocean, sea and island on earth. ``out geom;`` asks for the full
        vertex list of each way rather than bare node references, which is what
        lets us build segments in one round trip.
        """
        min_lat, min_lon, max_lat, max_lon = box
        timeout = int(max(10.0, float(settings.OVERPASS_TIMEOUT_SECONDS)))
        # Overpass bbox order is (south, west, north, east).
        return (
            f"[out:json][timeout:{timeout}];"
            f'(way["natural"="coastline"]'
            f"({min_lat:.6f},{min_lon:.6f},{max_lat:.6f},{max_lon:.6f}););"
            f"out geom;"
        )

    async def _overpass_fetch_coastline(self, box: BBox) -> List[List[Tuple[float, float]]]:
        """
        Calls Overpass with retry across mirrors. Returns coastline ways as
        lists of ``(lat, lon)`` vertices.

        Raises only when every mirror has been exhausted; the caller treats that
        as "no data" rather than a request failure.
        """
        query = self._build_overpass_query(box)
        urls = self._overpass_urls()
        attempts = max(1, int(settings.OVERPASS_MAX_ATTEMPTS))
        timeout = httpx.Timeout(float(settings.OVERPASS_TIMEOUT_SECONDS), connect=15.0)
        headers = {
            "User-Agent": settings.OVERPASS_USER_AGENT,
            "Accept": "*/*",
        }

        last_error: Optional[str] = None
        async with self._get_semaphore():
            for attempt in range(attempts):
                url = urls[attempt % len(urls)]
                try:
                    async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
                        response = await client.post(url, data={"data": query})

                    if response.status_code == 200:
                        return self._parse_overpass_response(response.json())

                    last_error = f"HTTP {response.status_code} from {url}"
                    if response.status_code in (403, 406, 429, 502, 503, 504):
                        await asyncio.sleep(min(1.0 * (attempt + 1), 3.0))
                        continue
                    if response.status_code == 400:
                        # Malformed QL syntax fails identically everywhere.
                        break
                except (httpx.HTTPError, ValueError) as exc:
                    last_error = f"{type(exc).__name__} from {url}: {exc}"
                    await asyncio.sleep(min(1.0 * (attempt + 1), 3.0))

        raise RuntimeError(last_error or "All Overpass mirrors were unreachable.")

    def _parse_overpass_response(self, payload: Any) -> List[List[Tuple[float, float]]]:
        """Extracts way geometries, ignoring anything malformed."""
        if not isinstance(payload, dict):
            return []
        ways: List[List[Tuple[float, float]]] = []
        for element in payload.get("elements") or []:
            if not isinstance(element, dict) or element.get("type") != "way":
                continue
            points: List[Tuple[float, float]] = []
            for node in element.get("geometry") or []:
                if not isinstance(node, dict):
                    continue
                lat, lon = node.get("lat"), node.get("lon")
                if lat is None or lon is None:
                    continue
                try:
                    lat_f, lon_f = float(lat), float(lon)
                except (TypeError, ValueError):
                    continue
                if gm.is_valid_latitude(lat_f) and gm.is_valid_longitude(lon_f):
                    points.append((lat_f, lon_f))
            if len(points) >= 2:
                ways.append(points)
        return ways

    def _ways_to_segments(self, ways: Sequence[Sequence[Tuple[float, float]]]) -> List[Segment]:
        """Simplifies each way, then explodes it into segment quads."""
        segments: List[Segment] = []
        for way in ways:
            simplified = self._simplify_way(way)
            for i in range(len(simplified) - 1):
                lat1, lon1 = simplified[i]
                lat2, lon2 = simplified[i + 1]
                # Skip zero-length segments, which OSM data contains.
                if abs(lat1 - lat2) < 1e-9 and abs(lon1 - lon2) < 1e-9:
                    continue
                segments.append((lat1, lon1, lat2, lon2))
        return segments

    def _simplify_way(self, way: Sequence[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Douglas-Peucker in a local metre frame, so the tolerance is real metres."""
        if len(way) < 3:
            return list(way)
        frame = gm.LocalFrame.around(way)
        planar = frame.to_xy_many(way)
        thinned = gm.douglas_peucker(planar, WAY_SIMPLIFY_TOLERANCE_METERS)
        return [frame.from_xy(x, y) for x, y in thinned]

    async def _store_tiles(
        self,
        db: AsyncIOMotorDatabase,
        tiles: List[Dict[str, Any]],
        segments: List[Segment],
        source: CoastlineSource,
    ) -> None:
        """
        Distributes segments into their tiles and upserts every tile - including
        the ones that end up empty, which is how "verified open water" gets
        cached.
        """
        by_tile: Dict[str, List[List[float]]] = {t["tile_key"]: [] for t in tiles}
        wanted = set(by_tile.keys())

        for seg in segments:
            for lat_i, lon_i in self._tiles_touched_by_segment(seg):
                key = self._tile_key(lat_i, lon_i)
                if key in wanted:
                    by_tile[key].append([seg[0], seg[1], seg[2], seg[3]])

        cap = max(100, int(settings.MARINE_MAX_SEGMENTS_PER_TILE))
        now = datetime.now(timezone.utc)
        col = db[COASTLINE_COLLECTION]

        bulk_ops = []
        for tile in tiles:
            key = tile["tile_key"]
            quads = by_tile.get(key, [])
            if len(quads) > cap:
                logger.warning("Coastline tile %s holds %d segments; capping at %d.", key, len(quads), cap)
                quads = quads[:cap]

            document = {
                "tile_key": key,
                "source": source.value,
                "tile_degrees": tile["tile_degrees"],
                "min_lat": tile["min_lat"],
                "min_lon": tile["min_lon"],
                "max_lat": tile["max_lat"],
                "max_lon": tile["max_lon"],
                "segments": quads,
                "segment_count": len(quads),
                "fetched_at": now,
                "updated_at": now,
            }
            bulk_ops.append(
                UpdateOne(
                    {"tile_key": key, "source": source.value},
                    {"$set": document},
                    upsert=True,
                )
            )

        if bulk_ops:
            try:
                await col.bulk_write(bulk_ops, ordered=False)
            except Exception as exc:
                logger.warning("Failed to bulk persist coastline tiles: %s", exc)


coastline_provider = CoastlineProvider()
