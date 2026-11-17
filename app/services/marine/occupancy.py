"""
Occupancy raster of the search corridor.

The route planner needs to answer one question, millions of times: *is this bit
of water navigable for a boat that must stay N metres off the shore?* Testing
that against raw coastline segments is what makes a visibility-graph search
collapse on a real coastline - downtown Miami alone is over twenty thousand
segments, and the cost is quadratic in the number of turn points considered.

So the corridor is rasterised once into a grid holding, for every cell, its
**distance to the nearest land in cells**. After that:

* "can a boat with 150 m clearance use this cell?" is one array lookup;
* every clearance level the planner tries reuses the same field, because a
  smaller margin is just a smaller threshold on the same numbers;
* the cost is linear in the area searched instead of quadratic in obstacle
  detail, so a dense urban waterway costs the same as open ocean.

The distance field is built by frontier expansion (a bounded multi-source BFS)
rather than a full distance transform: only cells within the largest clearance
the planner will ask for are ever visited, which is a small band around the
shore rather than the whole raster.
"""

import math
from collections import deque
from typing import List, Optional, Sequence, Tuple

XY = Tuple[float, float]
SegmentXY = Tuple[XY, XY]

# Cells further from land than this are all equally "open water" as far as any
# clearance decision goes; the field saturates here so expansion can stop early.
MAX_TRACKED_DISTANCE = 250

# Total cells the raster may hold. Bounds both memory (one byte per cell) and
# the time to build and search it, regardless of how large a corridor is asked
# for. The cell size is derived from this, not the other way round.
DEFAULT_CELL_BUDGET = 420000

# Never go finer than this: below a few metres the raster costs far more than
# the extra precision is worth on water.
MIN_CELL_METERS = 8.0
MAX_CELL_METERS = 250.0


class OccupancyGrid:
    """
    Distance-to-land raster over a rectangular corridor, in a local metre frame.

    ``distance[i]`` is 0 where land was rasterised, and otherwise the number of
    cells to the nearest land cell, saturating at :data:`MAX_TRACKED_DISTANCE`.
    """

    __slots__ = ("min_x", "min_y", "cell", "width", "height", "distance")

    def __init__(
        self,
        segments: Sequence[SegmentXY],
        bounds: Tuple[float, float, float, float],
        max_clearance_meters: float,
        cell_budget: int = DEFAULT_CELL_BUDGET,
    ):
        min_x, min_y, max_x, max_y = bounds
        span_x = max(1.0, max_x - min_x)
        span_y = max(1.0, max_y - min_y)

        # Choose the finest cell that keeps the raster inside its budget. A
        # channel has to be a few cells wide to be found, so resolution is the
        # thing worth spending the budget on.
        ideal = math.sqrt((span_x * span_y) / max(1, cell_budget))
        self.cell = max(MIN_CELL_METERS, min(MAX_CELL_METERS, ideal))

        self.min_x = min_x
        self.min_y = min_y
        self.width = max(1, int(span_x / self.cell) + 2)
        self.height = max(1, int(span_y / self.cell) + 2)

        self.distance = bytearray([MAX_TRACKED_DISTANCE]) * (self.width * self.height)
        self._rasterise(segments)
        self._expand(int(math.ceil(max_clearance_meters / self.cell)) + 1)

    # ------------------------------------------------------------------
    # Coordinate mapping
    # ------------------------------------------------------------------

    def cell_of(self, x: float, y: float) -> Tuple[int, int]:
        return (
            int((x - self.min_x) / self.cell),
            int((y - self.min_y) / self.cell),
        )

    def center_of(self, cx: int, cy: int) -> XY:
        return (
            self.min_x + (cx + 0.5) * self.cell,
            self.min_y + (cy + 0.5) * self.cell,
        )

    def contains(self, cx: int, cy: int) -> bool:
        return 0 <= cx < self.width and 0 <= cy < self.height

    def index(self, cx: int, cy: int) -> int:
        return cy * self.width + cx

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def _rasterise(self, segments: Sequence[SegmentXY]) -> None:
        """Stamps every coastline segment into the grid as distance 0."""
        distance = self.distance
        cell = self.cell
        width, height = self.width, self.height
        min_x, min_y = self.min_x, self.min_y

        for a, b in segments:
            length = math.dist(a, b)
            # Half-cell sampling guarantees no cell is stepped over, which would
            # leave a hole in the shoreline for a route to slip through.
            steps = max(1, int(length / (cell * 0.5)) + 1)
            dx = (b[0] - a[0]) / steps
            dy = (b[1] - a[1]) / steps
            x, y = a
            for _ in range(steps + 1):
                cx = int((x - min_x) / cell)
                cy = int((y - min_y) / cell)
                if 0 <= cx < width and 0 <= cy < height:
                    distance[cy * width + cx] = 0
                x += dx
                y += dy

    def _expand(self, max_radius_cells: int) -> None:
        """
        Frontier expansion outward from land, writing distance rings.

        Only cells within ``max_radius_cells`` of the shore are visited - the
        planner never asks about anything beyond its largest clearance, so
        computing the rest of the field would be wasted work.
        """
        limit = max(1, min(MAX_TRACKED_DISTANCE - 1, max_radius_cells))
        distance = self.distance
        width, height = self.width, self.height

        frontier = deque(i for i, value in enumerate(distance) if value == 0)
        current = 0

        while frontier and current < limit:
            current += 1
            for _ in range(len(frontier)):
                index = frontier.popleft()
                cy, cx = divmod(index, width)
                for nx, ny in (
                    (cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1),
                ):
                    if 0 <= nx < width and 0 <= ny < height:
                        neighbour = ny * width + nx
                        if distance[neighbour] > current:
                            distance[neighbour] = current
                            frontier.append(neighbour)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def clearance_cells(self, clearance_meters: float) -> int:
        """Cell-count threshold matching a clearance in metres."""
        return max(1, int(math.ceil(clearance_meters / self.cell)))

    def is_navigable(self, cx: int, cy: int, clearance_cells: int) -> bool:
        if not (0 <= cx < self.width and 0 <= cy < self.height):
            return False
        return self.distance[cy * self.width + cx] >= clearance_cells

    def nearest_navigable(
        self, cx: int, cy: int, clearance_cells: int, search_cells: int = 40
    ) -> Optional[Tuple[int, int]]:
        """
        Closest navigable cell to ``(cx, cy)``, or ``None`` within the search
        radius.

        An origin or destination legitimately sits right against the shore - a
        slip, a ramp, a beach - so the anchor cell for the search often has to
        be nudged off the bank. The true endpoint is still used as the actual
        waypoint; only the search anchor moves.
        """
        if self.is_navigable(cx, cy, clearance_cells):
            return (cx, cy)

        seen = {(cx, cy)}
        queue = deque([(cx, cy, 0)])
        while queue:
            x, y, depth = queue.popleft()
            if depth >= search_cells:
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if not self.contains(nx, ny) or (nx, ny) in seen:
                    continue
                seen.add((nx, ny))
                if self.is_navigable(nx, ny, clearance_cells):
                    return (nx, ny)
                queue.append((nx, ny, depth + 1))
        return None

    def reachable(
        self, start: Tuple[int, int], goal: Tuple[int, int], clearance_cells: int
    ) -> bool:
        """
        Flood fill from ``start``, asking only whether ``goal`` is connected by
        navigable water.

        This runs before the cost-based search as a cheap oracle. When two
        points simply are not connected - a landlocked destination, a bay closed
        off by a causeway - it says so in milliseconds instead of letting A*
        exhaust the whole corridor first.
        """
        if not self.is_navigable(*start, clearance_cells):
            return False
        if not self.is_navigable(*goal, clearance_cells):
            return False

        width, height = self.width, self.height
        distance = self.distance
        goal_index = goal[1] * width + goal[0]

        seen = bytearray(width * height)
        start_index = start[1] * width + start[0]
        seen[start_index] = 1
        queue = deque([start_index])

        while queue:
            index = queue.popleft()
            if index == goal_index:
                return True
            cy, cx = divmod(index, width)
            for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    neighbour = ny * width + nx
                    if not seen[neighbour] and distance[neighbour] >= clearance_cells:
                        seen[neighbour] = 1
                        queue.append(neighbour)
        return False

    def stats(self) -> dict:
        land = sum(1 for value in self.distance if value == 0)
        return {
            "cell_meters": round(self.cell, 1),
            "width": self.width,
            "height": self.height,
            "cells": self.width * self.height,
            "land_cells": land,
        }
