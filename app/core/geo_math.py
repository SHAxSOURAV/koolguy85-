"""
Pure-Python geodesy and planar-geometry primitives for marine navigation.

No third-party dependency is used here (no shapely / GEOS / GDAL) - every
routine is implemented on top of the standard library so the Docker image stays
small and the build never depends on a native geometry toolchain.

Two coordinate conventions are used and must never be mixed up:

* **Geographic** - ``(latitude, longitude)`` in decimal degrees. Every public
  function that talks about the real world uses this order, matching the rest
  of the codebase. (GeoJSON ``[lng, lat]`` ordering appears only at the
  MongoDB persistence layer, see ``app/models/map.py``.)
* **Local planar** - ``(x, y)`` in **metres**, produced by :class:`LocalFrame`.
  All intersection / containment / simplification helpers work in this frame so
  that tolerances, safety margins and grid cells are expressed in real metres
  instead of degrees.

The local frame is an equirectangular projection about a reference point. It is
accurate to well under a metre across the few-hundred-kilometre corridors the
route planner works with, and the planner refuses to use it above
``POLAR_LIMIT_DEGREES`` where the distortion becomes unacceptable.
"""

import math
from typing import Iterable, List, Sequence, Tuple

# --- Physical constants -------------------------------------------------

EARTH_RADIUS_METERS = 6371008.8       # IUGG mean radius
METERS_PER_NAUTICAL_MILE = 1852.0     # exact, by definition
METERS_PER_STATUTE_MILE = 1609.344    # exact, by definition
METERS_PER_KM = 1000.0
KNOTS_TO_MPH = 1.150779448            # 1852 / 1609.344
POLAR_LIMIT_DEGREES = 85.0            # planar geometry is not trusted beyond this

# 16-point compass rose, indexed by round(bearing / 22.5) % 16
_COMPASS_POINTS = (
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
)

LatLon = Tuple[float, float]
XY = Tuple[float, float]


# =======================================================================
# 1. Unit conversion
# =======================================================================

def meters_to_nautical_miles(meters: float) -> float:
    return meters / METERS_PER_NAUTICAL_MILE


def nautical_miles_to_meters(nm: float) -> float:
    return nm * METERS_PER_NAUTICAL_MILE


def meters_to_statute_miles(meters: float) -> float:
    return meters / METERS_PER_STATUTE_MILE


def meters_to_km(meters: float) -> float:
    return meters / METERS_PER_KM


def knots_to_meters_per_second(knots: float) -> float:
    return knots * METERS_PER_NAUTICAL_MILE / 3600.0


def knots_to_mph(knots: float) -> float:
    return knots * KNOTS_TO_MPH


def mph_to_knots(mph: float) -> float:
    return mph / KNOTS_TO_MPH


# =======================================================================
# 2. Coordinate hygiene
# =======================================================================

def normalize_longitude(lon: float) -> float:
    """Wraps any longitude into the canonical ``[-180, 180)`` range."""
    return ((float(lon) + 180.0) % 360.0) - 180.0


def unwrap_longitude(reference_lon: float, lon: float) -> float:
    """
    Shifts ``lon`` by whole turns of 360 degrees so it lands within 180 degrees
    of ``reference_lon``.

    This is what makes antimeridian-crossing routes work: a route from
    ``+179.9`` to ``-179.9`` is only 0.2 degrees wide once both longitudes are
    expressed in the same continuous frame, instead of the 359.8 degrees a naive
    subtraction would report.
    """
    return float(lon) - 360.0 * round((float(lon) - float(reference_lon)) / 360.0)


def is_valid_latitude(lat: float) -> bool:
    try:
        v = float(lat)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v) and -90.0 <= v <= 90.0


def is_valid_longitude(lon: float) -> bool:
    try:
        v = float(lon)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v) and -180.0 <= v <= 180.0


def is_polar(*latitudes: float) -> bool:
    """True when any latitude sits beyond the planar-geometry trust limit."""
    return any(abs(float(lat)) > POLAR_LIMIT_DEGREES for lat in latitudes)


# =======================================================================
# 3. Great-circle geodesy
# =======================================================================

def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Great-circle (orthodromic) distance in metres.

    Haversine is numerically stable for the short-to-medium distances this app
    deals with, and is antimeridian-safe because it only ever uses the
    *difference* of the longitudes inside a sine.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(normalize_longitude(lon2 - lon1))

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    a = min(1.0, max(0.0, a))
    return 2.0 * EARTH_RADIUS_METERS * math.asin(math.sqrt(a))


def haversine_nautical_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    return meters_to_nautical_miles(haversine_meters(lat1, lon1, lat2, lon2))


def initial_bearing_degrees(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    True initial bearing (forward azimuth) of the great circle, ``0-360``
    degrees clockwise from true north.

    Note this is the bearing *at the start of the leg*; on a great circle it
    changes continuously along the track. For a constant-heading course use
    :func:`rhumb_bearing_degrees`.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_lambda = math.radians(normalize_longitude(lon2 - lon1))

    y = math.sin(d_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(d_lambda)
    if abs(x) < 1e-15 and abs(y) < 1e-15:
        return 0.0
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def _isometric_latitude(phi: float) -> float:
    """
    Mercator isometric latitude, guarded against the poles where ``tan`` blows
    up. Used by both rhumb-line helpers below.
    """
    phi = max(-math.pi / 2.0 + 1e-9, min(math.pi / 2.0 - 1e-9, phi))
    return math.log(math.tan(math.pi / 4.0 + phi / 2.0))


def rhumb_bearing_degrees(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Constant-heading (loxodromic) bearing in degrees.

    This is the heading a helm actually holds: steer this number on the compass
    and you arrive without ever adjusting course.
    """
    d_lambda = math.radians(normalize_longitude(lon2 - lon1))
    d_psi = _isometric_latitude(math.radians(lat2)) - _isometric_latitude(math.radians(lat1))

    if abs(d_psi) < 1e-15 and abs(d_lambda) < 1e-15:
        return 0.0
    return (math.degrees(math.atan2(d_lambda, d_psi)) + 360.0) % 360.0


def rhumb_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance in metres along the constant-heading (rhumb line) track."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(normalize_longitude(lon2 - lon1))
    d_psi = _isometric_latitude(phi2) - _isometric_latitude(phi1)

    # q is the ratio d_phi/d_psi, degenerating to cos(phi) on a due-E/W track.
    q = d_phi / d_psi if abs(d_psi) > 1e-12 else math.cos(phi1)
    return EARTH_RADIUS_METERS * math.hypot(d_phi, q * d_lambda)


def destination_point(lat: float, lon: float, bearing_degrees: float, distance_meters: float) -> LatLon:
    """Point reached by travelling ``distance_meters`` along ``bearing_degrees``."""
    phi1 = math.radians(lat)
    lambda1 = math.radians(lon)
    theta = math.radians(bearing_degrees)
    delta = distance_meters / EARTH_RADIUS_METERS

    sin_phi2 = math.sin(phi1) * math.cos(delta) + math.cos(phi1) * math.sin(delta) * math.cos(theta)
    sin_phi2 = min(1.0, max(-1.0, sin_phi2))
    phi2 = math.asin(sin_phi2)
    lambda2 = lambda1 + math.atan2(
        math.sin(theta) * math.sin(delta) * math.cos(phi1),
        math.cos(delta) - math.sin(phi1) * sin_phi2,
    )
    return (math.degrees(phi2), normalize_longitude(math.degrees(lambda2)))


def interpolate_great_circle(
    lat1: float, lon1: float, lat2: float, lon2: float, fraction: float
) -> LatLon:
    """
    Point at ``fraction`` (0.0 -> origin, 1.0 -> destination) along the great
    circle, using spherical linear interpolation.
    """
    if fraction <= 0.0:
        return (float(lat1), float(lon1))
    if fraction >= 1.0:
        return (float(lat2), float(lon2))

    phi1, lambda1 = math.radians(lat1), math.radians(lon1)
    phi2, lambda2 = math.radians(lat2), math.radians(lon2)

    delta = haversine_meters(lat1, lon1, lat2, lon2) / EARTH_RADIUS_METERS
    if delta < 1e-12:
        return (float(lat1), float(lon1))

    a = math.sin((1.0 - fraction) * delta) / math.sin(delta)
    b = math.sin(fraction * delta) / math.sin(delta)

    x = a * math.cos(phi1) * math.cos(lambda1) + b * math.cos(phi2) * math.cos(lambda2)
    y = a * math.cos(phi1) * math.sin(lambda1) + b * math.cos(phi2) * math.sin(lambda2)
    z = a * math.sin(phi1) + b * math.sin(phi2)

    return (
        math.degrees(math.atan2(z, math.hypot(x, y))),
        normalize_longitude(math.degrees(math.atan2(y, x))),
    )


def densify_great_circle(
    lat1: float, lon1: float, lat2: float, lon2: float, max_segment_meters: float
) -> List[LatLon]:
    """
    Splits a leg into points no more than ``max_segment_meters`` apart.

    Used to give the mobile client a polyline that visually follows the curve of
    the earth instead of a straight screen line, and to sample hazards evenly
    along a long leg.
    """
    total = haversine_meters(lat1, lon1, lat2, lon2)
    if total <= max_segment_meters or max_segment_meters <= 0.0:
        return [(float(lat1), float(lon1)), (float(lat2), float(lon2))]

    steps = int(math.ceil(total / max_segment_meters))
    steps = min(steps, 500)  # hard cap keeps the response payload bounded
    return [interpolate_great_circle(lat1, lon1, lat2, lon2, i / steps) for i in range(steps + 1)]


def cross_track_distance_meters(
    point: LatLon, path_start: LatLon, path_end: LatLon
) -> float:
    """
    Signed perpendicular distance from ``point`` to the great circle through
    ``path_start`` -> ``path_end``. This is marine **cross-track error (XTE)**.

    Sign convention matches chartplotters: **negative = boat is left of track**,
    **positive = boat is right of track**, looking along the direction of
    travel. The magnitude is what "you are 120 m off course" means.
    """
    d13 = haversine_meters(path_start[0], path_start[1], point[0], point[1]) / EARTH_RADIUS_METERS
    if d13 < 1e-12:
        return 0.0
    theta13 = math.radians(initial_bearing_degrees(path_start[0], path_start[1], point[0], point[1]))
    theta12 = math.radians(initial_bearing_degrees(path_start[0], path_start[1], path_end[0], path_end[1]))
    return math.asin(min(1.0, max(-1.0, math.sin(d13) * math.sin(theta13 - theta12)))) * EARTH_RADIUS_METERS


def along_track_distance_meters(
    point: LatLon, path_start: LatLon, path_end: LatLon
) -> float:
    """
    How far along the ``path_start`` -> ``path_end`` leg the boat has actually
    progressed, measured from ``path_start``.

    Can be negative (boat has not reached the start of the leg yet) or larger
    than the leg length (boat has overshot the waypoint) - both are meaningful
    and the navigation service relies on them to advance legs.
    """
    d13 = haversine_meters(path_start[0], path_start[1], point[0], point[1]) / EARTH_RADIUS_METERS
    if d13 < 1e-12:
        return 0.0

    xtd = cross_track_distance_meters(point, path_start, path_end) / EARTH_RADIUS_METERS
    cos_xtd = math.cos(xtd)
    cos_ratio = math.cos(d13) / cos_xtd if abs(cos_xtd) > 1e-15 else 1.0
    magnitude = math.acos(min(1.0, max(-1.0, cos_ratio))) * EARTH_RADIUS_METERS

    # acos() only ever returns a positive angle, so recover the sign by asking
    # whether the point lies ahead of or behind the start of the leg.
    heading_to_point = initial_bearing_degrees(path_start[0], path_start[1], point[0], point[1])
    heading_to_end = initial_bearing_degrees(path_start[0], path_start[1], path_end[0], path_end[1])
    behind = abs(bearing_difference(heading_to_point, heading_to_end)) > 90.0
    return -magnitude if behind else magnitude


def bearing_difference(a: float, b: float) -> float:
    """Smallest signed difference ``a - b``, folded into ``[-180, 180]`` degrees."""
    return ((float(a) - float(b) + 180.0) % 360.0) - 180.0


def cardinal_from_bearing(bearing_degrees: float) -> str:
    """Converts a bearing to a 16-point compass label, e.g. ``48.2 -> 'NE'``."""
    idx = int(round((float(bearing_degrees) % 360.0) / 22.5)) % 16
    return _COMPASS_POINTS[idx]


def path_length_meters(points: Sequence[LatLon]) -> float:
    """Total great-circle length of a polyline given as ``[(lat, lon), ...]``."""
    return sum(
        haversine_meters(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])
        for i in range(len(points) - 1)
    )


# =======================================================================
# 4. Local planar frame
# =======================================================================

class LocalFrame:
    """
    Equirectangular projection about a reference point, in metres.

    ``x`` grows east, ``y`` grows north. Longitudes are unwrapped against the
    reference before projecting, so a frame straddling the antimeridian behaves
    exactly like any other frame.
    """

    __slots__ = ("ref_lat", "ref_lon", "_mx", "_my")

    def __init__(self, ref_lat: float, ref_lon: float):
        self.ref_lat = float(ref_lat)
        self.ref_lon = float(ref_lon)
        cos_ref = math.cos(math.radians(self.ref_lat))
        # Clamp so a near-polar frame cannot collapse the x axis onto zero.
        cos_ref = max(cos_ref, math.cos(math.radians(POLAR_LIMIT_DEGREES)))
        self._mx = math.radians(1.0) * EARTH_RADIUS_METERS * cos_ref
        self._my = math.radians(1.0) * EARTH_RADIUS_METERS

    @classmethod
    def around(cls, points: Sequence[LatLon]) -> "LocalFrame":
        """Builds a frame centred on the mean of ``points``."""
        if not points:
            return cls(0.0, 0.0)
        ref_lon_seed = float(points[0][1])
        lat_sum = sum(float(p[0]) for p in points)
        lon_sum = sum(unwrap_longitude(ref_lon_seed, float(p[1])) for p in points)
        n = float(len(points))
        return cls(lat_sum / n, normalize_longitude(lon_sum / n))

    def to_xy(self, lat: float, lon: float) -> XY:
        return (
            (unwrap_longitude(self.ref_lon, float(lon)) - self.ref_lon) * self._mx,
            (float(lat) - self.ref_lat) * self._my,
        )

    def to_xy_many(self, points: Iterable[LatLon]) -> List[XY]:
        return [self.to_xy(p[0], p[1]) for p in points]

    def from_xy(self, x: float, y: float) -> LatLon:
        return (
            self.ref_lat + (y / self._my),
            normalize_longitude(self.ref_lon + (x / self._mx)),
        )


# =======================================================================
# 5. Planar geometry (all inputs in LocalFrame metres)
# =======================================================================

def _orientation(a: XY, b: XY, c: XY) -> float:
    """Cross product of ``ab`` x ``ac``; the sign gives the turn direction."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: XY, b: XY, p: XY, epsilon: float) -> bool:
    """True when collinear point ``p`` lies within the ``ab`` bounding box."""
    return (
        min(a[0], b[0]) - epsilon <= p[0] <= max(a[0], b[0]) + epsilon
        and min(a[1], b[1]) - epsilon <= p[1] <= max(a[1], b[1]) + epsilon
    )


def segments_intersect(p1: XY, p2: XY, p3: XY, p4: XY, epsilon: float = 1e-9) -> bool:
    """
    True when segment ``p1-p2`` crosses or touches segment ``p3-p4``.

    Handles the collinear-overlap degenerate case, which matters because real
    coastline data is full of duplicated and collinear vertices.
    """
    d1 = _orientation(p3, p4, p1)
    d2 = _orientation(p3, p4, p2)
    d3 = _orientation(p1, p2, p3)
    d4 = _orientation(p1, p2, p4)

    if ((d1 > epsilon and d2 < -epsilon) or (d1 < -epsilon and d2 > epsilon)) and \
       ((d3 > epsilon and d4 < -epsilon) or (d3 < -epsilon and d4 > epsilon)):
        return True

    if abs(d1) <= epsilon and _on_segment(p3, p4, p1, epsilon):
        return True
    if abs(d2) <= epsilon and _on_segment(p3, p4, p2, epsilon):
        return True
    if abs(d3) <= epsilon and _on_segment(p1, p2, p3, epsilon):
        return True
    if abs(d4) <= epsilon and _on_segment(p1, p2, p4, epsilon):
        return True
    return False


def point_segment_distance(p: XY, a: XY, b: XY) -> float:
    """Shortest distance from point ``p`` to segment ``ab``, in metres."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom < 1e-18:
        return math.hypot(p[0] - ax, p[1] - ay)
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / denom))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def point_in_ring(p: XY, ring: Sequence[XY]) -> bool:
    """
    Ray-casting point-in-polygon test for a closed ring of planar points.

    A point exactly on the boundary is not guaranteed either way; callers that
    care use :func:`point_segment_distance` with an explicit margin instead.
    """
    if len(ring) < 3:
        return False
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > p[1]) != (yj > p[1]):
            denom = yj - yi
            if abs(denom) > 1e-18 and p[0] < xi + (xj - xi) * (p[1] - yi) / denom:
                inside = not inside
        j = i
    return inside


def douglas_peucker(points: Sequence[XY], tolerance_meters: float) -> List[XY]:
    """
    Ramer-Douglas-Peucker polyline simplification, written iteratively so a
    coastline with tens of thousands of vertices cannot blow the recursion
    limit.

    Dropping near-collinear coastline vertices is what keeps the visibility
    graph small enough to search in real time without changing the shape of the
    land the route has to avoid.
    """
    n = len(points)
    if n < 3 or tolerance_meters <= 0.0:
        return list(points)

    keep = [False] * n
    keep[0] = True
    keep[n - 1] = True
    stack: List[Tuple[int, int]] = [(0, n - 1)]

    while stack:
        start, end = stack.pop()
        if end <= start + 1:
            continue
        max_dist = -1.0
        max_idx = start
        a, b = points[start], points[end]
        for i in range(start + 1, end):
            d = point_segment_distance(points[i], a, b)
            if d > max_dist:
                max_dist = d
                max_idx = i
        if max_dist > tolerance_meters:
            keep[max_idx] = True
            stack.append((start, max_idx))
            stack.append((max_idx, end))

    return [points[i] for i in range(n) if keep[i]]


# =======================================================================
# 6. Bounding boxes (geographic degrees)
# =======================================================================

def bounding_box(points: Sequence[LatLon]) -> Tuple[float, float, float, float]:
    """
    Axis-aligned bounds as ``(min_lat, min_lon, max_lat, max_lon)``.

    Longitudes are unwrapped against the first point, so ``min_lon`` /
    ``max_lon`` may fall outside ``[-180, 180]`` for an antimeridian-crossing
    set. Callers that hand the box to an external service must normalise or
    split it first (see ``coastline_provider``).
    """
    if not points:
        return (0.0, 0.0, 0.0, 0.0)
    ref_lon = float(points[0][1])
    lats = [float(p[0]) for p in points]
    lons = [unwrap_longitude(ref_lon, float(p[1])) for p in points]
    return (min(lats), min(lons), max(lats), max(lons))


def expand_bounding_box(
    box: Tuple[float, float, float, float], margin_meters: float
) -> Tuple[float, float, float, float]:
    """Grows a bounding box outward by roughly ``margin_meters`` on all sides."""
    min_lat, min_lon, max_lat, max_lon = box
    lat_margin = margin_meters / (math.radians(1.0) * EARTH_RADIUS_METERS)
    mid_lat = (min_lat + max_lat) / 2.0
    cos_mid = max(math.cos(math.radians(mid_lat)), math.cos(math.radians(POLAR_LIMIT_DEGREES)))
    lon_margin = lat_margin / cos_mid
    return (
        max(-90.0, min_lat - lat_margin),
        min_lon - lon_margin,
        min(90.0, max_lat + lat_margin),
        max_lon + lon_margin,
    )


def bounding_box_area_sq_degrees(box: Tuple[float, float, float, float]) -> float:
    min_lat, min_lon, max_lat, max_lon = box
    return abs(max_lat - min_lat) * abs(max_lon - min_lon)


# =======================================================================
# 7. Human-readable formatting
# =======================================================================

def format_duration(total_seconds: float) -> str:
    """
    Formats a duration the way the mobile ETA chip reads it.

    Examples: ``45 Sec Away``, ``11 Min Away``, ``1 Hour 24 Mins``,
    ``2 Days 3 Hours``.
    """
    seconds = int(max(0.0, float(total_seconds)))
    if seconds < 60:
        return f"{max(1, seconds)} Sec Away"

    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} Min Away"

    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        hour_label = "Hour" if hours == 1 else "Hours"
        if minutes == 0:
            return f"{hours} {hour_label}"
        minute_label = "Min" if minutes == 1 else "Mins"
        return f"{hours} {hour_label} {minutes} {minute_label}"

    days, hours = divmod(hours, 24)
    day_label = "Day" if days == 1 else "Days"
    if hours == 0:
        return f"{days} {day_label}"
    hour_label = "Hour" if hours == 1 else "Hours"
    return f"{days} {day_label} {hours} {hour_label}"


def format_bearing(bearing_degrees: float) -> str:
    """Formats a bearing as a helm-readable string, e.g. ``'048 deg NE'``."""
    b = float(bearing_degrees) % 360.0
    return f"{int(round(b)):03d} deg {cardinal_from_bearing(b)}"
