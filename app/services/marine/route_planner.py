"""
Land-avoidance route planner.

Given an origin, a destination and a bag of coastline segments, this finds a
track that stays on water:

1. Project everything into a local metre frame (:class:`~app.core.geo_math.LocalFrame`).
2. If the direct track crosses no coastline, return it unchanged. That is the
   common case on open water and costs one indexed sweep.
3. Otherwise rasterise the corridor into an
   :class:`~app.services.marine.occupancy.OccupancyGrid` holding each cell's
   distance to the nearest land, flood-fill to confirm the two points are
   connected by water at all, then run eight-connected A-star over the
   navigable cells.
4. "String-pull" the resulting staircase of cells back against the real
   coastline segments, so the skipper gets two or three genuine turns instead
   of hundreds of cosmetic ones.
5. Re-verify every leg of the finished track before returning it.

**Why a raster and not a visibility graph.** The visibility graph is the
textbook answer and is lovely on a handful of tidy islands, but its cost is
quadratic in the number of turn points considered, and a real coastline is not
tidy - downtown Miami alone is twenty thousand segments of docks, causeways and
canals. The search then either blows its time budget or, worse, thins its
candidate turn points and quietly misses the one channel that actually gets
through. The raster costs the same whether the shore is a smooth beach or a
marina: linear in the area searched, not in how intricate the shore is.

Every stage is bounded - raster size, wall-clock budget and corridor width - and
the planner reports honestly when it hits a limit instead of returning a track
it could not verify. **A returned path is only claimed safe when the status is
``clear`` or ``rerouted``.**

The whole module is synchronous, CPU-bound, and pure Python; the service layer
runs it via ``asyncio.to_thread`` so it never blocks the event loop.
"""

import heapq
import logging
import math
import time
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from app.core import geo_math as gm
from app.models.marine import LandAvoidanceStatus
from app.services.marine.occupancy import OccupancyGrid

logger = logging.getLogger("marine.planner")

XY = Tuple[float, float]
LatLon = Tuple[float, float]
SegmentXY = Tuple[XY, XY]

# The clearance actually enforced is the requested margin times this factor.
# Backing off slightly absorbs the half-cell of quantisation the raster
# introduces, so a usable route is not rejected for missing its margin by
# centimetres.
_MIN_CLEARANCE_FACTOR = 0.85

# Shore-clearance ladder. The planner tries the requested margin first and only
# steps down when no route exists at that clearance - see ``plan``. The floor is
# 10% rather than 0 so a "route" is never drawn straight along a beach.
_MARGIN_RELAXATION_STEPS = (1.0, 0.5, 0.25, 0.1)

# Grid A* expands a great many cells and each expansion is very cheap, so the
# deadline is checked in batches. Small enough that the budget is still honoured
# closely; large enough that the clock is not the bottleneck.
_TIMEOUT_CHECK_GRID_INTERVAL = 2048

# Upper bound on points handed to the string-pull smoother. Smoothing is
# quadratic and each comparison is a real coastline clearance test, so this
# is what keeps a long, twisty route from costing more to tidy up than it did
# to find.
_MAX_STRING_PULL_POINTS = 250


@dataclass
class PlannerResult:
    """Outcome of a planning run. ``waypoints`` always has at least 2 entries."""

    waypoints: List[LatLon]
    status: LandAvoidanceStatus
    warnings: List[str] = field(default_factory=list)
    graph_node_count: int = 0
    nodes_expanded: int = 0
    segment_count: int = 0
    elapsed_seconds: float = 0.0
    # Shore clearance the returned track actually holds. Lower than requested
    # when the planner had to relax to get through a narrow channel.
    achieved_safety_margin_meters: float = 0.0

    @property
    def is_verified_water(self) -> bool:
        """True only when the track was actually checked against coastline data."""
        return self.status in (LandAvoidanceStatus.CLEAR, LandAvoidanceStatus.REROUTED)


class SegmentGrid:
    """
    Uniform-grid spatial index over coastline segments.

    Without it, every visibility test would scan every segment - O(n*m) over a
    400-node graph and thousands of segments, which is far too slow to answer a
    mobile request. Queries walk only the cells the test line actually passes
    through, using a DDA traversal.
    """

    __slots__ = ("cell_size", "cells", "segments", "_empty")

    def __init__(self, segments: Sequence[SegmentXY], cell_size: float):
        self.cell_size = max(1.0, float(cell_size))
        self.segments: Sequence[SegmentXY] = segments
        self.cells: Dict[Tuple[int, int], List[int]] = {}
        self._empty: List[int] = []

        for index, (a, b) in enumerate(segments):
            for cell in self._cells_on_line(a, b):
                self.cells.setdefault(cell, []).append(index)

    def _cell_of(self, p: XY) -> Tuple[int, int]:
        return (int(math.floor(p[0] / self.cell_size)), int(math.floor(p[1] / self.cell_size)))

    def _cells_on_line(self, a: XY, b: XY) -> Iterable[Tuple[int, int]]:
        """
        Amanatides-Woo style DDA: yields every cell the segment ``ab`` touches,
        walking cell to cell instead of rasterising the whole bounding box.
        """
        cx, cy = self._cell_of(a)
        ex, ey = self._cell_of(b)

        if (cx, cy) == (ex, ey):
            yield (cx, cy)
            return

        dx = b[0] - a[0]
        dy = b[1] - a[1]
        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1

        # Distance (in units of t along the line) to the next cell boundary.
        if abs(dx) > 1e-12:
            next_x = (cx + (1 if step_x > 0 else 0)) * self.cell_size
            t_max_x = (next_x - a[0]) / dx
            t_delta_x = self.cell_size / abs(dx)
        else:
            t_max_x = float("inf")
            t_delta_x = float("inf")

        if abs(dy) > 1e-12:
            next_y = (cy + (1 if step_y > 0 else 0)) * self.cell_size
            t_max_y = (next_y - a[1]) / dy
            t_delta_y = self.cell_size / abs(dy)
        else:
            t_max_y = float("inf")
            t_delta_y = float("inf")

        yield (cx, cy)
        # Bound the walk so a degenerate input cannot spin forever.
        guard = 0
        max_steps = 4 * (abs(ex - cx) + abs(ey - cy)) + 8
        while (cx, cy) != (ex, ey) and guard < max_steps:
            guard += 1
            if t_max_x < t_max_y:
                cx += step_x
                t_max_x += t_delta_x
            else:
                cy += step_y
                t_max_y += t_delta_y
            yield (cx, cy)

    def candidates_for_line(self, a: XY, b: XY, radius: float = 0.0) -> Set[int]:
        """
        Indices of segments that could possibly intersect line ``ab``, or come
        within ``radius`` of it.

        A non-zero radius widens the cell walk by whole cells on each side,
        which is what lets a clearance test see shore that the line itself does
        not touch.
        """
        found: Set[int] = set()
        span = int(math.ceil(radius / self.cell_size)) if radius > 0.0 else 0
        for cell in self._cells_on_line(a, b):
            if span == 0:
                bucket = self.cells.get(cell)
                if bucket:
                    found.update(bucket)
                continue
            for ix in range(cell[0] - span, cell[0] + span + 1):
                for iy in range(cell[1] - span, cell[1] + span + 1):
                    bucket = self.cells.get((ix, iy))
                    if bucket:
                        found.update(bucket)
        return found

    def crosses(self, a: XY, b: XY) -> bool:
        """True when the line ``ab`` intersects any indexed coastline segment."""
        for index in self.candidates_for_line(a, b):
            s_a, s_b = self.segments[index]
            if gm.segments_intersect(a, b, s_a, s_b):
                return True
        return False

    @staticmethod
    def _segment_gap(a: XY, b: XY, c: XY, d: XY) -> float:
        """Shortest distance between segment ``ab`` and segment ``cd``."""
        if gm.segments_intersect(a, b, c, d):
            return 0.0
        return min(
            gm.point_segment_distance(a, c, d),
            gm.point_segment_distance(b, c, d),
            gm.point_segment_distance(c, a, b),
            gm.point_segment_distance(d, a, b),
        )

    def blocked(self, a: XY, b: XY, min_clearance: float = 0.0) -> bool:
        """
        True when a boat cannot run the line ``ab`` - either because it crosses
        the shore, or because it would shave past closer than
        ``min_clearance`` metres.

        Crossing alone is not a sufficient test. A visibility graph built from
        offset vertices happily produces a leg that clips a headland corner
        without technically intersecting it; on the water that is a grounding,
        not a route.
        """
        if min_clearance <= 0.0:
            return self.crosses(a, b)
        for index in self.candidates_for_line(a, b, radius=min_clearance):
            s_a, s_b = self.segments[index]
            if self._segment_gap(a, b, s_a, s_b) < min_clearance:
                return True
        return False


class RoutePlanner:
    """Stateless planner; safe to call concurrently from many threads."""

    def plan(
        self,
        origin: LatLon,
        destination: LatLon,
        segments_latlon: Sequence[Tuple[float, float, float, float]],
        safety_margin_meters: float,
        cell_budget: int,
        timeout_seconds: float,
        corridor_half_width_meters: float,
    ) -> PlannerResult:
        """
        Plans a water-only track. See the module docstring for the algorithm.

        ``segments_latlon`` holds coastline as ``(lat1, lng1, lat2, lng2)``
        quads. ``corridor_half_width_meters`` bounds how far off the direct
        track a detour may wander - it must not exceed the area coastline was
        actually loaded for, or the planner could route through unmapped land.
        ``cell_budget`` caps the raster, and so sets its resolution: a wider
        corridor is searched with coarser cells rather than more of them.
        """
        started = time.monotonic()
        warnings: List[str] = []
        direct = [origin, destination]

        if not segments_latlon:
            return PlannerResult(
                waypoints=direct,
                status=LandAvoidanceStatus.NO_DATA,
                warnings=["No coastline geometry available for this area; the direct track is unverified."],
                elapsed_seconds=time.monotonic() - started,
            )

        frame = gm.LocalFrame.around([origin, destination])
        start_xy = frame.to_xy(origin[0], origin[1])
        goal_xy = frame.to_xy(destination[0], destination[1])

        segments_xy: List[SegmentXY] = [
            (frame.to_xy(q[0], q[1]), frame.to_xy(q[2], q[3])) for q in segments_latlon
        ]

        route_length = math.dist(start_xy, goal_xy)
        cell_size = max(250.0, route_length / 50.0)
        # Kept for the fast direct-line check and for verifying the final track
        # against the true segments; the search itself uses the raster below.
        segment_grid = SegmentGrid(segments_xy, cell_size)

        # --- Fast path: is the straight shot already clear? ---------------
        if not segment_grid.crosses(start_xy, goal_xy):
            return PlannerResult(
                waypoints=direct,
                status=LandAvoidanceStatus.CLEAR,
                graph_node_count=2,
                segment_count=len(segments_xy),
                elapsed_seconds=time.monotonic() - started,
            )

        # --- Search over the occupancy raster -----------------------------
        #
        # The corridor is rasterised once into a distance-to-land field, then
        # searched with A* over cells. This is linear in the area searched
        # rather than quadratic in coastline detail, which is what lets a dense
        # urban waterway be planned in the same time as open ocean.
        #
        # The clearance ladder reuses one raster: a smaller margin is just a
        # smaller threshold on the same distance numbers, so relaxing costs
        # nothing but another search.
        deadline = started + max(0.5, float(timeout_seconds))
        requested_margin = max(10.0, float(safety_margin_meters))

        bounds = self._corridor_bounds(start_xy, goal_xy, corridor_half_width_meters)
        try:
            grid = OccupancyGrid(
                segments=segments_xy,
                bounds=bounds,
                max_clearance_meters=requested_margin,
                cell_budget=max(10000, int(cell_budget)),
            )
        except (MemoryError, ValueError) as exc:
            logger.warning("Could not rasterise the search corridor: %s", exc)
            return PlannerResult(
                waypoints=direct,
                status=LandAvoidanceStatus.NO_DATA,
                warnings=[f"Could not build the search grid for this area: {exc}"],
                segment_count=len(segments_xy),
                elapsed_seconds=time.monotonic() - started,
            )

        cell_path: List[XY] = []
        expanded = 0
        timed_out = False
        achieved_margin = requested_margin
        relaxed = False
        unreachable_at_full_margin = False

        for attempt, factor in enumerate(_MARGIN_RELAXATION_STEPS):
            if time.monotonic() > deadline:
                timed_out = True
                break

            margin = requested_margin * factor
            clearance_cells = grid.clearance_cells(margin * _MIN_CLEARANCE_FACTOR)

            # Endpoints routinely sit hard against the shore - a slip, a ramp, a
            # beach. Nudge the search anchor into navigable water; the true
            # origin and destination are still what the route reports.
            start_cell = grid.nearest_navigable(*grid.cell_of(*start_xy), clearance_cells)
            goal_cell = grid.nearest_navigable(*grid.cell_of(*goal_xy), clearance_cells)
            if start_cell is None or goal_cell is None:
                continue

            # Cheap oracle first: a flood fill settles "are these two points
            # even connected by water?" in milliseconds. Without it, a
            # landlocked destination makes A* exhaust the entire corridor
            # before admitting defeat.
            if not grid.reachable(start_cell, goal_cell, clearance_cells):
                if attempt == 0:
                    unreachable_at_full_margin = True
                continue

            cells, expanded_now, timed_out = self._astar_grid(
                grid=grid,
                start=start_cell,
                goal=goal_cell,
                clearance_cells=clearance_cells,
                deadline=deadline,
            )
            expanded += expanded_now

            if cells:
                cell_path = [grid.center_of(cx, cy) for cx, cy in cells]
                achieved_margin = margin
                relaxed = attempt > 0
                break
            if timed_out:
                break

        elapsed = time.monotonic() - started
        edge_clearance = achieved_margin * _MIN_CLEARANCE_FACTOR

        if timed_out and not cell_path:
            return PlannerResult(
                waypoints=direct,
                status=LandAvoidanceStatus.TIMEOUT,
                warnings=[
                    f"Land-avoidance search exceeded its {timeout_seconds:.1f}s budget. "
                    "The returned track is the direct line and is unverified."
                ],
                graph_node_count=grid.width * grid.height,
                nodes_expanded=expanded,
                segment_count=len(segments_xy),
                elapsed_seconds=elapsed,
                achieved_safety_margin_meters=achieved_margin,
            )

        if not cell_path:
            detail = (
                "These two points are not connected by navigable water inside the search "
                "corridor - the destination may be landlocked, inside a closed basin, or "
                "reachable only by a longer passage than the corridor covers."
                if unreachable_at_full_margin else
                "No water-only path was found between these points inside the search corridor, "
                "even after relaxing the shore clearance."
            )
            return PlannerResult(
                waypoints=direct,
                status=LandAvoidanceStatus.BLOCKED,
                warnings=[detail + " The returned track is unverified."],
                graph_node_count=grid.width * grid.height,
                nodes_expanded=expanded,
                segment_count=len(segments_xy),
                elapsed_seconds=elapsed,
                achieved_safety_margin_meters=achieved_margin,
            )

        if relaxed:
            warnings.append(
                f"No route existed with the requested {requested_margin:.0f} m shore clearance. "
                f"This track holds {achieved_margin:.0f} m instead - it passes through water "
                "narrower than you asked for, so check the chart before running it."
            )

        # The grid path is a staircase of cell centres - potentially thousands
        # of them. Replace its endpoints with the true origin and destination,
        # thin the staircase, then string-pull what is left against the real
        # coastline so the skipper gets a handful of genuine turns.
        cell_path[0] = start_xy
        cell_path[-1] = goal_xy

        # Douglas-Peucker first. String-pulling is quadratic in the number of
        # points and every comparison is a real clearance test against the
        # coastline, so handing it the raw staircase would be far slower than
        # the search that produced it. Collapsing collinear runs costs almost
        # nothing and typically removes over 95% of the points.
        thinned = gm.douglas_peucker(cell_path, grid.cell * 1.5)
        if len(thinned) > _MAX_STRING_PULL_POINTS:
            # Still too many - a genuinely wandering path through an archipelago.
            # Keep an evenly spaced subset plus both endpoints so the shape
            # survives and the smoothing stays inside its time budget.
            step = len(thinned) / float(_MAX_STRING_PULL_POINTS)
            sampled = [thinned[int(i * step)] for i in range(_MAX_STRING_PULL_POINTS)]
            sampled[0] = thinned[0]
            sampled[-1] = thinned[-1]
            thinned = sampled

        pulled = self._string_pull(thinned, segment_grid, edge_clearance)
        waypoints = [origin] + [frame.from_xy(x, y) for x, y in pulled[1:-1]] + [destination]

        # Belt and braces: re-verify every leg of what we are about to hand
        # back, against the real coastline segments rather than the raster.
        # Never claim a route is safe on the strength of the search alone.
        #
        # The first and last legs are checked for crossing only, not clearance:
        # an origin or destination is very often a slip, a ramp or a beach that
        # legitimately sits within the safety margin of the shore, and refusing
        # to route out of a marina would make the feature useless.
        for i in range(len(pulled) - 1):
            touches_endpoint = (i == 0) or (i == len(pulled) - 2)
            leg_clearance = 0.0 if touches_endpoint else edge_clearance
            if segment_grid.blocked(pulled[i], pulled[i + 1], leg_clearance):
                warnings.append(
                    "The planned track could not be fully verified against the coastline; "
                    "treat it as advisory and confirm visually on the chart."
                )
                return PlannerResult(
                    waypoints=waypoints,
                    status=LandAvoidanceStatus.BLOCKED,
                    warnings=warnings,
                    graph_node_count=len(cell_path),
                    nodes_expanded=expanded,
                    segment_count=len(segments_xy),
                    elapsed_seconds=elapsed,
                    achieved_safety_margin_meters=achieved_margin,
                )

        return PlannerResult(
            waypoints=waypoints,
            status=LandAvoidanceStatus.REROUTED,
            warnings=warnings,
            graph_node_count=len(cell_path),
            nodes_expanded=expanded,
            segment_count=len(segments_xy),
            elapsed_seconds=elapsed,
            achieved_safety_margin_meters=achieved_margin,
        )

    # ------------------------------------------------------------------
    # Raster search
    # ------------------------------------------------------------------

    def _corridor_bounds(
        self, start_xy: XY, goal_xy: XY, corridor_half_width_meters: float
    ) -> Tuple[float, float, float, float]:
        """Rectangle around the direct track, padded by the corridor width."""
        pad = max(500.0, float(corridor_half_width_meters))
        return (
            min(start_xy[0], goal_xy[0]) - pad,
            min(start_xy[1], goal_xy[1]) - pad,
            max(start_xy[0], goal_xy[0]) + pad,
            max(start_xy[1], goal_xy[1]) + pad,
        )

    def _astar_grid(
        self,
        grid: OccupancyGrid,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        clearance_cells: int,
        deadline: float,
    ) -> Tuple[List[Tuple[int, int]], int, bool]:
        """
        Eight-connected A* over navigable cells.

        The heuristic is octile distance, exactly admissible for eight-connected
        movement: it never overestimates, so the path found really is the
        shortest available at this clearance and the search does not wander.

        Returns ``(cell_path, cells_expanded, timed_out)``.
        """
        width, height = grid.width, grid.height
        distance = grid.distance
        cell = grid.cell
        diagonal = cell * math.sqrt(2.0)

        goal_x, goal_y = goal
        start_index = start[1] * width + start[0]
        goal_index = goal_y * width + goal_x

        def heuristic(index: int) -> float:
            cy, cx = divmod(index, width)
            dx = abs(cx - goal_x)
            dy = abs(cy - goal_y)
            # Octile: go diagonally as far as possible, then straight.
            return cell * (dx + dy) + (diagonal - 2.0 * cell) * min(dx, dy)

        open_heap: List[Tuple[float, int]] = [(heuristic(start_index), start_index)]
        came_from: Dict[int, int] = {}
        g_score: Dict[int, float] = {start_index: 0.0}
        closed = bytearray(width * height)
        expanded = 0

        # (dx, dy, step cost). Diagonals cost sqrt(2) cells so the accumulated
        # cost is a true distance rather than a count of moves.
        neighbours = (
            (1, 0, cell), (-1, 0, cell), (0, 1, cell), (0, -1, cell),
            (1, 1, diagonal), (1, -1, diagonal), (-1, 1, diagonal), (-1, -1, diagonal),
        )

        while open_heap:
            if expanded % _TIMEOUT_CHECK_GRID_INTERVAL == 0 and time.monotonic() > deadline:
                return [], expanded, True

            _, current = heapq.heappop(open_heap)
            if closed[current]:
                continue
            if current == goal_index:
                return self._reconstruct_cells(came_from, current, width), expanded, False

            closed[current] = 1
            expanded += 1
            cy, cx = divmod(current, width)
            current_g = g_score[current]

            for dx, dy, step in neighbours:
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < width and 0 <= ny < height):
                    continue
                neighbour = ny * width + nx
                if closed[neighbour] or distance[neighbour] < clearance_cells:
                    continue
                # Do not let a diagonal step squeeze through the corner gap
                # between two blocked cells - on the water that is a grounding.
                if dx and dy:
                    if (distance[cy * width + nx] < clearance_cells
                            or distance[ny * width + cx] < clearance_cells):
                        continue
                tentative = current_g + step
                if tentative < g_score.get(neighbour, float("inf")):
                    g_score[neighbour] = tentative
                    came_from[neighbour] = current
                    heapq.heappush(open_heap, (tentative + heuristic(neighbour), neighbour))

        return [], expanded, False

    def _reconstruct_cells(
        self, came_from: Dict[int, int], current: int, width: int
    ) -> List[Tuple[int, int]]:
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return [(index % width, index // width) for index in path]

    def _string_pull(self, path: Sequence[XY], grid: SegmentGrid, clearance: float) -> List[XY]:
        """
        Removes waypoints the boat can simply see past.

        The raster search returns the shortest path *through the grid*, which
        steps around every cell along a smooth stretch of shore. Collapsing
        those gives the skipper two or three real turns instead of dozens of
        cosmetic ones.

        Shortcuts are held to the same clearance rule as the search, so
        smoothing can never quietly pull the track in against a headland.
        """
        if len(path) <= 2:
            return list(path)

        last = len(path) - 1
        pulled: List[XY] = [path[0]]
        anchor = 0
        while anchor < last:
            furthest = anchor + 1
            for candidate in range(last, anchor, -1):
                touches_endpoint = (anchor == 0) or (candidate == last)
                leg_clearance = 0.0 if touches_endpoint else clearance
                if not grid.blocked(path[anchor], path[candidate], leg_clearance):
                    furthest = candidate
                    break
            pulled.append(path[furthest])
            anchor = furthest
        return pulled


route_planner = RoutePlanner()
