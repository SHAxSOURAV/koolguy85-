# 🚀 GPS Track Recording & Breadcrumb Path History — API Documentation

> **Production Base URL:** `https://api.reelcirclefishing.com/api/v1`  
> **Production WebSocket:** `wss://api.reelcirclefishing.com/api/v1/ws/tracks/{track_id}?token=<access_token>`  
> **Local Base URL:** `http://localhost:7777/api/v1`  
> **Local WebSocket:** `ws://localhost:7777/api/v1/ws/tracks/{track_id}?token=<access_token>`  
> **Auth:** All endpoints require `Authorization: Bearer <access_token>` header.

---

## 📋 Table of Contents

1. [Authentication (Get Token)](#1-authentication-get-token)
2. [Complete Lifecycle Flow](#2-complete-lifecycle-flow)
3. [REST API Endpoints](#3-rest-api-endpoints)
   - [Start Track](#31-start-a-new-gps-tracking-session)
   - [Record GPS Point (HTTP)](#32-record-gps-point-via-http-fallbackoffline-sync)
   - [Pause Track](#33-pause-gps-tracking)
   - [Resume Track](#34-resume-gps-tracking)
   - [Stop Track](#35-stop--finish-gps-tracking-session)
   - [Get Track by ID](#36-get-track-by-id-with-all-gps-breadcrumb-points)
   - [List My Tracks](#37-list-my-recorded-tracks)
   - [Delete Track](#38-delete-a-recorded-track)
4. [WebSocket API (Real-Time GPS Streaming)](#4-websocket-api-real-time-gps-streaming)
   - [Connection](#41-connection)
   - [Client → Server Events](#42-client--server-events)
   - [Server → Client Events](#43-server--client-events)
5. [Error Handling](#5-error-handling)
6. [Field Reference](#6-field-reference)

---

## 1. Authentication (Get Token)

Before using any Track API, sign in to get an `access_token`.

### `POST /api/v1/auth/signin`

**Request:**
```json
{
  "email": "x1@yopmail.com",
  "password": "Secure123@",
  "onesignal_id": "b3a4f890-1234-5678-9abc-def123456789"
}
```

**Response** `200 OK`:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2YTZlZGIxMzRkYjliNmI3YjMzYzI3NGIiLCJyb2xlIjoiVXNlciIsInR5cGUiOiJhY2Nlc3MiLCJleHAiOjE3OTEwOTk3MDAsImlhdCI6MTc5MDQ5OTc2MH0.d4esC6g5q7-ghBlGdzwtkRb4WuJOUqls21gR09QwjUQ",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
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

> Use `access_token` for all subsequent requests as:  
> **Header:** `Authorization: Bearer <access_token>`

---

## 2. Complete Lifecycle Flow

```
┌──────────────────────────────────────────────────────────────────┐
│                    GPS Track Recording Flow                       │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  1. POST /tracks/start                                           │
│     └─→ Returns { id: "track_id", status: "recording" }         │
│                                                                   │
│  2. CONNECT WebSocket ws://.../ws/tracks/{track_id}?token=JWT    │
│     └─→ Server sends { event: "connected" }                     │
│                                                                   │
│  3. EMIT via WebSocket:                                          │
│     { type: "point", latitude: 26.25, longitude: -80.07 }       │
│     └─→ Server responds { event: "point_recorded", sequence: 1 }│
│                                                                   │
│     (OR use HTTP fallback: POST /tracks/{track_id}/point)        │
│                                                                   │
│  4. OPTIONAL: Pause / Resume via WS or HTTP                     │
│     { type: "pause" }  →  { event: "track_paused" }             │
│     { type: "resume" } →  { event: "track_resumed" }            │
│                                                                   │
│  5. EMIT via WebSocket:                                          │
│     { type: "stop", title: "My Trip" }                           │
│     └─→ Server responds { event: "track_stopped" }               │
│     └─→ WebSocket connection closes                              │
│                                                                   │
│  6. GET /tracks/{track_id}?include_points=true                   │
│     └─→ Returns full track + all GPS breadcrumb points           │
│                                                                   │
│  7. GET /tracks?limit=50&status=completed                        │
│     └─→ Returns paginated list of saved tracks                   │
│                                                                   │
│  8. DELETE /tracks/{track_id}                                    │
│     └─→ Permanently removes track + all points                  │
└──────────────────────────────────────────────────────────────────┘
```

---

## 3. REST API Endpoints

### 3.1 Start a New GPS Tracking Session

> **`POST /api/v1/tracks/start`**

Initiate a live GPS tracking and breadcrumb recording session. Returns a `track_id` used for all subsequent operations.

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "title": "API Doc Demo Track",
  "activity_type": "boat",
  "vessel_profile_id": null,
  "notes": "Testing track recording for API documentation",
  "replace_active": false
}
```

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `title` | `string` | No | Auto-generated (`"Track on Sep 27, 2026 03:02 PM"`) | Name for the track (1–150 chars) |
| `activity_type` | `string` | No | `"boat"` | One of: `boat`, `fishing`, `kayak`, `sailing`, `drive`, `walk` |
| `vessel_profile_id` | `string` | No | `null` | Saved vessel profile ID to link with this trip |
| `notes` | `string` | No | `null` | Free-form notes (max 2000 chars) |
| `replace_active` | `boolean` | No | `false` | If `true`, auto-completes any currently active track instead of returning `409` |

**Response** `201 Created`:
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "API Doc Demo Track",
  "activity_type": "boat",
  "status": "recording",
  "vessel_profile_id": null,
  "notes": "Testing track recording for API documentation",
  "started_at": "2026-09-27T09:02:51.783387Z",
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
  "created_at": "2026-09-27T09:02:51.783387Z",
  "updated_at": "2026-09-27T09:02:51.783387Z"
}
```

**Error — Active Track Already Exists** `409 Conflict`:
```json
{
  "detail": {
    "message": "A track recording is already active for this user.",
    "active_track_id": "6ab8dbbb668446c469cd3c42",
    "title": "Previous Track",
    "started_at": "2026-09-27T09:00:00Z"
  }
}
```

---

### 3.2 Record GPS Point via HTTP (Fallback/Offline Sync)

> **`POST /api/v1/tracks/{track_id}/point`**

Record a single GPS fix via HTTP REST. Use this for offline sync or as a fallback when WebSocket is unavailable. **WebSocket is recommended for real-time streaming (lower latency).**

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body:**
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

| Field | Type | Required | Range / Default | Description |
|---|---|---|---|---|
| `latitude` | `float` | **Yes** | `-90.0` to `90.0` | GPS latitude in decimal degrees |
| `longitude` | `float` | **Yes** | `-180.0` to `180.0` | GPS longitude in decimal degrees |
| `speed_mph` | `float` | No | `≥ 0.0`, default `null` | Ground speed in miles per hour |
| `heading_degrees` | `float` | No | `0.0` to `360.0`, default `null` | Compass course over ground |
| `accuracy_meters` | `float` | No | `≥ 0.0`, default `null` | GPS horizontal accuracy estimate |
| `altitude_meters` | `float` | No | any float, default `null` | Altitude/elevation (can be negative for below sea level) |
| `recorded_at` | `string (ISO-8601)` | No | default = server UTC now | Device GPS fix timestamp. Future timestamps are clamped to `now`. |

**Response** `201 Created`:
```json
{
  "id": "6ab8dbc8668446c469cd3c43",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "sequence": 1,
  "latitude": 26.252633,
  "longitude": -80.07066,
  "speed_mph": 18.5,
  "heading_degrees": 45.0,
  "accuracy_meters": 3.2,
  "altitude_meters": 1.0,
  "recorded_at": "2026-09-27T09:03:04.687667Z"
}
```

---

### 3.3 Pause GPS Tracking

> **`POST /api/v1/tracks/{track_id}/pause`**

Pauses point recording. Track must be in `"recording"` state.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response** `200 OK`:
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "API Doc Demo Track",
  "activity_type": "boat",
  "status": "paused",
  "vessel_profile_id": null,
  "notes": "Testing track recording for API documentation",
  "started_at": "2026-09-27T09:02:51.783000Z",
  "ended_at": null,
  "duration_seconds": 24,
  "formatted_duration": "24 sec",
  "distance_miles": 0.112,
  "distance_nautical_miles": 0.098,
  "distance_km": 0.181,
  "point_count": 2,
  "max_speed_mph": 22.0,
  "avg_speed_mph": 16.8,
  "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
  "end_location": { "latitude": 26.2539, "longitude": -80.0718 },
  "preview_polyline": [[26.252633, -80.07066], [26.2539, -80.0718]],
  "created_at": "2026-09-27T09:02:51.783000Z",
  "updated_at": "2026-09-27T09:03:30.057121Z"
}
```

**Error — Wrong State** `400 Bad Request`:
```json
{
  "detail": "Track is currently 'paused', only 'recording' tracks can be paused."
}
```

---

### 3.4 Resume GPS Tracking

> **`POST /api/v1/tracks/{track_id}/resume`**

Resumes point recording. Track must be in `"paused"` state.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response** `200 OK`:
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "API Doc Demo Track",
  "activity_type": "boat",
  "status": "recording",
  "...": "... (same TrackSummary shape as above)"
}
```

**Error — Wrong State** `400 Bad Request`:
```json
{
  "detail": "Track is currently 'recording', only 'paused' tracks can be resumed."
}
```

---

### 3.5 Stop / Finish GPS Tracking Session

> **`POST /api/v1/tracks/{track_id}/stop`**

Conclude an active tracking session. Computes final distance, duration, and average speed.

**Headers:**
```
Authorization: Bearer <access_token>
Content-Type: application/json
```

**Request Body** (all fields optional):
```json
{
  "title": "Completed Demo Track",
  "notes": "Documentation test - caught 2 mahi near reef",
  "discard": false
}
```

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `title` | `string` | No | keeps existing | Update final title upon saving (max 150 chars) |
| `notes` | `string` | No | keeps existing | Updated notes or catch recap (max 2000 chars) |
| `discard` | `boolean` | No | `false` | If `true`, marks as `"discarded"` instead of `"completed"` |

**Response** `200 OK`:
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "Completed Demo Track",
  "activity_type": "boat",
  "status": "completed",
  "vessel_profile_id": null,
  "notes": "Documentation test - caught 2 mahi near reef",
  "started_at": "2026-09-27T09:02:51.783000Z",
  "ended_at": "2026-09-27T09:03:48.155029Z",
  "duration_seconds": 56,
  "formatted_duration": "56 sec",
  "distance_miles": 0.112,
  "distance_nautical_miles": 0.098,
  "distance_km": 0.181,
  "point_count": 2,
  "max_speed_mph": 22.0,
  "avg_speed_mph": 7.2,
  "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
  "end_location": { "latitude": 26.2539, "longitude": -80.0718 },
  "preview_polyline": [[26.252633, -80.07066], [26.2539, -80.0718]],
  "created_at": "2026-09-27T09:02:51.783000Z",
  "updated_at": "2026-09-27T09:03:48.155029Z"
}
```

---

### 3.6 Get Track by ID (with All GPS Breadcrumb Points)

> **`GET /api/v1/tracks/{track_id}?include_points=true`**

Retrieve the complete track with all recorded GPS coordinates.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**

| Param | Type | Default | Description |
|---|---|---|---|
| `include_points` | `boolean` | `true` | Set `false` to omit the large `points` array (lighter payload) |

**Response** `200 OK`:
```json
{
  "id": "6ab8dbbb668446c469cd3c42",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "Completed Demo Track",
  "activity_type": "boat",
  "status": "completed",
  "vessel_profile_id": null,
  "notes": "Documentation test - caught 2 mahi near reef",
  "started_at": "2026-09-27T09:02:51.783000Z",
  "ended_at": "2026-09-27T09:03:48.155000Z",
  "duration_seconds": 56,
  "formatted_duration": "56 sec",
  "distance_miles": 0.112,
  "distance_nautical_miles": 0.098,
  "distance_km": 0.181,
  "point_count": 2,
  "max_speed_mph": 22.0,
  "avg_speed_mph": 7.2,
  "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
  "end_location": { "latitude": 26.2539, "longitude": -80.0718 },
  "preview_polyline": [[26.252633, -80.07066], [26.2539, -80.0718]],
  "created_at": "2026-09-27T09:02:51.783000Z",
  "updated_at": "2026-09-27T09:03:48.155000Z",
  "points": [
    {
      "id": "6ab8dbc8668446c469cd3c43",
      "track_id": "6ab8dbbb668446c469cd3c42",
      "sequence": 1,
      "latitude": 26.252633,
      "longitude": -80.07066,
      "speed_mph": 18.5,
      "heading_degrees": 45.0,
      "accuracy_meters": 3.2,
      "altitude_meters": 1.0,
      "recorded_at": "2026-09-27T09:03:04.687000Z"
    },
    {
      "id": "6ab8dbd4668446c469cd3c44",
      "track_id": "6ab8dbbb668446c469cd3c42",
      "sequence": 2,
      "latitude": 26.2539,
      "longitude": -80.0718,
      "speed_mph": 22.0,
      "heading_degrees": 310.0,
      "accuracy_meters": 2.8,
      "altitude_meters": null,
      "recorded_at": "2026-09-27T09:03:16.064000Z"
    }
  ],
  "websocket_url": "/api/v1/ws/tracks/6ab8dbbb668446c469cd3c42"
}
```

---

### 3.7 List My Recorded Tracks

> **`GET /api/v1/tracks`**

Retrieve a paginated list of all GPS tracks recorded by the authenticated user.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**

| Param | Type | Default | Description |
|---|---|---|---|
| `status` | `string` | `null` (all) | Filter by: `recording`, `paused`, `completed`, `discarded` |
| `activity_type` | `string` | `null` (all) | Filter by: `boat`, `fishing`, `kayak`, `sailing`, `drive`, `walk` |
| `limit` | `integer` | `50` | Items per page (1–100) |
| `skip` | `integer` | `0` | Pagination offset |

**Example:**
```
GET /api/v1/tracks?status=completed&activity_type=boat&limit=10&skip=0
```

**Response** `200 OK`:
```json
{
  "tracks": [
    {
      "id": "6ab8dbbb668446c469cd3c42",
      "user_id": "6a6edb134db9b6b7b33c274b",
      "title": "Completed Demo Track",
      "activity_type": "boat",
      "status": "completed",
      "vessel_profile_id": null,
      "notes": "Documentation test - caught 2 mahi near reef",
      "started_at": "2026-09-27T09:02:51.783000Z",
      "ended_at": "2026-09-27T09:03:48.155000Z",
      "duration_seconds": 56,
      "formatted_duration": "56 sec",
      "distance_miles": 0.112,
      "distance_nautical_miles": 0.098,
      "distance_km": 0.181,
      "point_count": 2,
      "max_speed_mph": 22.0,
      "avg_speed_mph": 7.2,
      "start_location": { "latitude": 26.252633, "longitude": -80.07066 },
      "end_location": { "latitude": 26.2539, "longitude": -80.0718 },
      "preview_polyline": [[26.252633, -80.07066], [26.2539, -80.0718]],
      "created_at": "2026-09-27T09:02:51.783000Z",
      "updated_at": "2026-09-27T09:03:48.155000Z"
    }
  ],
  "total_count": 1
}
```

---

### 3.8 Delete a Recorded Track

> **`DELETE /api/v1/tracks/{track_id}`**

Permanently deletes a track and **cascades deletion to all associated GPS points**.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response** `200 OK`:
```json
{
  "message": "Track 6ab8dbbb668446c469cd3c42 and all associated GPS points deleted successfully.",
  "data": null
}
```

---

## 4. WebSocket API (Real-Time GPS Streaming)

> **Recommended for live tracking** — lower latency than HTTP polling.

### 4.1 Connection

**URL:**
```
ws://<YOUR_SERVER>:7777/api/v1/ws/tracks/{track_id}?token=<access_token>
```

**Example (JavaScript):**
```javascript
const trackId = "6ab8dbbb668446c469cd3c42";
const token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...";

const ws = new WebSocket(
  `ws://YOUR_SERVER:7777/api/v1/ws/tracks/${trackId}?token=${token}`
);

ws.onopen = () => console.log("WebSocket connected");
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log("Received:", data);
};
ws.onerror = (err) => console.error("WS Error:", err);
ws.onclose = () => console.log("WebSocket closed");
```

**Connection Success — Server Sends:**
```json
{
  "event": "connected",
  "room_id": "track_6ab8dbbb668446c469cd3c42",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "title": "API Doc Demo Track",
  "status": "recording",
  "point_count": 0,
  "message": "Connected to GPS track recording stream. Send {'type': 'point', 'latitude': float, 'longitude': float}"
}
```

---

### 4.2 Client → Server Events

#### 4.2.1 Heartbeat (Ping/Pong)

**Client Sends** (plain text, NOT JSON):
```
ping
```

**Server Responds** (plain text):
```
pong
```

---

#### 4.2.2 Stream GPS Point

**Client Sends (emit):**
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

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | `string` | **Yes** | Must be `"point"` (also accepts `"location_update"`, `"track_point"`) |
| `latitude` | `float` | **Yes** | `-90.0` to `90.0` |
| `longitude` | `float` | **Yes** | `-180.0` to `180.0` |
| `speed_mph` | `float` | No | Ground speed in mph |
| `heading_degrees` | `float` | No | Compass bearing 0–360 |
| `accuracy_meters` | `float` | No | GPS accuracy in meters |
| `altitude_meters` | `float` | No | Elevation in meters |

**Server Responds (listen):**
```json
{
  "event": "point_recorded",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "sequence": 1,
  "latitude": 26.252633,
  "longitude": -80.07066,
  "total_distance_miles": 0.0,
  "total_distance_nautical_miles": 0.0,
  "total_distance_km": 0.0,
  "point_count": 1,
  "duration_seconds": 15,
  "formatted_duration": "15 sec",
  "max_speed_mph": 18.5,
  "avg_speed_mph": 0.0
}
```

---

#### 4.2.3 Pause Recording

**Client Sends (emit):**
```json
{
  "type": "pause"
}
```

**Server Responds (listen):**
```json
{
  "event": "track_paused",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "status": "paused"
}
```

---

#### 4.2.4 Resume Recording

**Client Sends (emit):**
```json
{
  "type": "resume"
}
```

**Server Responds (listen):**
```json
{
  "event": "track_resumed",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "status": "recording"
}
```

---

#### 4.2.5 Stop / Finish Recording

> ⚠️ **After sending `stop`, the WebSocket connection will close.**

**Client Sends (emit):**
```json
{
  "type": "stop",
  "title": "My Completed Trip",
  "notes": "Caught 2 mahi near Fowey Rocks",
  "discard": false
}
```

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `type` | `string` | **Yes** | — | Must be `"stop"` (also accepts `"finish"`) |
| `title` | `string` | No | keeps existing | Update the track title upon completing |
| `notes` | `string` | No | keeps existing | Add/update notes |
| `discard` | `boolean` | No | `false` | If `true`, marks as `"discarded"` instead of `"completed"` |

**Server Responds (listen):**
```json
{
  "event": "track_stopped",
  "track_id": "6ab8dbbb668446c469cd3c42",
  "status": "completed",
  "total_distance_miles": 0.112,
  "duration_seconds": 56,
  "formatted_duration": "56 sec",
  "point_count": 2,
  "avg_speed_mph": 7.2
}
```

---

### 4.3 Server → Client Events

| Event Name | When Triggered | Key Fields |
|---|---|---|
| `connected` | Upon successful WebSocket connection | `track_id`, `status`, `point_count`, `message` |
| `point_recorded` | After each GPS point is saved | `sequence`, `latitude`, `longitude`, `total_distance_miles`, `point_count`, `duration_seconds` |
| `track_paused` | After pause command processed | `track_id`, `status: "paused"` |
| `track_resumed` | After resume command processed | `track_id`, `status: "recording"` |
| `track_stopped` | After stop command processed | `track_id`, `status`, `total_distance_miles`, `duration_seconds`, `point_count` |
| `error` | When any error occurs | `detail` (error message string) |

---

## 5. Error Handling

### HTTP Error Responses

| Status Code | Condition | Example Response |
|---|---|---|
| `400 Bad Request` | Invalid ObjectId format or wrong track state | `{"detail": "Invalid track_id format: 'not-valid'."}` |
| `401 Unauthorized` | Missing or invalid JWT token | `{"detail": "Could not validate credentials"}` |
| `404 Not Found` | Track ID doesn't exist or belongs to another user | `{"detail": "Track recording session '...' not found."}` |
| `409 Conflict` | Active track already exists (`replace_active=false`) | `{"detail": {"message": "A track recording is already active...", "active_track_id": "..."}}` |
| `422 Unprocessable Entity` | Invalid request body (Pydantic validation) | `{"detail": [{"loc": ["body", "latitude"], "msg": "Field required"}]}` |

### WebSocket Error Events

When an error occurs during WebSocket streaming, the server sends:
```json
{
  "event": "error",
  "detail": "Error description here"
}
```

**Common WebSocket errors:**

| Scenario | Error Detail |
|---|---|
| Invalid JSON sent | `"Invalid JSON format."` |
| Unknown event type | `"Unknown event type 'xyz'. Expected 'point', 'pause', 'resume', or 'stop'."` |
| Missing lat/lng in point | `"latitude and longitude required for point."` |
| Invalid track_id on connect | `"Invalid track_id: 'NOT-VALID-OID'"` |
| Track not found on connect | `"Track '...' not found for this user."` |
| Point to non-recording track | `"Cannot append points to track in 'paused' state."` |

---

## 6. Field Reference

### Track Status Values

| Status | Description |
|---|---|
| `recording` | Actively accepting GPS points |
| `paused` | Temporarily paused; no new points accepted until resumed |
| `completed` | Session finished successfully; read-only |
| `discarded` | Session was discarded (stopped with `discard: true`); read-only |

### Activity Type Values

| Value | Description |
|---|---|
| `boat` | Motorboat / powerboat trip |
| `fishing` | Fishing-focused trip |
| `kayak` | Kayak / canoe trip |
| `sailing` | Sailing trip |
| `drive` | Land-based driving |
| `walk` | Walking / hiking |

### Track Summary Fields

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Unique track session ID (MongoDB ObjectId) |
| `user_id` | `string` | Owner user ID |
| `title` | `string` | User-friendly track name |
| `activity_type` | `string` | Activity mode (`boat`, `fishing`, etc.) |
| `status` | `string` | Lifecycle state (`recording`, `paused`, `completed`, `discarded`) |
| `vessel_profile_id` | `string \| null` | Linked vessel profile ID |
| `notes` | `string \| null` | User notes / catch recap |
| `started_at` | `string (ISO-8601)` | UTC timestamp when recording began |
| `ended_at` | `string \| null` | UTC timestamp when recording stopped |
| `duration_seconds` | `integer` | Total active duration in seconds |
| `formatted_duration` | `string` | Human-readable duration (e.g. `"1 hr 25 min"`) |
| `distance_miles` | `float` | Total distance in statute miles |
| `distance_nautical_miles` | `float` | Total distance in nautical miles |
| `distance_km` | `float` | Total distance in kilometers |
| `point_count` | `integer` | Total GPS points recorded |
| `max_speed_mph` | `float` | Peak speed in mph |
| `avg_speed_mph` | `float` | Average speed in mph |
| `start_location` | `object \| null` | First GPS point `{ latitude, longitude }` |
| `end_location` | `object \| null` | Latest/final GPS point `{ latitude, longitude }` |
| `preview_polyline` | `array` | Downsampled `[[lat, lng], ...]` for map overview rendering |
| `created_at` | `string (ISO-8601)` | Record creation timestamp |
| `updated_at` | `string (ISO-8601)` | Last update timestamp |

### GPS Point Fields

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Unique point record ID |
| `track_id` | `string` | Parent track session ID |
| `sequence` | `integer` | 1-indexed order along the path |
| `latitude` | `float` | GPS latitude (`-90.0` to `90.0`) |
| `longitude` | `float` | GPS longitude (`-180.0` to `180.0`) |
| `speed_mph` | `float \| null` | Ground speed in mph |
| `heading_degrees` | `float \| null` | Compass bearing (`0`–`360`) |
| `accuracy_meters` | `float \| null` | GPS horizontal accuracy |
| `altitude_meters` | `float \| null` | Altitude/elevation in meters |
| `recorded_at` | `string (ISO-8601)` | UTC timestamp of the GPS fix |

---

## 🔌 Full JavaScript Integration Example

```javascript
// ====== STEP 1: Sign In ======
const API_BASE = "http://YOUR_SERVER:7777/api/v1";

const signinRes = await fetch(`${API_BASE}/auth/signin`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    email: "x1@yopmail.com",
    password: "Secure123@",
    onesignal_id: "b3a4f890-1234-5678-9abc-def123456789"
  })
});
const { access_token } = await signinRes.json();
const AUTH = { "Authorization": `Bearer ${access_token}`, "Content-Type": "application/json" };


// ====== STEP 2: Start Track ======
const startRes = await fetch(`${API_BASE}/tracks/start`, {
  method: "POST",
  headers: AUTH,
  body: JSON.stringify({
    title: "Morning Offshore Run",
    activity_type: "boat",
    notes: "Heading to Fowey Rocks"
  })
});
const track = await startRes.json();
const trackId = track.id;
console.log("Track started:", trackId, "Status:", track.status);


// ====== STEP 3: Connect WebSocket & Stream Points ======
const ws = new WebSocket(
  `ws://YOUR_SERVER:7777/api/v1/ws/tracks/${trackId}?token=${access_token}`
);

ws.onopen = () => {
  console.log("WebSocket connected. Streaming GPS...");

  // Start sending GPS points (e.g., from device location API)
  navigator.geolocation.watchPosition((pos) => {
    ws.send(JSON.stringify({
      type: "point",
      latitude: pos.coords.latitude,
      longitude: pos.coords.longitude,
      speed_mph: (pos.coords.speed || 0) * 2.237, // m/s → mph
      heading_degrees: pos.coords.heading,
      accuracy_meters: pos.coords.accuracy,
      altitude_meters: pos.coords.altitude
    }));
  }, console.error, { enableHighAccuracy: true });
};

ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);

  switch (msg.event) {
    case "connected":
      console.log("✅ Connected to track:", msg.track_id);
      break;

    case "point_recorded":
      console.log(`📍 Point #${msg.sequence} | ${msg.total_distance_miles} mi | ${msg.formatted_duration}`);
      break;

    case "track_paused":
      console.log("⏸️ Track paused");
      break;

    case "track_resumed":
      console.log("▶️ Track resumed");
      break;

    case "track_stopped":
      console.log(`🏁 Track completed: ${msg.total_distance_miles} mi in ${msg.formatted_duration}`);
      break;

    case "error":
      console.error("❌ Error:", msg.detail);
      break;
  }
};


// ====== STEP 4: Pause / Resume (when user taps button) ======
function pauseTrack()  { ws.send(JSON.stringify({ type: "pause" })); }
function resumeTrack() { ws.send(JSON.stringify({ type: "resume" })); }


// ====== STEP 5: Stop Track ======
function stopTrack() {
  ws.send(JSON.stringify({
    type: "stop",
    title: "Morning Run - Completed",
    notes: "Great conditions, caught 3 snapper"
  }));
  // WebSocket will close after this
}


// ====== STEP 6: Retrieve Saved Track Later ======
async function getTrack(id) {
  const res = await fetch(`${API_BASE}/tracks/${id}?include_points=true`, {
    headers: AUTH
  });
  const data = await res.json();
  console.log("Track:", data.title, "| Points:", data.points.length);
  // Render data.points on map as breadcrumb polyline
  return data;
}


// ====== STEP 7: List All Completed Tracks ======
async function listTracks() {
  const res = await fetch(`${API_BASE}/tracks?status=completed&limit=20`, {
    headers: AUTH
  });
  const data = await res.json();
  console.log(`Found ${data.total_count} tracks`);
  data.tracks.forEach(t => {
    console.log(`  - ${t.title}: ${t.distance_miles} mi, ${t.formatted_duration}`);
  });
  return data;
}
```

---

> **📝 Notes for App Developer:**
> - All timestamps are **UTC ISO-8601** format.
> - WebSocket is the **primary** method for real-time tracking. Use HTTP `POST /point` only for offline buffered sync.
> - The `preview_polyline` field is a downsampled `[[lat, lng]]` array (max 500 points) for lightweight map rendering. Use the `points` array from `GET /tracks/{id}` for full-resolution path.
> - Speed values are in **mph** (miles per hour). Convert as needed for your UI.
> - Distance is provided in three units: `distance_miles`, `distance_nautical_miles`, `distance_km`.
> - Only one active (`recording`) track per user at a time. Use `replace_active: true` to auto-complete the old one.
