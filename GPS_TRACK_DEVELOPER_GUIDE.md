# 🧭 Marine Social Navigation — GPS Track Recording & Breadcrumb Trails
## Mobile Developer Integration Guide & Complete API Specification

> **Target Platform:** Mobile Apps (Flutter / React Native / iOS Swift / Android Kotlin)  
> **Production API Base URL:** `https://api.marine-navfishing.com/api/v1`  
> **Production WebSocket URL:** `wss://api.marine-navfishing.com/api/v1/ws/tracks/{track_id}?token=<access_token>`  
> **Local Dev API Base URL:** `http://localhost:7777/api/v1`  
> **Local Dev WebSocket URL:** `ws://localhost:7777/api/v1/ws/tracks/{track_id}?token=<access_token>`  
> **Swagger Interactive Docs:** `https://api.marine-navfishing.com/docs`  

---

## 📑 Table of Contents
1. [Overview & Concept](#1-overview--concept)
2. [End-to-End Tracking Lifecycle](#2-end-to-end-tracking-lifecycle)
3. [Authentication Header](#3-authentication-header)
4. [Complete REST API Reference (All 8 Endpoints)](#4-complete-rest-api-reference)
   - [4.1 Start Tracking Session (`POST /tracks/start`)](#41-start-tracking-session)
   - [4.2 Record GPS Point via HTTP (`POST /tracks/{track_id}/point`)](#42-record-gps-point-via-http)
   - [4.3 Pause Tracking (`POST /tracks/{track_id}/pause`)](#43-pause-tracking)
   - [4.4 Resume Tracking (`POST /tracks/{track_id}/resume`)](#44-resume-tracking)
   - [4.5 Stop & Save Track (`POST /tracks/{track_id}/stop`)](#45-stop--save-track)
   - [4.6 List My Recorded Tracks (`GET /tracks`)](#46-list-my-recorded-tracks)
   - [4.7 Get Track by ID with Full Breadcrumbs (`GET /tracks/{track_id}`)](#47-get-track-by-id-with-full-breadcrumbs)
   - [4.8 Delete Track (`DELETE /tracks/{track_id}`)](#48-delete-track)
5. [WebSocket Real-Time GPS Streaming Protocol](#5-websocket-real-time-gps-streaming-protocol)
6. [Maritime Offline & Battery Optimization Guidelines](#6-maritime-offline--battery-optimization-guidelines)
7. [TypeScript / Dart Models for Frontend](#7-typescript--dart-models-for-frontend)

---

## 1. Overview & Concept

The **GPS Track Recording & Breadcrumbs** engine is designed for marine angling and boating adventures. Similar to fitness trackers (Strava/AllTrails), it enables anglers to:
* **Record Live Paths:** Stream GPS coordinates every 2–5 seconds while underway.
* **Auto-Compute Marine Metrics:** Backend automatically calculates ground distance in **Nautical Miles (`NM`)**, statute miles, kilometers, duration, top speed, and average speed using the high-precision **Haversine formula**.
* **Visual Polyline:** Generates an optimized coordinate array (`preview_polyline`) ready to be drawn directly on Google Maps, Mapbox, or Apple Maps.
* **Resilient Connectivity:** Supports high-frequency WebSocket streaming when online, plus an HTTP point buffering fallback for offshore zones with intermittent cellular coverage.

---

## 2. End-to-End Tracking Lifecycle

```text
  📱 Mobile Client                                       🖥️ Backend Server
         │                                                      │
         ├──────── 1. POST /tracks/start ─────────────────────►│ (Initializes session,
         │◄─────── 201 Created (track_id: "6ab8...") ──────────┤  sets status='recording')
         │                                                      │
         │  [Option A: Real-Time WebSocket Streaming]           │
         ├──────── 2a. Connect wss://.../ws/tracks/{id} ───────►│
         │◄─────── Connected handshake ────────────────────────┤
         │                                                      │
         │  [Periodic GPS sampling every 2-5 sec]               │
         ├──────── 2b. WS emit: { type: "point", lat, lon } ───►│ (Appends breadcrumb,
         │◄─────── WS ack: { event: "point_recorded" } ────────┤  updates live stats)
         │                                                      │
         │  [Option B: Offshore / Offline HTTP Fallback]        │
         ├──────── 2c. POST /tracks/{id}/point ────────────────►│ (Buffered sync)
         │                                                      │
         │  [Temporary Anchorage / Stop]                        │
         ├──────── 3. POST /tracks/{id}/pause ─────────────────►│ (status='paused')
         ├──────── 4. POST /tracks/{id}/resume ────────────────►│ (status='recording')
         │                                                      │
         │  [Arrival at Dock / Trip Finish]                     │
         ├──────── 5. POST /tracks/{id}/stop ──────────────────►│ (Finalizes metrics,
         │◄─────── 200 OK (final distance, speeds, duration) ──┤  sets status='completed')
         │                                                      │
         │  [Viewing History & Map Detail]                      │
         ├──────── 6. GET /tracks ─────────────────────────────►│ (History list)
         ├──────── 7. GET /tracks/{id}?include_points=true ────►│ (All coordinates for map line)
```

---

## 3. Authentication Header

All REST endpoints and WebSockets require user authentication.

Include the JWT bearer token in the HTTP header:
```http
Authorization: Bearer <access_token>
```

For WebSocket connections, pass the token as a query parameter:
```text
wss://api.marine-navfishing.com/api/v1/ws/tracks/{track_id}?token=<access_token>
```

---

## 4. Complete REST API Reference

### 4.1 Start Tracking Session

Initiates a new GPS recording session. Returns a unique `id` (`track_id`) required for all subsequent calls.

* **Endpoint:** `POST /api/v1/tracks/start`
* **Content-Type:** `application/json`

#### Request Body:
```json
{
  "title": "Morning Offshore Run",
  "activity_type": "boat",
  "vessel_profile_id": null,
  "notes": "Heading toward the 30-fathom drop off",
  "replace_active": false
}
```

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `title` | `string` | No | Auto-generated date string | Track title (max 150 chars) |
| `activity_type` | `string` | No | `"boat"` | Options: `"boat"`, `"marine"`, `"kayak"`, `"sailing"`, `"drive"`, `"walk"` |
| `vessel_profile_id` | `string` | No | `null` | Optional vessel ID to associate with this trip |
| `notes` | `string` | No | `null` | Trip notes / description (max 2000 chars) |
| `replace_active` | `boolean` | No | `false` | If `true`, auto-finishes any existing active track. If `false` and an active track exists, returns `409 Conflict`. |

#### Response (`201 Created`):
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "Morning Offshore Run",
  "activity_type": "boat",
  "status": "recording",
  "vessel_profile_id": null,
  "notes": "Heading toward the 30-fathom drop off",
  "started_at": "2026-09-27T09:02:51.783000Z",
  "ended_at": null,
  "duration_seconds": 0,
  "formatted_duration": "0 sec",
  "distance_miles": 0.0,
  "distance_nautical_miles": 0.0,
  "distance_km": 0.0,
  "point_count": 0,
  "max_speed_mph": 0.0,
  "avg_speed_mph": 0.0,
  "start_location": null,
  "end_location": null,
  "preview_polyline": [],
  "created_at": "2026-09-27T09:02:51.783000Z",
  "updated_at": "2026-09-27T09:02:51.783000Z"
}
```

---

### 4.2 Record GPS Point via HTTP

Appends a GPS fix to an active track. Used as an offline sync fallback or when WebSocket is not used.

* **Endpoint:** `POST /api/v1/tracks/{track_id}/point`
* **Content-Type:** `application/json`

#### Request Body:
```json
{
  "latitude": 26.252633,
  "longitude": -80.070660,
  "speed_mph": 18.5,
  "heading_degrees": 45.0,
  "accuracy_meters": 3.2,
  "altitude_meters": 1.0,
  "recorded_at": null
}
```

| Parameter | Type | Required | Description |
|---|---|---|---|
| `latitude` | `float` | **Yes** | GPS latitude (`-90.0` to `90.0`) |
| `longitude` | `float` | **Yes** | GPS longitude (`-180.0` to `180.0`) |
| `speed_mph` | `float` | No | Current ground speed in miles per hour (≥ 0.0) |
| `heading_degrees` | `float` | No | Compass course over ground (`0.0` to `360.0`) |
| `accuracy_meters` | `float` | No | GPS horizontal accuracy estimate in meters |
| `altitude_meters` | `float` | No | Altitude above sea level in meters |
| `recorded_at` | `string` | No | Device ISO-8601 timestamp (defaults to server UTC `now`) |

#### Response (`201 Created`):
```json
{
  "id": "6ab8dbc8668446c469cd3c43",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "sequence": 1,
  "latitude": 26.252633,
  "longitude": -80.070660,
  "speed_mph": 18.5,
  "heading_degrees": 45.0,
  "accuracy_meters": 3.2,
  "altitude_meters": 1.0,
  "recorded_at": "2026-09-27T09:03:04.687000Z"
}
```

---

### 4.3 Pause Tracking

Pauses recording (e.g. while anchored or resting). Paused tracks reject new points until resumed.

* **Endpoint:** `POST /api/v1/tracks/{track_id}/pause`
* **Body:** Empty

#### Response (`200 OK`):
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "status": "paused",
  "duration_seconds": 124,
  "formatted_duration": "2 min 4 sec",
  "distance_nautical_miles": 0.58,
  "point_count": 12,
  "updated_at": "2026-09-27T09:05:00.000000Z"
}
```

---

### 4.4 Resume Tracking

Resumes an active tracking session that was paused.

* **Endpoint:** `POST /api/v1/tracks/{track_id}/resume`
* **Body:** Empty

#### Response (`200 OK`):
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "status": "recording",
  "updated_at": "2026-09-27T09:08:00.000000Z"
}
```

---

### 4.5 Stop & Save Track

Finalizes and closes the tracking session. Calculates total voyage distance, final speeds, and duration.

* **Endpoint:** `POST /api/v1/tracks/{track_id}/stop`
* **Content-Type:** `application/json`

#### Request Body (All fields optional):
```json
{
  "title": "Completed Mahi Trolling Trip",
  "notes": "Caught 2 Mahi Mahi and 1 Wahoo near FAD buoy",
  "discard": false
}
```

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `title` | `string` | No | Keeps existing | Updated final title |
| `notes` | `string` | No | Keeps existing | Final trip notes or catch summary |
| `discard` | `boolean` | No | `false` | If `true`, marks track as `"discarded"` instead of `"completed"` |

#### Response (`200 OK`):
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "Completed Mahi Trolling Trip",
  "activity_type": "boat",
  "status": "completed",
  "vessel_profile_id": null,
  "notes": "Caught 2 Mahi Mahi and 1 Wahoo near FAD buoy",
  "started_at": "2026-09-27T09:02:51.783000Z",
  "ended_at": "2026-09-27T10:32:51.783000Z",
  "duration_seconds": 5400,
  "formatted_duration": "1 hr 30 min",
  "distance_miles": 18.42,
  "distance_nautical_miles": 16.01,
  "distance_km": 29.64,
  "point_count": 482,
  "max_speed_mph": 28.4,
  "avg_speed_mph": 12.28,
  "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
  "end_location": { "latitude": 26.315200, "longitude": -80.02140 },
  "preview_polyline": [
    [26.252633, -80.07066],
    [26.261400, -80.06520],
    [26.315200, -80.02140]
  ],
  "created_at": "2026-09-27T09:02:51.783000Z",
  "updated_at": "2026-09-27T10:32:51.783000Z"
}
```

---

### 4.6 List My Recorded Tracks

Retrieves a paginated list of saved tracks for the authenticated user.

* **Endpoint:** `GET /api/v1/tracks`
* **Query Parameters:**
  * `status` (optional): Filter by `"completed"`, `"recording"`, `"paused"`, `"discarded"`
  * `activity_type` (optional): Filter by `"boat"`, `"marine"`, `"kayak"`, etc.
  * `limit` (optional): Default `50`, range `1–100`
  * `skip` (optional): Default `0`

#### Example Request:
```http
GET /api/v1/tracks?status=completed&limit=20&skip=0
```

#### Response (`200 OK`):
```json
{
  "tracks": [
    {
      "id": "6ab8dbbb668446c469cd3c42",
      "user_id": "6a6edb134db9b6b7b33c274b",
      "title": "Completed Mahi Trolling Trip",
      "activity_type": "boat",
      "status": "completed",
      "vessel_profile_id": null,
      "notes": "Caught 2 Mahi Mahi and 1 Wahoo near FAD buoy",
      "started_at": "2026-09-27T09:02:51.783000Z",
      "ended_at": "2026-09-27T10:32:51.783000Z",
      "duration_seconds": 5400,
      "formatted_duration": "1 hr 30 min",
      "distance_miles": 18.42,
      "distance_nautical_miles": 16.01,
      "distance_km": 29.64,
      "point_count": 482,
      "max_speed_mph": 28.4,
      "avg_speed_mph": 12.28,
      "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
      "end_location": { "latitude": 26.315200, "longitude": -80.02140 },
      "preview_polyline": [[26.252633, -80.07066], [26.315200, -80.02140]],
      "created_at": "2026-09-27T09:02:51.783000Z",
      "updated_at": "2026-09-27T10:32:51.783000Z"
    }
  ],
  "total_count": 1
}
```

---

### 4.7 Get Track by ID with Full Breadcrumbs

Retrieves full track details along with every breadcrumb GPS point for rendering exact map lines.

* **Endpoint:** `GET /api/v1/tracks/{track_id}?include_points=true`

#### Response (`200 OK`):
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "title": "Completed Mahi Trolling Trip",
  "activity_type": "boat",
  "status": "completed",
  "duration_seconds": 5400,
  "formatted_duration": "1 hr 30 min",
  "distance_nautical_miles": 16.01,
  "max_speed_mph": 28.4,
  "avg_speed_mph": 12.28,
  "points": [
    {
      "id": "6ab8dbc8668446c469cd3c43",
      "sequence": 1,
      "latitude": 26.252633,
      "longitude": -80.070660,
      "speed_mph": 18.5,
      "heading_degrees": 45.0,
      "accuracy_meters": 3.2,
      "altitude_meters": 1.0,
      "recorded_at": "2026-09-27T09:03:04.687000Z"
    },
    {
      "id": "6ab8dbd4668446c469cd3c44",
      "sequence": 2,
      "latitude": 26.254100,
      "longitude": -80.069800,
      "speed_mph": 21.0,
      "heading_degrees": 48.0,
      "accuracy_meters": 2.9,
      "altitude_meters": 1.2,
      "recorded_at": "2026-09-27T09:03:09.687000Z"
    }
  ],
  "websocket_url": "/api/v1/ws/tracks/6ab8dbbb668446c469cd3c42"
}
```

---

### 4.8 Delete Track

Permanently removes a track and cascades deletion to all associated breadcrumb points.

* **Endpoint:** `DELETE /api/v1/tracks/{track_id}`

#### Response (`200 OK`):
```json
{
  "message": "Track deleted successfully.",
  "track_id": "6ab8dbbb668446c469cd3c42"
}
```

---

## 5. WebSocket Real-Time GPS Streaming Protocol

For live boat tracking on an open map, streaming over WebSocket provides low latency and minimal battery consumption.

### 5.1 Connection URL
```text
wss://api.marine-navfishing.com/api/v1/ws/tracks/{track_id}?token=<access_token>
```

Upon connection, the server sends:
```json
{
  "event": "connected",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "status": "recording",
  "point_count": 0
}
```

### 5.2 Sending a Live GPS Point (Client → Server)
Send JSON over the WebSocket connection every 2–5 seconds:
```json
{
  "type": "point",
  "latitude": 26.252633,
  "longitude": -80.070660,
  "speed_mph": 18.5,
  "heading_degrees": 45.0,
  "accuracy_meters": 3.2,
  "altitude_meters": 1.0
}
```

Server replies with acknowledgment:
```json
{
  "event": "point_recorded",
  "sequence": 1,
  "distance_nautical_miles": 0.05,
  "duration_seconds": 5,
  "current_speed_mph": 18.5,
  "max_speed_mph": 18.5
}
```

### 5.3 Live Pause / Resume via WebSocket
* **Pause:** `{"type": "pause"}` → Server responds: `{"event": "track_paused"}`
* **Resume:** `{"type": "resume"}` → Server responds: `{"event": "track_resumed"}`

### 5.4 Live Stop via WebSocket
```json
{
  "type": "stop",
  "title": "Completed Run",
  "notes": "Finished",
  "discard": false
}
```
Server responds with `{"event": "track_stopped", "track": { ... }}` and cleanly closes the socket.

---

## 6. Maritime Offline & Battery Optimization Guidelines

### 6.1 Offshore Offline Queueing Strategy
1. When offshore, cellular connection may drop.
2. In the mobile app, store GPS fixes in a local SQLite / Hive / Room database.
3. Once back in cellular range, drain the queue by posting points sequentially to `POST /tracks/{track_id}/point` using their original `recorded_at` timestamps.
4. Finally, call `POST /tracks/{track_id}/stop` to finalize.

### 6.2 Recommended GPS Sampling Configuration
* **Sampling Rate:** Every **3 to 5 seconds** while boat speed is > 2 knots.
* **Distance Filter:** Discard points if distance from last point is < 5 meters (prevents GPS jitter while drifting or docked).
* **Speed Smoothing:** Filter out points with GPS accuracy > 20 meters.

---

## 7. TypeScript / Dart Models for Frontend

### TypeScript (React Native / Web)
```typescript
export interface LocationPoint {
  latitude: number;
  longitude: number;
}

export interface BreadcrumbPoint {
  id: string;
  sequence: number;
  latitude: number;
  longitude: number;
  speed_mph?: number;
  heading_degrees?: number;
  accuracy_meters?: number;
  altitude_meters?: number;
  recorded_at: string;
}

export interface TrackSummary {
  id: string;
  user_id: string;
  title: string;
  activity_type: 'boat' | 'marine' | 'kayak' | 'sailing' | 'drive' | 'walk';
  status: 'recording' | 'paused' | 'completed' | 'discarded';
  notes?: string;
  started_at: string;
  ended_at?: string;
  duration_seconds: number;
  formatted_duration: string;
  distance_miles: number;
  distance_nautical_miles: number;
  distance_km: number;
  point_count: number;
  max_speed_mph: number;
  avg_speed_mph: number;
  start_location?: LocationPoint;
  end_location?: LocationPoint;
  preview_polyline: [number, number][]; // [lat, lon][]
  created_at: string;
  updated_at: string;
}

export interface TrackDetail extends TrackSummary {
  points?: BreadcrumbPoint[];
  websocket_url?: string;
}
```

### Dart (Flutter)
```dart
class TrackSummary {
  final String id;
  final String title;
  final String activityType;
  final String status;
  final int durationSeconds;
  final String formattedDuration;
  final double distanceNauticalMiles;
  final double maxSpeedMph;
  final double avgSpeedMph;
  final List<List<double>> previewPolyline;

  TrackSummary.fromJson(Map<String, dynamic> json)
      : id = json['id'],
        title = json['title'] ?? '',
        activityType = json['activity_type'] ?? 'boat',
        status = json['status'] ?? 'completed',
        durationSeconds = json['duration_seconds'] ?? 0,
        formattedDuration = json['formatted_duration'] ?? '0 sec',
        distanceNauticalMiles = (json['distance_nautical_miles'] as num?)?.toDouble() ?? 0.0,
        maxSpeedMph = (json['max_speed_mph'] as num?)?.toDouble() ?? 0.0,
        avgSpeedMph = (json['avg_speed_mph'] as num?)?.toDouble() ?? 0.0,
        previewPolyline = (json['preview_polyline'] as List? ?? [])
            .map((p) => [ (p[0] as num).toDouble(), (p[1] as num).toDouble() ])
            .toList();
}
```
