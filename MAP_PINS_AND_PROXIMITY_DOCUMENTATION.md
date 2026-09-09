# 📍 Map Pins, 12 Marine Categories & Quarter-Mile Proximity Alerts Documentation

This document provides complete technical specifications, architecture explanations, WebSocket protocols, and integration examples for the mobile and web application developers.

---

## 📑 Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [Exact Geospatial Constants & Math](#2-exact-geospatial-constants--math)
3. [The 12 Map Pin Categories](#3-the-12-map-pin-categories)
4. [Two-Way Proximity Detection Engine](#4-two-way-proximity-detection-engine)
5. [WebSocket Protocol (`/api/v1/ws/maps/pins`)](#5-websocket-protocol)
6. [HTTP REST Location Tracking API](#6-http-rest-location-tracking-api)
7. [Map Pin CRUD & Community Verification](#7-map-pin-crud--community-verification)
8. [Background & Offline Push Notifications](#8-background--offline-push-notifications)
9. [Mobile Developer Integration Checklist](#9-mobile-developer-integration-checklist)

---

## 1. Architecture Overview

The proximity and hazard alerting system operates as a **two-way geospatial geofencing engine** powered by **MongoDB 2DSphere Spherical Indexing** and real-time **WebSockets**:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                               TWO-WAY PROXIMITY ENGINE                                 │
├────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│  CASE A: Pin-Centric Alert (New Pin Dropped)                                           │
│  User A drops a Pin ──────> Backend scans 'user_locations' within 0.25 miles (402.3m)  │
│                             └──> Dispatches real-time WebSocket alert to active users  │
│                             └──> Dispatches Push Notification to offline users         │
│                                                                                        │
│  CASE B: User-Centric Alert (Moving User Crosses Boundary)                             │
│  User B streams GPS ──────> Backend scans 'community_map_pins' within 0.25 miles ahead │
│                             └──> If hazard within 0.25 mi (and unnotified in last 15m) │
│                             └──> Dispatches real-time WebSocket alert / Push           │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Exact Geospatial Constants & Math

| Constant | Value | Description |
| :--- | :--- | :--- |
| **Detection Radius (Miles)** | `0.25 mi` | Exactly one quarter of a statute mile |
| **Detection Radius (Meters)** | `402.336 m` | `0.25 * 1609.344` meters |
| **Earth Radius (Spherical)** | `3958.7613 mi` | WGS84 great-circle model |
| **GeoJSON Format** | `[longitude, latitude]` | **MongoDB requirement**: Longitude ALWAYS comes first in arrays |
| **Alert Suppression Window** | `15 minutes` | Prevents spamming the user on repeated GPS ticks near the same pin |

---

## 3. The 12 Map Pin Categories

All map pins strictly belong to one of these 12 marine/boating categories:

```typescript
export type MapPinCategory =
  | 'hazard'
  | 'debris'
  | 'shallow_water'
  | 'disabled_boat'
  | 'accident'
  | 'diver_down'
  | 'drinking_water'
  | 'parking_full'
  | 'bait_fishing'
  | 'wildlife_officer'
  | 'police'
  | 'coast_guard';
```

### Category Metadata Reference
| Category Key | Label | Icon Identifier | Description |
| :--- | :--- | :--- | :--- |
| `hazard` | Hazard | `hazard_icon` | Navigation hazard or obstruction in water/road |
| `debris` | Debris | `debris_icon` | Floating debris, logs, or trash in the water |
| `shallow_water` | Shallow Water | `shallow_water_icon` | Low depth, sandbars, or shallow water hazard |
| `disabled_boat` | Disabled Boat | `disabled_boat_icon` | Vessel in distress, broken down, or adrift |
| `accident` | Accident | `accident_icon` | Boating accident or collision reported |
| `diver_down` | Diver Down | `diver_down_icon` | Divers or swimmers in the water nearby |
| `drinking_water` | Drinking Water | `water_icon` | Fresh potable drinking water refill station |
| `parking_full` | Parking Full | `parking_icon` | Boat ramp or marina vehicle/trailer parking full |
| `bait_fishing` | Bait & Fishing | `bait_fishing_icon` | Live bait spot or active fishing hotspot |
| `wildlife_officer` | Wildlife Officer | `wildlife_officer_icon` | Wildlife officer / fish & game patrol in area |
| `police` | Police | `police_icon` | Marine police patrol or speed enforcement |
| `coast_guard` | Coast Guard | `coast_guard_icon` | Coast Guard vessel, station, or inspection |

---

## 4. Two-Way Proximity Detection Engine

### Case A: When a Pin is Dropped
1. An angler drops a pin via `POST /api/v1/maps/pins`.
2. The server queries `user_locations` collection using `$near`:
   ```json
   {
     "location": {
       "$near": {
         "$geometry": { "type": "Point", "coordinates": [longitude, latitude] },
         "$maxDistance": 402.336
       }
     },
     "user_id": { "$ne": "<REPORTER_ID>" },
     "updated_at": { "$gte": "<ACTIVE_IN_LAST_3_HOURS>" }
   }
   ```
3. For every angler within 402.3m:
   - **If Online (WebSocket open)**: Pushes `hazard_proximity_alert` frame instantly.
   - **If Background / Offline**: Dispatches high-priority push notification.

### Case B: When a Moving User Enters the Range
1. As the user moves, the app streams GPS coordinates via WebSocket (`location_update`) or HTTP (`POST /api/v1/maps/locations/me`).
2. The server updates the user's GPS in MongoDB and executes `$nearSphere` on `community_map_pins`:
   ```json
   {
     "location": {
       "$nearSphere": {
         "$geometry": { "type": "Point", "coordinates": [longitude, latitude] },
         "$maxDistance": 402.336
       }
     },
     "expires_at": { "$gt": "<NOW>" },
     "user_id": { "$ne": "<CURRENT_USER_ID>" }
   }
   ```
3. If an active pin is detected ahead:
   - **Anti-Spam Filter**: Checks `_RECENT_USER_PIN_ALERTS[user_id:pin_id]`. If alerted within the last **15 minutes**, it is suppressed.
   - If not yet alerted, emits the `hazard_proximity_alert` WebSocket frame and push notification.

---

## 5. WebSocket Protocol

### 5.1 Connection Setup
* **URL**: `ws://<HOST>:7777/api/v1/ws/maps/pins?token=YOUR_JWT_ACCESS_TOKEN`
* **Query Parameter**: `token` (Mandatory JWT Access Token)
* **Initial Server Response**:
  ```json
  {
    "event": "connected",
    "room_id": "map_pins",
    "message": "Connected to real-time map pins room. Send {'type': 'location_update', 'latitude': float, 'longitude': float} to update your GPS live position."
  }
  ```

### 5.2 Keep-Alive (Heartbeat)
Send a plain text string:
* **Client sends**: `"ping"`
* **Server replies**: `"pong"`  
*(Send every 30 seconds to prevent NAT/proxy timeouts)*

### 5.3 Client-to-Server: Stream GPS Location
Send a JSON string message whenever the device location changes:
```json
{
  "type": "location_update",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 18.5,
  "heading_degrees": 210.0,
  "accuracy_meters": 4.5
}
```
* **Server Response**:
  ```json
  {
    "event": "location_updated",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "updated_at": "2026-09-09T11:45:00.000Z"
  }
  ```

### 5.4 Server-to-Client: Proximity Hazard Alert Frame
Received when approaching a hazard or when a hazard is dropped nearby:
```json
{
  "event": "hazard_proximity_alert",
  "distance_miles": 0.18,
  "distance_meters": 290.0,
  "pin": {
    "id": "6aa0f1adeae943b6280f5621",
    "user_id": "64f8a9e102f4a56c7d8e9f01",
    "title": "Submerged Shallow Sandbar",
    "category": "shallow_water",
    "description": "Depth under 3 feet at low tide.",
    "latitude": 25.7620,
    "longitude": -80.1920,
    "address": "Biscayne Bay South Channel",
    "expires_at": "2026-09-09T12:45:00.000Z",
    "is_my_pin": false,
    "created_at": "2026-09-09T11:45:00.000Z"
  }
}
```

### 5.5 Server-to-Client: New Pin Dropped Broadcast
Received by all connected clients in the room:
```json
{
  "event": "new_map_pin",
  "pin": {
    "id": "6aa0f1adeae943b6280f5621",
    "user_id": "64f8a9e102f4a56c7d8e9f01",
    "title": "Floating Debris / Logs",
    "category": "debris",
    "latitude": 25.7620,
    "longitude": -80.1920,
    "expires_at": "2026-09-09T12:45:00.000Z",
    "created_at": "2026-09-09T11:45:00.000Z"
  }
}
```

### 5.6 Server-to-Client: Pin Deleted / Removed Broadcast
Received when a pin expires, is deleted by creator/admin, or **auto-removed by 3 false community votes**:
```json
{
  "event": "pin_deleted",
  "pin_id": "6aa0f1adeae943b6280f5621",
  "reason": "removed_by_community_reports"
}
```

---

## 6. HTTP REST Location Tracking API

If the app cannot maintain a continuous WebSocket connection in the background, send periodic GPS updates via HTTP:

### `POST` `/api/v1/maps/locations/me`
* **Headers**: `Authorization: Bearer <JWT_ACCESS_TOKEN>`
* **Content-Type**: `application/json`
* **Request Body**:
  ```json
  {
    "latitude": 25.7617,
    "longitude": -80.1918,
    "speed_mph": 18.5,
    "heading_degrees": 210.0,
    "accuracy_meters": 4.5
  }
  ```
* **Response `200 OK`**:
  ```json
  {
    "user_id": "64f8a9e102f4a56c7d8e9f01",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "speed_mph": 18.5,
    "heading_degrees": 210.0,
    "accuracy_meters": 4.5,
    "updated_at": "2026-09-09T11:45:00.000Z",
    "message": "Location updated successfully."
  }
  ```

---

## 7. Map Pin CRUD & Community Verification

### 7.1 Drop / Report Community Pin
* **`POST` `/api/v1/maps/pins`**
* **Headers**: `Authorization: Bearer <TOKEN>`
* **Request Body**:
  ```json
  {
    "title": "Low Water Depth Ahead",
    "category": "shallow_water",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "description": "Sandbar extending into marked channel",
    "address": "Biscayne Bay Channel Marker 4",
    "expires_in_hours": 2
  }
  ```
* **Response `201 Created`**:
  ```json
  {
    "id": "6aa0f1adeae943b6280f5621",
    "user_id": "64f8a9e102f4a56c7d8e9f01",
    "title": "Low Water Depth Ahead",
    "category": "shallow_water",
    "description": "Sandbar extending into marked channel",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "address": "Biscayne Bay Channel Marker 4",
    "expires_at": "2026-09-09T13:45:00.000Z",
    "is_my_pin": true,
    "correct_votes_count": 0,
    "incorrect_votes_count": 0,
    "comments_count": 0,
    "user_vote": null,
    "created_at": "2026-09-09T11:45:00.000Z"
  }
  ```

---

### 7.2 Community Verification: Vote & Comment on a Pin
Any user can submit whether a pin report is correct or false.

> 🚨 **Critical Rule**: If **three distinct users** vote `is_correct: false`, the pin is **permanently deleted from the database** and a `pin_deleted` broadcast is emitted to all users.

* **`POST` `/api/v1/maps/pins/{pin_id}/comments`**
* **Headers**: `Authorization: Bearer <TOKEN>`
* **Request Body**:
  ```json
  {
    "is_correct": false,
    "comment": "Dredging completed, sandbar is completely gone."
  }
  ```

#### Response when `< 3` false votes:
```json
{
  "pin_id": "6aa0f1adeae943b6280f5621",
  "user_id": "64f8a9e102f4a56c7d8e9f02",
  "username": "@captain_mike",
  "is_correct": false,
  "comment": "Dredging completed, sandbar is completely gone.",
  "correct_votes_count": 1,
  "incorrect_votes_count": 2,
  "pin_removed": false,
  "message": "Verification submitted successfully."
}
```

#### Response when the 3rd false vote is submitted:
```json
{
  "pin_id": "6aa0f1adeae943b6280f5621",
  "user_id": "64f8a9e102f4a56c7d8e9f04",
  "username": "@salty_dog",
  "is_correct": false,
  "comment": "False report, channel is deep.",
  "correct_votes_count": 1,
  "incorrect_votes_count": 3,
  "pin_removed": true,
  "message": "Verification submitted. The pin received 3 false reports and has been removed from the map."
}
```

---

### 7.3 Get Pin Comments & Verification History
* **`GET` `/api/v1/maps/pins/{pin_id}/comments?page=1&size=20`**
* **Response `200 OK`**:
  ```json
  {
    "items": [
      {
        "id": "6aa0f1adeae943b6280f5699",
        "pin_id": "6aa0f1adeae943b6280f5621",
        "user_id": "64f8a9e102f4a56c7d8e9f02",
        "username": "@captain_mike",
        "profile_picture": "https://bucket.s3.amazonaws.com/users/pfp.jpg",
        "is_correct": false,
        "comment": "Dredging completed, sandbar is completely gone.",
        "created_at": "2026-09-09T11:50:00.000Z"
      }
    ],
    "total": 1,
    "correct_votes_count": 0,
    "incorrect_votes_count": 1,
    "pin_removed": false
  }
  ```

---

## 8. Background & Offline Push Notifications

When an angler is not connected to the WebSocket (app in background or phone locked), the backend dispatches a push notification via **OneSignal / Firebase Cloud Messaging (FCM)**:

* **Notification Title**: `⚠️ Shallow Water Alert Ahead!`
* **Notification Body**: `Caution: 'Low Water Depth Ahead' is 0.18 mi ahead of your current location.`
* **Additional Data Payload (`data`)**:
  ```json
  {
    "notification_type": "SYSTEM",
    "target_id": "6aa0f1adeae943b6280f5621",
    "sender_id": "64f8a9e102f4a56c7d8e9f01"
  }
  ```
* **App Deep-Linking Behavior**:
  When user taps the notification:
  1. Parse `target_id` (the `pin_id`).
  2. Navigate to Map view.
  3. Fetch `GET /api/v1/maps/pins/{target_id}`.
  4. Pan and center camera on the pin coordinates and show detail popup.

---

## 9. Mobile Developer Integration Checklist

### 1. Map View Lifecycle
- [ ] Connect to WebSocket `ws://<HOST>:7777/api/v1/ws/maps/pins?token=<TOKEN>` upon mounting map screen.
- [ ] Implement `ping` / `pong` heartbeat timer every 30 seconds.
- [ ] Reconnect automatically with exponential backoff on disconnect.

### 2. Location Tracking
- [ ] Request `ACCESS_FINE_LOCATION` (Android) / `NSLocationWhenInUseUsageDescription` (iOS).
- [ ] Send `location_update` WebSocket frame every 5–10 seconds when moving.
- [ ] Fall back to HTTP `POST /api/v1/maps/locations/me` if WebSocket is unavailable.

### 3. Proximity Hazard Alert Handling
- [ ] Listen for `"event": "hazard_proximity_alert"` on WebSocket.
- [ ] Display an audio/haptic heads-up notification card with distance and category icon.
- [ ] Highlight the hazard pin on the map.

### 4. Community Verification UI
- [ ] On pin detail sheet, display:
  - Total correct votes (`correct_votes_count`)
  - Total false reports (`incorrect_votes_count` / `3`)
  - Two buttons: **"Yes, Still Here"** (`is_correct: true`) and **"No, False / Cleared"** (`is_correct: false`)
- [ ] Call `POST /api/v1/maps/pins/{pin_id}/comments`.
- [ ] If response has `pin_removed: true`, immediately remove the pin marker from the map canvas and show a toast: *"Pin removed due to 3 community reports"*.
