# Community Map Pins — WebSocket & API Integration Guide

> **Audience**: Mobile App Developers (iOS / Android / Flutter / React Native)
> **Backend Version**: v1
> **Base HTTP URL**: `http://<backend-host>:7777/api/v1`
> **Base WebSocket URL**: `ws://<backend-host>:7777/api/v1/ws`

---

## Table of Contents

1. [Overview & Architecture](#1-overview--architecture)
2. [WebSocket Connection & Authentication](#2-websocket-connection--authentication)
3. [Client → Server (Emitting Events)](#3-client--server-emitting-events)
4. [Server → Client (Listening for Events)](#4-server--client-listening-for-events)
5. [End-to-End Pin Lifecycle](#5-end-to-end-pin-lifecycle)
6. [REST API Endpoints](#6-rest-api-endpoints)
7. [Proximity Push Notifications](#7-proximity-push-notifications)
8. [Server Console Log Reference](#8-server-console-log-reference)
9. [Code Examples (Flutter / JavaScript)](#9-code-examples-flutter--javascript)

---

## 1. Overview & Architecture

Community Map Pins let users report live hazards, patrol sightings, and points of interest on the map in real time.

### Key Characteristics

| Property | Value |
| :--- | :--- |
| Default pin lifespan | **20 minutes** (configurable via `expires_in_minutes` or `expires_in_hours`) |
| WebSocket room name | `map_pins` |
| Proximity alert radius | **0.25 miles (402.3 meters)** |
| Auto-removal threshold | **3 false reports** from distinct users |

### Supported Pin Categories

| Category | Description |
| :--- | :--- |
| `hazard` | General underwater obstruction or hazard |
| `debris` | Floating debris or obstacles |
| `shallow_water` | Shallow reef or low-depth warning |
| `disabled_boat` | Disabled or stranded vessel |
| `accident` | Marine accident or collision |
| `diver_down` | Diver-down flag area |
| `drinking_water` | Fresh water station |
| `parking_full` | Full parking lot |
| `bait_fishing` | Bait fishing spot |
| `wildlife_officer` | Fish & Game warden sighting |
| `police` | Marine police or patrol vessel |
| `coast_guard` | USCG vessel or inspection point |

### Delivery Strategy

| User State | Delivery Method |
| :--- | :--- |
| Online, connected to `map_pins` room | WebSocket broadcast (`new_map_pin`, `pin_deleted`, etc.) |
| Online, within 402m of new pin | Personal WebSocket event (`hazard_proximity_alert`) |
| Background / Offline, within 402m | Push Notification (OneSignal / FCM) |

---

## 2. WebSocket Connection & Authentication

### Connection URL

```
ws://<backend-host>:7777/api/v1/ws/maps/pins?token=YOUR_JWT_ACCESS_TOKEN
```

Pass the JWT access token as a query parameter. The server validates the token, joins the client to the `map_pins` room, and sends a confirmation event.

### Connection Confirmation (Server → Client)

Upon successful connection, the server emits:

```json
{
  "event": "connected",
  "room_id": "map_pins",
  "message": "Connected to real-time map pins room. Send {'type': 'location_update', 'latitude': float, 'longitude': float} to update your GPS live position."
}
```

### Heartbeat (Keep-Alive)

To prevent the socket from timing out on mobile networks, send a plain text `"ping"` every **30 seconds**.

| Direction | Payload |
| :--- | :--- |
| Client → Server | `"ping"` (plain text) |
| Server → Client | `"pong"` (plain text) |

---

## 3. Client → Server (Emitting Events)

These are the events the mobile app **sends** to the server over WebSocket.

### 3.1 `location_update`

Send this when the user's GPS position changes or on a regular timer (every 5–10 seconds). The server uses this to detect nearby hazards and trigger proximity alerts.

**Payload:**

```json
{
  "type": "location_update",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 18.5,
  "heading_degrees": 145.0,
  "accuracy_meters": 4.5
}
```

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `type` | string | Yes | Must be `"location_update"` |
| `latitude` | float | Yes | GPS latitude (`-90.0` to `90.0`) |
| `longitude` | float | Yes | GPS longitude (`-180.0` to `180.0`) |
| `speed_mph` | float | No | Ground speed in miles per hour |
| `heading_degrees` | float | No | Compass bearing (`0.0` to `360.0`) |
| `accuracy_meters` | float | No | GPS horizontal accuracy in meters |

**Server Acknowledgement:**

```json
{
  "event": "location_updated",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "updated_at": "2026-09-24T10:19:55.123000Z"
}
```

---

## 4. Server → Client (Listening for Events)

These are the events the mobile app **receives** from the server. Register listeners for each event type.

### 4.1 `new_map_pin`

**Trigger**: A user creates a new map pin.
**Scope**: Broadcast to **all** users connected to the `map_pins` room.

```json
{
  "event": "new_map_pin",
  "pin": {
    "id": "6ab4eb69b9b95effdcbd915f",
    "user_id": "6a6edb134db9b6b7b33c274b",
    "title": "Police Speed Check Ahead",
    "category": "police",
    "description": "Marine patrol monitoring speed near boat ramp",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "address": "100 Ocean Drive, Miami, FL",
    "expires_at": "2026-09-24T10:20:41.621000Z",
    "created_at": "2026-09-24T10:19:41.621000Z"
  }
}
```

**Required UI Action**: Immediately add a marker to the map without calling any REST API.

---

### 4.2 `hazard_proximity_alert`

**Trigger**: A new pin is dropped within 0.25 miles of the user, OR the user moves into range of an existing pin.
**Scope**: Sent **personally** to the affected user only.

```json
{
  "event": "hazard_proximity_alert",
  "distance_miles": 0.15,
  "distance_meters": 241,
  "pin": {
    "id": "6ab4eb69b9b95effdcbd915f",
    "user_id": "6a6edb134db9b6b7b33c274b",
    "title": "Police Speed Check Ahead",
    "category": "police",
    "description": "Marine patrol monitoring speed near boat ramp",
    "latitude": 25.7617,
    "longitude": -80.1918,
    "address": "100 Ocean Drive, Miami, FL",
    "expires_at": "2026-09-24T10:20:41.621000Z",
    "is_my_pin": false,
    "created_at": "2026-09-24T10:19:41.621000Z"
  }
}
```

**Required UI Action**: Display an alert banner or modal (e.g. *"Police Alert Ahead! 241m away"*). Optionally trigger vibration or a warning sound.

---

### 4.3 `pin_deleted`

**Trigger**: A pin expires, is manually deleted by its creator, or is auto-removed after 3 false reports.
**Scope**: Broadcast to **all** users in the `map_pins` room.

```json
{
  "event": "pin_deleted",
  "pin_id": "6ab4eb69b9b95effdcbd915f",
  "reason": "expired"
}
```

| `reason` Value | Meaning |
| :--- | :--- |
| `"expired"` | Pin reached its expiration time |
| `"deleted_by_creator"` | Creator manually deleted the pin |
| `"removed_by_community_reports"` | 3 distinct users reported it as false |

**Required UI Action**: Remove the marker with matching `pin_id` from the map immediately.

---

### 4.4 `pin_vote_updated`

**Trigger**: A user submits a verification vote (correct or incorrect) on a pin.
**Scope**: Broadcast to **all** users in the `map_pins` room.

```json
{
  "event": "pin_vote_updated",
  "pin_id": "6ab4eb69b9b95effdcbd915f",
  "correct_votes_count": 4,
  "incorrect_votes_count": 1
}
```

**Required UI Action**: Update the vote count badge on the pin's callout or detail sheet.

---

### 4.5 `pin_comment_added`

**Trigger**: A user posts a comment on a pin.
**Scope**: Broadcast to **all** users in the `map_pins` room.

```json
{
  "event": "pin_comment_added",
  "pin_id": "6ab4eb69b9b95effdcbd915f",
  "comments_count": 3,
  "comment": {
    "id": "6ab4f012b9b95effdcbd916a",
    "user_id": "6a6edb134db9b6b7b33c274b",
    "user_name": "Captain Dave",
    "content": "Still here near the north dock.",
    "created_at": "2026-09-24T10:20:00.000000Z"
  }
}
```

**Required UI Action**: Update the comments count and append the new comment if the detail view is open.

---

### 4.6 `error`

**Trigger**: Server encountered an error processing a client message (e.g. missing coordinates).
**Scope**: Sent **personally** to the affected user only.

```json
{
  "event": "error",
  "detail": "latitude and longitude required for location_update."
}
```

---

## 5. End-to-End Pin Lifecycle

```
 User A (Creator)                   Backend Server               User B (On Map)         User C (Within 402m)
       │                                │                              │                       │
 1. POST /api/v1/maps/pins              │                              │                       │
       ├───────────────────────────────>│                              │                       │
 2. 201 Created (HTTP Response)         │                              │                       │
       │<───────────────────────────────┤                              │                       │
       │                                │                              │                       │
       │                                ├── 3. Emit: new_map_pin ─────>│                       │
       │                                │   (Add marker to map)        │                       │
       │                                │                                                      │
       │                                ├── 4. Emit: hazard_proximity_alert ──────────────────>│
       │                                │   (Show warning alert)                               │
       │                                │                                                      │
       │                                ├── 5. Push Notification (OneSignal/FCM) ─────────────>│
       │                                │   (For background / locked devices)                  │
       │                                │                                                      │
       │                         [Pin Expires (1 min)]                                         │
       │                                │                                                      │
       │                                ├── 6. Emit: pin_deleted (reason: expired) ───────────>│
       │                                ├── 6. Emit: pin_deleted (reason: expired) ───────────>│
       │                                │   (Remove marker from map)                           │
```

---

## 6. REST API Endpoints

All endpoints require `Authorization: Bearer <JWT_TOKEN>` header.

### 6.1 Create Pin

**`POST /api/v1/maps/pins`**

```json
{
  "title": "Police Speed Check Ahead",
  "category": "police",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "description": "Marine police patrol near boat ramp",
  "address": "100 Ocean Drive, Miami, FL",
  "expires_in_minutes": 20
}
```

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `title` | string | Yes | Pin title or report label |
| `category` | string | Yes | One of the supported [pin categories](#supported-pin-categories) |
| `latitude` | float | Yes | Latitude coordinate |
| `longitude` | float | Yes | Longitude coordinate |
| `description` | string | No | Additional report details |
| `address` | string | No | Street address or location name |
| `expires_in_minutes` | int | No | Expiration time in minutes (default: `20`) |
| `expires_in_hours` | int | No | Expiration time in hours (used only if `expires_in_minutes` is `null`) |

**Response `201 Created`:**

```json
{
  "id": "6ab4eb69b9b95effdcbd915f",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "title": "Police Speed Check Ahead",
  "category": "police",
  "description": "Marine police patrol near boat ramp",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "expires_at": "2026-09-24T10:20:41.621000Z",
  "is_my_pin": true,
  "correct_votes_count": 0,
  "incorrect_votes_count": 0,
  "comments_count": 0,
  "user_vote": null,
  "created_at": "2026-09-24T10:19:41.621000Z"
}
```

**Side Effects:**
- Emits `new_map_pin` to all users in the `map_pins` WebSocket room.
- Emits `hazard_proximity_alert` to users within 402m.
- Sends push notification to background/offline users within 402m.

---

### 6.2 Get Active Pins

**`GET /api/v1/maps/pins`**

| Parameter | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `min_lat` | float | Conditional | Bounding box minimum latitude |
| `min_lng` | float | Conditional | Bounding box minimum longitude |
| `max_lat` | float | Conditional | Bounding box maximum latitude |
| `max_lng` | float | Conditional | Bounding box maximum longitude |
| `lat` | float | Conditional | Center latitude for radius query |
| `lng` | float | Conditional | Center longitude for radius query |
| `radius_miles` | float | Conditional | Radius in miles (`0.1` – `500.0`) |
| `category` | string | No | Filter by pin category |
| `page` | int | No | Page number (default: `1`) |
| `size` | int | No | Page size (default: `20`, max: `100`) |
| `offset` | int | No | Pagination offset (alternative to `page`) |

Use **either** bounding box params (`min_lat`, `min_lng`, `max_lat`, `max_lng`) **or** radius params (`lat`, `lng`, `radius_miles`).

---

### 6.3 Get Pin Details

**`GET /api/v1/maps/pins/{pin_id}`**

Returns the full details of a single pin.

---

### 6.4 Verify / Comment on a Pin

**`POST /api/v1/maps/pins/{pin_id}/comments`**

```json
{
  "is_correct": true,
  "comment": "Confirmed, still there near the north dock."
}
```

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `is_correct` | boolean | Yes | `true` = pin is correct, `false` = pin is incorrect |
| `comment` | string | No | Optional text comment |

**Side Effects:**
- Emits `pin_vote_updated` to all users in the `map_pins` room.
- Emits `pin_comment_added` to all users in the `map_pins` room.
- If **3 distinct users** vote `is_correct = false`, the pin is automatically deleted and `pin_deleted` is emitted with `reason: "removed_by_community_reports"`.

---

### 6.5 Get Pin Comments

**`GET /api/v1/maps/pins/{pin_id}/comments`**

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | int | `1` | Page number |
| `size` | int | `20` | Page size (max: `100`) |

---

### 6.6 Delete Pin

**`DELETE /api/v1/maps/pins/{pin_id}`**

Only the pin creator or an admin can delete a pin.

**Side Effects:**
- Emits `pin_deleted` to all users in the `map_pins` room.

---

## 7. Proximity Push Notifications

When a pin is dropped within 0.25 miles (402.3m) of a user whose app is in the background or phone is locked, a push notification is sent.

**Notification Content:**

| Field | Example |
| :--- | :--- |
| Title | `Police Alert Ahead!` |
| Body | `A 'Police Speed Check Ahead' report was dropped 0.15 mi from your location.` |

**Data Payload:**

```json
{
  "type": "MAP_PIN_HAZARD",
  "pin_id": "6ab4eb69b9b95effdcbd915f",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "category": "police"
}
```

**Tap Handling:** Deep-link to the map screen centered on the pin coordinates `(latitude, longitude)`.

---

## 8. Server Console Log Reference

These are the log messages the backend server prints to the console for debugging and monitoring.

### Connection & Heartbeat Logs

| Log Message | Meaning |
| :--- | :--- |
| `[Map Socket] Connected: user={id} joined room 'map_pins'` | User successfully connected to the WebSocket room |
| `[Map Socket] Heartbeat: ping/pong from user={id}` | Heartbeat keep-alive received |
| `[Map Socket] Disconnected: user={id} left room 'map_pins'` | User disconnected from the room |
| `[Map Socket] Error: unexpected failure for user={id} \| {error}` | Unexpected WebSocket error |

### Message Receive Logs (Client → Server)

| Log Message | Meaning |
| :--- | :--- |
| `[Map Socket] Received 'location_update' from user={id} \| lat=..., lng=...` | Server received a GPS location update |
| `[Map Socket] Emitted 'location_updated' to user={id}` | Server acknowledged the location update |
| `[Map Socket] Error: 'location_update' failed for user={id} \| {error}` | Location update processing failed |
| `[Map Socket] Warning: 'location_update' missing coordinates from user={id}` | Client sent location_update without lat/lng |

### Pin Lifecycle Logs

| Log Message | Meaning |
| :--- | :--- |
| `[Map Pin] Created: pin_id={id}, category=..., title=..., user=...` | New pin inserted into database |
| `[Map Pin] Emitting 'new_map_pin': pin_id={id} \| room='map_pins' has N listener(s) \| listener_ids=[...]` | About to broadcast new pin to listeners |
| `[Map Pin] Emitted 'new_map_pin': pin_id={id} \| delivered to N listener(s)` | Broadcast completed successfully |
| `[Map Pin] Error: failed to emit 'new_map_pin' for pin_id={id}` | Broadcast failed |

### Expiration & Cleanup Logs

| Log Message | Meaning |
| :--- | :--- |
| `[Map Pin] Expired: pin_id={id} deleted after Ns` | Pin expired and was deleted by the scheduled timer |
| `[Map Pin] Emitted 'pin_deleted' (reason=expired): pin_id={id}` | Expiration broadcast sent to all listeners |
| `[Map Pin] Cleanup: expired pin deleted, pin_id={id}` | Background cleanup worker deleted an expired pin |
| `[Map Pin] Cleanup complete: N expired pin(s) removed` | Cleanup sweep summary |

### User Action Logs

| Log Message | Meaning |
| :--- | :--- |
| `[Map Pin] Deleted: pin_id={id} manually removed by user={id}` | Creator or admin manually deleted a pin |
| `[Map Pin] Voted: pin_id={id}, user={id} (@username), is_correct=..., comment='...'` | User submitted a verification vote |
| `[Map Pin] Auto-removed: pin_id={id} received 3 false reports \| correct=N, incorrect=N` | Pin auto-deleted after 3 false community reports |

---

## 9. Code Examples (Flutter / JavaScript)

### Flutter (Dart)

```dart
import 'dart:convert';
import 'dart:async';
import 'package:web_socket_channel/io.dart';

class MapPinsWebSocketService {
  IOWebSocketChannel? _channel;
  Timer? _heartbeatTimer;

  void connect(String token) {
    final uri = Uri.parse('ws://YOUR_HOST:7777/api/v1/ws/maps/pins?token=$token');
    _channel = IOWebSocketChannel.connect(uri);

    // Start heartbeat every 30 seconds
    _heartbeatTimer = Timer.periodic(Duration(seconds: 30), (_) {
      _channel?.sink.add('ping');
    });

    _channel!.stream.listen((message) {
      // Handle heartbeat response
      if (message == 'pong') return;

      final data = jsonDecode(message);
      final event = data['event'];

      switch (event) {
        case 'connected':
          print('Connected to map_pins room');
          break;

        case 'new_map_pin':
          final pin = data['pin'];
          // Add a new marker to the map at pin['latitude'], pin['longitude']
          break;

        case 'hazard_proximity_alert':
          final distMeters = data['distance_meters'];
          final pin = data['pin'];
          // Show alert: "${pin['title']} is ${distMeters}m away!"
          break;

        case 'pin_deleted':
          final pinId = data['pin_id'];
          final reason = data['reason'];
          // Remove the marker with this pinId from the map
          break;

        case 'pin_vote_updated':
          final pinId = data['pin_id'];
          final correctCount = data['correct_votes_count'];
          final incorrectCount = data['incorrect_votes_count'];
          // Update the vote badge on the pin
          break;

        case 'pin_comment_added':
          final pinId = data['pin_id'];
          final comment = data['comment'];
          // Append comment to the pin's detail view
          break;

        case 'location_updated':
          // Server acknowledged the GPS update
          break;

        case 'error':
          print('Server error: ${data['detail']}');
          break;
      }
    });
  }

  /// Send live GPS position to the server
  void updateLocation({
    required double lat,
    required double lng,
    double? speed,
    double? heading,
    double? accuracy,
  }) {
    final payload = {
      'type': 'location_update',
      'latitude': lat,
      'longitude': lng,
      if (speed != null) 'speed_mph': speed,
      if (heading != null) 'heading_degrees': heading,
      if (accuracy != null) 'accuracy_meters': accuracy,
    };
    _channel?.sink.add(jsonEncode(payload));
  }

  void disconnect() {
    _heartbeatTimer?.cancel();
    _channel?.sink.close();
  }
}
```

### JavaScript (React Native / Web)

```javascript
class MapPinsWebSocket {
  constructor(token) {
    this.token = token;
    this.ws = null;
    this.heartbeatInterval = null;
  }

  connect() {
    this.ws = new WebSocket(
      `ws://YOUR_HOST:7777/api/v1/ws/maps/pins?token=${this.token}`
    );

    this.ws.onopen = () => {
      console.log('Connected to map_pins room');

      // Start heartbeat every 30 seconds
      this.heartbeatInterval = setInterval(() => {
        this.ws.send('ping');
      }, 30000);
    };

    this.ws.onmessage = (event) => {
      // Handle heartbeat response
      if (event.data === 'pong') return;

      const data = JSON.parse(event.data);

      switch (data.event) {
        case 'connected':
          console.log('Joined room:', data.room_id);
          break;

        case 'new_map_pin':
          // Add marker to map
          this.onNewPin(data.pin);
          break;

        case 'hazard_proximity_alert':
          // Show proximity warning
          this.onProximityAlert(data.pin, data.distance_meters);
          break;

        case 'pin_deleted':
          // Remove marker from map
          this.onPinDeleted(data.pin_id, data.reason);
          break;

        case 'pin_vote_updated':
          // Update vote counts
          this.onVoteUpdated(data.pin_id, data.correct_votes_count, data.incorrect_votes_count);
          break;

        case 'pin_comment_added':
          // Append new comment
          this.onCommentAdded(data.pin_id, data.comment);
          break;

        case 'location_updated':
          // GPS position acknowledged
          break;

        case 'error':
          console.error('Server error:', data.detail);
          break;
      }
    };

    this.ws.onclose = () => {
      clearInterval(this.heartbeatInterval);
      console.log('Disconnected from map_pins room');
    };
  }

  /** Send live GPS position to the server */
  updateLocation(lat, lng, speed = null, heading = null, accuracy = null) {
    const payload = {
      type: 'location_update',
      latitude: lat,
      longitude: lng,
      ...(speed !== null && { speed_mph: speed }),
      ...(heading !== null && { heading_degrees: heading }),
      ...(accuracy !== null && { accuracy_meters: accuracy }),
    };
    this.ws.send(JSON.stringify(payload));
  }

  disconnect() {
    clearInterval(this.heartbeatInterval);
    this.ws?.close();
  }

  // Override these in your app
  onNewPin(pin) {}
  onProximityAlert(pin, distanceMeters) {}
  onPinDeleted(pinId, reason) {}
  onVoteUpdated(pinId, correctCount, incorrectCount) {}
  onCommentAdded(pinId, comment) {}
}
```
