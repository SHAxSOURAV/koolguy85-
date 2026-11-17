# 🧭 Marine Route Navigation & Waypoint Calculation API Documentation

> **Base URL:** `http://<YOUR_SERVER>:7777/api/v1`  
> **Endpoint:** `GET /api/v1/maps/route`  
> **Auth:** Requires `Authorization: Bearer <access_token>` header.  

---

## 📋 Table of Contents

1. [Overview & Problem Solved](#1-overview--problem-solved)
2. [Authentication (Get Token)](#2-authentication-get-token)
3. [The Navigation Endpoint (`GET /api/v1/maps/route`)](#3-the-navigation-endpoint)
   - [Request Query Parameters](#31-request-query-parameters)
   - [Live Real-World Request & Response (Waterway Navigable Route)](#32-live-real-world-request--response)
   - [Straight-Line Fallback Response (When No Marine Route Exists)](#33-straight-line-fallback-response)
   - [Strict Mode Error (422 Marine Route Unavailable)](#34-strict-mode-error-422-marine-route-unavailable)
4. [Complete Field Reference](#4-complete-field-reference)
5. [Behavior & Edge Cases](#5-behavior--edge-cases)
6. [Frontend Developer Integration Guide](#6-frontend-developer-integration-guide)
   - [Flutter / Dart Example](#61-flutter--dart-example)
   - [React Native / TypeScript Example](#62-react-native--typescript-example)
   - [Map Rendering Best Practices](#63-map-rendering-best-practices)

---

## 1. Overview & Problem Solved

### The Problem
Previously, when the mobile app requested a boat route between two points on the water:
```
GET /api/v1/maps/route?origin_lat=26.252633&origin_lng=-80.07066&dest_lat=26.2601&dest_lng=-80.0822&travel_mode=boat
```
The system returned only a 2-point straight line connecting origin and destination directly, which cuts straight through land, peninsulas, sandbars, and islands.

### The Solution
The backend now utilizes OpenStreetMap (OSM) marine waterway graph data and coastline avoidance to:
1. Identify navigable water channels, canals, and waterways between origin and destination.
2. Route around land barriers safely using A* graph routing on water vectors.
3. Return the full navigable path in the **`waypoints`** array as ordered `{ latitude, longitude }` objects.
4. Provide standard marine metrics: **Nautical Miles (NM)**, **Knots**, compass **Bearing** (degrees & cardinal), **Per-Leg turn breakdown**, and **ETA**.
5. Explicitly flag whether the route is an actual routed water geometry or a fallback via **`is_fallback`**, **`geometry_source`**, and **`route_status`**.
6. Support **`strict_marine=true`**: If real navigable channel geometry cannot be computed, the backend returns `422 Unprocessable Content` with message `"Marine route unavailable."` rather than returning a straight line across land.

---

## 2. Authentication (Get Token)

All `/maps` endpoints require an authenticated user JWT token.

### `POST /api/v1/auth/signin`

**Request:**
```http
POST /api/v1/auth/signin HTTP/1.1
Host: localhost:7777
Content-Type: application/json

{
  "email": "x1@yopmail.com",
  "password": "Secure123@",
  "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789"
}
```

**Live Response (`200 OK`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YTZlZGIxMzRkYjliNmI3YjMzYzI3NGIiLCJyb2xlIjoiVXNlciIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjE3OTExMDEwODAsImlhdCI6MTc5MDUwMTE0MH0.VAH4venNEp7ZPqbOjuvtSiBZboLlBgXvL1JnlYSujvY",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YTZlZGIxMzRkYjliNmI3YjMzYzI3NGIiLCJyb2xlIjoiVXNlciIsInR5cGUiOiJyZWZyZXNoIiwiZXhwIjoyNjU0NDE0NzQwLCJpYXQiOjE3OTA1MDExNDB9.wVsi-dX3fdOMNrPN3l_m8bT7j5azUkRnHmUscifZ8Sk",
  "token_type": "bearer",
  "user": {
    "id": "6a6edb134db9b6b7b33c274b",
    "email": "x1@yopmail.com",
    "role": "User",
    "is_verified": true,
    "is_identity_verified": true,
    "is_onboarding_complete": true,
    "is_blocked": false,
    "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789",
    "timezone": "UTC",
    "is_subscription_active": true,
    "subscription_status": "lifetime",
    "subscription_tier": "lifetime",
    "subscription_period_type": "manual",
    "subscription_expires_at": null,
    "subscription_cancel_at_period_end": false,
    "subscription_product_id": null,
    "created_at": "2026-08-02T05:52:19.408000Z",
    "updated_at": "2026-09-26T11:53:50.640000Z"
  }
}
```

> **Header for subsequent requests:**  
> `Authorization: Bearer <access_token>`

---

## 3. The Navigation Endpoint

### `GET /api/v1/maps/route`

Calculates a navigable route, distance, compass heading, turn-by-turn legs, ETA, and land avoidance status.

### 3.1 Request Query Parameters

| Parameter | Type | Required | Default | Supported Values / Format | Description |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `origin_lat` | `float` | **Yes** | — | `-90.0` to `90.0` (e.g. `26.252633`) | Starting latitude |
| `origin_lng` | `float` | **Yes** | — | `-180.0` to `180.0` (e.g. `-80.07066`) | Starting longitude |
| `dest_lat` | `float` | **Yes** | — | `-90.0` to `90.0` (e.g. `26.2601`) | Destination latitude |
| `dest_lng` | `float` | **Yes** | — | `-180.0` to `180.0` (e.g. `-80.0822`) | Destination longitude |
| `travel_mode` | `string` | No | `boat` | `boat`, `drive`, `walk` | Travel mode. Marine waterway routing applies to `boat`. |
| `cruise_speed_knots` | `float` | No | `15.0` (or vessel default) | `0.1` to `80.0` (e.g. `18.0`) | Overrides the boat cruise speed in knots used for ETA calculation. |
| `vessel_profile_id` | `string` | No | `null` | 24-char hex string (MongoDB ObjectId) | Uses cruise speed and draft of a saved vessel profile. |
| `avoid_land` | `boolean` | No | `true` (for `boat`) | `true`, `false` | When `true`, enforces land avoidance and waterway graph routing. |
| `include_hazards` | `boolean` | No | `true` | `true`, `false` | Includes community reported hazards detected along the route path. |
| `strict_marine` | `boolean` | No | `false` | `true`, `false` | **Critical Flag:** If `true` and the backend cannot find a valid navigable marine path (falls back to straight line), the backend throws `422 Unprocessable Content` instead of returning a fallback route. |

---

### 3.2 Live Real-World Request & Response

#### Request (Navigable Boat Route in Fort Lauderdale / Pompano Beach canal system):
```http
GET /api/v1/maps/route?origin_lat=26.252633&origin_lng=-80.07066&dest_lat=26.2601&dest_lng=-80.0822&travel_mode=boat HTTP/1.1
Host: localhost:7777
Authorization: Bearer <access_token>
```

#### Real Live Response (`200 OK`):
```json
{
  "origin_latitude": 26.252633,
  "origin_longitude": -80.07066,
  "dest_latitude": 26.2601,
  "dest_longitude": -80.0822,
  "travel_mode": "boat",
  "distance_miles": 1.31,
  "distance_km": 2.11,
  "estimated_duration_seconds": 273,
  "formatted_eta": "4 min",
  "is_fallback": false,
  "route_status": "ok",
  "geometry_source": "marine_router",
  "waypoints": [
    {
      "latitude": 26.252633,
      "longitude": -80.07066
    },
    {
      "latitude": 26.256937,
      "longitude": -80.080633
    },
    {
      "latitude": 26.262492,
      "longitude": -80.083827
    },
    {
      "latitude": 26.2601,
      "longitude": -80.0822
    }
  ],
  "min_depth_feet": null,
  "depth_warnings": [],
  "restricted_area_warnings": [],
  "hazards_near_route": [],
  "distance_nautical_miles": 1.139,
  "distance_meters": 2110.3,
  "direct_distance_nautical_miles": 0.766,
  "detour_nautical_miles": 0.373,
  "bearing_degrees": 295.7,
  "bearing_cardinal": "WNW",
  "bearing_formatted": "296 deg WNW",
  "cruise_speed_knots": 15.0,
  "cruise_speed_mph": 17.26,
  "eta_utc": "2026-09-27T09:30:31.413865Z",
  "land_avoidance_status": "rerouted",
  "land_avoidance_verified": true,
  "land_avoidance_message": "Navigable waterway channel route calculated successfully.",
  "land_avoidance_warnings": [],
  "legs": [
    {
      "leg_index": 0,
      "from_latitude": 26.252633,
      "from_longitude": -80.07066,
      "to_latitude": 26.256937,
      "to_longitude": -80.080633,
      "distance_meters": 1103.7,
      "distance_nautical_miles": 0.596,
      "bearing_degrees": 295.7,
      "bearing_cardinal": "WNW",
      "bearing_formatted": "296 deg WNW",
      "duration_seconds": 143,
      "formatted_duration": "2 Min Away"
    },
    {
      "leg_index": 1,
      "from_latitude": 26.256937,
      "from_longitude": -80.080633,
      "to_latitude": 26.262492,
      "to_longitude": -80.083827,
      "distance_meters": 695.0,
      "distance_nautical_miles": 0.375,
      "bearing_degrees": 332.7,
      "bearing_cardinal": "NNW",
      "bearing_formatted": "333 deg NNW",
      "duration_seconds": 90,
      "formatted_duration": "1 Min Away"
    },
    {
      "leg_index": 2,
      "from_latitude": 26.262492,
      "from_longitude": -80.083827,
      "to_latitude": 26.2601,
      "to_longitude": -80.0822,
      "distance_meters": 311.6,
      "distance_nautical_miles": 0.168,
      "bearing_degrees": 148.6,
      "bearing_cardinal": "SSE",
      "bearing_formatted": "149 deg SSE",
      "duration_seconds": 40,
      "formatted_duration": "40 Sec Away"
    }
  ],
  "polyline": [
    [26.252633, -80.07066],
    [26.256937, -80.080633],
    [26.262492, -80.083827],
    [26.2601, -80.0822]
  ],
  "hazards_along_route": [],
  "hazards_detected_along_route": 0
}
```

---

### 3.3 Straight-Line Fallback Response

When `strict_marine=false` (default) and no navigable waterway graph connects the two points (e.g., remote inland or areas without mapped water channels):

**Response (`200 OK`):**
```json
{
  "origin_latitude": 25.0,
  "origin_longitude": -80.0,
  "dest_latitude": 25.1,
  "dest_longitude": -80.1,
  "travel_mode": "boat",
  "distance_miles": 9.38,
  "distance_km": 15.1,
  "estimated_duration_seconds": 2252,
  "formatted_eta": "38 min",
  "is_fallback": true,
  "route_status": "fallback",
  "geometry_source": "straight_line",
  "waypoints": [
    {
      "latitude": 25.0,
      "longitude": -80.0
    },
    {
      "latitude": 25.1,
      "longitude": -80.1
    }
  ],
  "min_depth_feet": null,
  "depth_warnings": [],
  "restricted_area_warnings": [],
  "hazards_near_route": [],
  "distance_nautical_miles": 8.15,
  "distance_meters": 15099.0,
  "direct_distance_nautical_miles": 8.15,
  "detour_nautical_miles": 0.0,
  "bearing_degrees": 318.2,
  "bearing_cardinal": "NW",
  "bearing_formatted": "318 deg NW",
  "cruise_speed_knots": 15.0,
  "cruise_speed_mph": 17.26,
  "eta_utc": "2026-09-27T10:05:00.000000Z",
  "land_avoidance_status": "no_data",
  "land_avoidance_verified": false,
  "land_avoidance_message": "Direct track: land avoidance not available for this area.",
  "land_avoidance_warnings": [
    "No navigable waterway network found connecting points."
  ],
  "legs": [],
  "polyline": [
    [25.0, -80.0],
    [25.1, -80.1]
  ],
  "hazards_along_route": [],
  "hazards_detected_along_route": 0
}
```

---

### 3.4 Strict Mode Error (422 Marine Route Unavailable)

If your app passes `strict_marine=true`, the backend **will never return a fake straight-line route** if water routing fails. Instead, it rejects with `422`:

#### Request:
```http
GET /api/v1/maps/route?origin_lat=40.0&origin_lng=-100.0&dest_lat=40.5&dest_lng=-100.5&travel_mode=boat&strict_marine=true HTTP/1.1
Host: localhost:7777
Authorization: Bearer <access_token>
```

#### Response (`422 Unprocessable Content`):
```json
{
  "detail": "Marine route unavailable."
}
```

---

## 4. Complete Field Reference

| Field Name | Type | Description | Example Value |
| :--- | :--- | :--- | :--- |
| `origin_latitude` | `float` | Origin latitude | `26.252633` |
| `origin_longitude` | `float` | Origin longitude | `-80.07066` |
| `dest_latitude` | `float` | Destination latitude | `26.2601` |
| `dest_longitude` | `float` | Destination longitude | `-80.0822` |
| `travel_mode` | `string` | Mode requested: `boat`, `drive`, `walk` | `"boat"` |
| `distance_miles` | `float` | Total route distance in statute miles | `1.31` |
| `distance_km` | `float` | Total route distance in kilometers | `2.11` |
| `distance_nautical_miles`| `float` | Standard marine nautical distance (1 NM = 1852m) | `1.139` |
| `distance_meters` | `float` | Total distance in meters | `2110.3` |
| `direct_distance_nautical_miles` | `float` | Straight-line distance ignoring land detours | `0.766` |
| `detour_nautical_miles`| `float` | Extra NM added to avoid land/follow channels | `0.373` |
| `estimated_duration_seconds` | `int` | Estimated voyage duration in seconds | `273` |
| `formatted_eta` | `string` | Clean human-readable ETA for UI labels | `"4 min"` |
| `is_fallback` | `boolean` | **`false`** if real waterway route; **`true`** if fallback | `false` |
| `route_status` | `string` | Status indicator: `"ok"` or `"fallback"` | `"ok"` |
| `geometry_source` | `string` | Source of points: `"marine_router"` or `"straight_line"` | `"marine_router"` |
| `waypoints` | `array[object]` | Ordered `{latitude, longitude}` objects for map polyline | `[{"latitude": 26.252633, "longitude": -80.07066}, ...]` |
| `polyline` | `array[array]` | Densified `[[lat, lng], ...]` coordinate array | `[[26.252633, -80.07066], ...]` |
| `bearing_degrees` | `float` | True compass bearing for first leg (0.0 to 360.0°) | `295.7` |
| `bearing_cardinal` | `string` | 16-point cardinal compass direction | `"WNW"` |
| `bearing_formatted` | `string` | Mariner helm formatted compass display | `"296 deg WNW"` |
| `cruise_speed_knots` | `float` | Speed used for calculation in knots | `15.0` |
| `cruise_speed_mph` | `float` | Speed converted to miles per hour | `17.26` |
| `eta_utc` | `ISO 8601 string` | Projected arrival datetime in UTC | `"2026-09-27T09:30:31.413865Z"` |
| `land_avoidance_status`| `string` | `rerouted`, `clear`, `blocked`, `no_data`, `timeout` | `"rerouted"` |
| `land_avoidance_verified`| `boolean`| `true` if verified against marine waterway/coastline | `true` |
| `land_avoidance_message` | `string` | Safe user-facing description | `"Navigable waterway channel route calculated successfully."` |
| `land_avoidance_warnings`| `array[string]`| List of warnings encountered during routing | `[]` |
| `legs` | `array[object]` | Turn-by-turn navigation leg segments (see below) | `[ { "leg_index": 0, ... } ]` |
| `min_depth_feet` | `float \| null`| Minimum water depth along route (if bathymetry present)| `null` |
| `depth_warnings` | `array[string]`| Water depth warning alerts | `[]` |
| `restricted_area_warnings`| `array[string]`| Marine protected / restricted zone notices | `[]` |
| `hazards_near_route` | `array[object]`| Community hazards within safety corridor | `[]` |
| `hazards_along_route` | `array[object]`| Detailed pin documents for hazards near route | `[]` |
| `hazards_detected_along_route` | `int` | Total count of hazard pins detected | `0` |

### Legs Array Schema
Each entry in `legs` represents a straight segment between channel turns:
```json
{
  "leg_index": 0,
  "from_latitude": 26.252633,
  "from_longitude": -80.07066,
  "to_latitude": 26.256937,
  "to_longitude": -80.080633,
  "distance_meters": 1103.7,
  "distance_nautical_miles": 0.596,
  "bearing_degrees": 295.7,
  "bearing_cardinal": "WNW",
  "bearing_formatted": "296 deg WNW",
  "duration_seconds": 143,
  "formatted_duration": "2 Min Away"
}
```

---

## 5. Behavior & Edge Cases

| Scenario | `strict_marine` | HTTP Status | `is_fallback` | `waypoints` | UX Recommendation |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Waterway channels found** | `false` or `true` | `200 OK` | `false` | Full multi-point navigable channel coordinates | Render green/blue marine route line on map with turn arrows. |
| **Open water (clear of land)** | `false` or `true` | `200 OK` | `false` | Direct/open water waypoints | Render route, show `"Clear water"`. |
| **No waterway data (remote/inland)** | `false` (default) | `200 OK` | `true` | Start point + Destination point only | Show route in dotted/amber line with a banner: *"Estimated direct path. Always verify navigational charts."* |
| **No waterway data (strict mode)** | `true` | `422 Unprocessable Content` | — | None (`{"detail": "Marine route unavailable."}`) | Show alert modal: *"A safe water route could not be calculated for this area."* |
| **Invalid coordinates** | Any | `422 Unprocessable Content` | — | None | Latitude must be between `-90.0` and `90.0`; Longitude `-180.0` to `180.0`. |
| **Missing token / Expired** | Any | `401 Unauthorized` | — | None | Refresh token or redirect to Sign In screen. |
| **Too many requests** | Any | `429 Too Many Requests` | — | None | Backoff and retry. |

---

## 6. Frontend Developer Integration Guide

### 6.1 Flutter / Dart Example

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:google_maps_flutter/google_maps_flutter.dart';

class MarineRouteService {
  final String baseUrl = 'http://YOUR_SERVER:7777/api/v1';

  Future<MarineRouteResult?> fetchRoute({
    required LatLng origin,
    required LatLng destination,
    required String accessToken,
    bool strictMarine = false,
    double cruiseSpeedKnots = 15.0,
  }) async {
    final uri = Uri.parse('$baseUrl/maps/route').replace(queryParameters: {
      'origin_lat': origin.latitude.toString(),
      'origin_lng': origin.longitude.toString(),
      'dest_lat': destination.latitude.toString(),
      'dest_lng': destination.longitude.toString(),
      'travel_mode': 'boat',
      'cruise_speed_knots': cruiseSpeedKnots.toString(),
      'strict_marine': strictMarine.toString(),
    });

    final response = await http.get(
      uri,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Accept': 'application/json',
      },
    );

    if (response.statusCode == 200) {
      final data = json.decode(response.body);
      return MarineRouteResult.fromJson(data);
    } else if (response.statusCode == 422) {
      final error = json.decode(response.body);
      throw MarineRouteException(error['detail'] ?? 'Marine route unavailable.');
    } else {
      throw Exception('Failed to load route: ${response.statusCode}');
    }
  }
}

class MarineRouteResult {
  final bool isFallback;
  final String routeStatus;
  final String geometrySource;
  final double distanceNauticalMiles;
  final String formattedEta;
  final String bearingFormatted;
  final List<LatLng> waypoints;

  MarineRouteResult({
    required this.isFallback,
    required this.routeStatus,
    required this.geometrySource,
    required this.distanceNauticalMiles,
    required this.formattedEta,
    required this.bearingFormatted,
    required this.waypoints,
  });

  factory MarineRouteResult.fromJson(Map<String, dynamic> json) {
    final rawWaypoints = json['waypoints'] as List? ?? [];
    final points = rawWaypoints
        .map((p) => LatLng((p['latitude'] as num).toDouble(), (p['longitude'] as num).toDouble()))
        .toList();

    return MarineRouteResult(
      isFallback: json['is_fallback'] ?? false,
      routeStatus: json['route_status'] ?? 'ok',
      geometrySource: json['geometry_source'] ?? 'marine_router',
      distanceNauticalMiles: (json['distance_nautical_miles'] as num?)?.toDouble() ?? 0.0,
      formattedEta: json['formatted_eta'] ?? '',
      bearingFormatted: json['bearing_formatted'] ?? '',
      waypoints: points,
    );
  }
}

class MarineRouteException implements Exception {
  final String message;
  MarineRouteException(this.message);
  @override
  String toString() => message;
}
```

---

### 6.2 React Native / TypeScript Example

```typescript
import axios from 'axios';

export interface RouteWaypoint {
  latitude: number;
  longitude: number;
}

export interface MarineRouteResponse {
  origin_latitude: number;
  origin_longitude: number;
  dest_latitude: number;
  dest_longitude: number;
  travel_mode: 'boat' | 'drive' | 'walk';
  distance_miles: number;
  distance_km: number;
  distance_nautical_miles: number;
  estimated_duration_seconds: number;
  formatted_eta: string;
  is_fallback: boolean;
  route_status: 'ok' | 'fallback';
  geometry_source: 'marine_router' | 'straight_line';
  bearing_degrees: number;
  bearing_cardinal: string;
  bearing_formatted: string;
  waypoints: RouteWaypoint[];
  polyline: [number, number][];
  land_avoidance_status: string;
  land_avoidance_verified: boolean;
  land_avoidance_message: string;
}

export async function fetchMarineRoute(
  origin: { latitude: number; longitude: number },
  dest: { latitude: number; longitude: number },
  accessToken: string,
  options?: { strictMarine?: boolean; cruiseSpeedKnots?: number }
): Promise<MarineRouteResponse> {
  const params: Record<string, string | number | boolean> = {
    origin_lat: origin.latitude,
    origin_lng: origin.longitude,
    dest_lat: dest.latitude,
    dest_lng: dest.longitude,
    travel_mode: 'boat',
    strict_marine: options?.strictMarine ?? false,
  };

  if (options?.cruiseSpeedKnots) {
    params.cruise_speed_knots = options.cruiseSpeedKnots;
  }

  try {
    const res = await axios.get<MarineRouteResponse>(
      'http://YOUR_SERVER:7777/api/v1/maps/route',
      {
        params,
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      }
    );
    return res.data;
  } catch (error: any) {
    if (error.response?.status === 422) {
      throw new Error(error.response.data?.detail || 'Marine route unavailable.');
    }
    throw error;
  }
}
```

---

### 6.3 Map Rendering Best Practices

1. **Draw Polyline Directly from `waypoints`**:
   The `waypoints` array contains ordered `{ latitude, longitude }` objects. Pass this directly into your map component's Polyline:
   ```jsx
   <Polyline
     coordinates={route.waypoints}
     strokeColor={route.is_fallback ? "#FF9800" : "#0288D1"}
     strokeWidth={4}
     lineDashPattern={route.is_fallback ? [6, 4] : undefined}
   />
   ```
2. **Display Warning Banner on Fallback**:
   When `route.is_fallback === true`, warn the captain/user:
   > ⚠️ *Note: Navigable channel data not available for this area. Showing direct bearing line. Avoid shallow water and obstructions.*
3. **Compass & Heading Indicator**:
   Display `route.bearing_formatted` (e.g. `296° WNW`) on the navigation HUD so the captain knows their compass departure heading immediately.
4. **ETA & Nautical Distance**:
   Display `distance_nautical_miles` (e.g. `1.14 NM`) and `formatted_eta` (e.g. `4 min`) which match maritime navigation standards.
