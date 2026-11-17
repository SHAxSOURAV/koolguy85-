"""
Navigable waterway channel network router.

Finds navigable routes along designated channels, canals, and waterways
(e.g. Atlantic Intracoastal Waterway, shipping fairways, rivers).
"""

import heapq
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.core import geo_math as gm

LatLon = Tuple[float, float]


def parse_depth_feet(depth_str: Optional[str]) -> Optional[float]:
    if not depth_str:
        return None
    s = str(depth_str).strip().lower()
    try:
        if "ft" in s or "feet" in s:
            val = float(s.replace("feet", "").replace("ft", "").strip())
            return round(val, 1)
        elif "m" in s:
            val = float(s.replace("m", "").strip())
            return round(val * 3.28084, 1)
        else:
            return round(float(s), 1)
    except Exception:
        return None


class WaterwayRouter:
    """Calculates channel-following marine routes over navigable waterway networks."""

    def plan_channel_route(
        self,
        origin: LatLon,
        destination: LatLon,
        waterways: List[Dict[str, Any]],
        cruise_speed_knots: float,
        vessel_profile: Optional[Dict[str, Any]] = None,
        max_entry_distance_meters: float = 3500.0,
    ) -> Optional[Dict[str, Any]]:
        """
        Plans a route along the waterway network if origin and destination connect to it.
        Returns None if no channel path connects them.
        """
        if not waterways:
            return None

        adj: Dict[LatLon, List[Tuple[LatLon, float]]] = {}
        edge_depths: Dict[Tuple[LatLon, LatLon], Optional[float]] = {}

        for w in waterways:
            tags_depth = parse_depth_feet(w.get("depth"))
            geom = w.get("geometry") or []
            if len(geom) < 2:
                continue

            coords = [(round(p[0], 6), round(p[1], 6)) for p in geom]
            for i in range(len(coords) - 1):
                u = coords[i]
                v = coords[i + 1]
                d = gm.haversine_meters(u[0], u[1], v[0], v[1])
                adj.setdefault(u, []).append((v, d))
                adj.setdefault(v, []).append((u, d))

                edge_key = (min(u, v), max(u, v))
                if edge_key not in edge_depths or tags_depth is not None:
                    edge_depths[edge_key] = tags_depth

        if not adj:
            return None

        # Snap origin and destination to closest nodes on the graph
        start_node, dist_start = self._project_to_graph(adj, origin)
        goal_node, dist_goal = self._project_to_graph(adj, destination)

        if start_node is None or goal_node is None:
            return None

        if dist_start > max_entry_distance_meters or dist_goal > max_entry_distance_meters:
            return None

        # Search shortest path along channels using A*
        path_nodes, channel_distance = self._astar_search(adj, start_node, goal_node)
        if not path_nodes:
            return None

        # Assemble full route
        full_waypoints: List[LatLon] = [origin]
        # Avoid duplicate coordinate if origin snapped right to start_node
        if full_waypoints[-1] != path_nodes[0]:
            full_waypoints.extend(path_nodes)
        else:
            full_waypoints.extend(path_nodes[1:])

        if full_waypoints[-1] != destination:
            full_waypoints.append(destination)

        # Min depth and depth warnings
        depths_encountered = []
        for i in range(len(path_nodes) - 1):
            ek = (min(path_nodes[i], path_nodes[i + 1]), max(path_nodes[i], path_nodes[i + 1]))
            d_val = edge_depths.get(ek)
            if d_val is not None:
                depths_encountered.append(d_val)

        min_depth = min(depths_encountered) if depths_encountered else None
        depth_warnings = []
        vessel_draft = (vessel_profile or {}).get("draft_feet")
        if vessel_draft and min_depth is not None:
            if vessel_draft > min_depth:
                depth_warnings.append(
                    f"Vessel draft ({vessel_draft:.1f} ft) exceeds charted minimum channel depth ({min_depth:.1f} ft)."
                )

        return {
            "waypoints": full_waypoints,
            "min_depth_feet": min_depth,
            "depth_warnings": depth_warnings,
            "geometry_source": "marine_router",
            "is_fallback": False,
            "route_status": "ok",
        }

    def _project_to_graph(
        self, adj: Dict[LatLon, Any], pt: LatLon
    ) -> Tuple[Optional[LatLon], float]:
        best_node = None
        best_dist = float("inf")
        for node in adj.keys():
            d = gm.haversine_meters(pt[0], pt[1], node[0], node[1])
            if d < best_dist:
                best_dist = d
                best_node = node
        return best_node, best_dist

    def _astar_search(
        self, adj: Dict[LatLon, List[Tuple[LatLon, float]]], start: LatLon, goal: LatLon
    ) -> Tuple[List[LatLon], float]:
        """A* search over the waterway channel graph."""
        if start == goal:
            return [start], 0.0

        def heuristic(node: LatLon) -> float:
            return gm.haversine_meters(node[0], node[1], goal[0], goal[1])

        open_heap: List[Tuple[float, float, LatLon]] = [(heuristic(start), 0.0, start)]
        came_from: Dict[LatLon, LatLon] = {}
        g_score: Dict[LatLon, float] = {start: 0.0}

        while open_heap:
            _, current_g, current = heapq.heappop(open_heap)

            if current == goal:
                break

            if current_g > g_score.get(current, float("inf")):
                continue

            for neighbor, weight in adj.get(current, []):
                tentative_g = current_g + weight
                if tentative_g < g_score.get(neighbor, float("inf")):
                    g_score[neighbor] = tentative_g
                    came_from[neighbor] = current
                    f_score = tentative_g + heuristic(neighbor)
                    heapq.heappush(open_heap, (f_score, tentative_g, neighbor))

        if goal not in came_from and start != goal:
            return [], float("inf")

        path = []
        curr = goal
        while curr in came_from:
            path.append(curr)
            curr = came_from[curr]
        path.append(start)
        path.reverse()
        return path, g_score[goal]


waterway_router = WaterwayRouter()
