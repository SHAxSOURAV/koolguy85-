# Real-Time WebSocket API Guide: Unread Notifications & Unread Messages Counters

> **Target Audience:** Mobile App Developers (Flutter / React Native / iOS Swift / Android Kotlin)  
> **Backend Base URL:** `http://localhost:7777` (Local Dev) / `http://16.16.106.222:7777` (Production EC2)  
> **WebSocket Protocol:** `ws://` (or `wss://` when behind SSL/TLS reverse proxy)  
> **Authentication:** Bearer JWT Access Token passed as `?token=<access_token>` in the WebSocket handshake URL.

---

## 1. Executive Summary & Architecture

The mobile app requires real-time badge updates for:
1. **Top Bar Bell Icon:** Unread bell notifications (`unread_notification_count`).
2. **Bottom Nav / Chat Tab:** Unread direct messages (`unread_message_count` and `unread_conversations_count`).

Instead of inefficient HTTP polling every few seconds, the backend provides **real-time push events via WebSocket**. Whenever an action occurs anywhere across the platform (such as receiving a chat message, reading a notification, deleting a message, or marking all as read), the backend **automatically pushes updated counts** to all active mobile sessions for that user.

```
       +-------------------------------------------------------------+
       |                         Mobile App                          |
       +-------------------------------------------------------------+
              |                                            ^
  1. Handshake with Token                                  |
     ws://.../ws/notifications?token=JWT                   | 3. Instant Push of Counters
              v                                            |    & Live Event Stream
       +-------------------------------------------------------------+
       |               FastAPI WebSocket Gateway                     |
       +-------------------------------------------------------------+
              |                                            ^
              v                                            |
       +-------------------------------------------------------------+
       |     MongoDB Collections (user_notifications, user_messages) |
       +-------------------------------------------------------------+
```

---

## 2. WebSocket Connection Endpoints

The app can connect to either of the following WebSocket endpoints. Both endpoints are fully instrumented to stream notification and message counters:

| Endpoint | Purpose | URL |
| :--- | :--- | :--- |
| **Notifications Stream** *(Recommended for Main App)* | Global in-app bell notifications, badges & live announcements | `ws://<host>:<port>/api/v1/ws/notifications?token=<JWT_TOKEN>` |
| **Chat Stream** *(Used in Chat UI)* | 1-on-1 direct chat, typing status, message receipts & badges | `ws://<host>:<port>/api/v1/ws/chat?token=<JWT_TOKEN>` |

### Authentication & Connection Handshake
- **Query Parameter:** `token` (Mandatory). Contains the standard user JWT access token obtained during login/refresh.
- **Unauthorized Handling:** If the token is missing, expired, or invalid, the WebSocket connection will be closed with HTTP status code `4003` (`Forbidden`).
- **Initial Connection Event:** Upon successful handshake, the server immediately sends a confirmation event, followed **immediately** by the current unread notifications and unread messages counters.

#### Example Server Handshake Response
```json
{
  "event": "connected",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "message": "Connected to notifications real-time WebSocket."
}
```

---

## 3. Server-Pushed Real-Time Events Specification

Every payload provides data both at the **root level** and nested inside a **`data` object**. This ensures seamless parsing whether your mobile framework models use flat classes or nested `data` wrappers.

---

### Event 1: `unread_notifications_count`

Sent immediately upon connecting, and pushed whenever notifications are received, marked read, or deleted.

#### When Does the Server Push This Event?
1. Client connects to `/ws/notifications`.
2. A new notification is generated (e.g. review prompt, trip update, mention, message preview).
3. The user marks a specific notification as read (`PUT /api/v1/notifications/{id}/read`).
4. The user marks all notifications as read (`PUT /api/v1/notifications/read-all`).
5. The user deletes a notification (`DELETE /api/v1/notifications/{id}`).
6. The client explicitly queries count over WebSocket (`{"type": "get_unread_notifications_count"}`).

#### JSON Payload Structure
```json
{
  "event": "unread_notifications_count",
  "have_unread_notifications": true,
  "unread_notification_count": 14,
  "data": {
    "have_unread_notifications": true,
    "unread_notification_count": 14
  }
}
```

#### Field Definitions & Supported Values
| Field | Type | Supported Values | Description |
| :--- | :--- | :--- | :--- |
| `event` | `string` | `"unread_notifications_count"` | Identifier of the WebSocket event. |
| `have_unread_notifications` | `boolean` | `true`, `false` | Convenience flag for rendering a red indicator dot without checking integers. `true` if `unread_notification_count > 0`. |
| `unread_notification_count` | `integer` | `0` to `999999` (non-negative integer) | Absolute count of unread bell notifications for this user. Shows `0` when all are read. Never `null`. |
| `data` | `object` | `{ "have_unread_notifications": bool, "unread_notification_count": int }` | Duplicate mirror of the fields for generic API response parsers. |

#### Zero-State Example (All Read)
```json
{
  "event": "unread_notifications_count",
  "have_unread_notifications": false,
  "unread_notification_count": 0,
  "data": {
    "have_unread_notifications": false,
    "unread_notification_count": 0
  }
}
```

---

### Event 2: `unread_messages_count`

Sent immediately upon connecting, and pushed whenever private chat messages arrive, are viewed, or are deleted.

#### When Does the Server Push This Event?
1. Client connects to `/ws/notifications` or `/ws/chat`.
2. A new direct chat message is sent to the authenticated user.
3. The authenticated user opens and views a chat conversation (`mark_conversation_seen`).
4. The authenticated user deletes a conversation or individual message.
5. The client explicitly queries count over WebSocket (`{"type": "get_unread_messages_count"}`).

#### JSON Payload Structure
```json
{
  "event": "unread_messages_count",
  "have_unread_messages": true,
  "unread_message_count": 5,
  "unread_conversations_count": 2,
  "data": {
    "have_unread_messages": true,
    "unread_message_count": 5,
    "unread_conversations_count": 2
  }
}
```

#### Field Definitions & Supported Values
| Field | Type | Supported Values | Description |
| :--- | :--- | :--- | :--- |
| `event` | `string` | `"unread_messages_count"` | Identifier of the WebSocket event. |
| `have_unread_messages` | `boolean` | `true`, `false` | Convenience flag. `true` when `unread_message_count > 0`. |
| `unread_message_count` | `integer` | `0` to `999999` (non-negative integer) | Total count of unread messages across all 1-on-1 chats combined. Never `null`. |
| `unread_conversations_count` | `integer` | `0` to `999999` (non-negative integer) | Total number of unique senders/conversations with at least 1 unread message. **Recommended for Bottom Navigation Chat badge.** |
| `data` | `object` | Mirror of above fields | Duplicate mirror for generic parser compatibility. |

#### Zero-State Example (No Unread Messages)
```json
{
  "event": "unread_messages_count",
  "have_unread_messages": false,
  "unread_message_count": 0,
  "unread_conversations_count": 0,
  "data": {
    "have_unread_messages": false,
    "unread_message_count": 0,
    "unread_conversations_count": 0
  }
}
```

---

### Event 3: `unread_counts` (Consolidated)

Dispatched when requesting a unified synchronization of both counters simultaneously.

#### JSON Payload Structure
```json
{
  "event": "unread_counts",
  "notifications": {
    "have_unread_notifications": true,
    "unread_notification_count": 14
  },
  "messages": {
    "have_unread_messages": true,
    "unread_message_count": 1,
    "unread_conversations_count": 1
  },
  "data": {
    "notifications": {
      "have_unread_notifications": true,
      "unread_notification_count": 14
    },
    "messages": {
      "have_unread_messages": true,
      "unread_message_count": 1,
      "unread_conversations_count": 1
    }
  }
}
```

---

## 4. Client-to-Server Messages (On-Demand Triggers)

The mobile client can send JSON messages or text frames over the open WebSocket at any time:

### A. Request Latest Notifications Count
Send this message if the screen comes to the foreground and you wish to verify count:
```json
{
  "type": "get_unread_notifications_count"
}
```
*Server replies with event: `unread_notifications_count`.*

### B. Request Latest Messages Count
Send this message to request the latest unread message metrics:
```json
{
  "type": "get_unread_messages_count"
}
```
*Server replies with event: `unread_messages_count`.*

### C. Request Consolidated Count Sync
```json
{
  "type": "get_unread_counts"
}
```
*Server replies with event: `unread_counts` (as well as individual count events).*

### D. Keep-Alive Heartbeat (Ping / Pong)
To maintain the connection through NAT timeouts and mobile carrier sleep cycles:
- **Client sends:** plain text string `"ping"`
- **Server responds:** plain text string `"pong"`
- **Recommended frequency:** Every `25` to `30` seconds.

---

## 5. Companion REST Endpoints (Fallback)

If the mobile app is temporarily offline, or in a screen where a persistent WebSocket is not yet active, you can fetch the exact same data using standard HTTP GET:

### 1. Unread Notifications Count
- **HTTP Method:** `GET`
- **Endpoint:** `/api/v1/profile/unread-notifications-count`
- **Header:** `Authorization: Bearer <JWT_ACCESS_TOKEN>`
- **Response `200 OK`:**
```json
{
  "have_unread_notifications": true,
  "unread_notification_count": 14
}
```

### 2. Unread Messages Count
- **HTTP Method:** `GET`
- **Endpoint:** `/api/v1/profile/unread-messages-count`
- **Header:** `Authorization: Bearer <JWT_ACCESS_TOKEN>`
- **Response `200 OK`:**
```json
{
  "have_unread_messages": true,
  "unread_message_count": 1,
  "unread_conversations_count": 1
}
```

---

## 6. Mobile Implementation Architecture & Code Recipes

### Recommended State Architecture (Riverpod / Bloc / Redux)

```
  +-----------------------------------------------------------+
  |              AppWebSocketManager (Singleton)              |
  |  - Connects to ws://.../ws/notifications?token=...        |
  |  - Auto-reconnect with exponential backoff (1s, 2s, 5s)   |
  |  - Sends "ping" every 30 seconds                          |
  +-----------------------------------------------------------+
                                |
             +------------------+------------------+
             |                                     |
             v                                     v
  +---------------------+               +---------------------+
  | NotificationNotifier|               |    ChatNotifier     |
  | (unreadNotifCount)  |               |  (unreadMsgCount)   |
  +---------------------+               +---------------------+
             |                                     |
             v                                     v
  Top Bell Badge (UI)                   Bottom Tab Badge (UI)
```

---

### Flutter (Dart) Example Implementation

```dart
import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class RealtimeBadgeService {
  WebSocketChannel? _channel;
  Timer? _heartbeatTimer;
  bool _isConnected = false;

  void connect(String wsBaseUrl, String accessToken) {
    final uri = Uri.parse('$wsBaseUrl/api/v1/ws/notifications?token=$accessToken');
    _channel = WebSocketChannel.connect(uri);

    _channel!.stream.listen(
      (dynamic rawMessage) {
        _handleIncomingMessage(rawMessage);
      },
      onDone: () {
        _isConnected = false;
        _stopHeartbeat();
        _scheduleReconnect(wsBaseUrl, accessToken);
      },
      onError: (error) {
        _isConnected = false;
        _stopHeartbeat();
      },
    );

    _startHeartbeat();
  }

  void _handleIncomingMessage(dynamic rawMessage) {
    if (rawMessage == 'pong') return; // Heartbeat response

    try {
      final Map<String, dynamic> data = jsonDecode(rawMessage as String);
      final String? event = data['event'];

      switch (event) {
        case 'connected':
          _isConnected = true;
          break;

        case 'unread_notifications_count':
          final int count = data['unread_notification_count'] ?? 0;
          final bool hasUnread = data['have_unread_notifications'] ?? false;
          // Update your UI State / Riverpod / Bloc
          print('🔔 Notification Badge updated: $count (hasUnread: $hasUnread)');
          break;

        case 'unread_messages_count':
          final int msgCount = data['unread_message_count'] ?? 0;
          final int convCount = data['unread_conversations_count'] ?? 0;
          // Update your Chat badge in Bottom Navigation Bar
          print('💬 Chat Badge updated: $msgCount messages across $convCount conversations');
          break;

        case 'unread_counts':
          final notifCount = data['notifications']?['unread_notification_count'] ?? 0;
          final msgCount = data['messages']?['unread_message_count'] ?? 0;
          print('🔄 Consolidated Sync: Notif=$notifCount, Msg=$msgCount');
          break;
      }
    } catch (e) {
      print('WS Parsing error: $e');
    }
  }

  void requestRefresh() {
    if (_isConnected && _channel != null) {
      _channel!.sink.add(jsonEncode({'type': 'get_unread_counts'}));
    }
  }

  void _startHeartbeat() {
    _heartbeatTimer?.cancel();
    _heartbeatTimer = Timer.periodic(const Duration(seconds: 25), (timer) {
      if (_channel != null) {
        _channel!.sink.add('ping');
      }
    });
  }

  void _stopHeartbeat() {
    _heartbeatTimer?.cancel();
    _heartbeatTimer = null;
  }

  void _scheduleReconnect(String wsBaseUrl, String accessToken) {
    Future.delayed(const Duration(seconds: 3), () {
      connect(wsBaseUrl, accessToken);
    });
  }

  void disconnect() {
    _stopHeartbeat();
    _channel?.sink.close();
    _channel = null;
  }
}
```

---

### React Native / TypeScript Example Implementation

```typescript
type UnreadNotificationPayload = {
  event: 'unread_notifications_count';
  have_unread_notifications: boolean;
  unread_notification_count: number;
};

type UnreadMessagePayload = {
  event: 'unread_messages_count';
  have_unread_messages: boolean;
  unread_message_count: number;
  unread_conversations_count: number;
};

class RealtimeNotificationManager {
  private socket: WebSocket | null = null;
  private pingInterval: any = null;

  connect(wsBaseUrl: string, token: string) {
    const url = `${wsBaseUrl}/api/v1/ws/notifications?token=${encodeURIComponent(token)}`;
    this.socket = new WebSocket(url);

    this.socket.onopen = () => {
      // Start ping heartbeat
      this.pingInterval = setInterval(() => {
        if (this.socket?.readyState === WebSocket.OPEN) {
          this.socket.send('ping');
        }
      }, 25000);
    };

    this.socket.onmessage = (event) => {
      if (event.data === 'pong') return;

      try {
        const payload = JSON.parse(event.data);
        if (payload.event === 'unread_notifications_count') {
          const { unread_notification_count, have_unread_notifications } = payload as UnreadNotificationPayload;
          // Update Redux / Zustand / React Context
          console.log(`Bell badge count: ${unread_notification_count}`);
        } else if (payload.event === 'unread_messages_count') {
          const { unread_message_count, unread_conversations_count } = payload as UnreadMessagePayload;
          // Update Bottom Nav Chat badge
          console.log(`Chat conversations count: ${unread_conversations_count}`);
        }
      } catch (err) {
        console.error('Failed to parse WS payload', err);
      }
    };

    this.socket.onclose = () => {
      clearInterval(this.pingInterval);
      // Auto-reconnect after 3 seconds
      setTimeout(() => this.connect(wsBaseUrl, token), 3000);
    };
  }

  refreshCounts() {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify({ type: 'get_unread_counts' }));
    }
  }

  disconnect() {
    clearInterval(this.pingInterval);
    this.socket?.close();
  }
}
```

---

## 7. Edge Cases & Worst-Case Error Handling

| Scenario | Server Behavior | Client Action / Recommendation |
| :--- | :--- | :--- |
| **Expired or Revoked JWT Token** | Connection is rejected immediately with HTTP `4003` / WS Close code `1008`. | Refresh user session via `POST /api/v1/auth/refresh-token`, then re-connect with new token. |
| **User Has Zero Unread Notifications** | Pushes `unread_notification_count: 0`, `have_unread_notifications: false`. Value is **never** null or negative. | Hide notification badge / remove red dot. |
| **User Has Zero Unread Messages** | Pushes `unread_message_count: 0`, `unread_conversations_count: 0`, `have_unread_messages: false`. | Clear chat tab badge. |
| **Device Goes to Sleep or Changes Network (WiFi -> LTE)** | Socket connection drops silently. | Send `ping` every 25–30s. If no `"pong"` within 5s, call `socket.close()` and trigger automatic reconnect. |
| **App Resumes from Background** | Connection may have been severed by OS while backgrounded. | On app lifecycle `resumed` / `foreground`: check if socket is open. If closed, re-open immediately. If open, emit `{"type": "get_unread_counts"}`. |
| **Rapid Successive Actions (e.g. user reads 5 messages rapidly)** | Server emits counts on each update. MongoDB aggregate pipelines use optimized indexes on `recipient_id` + `status`. | Debounce UI animations if necessary; state updates are idempotent. |
