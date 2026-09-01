# 💬 KoolGuy85 / Reel Circle - Chat & Real-Time Messaging Documentation

> **Target Audience**: Mobile Application Developers (Flutter, React Native, Swift iOS, Kotlin Android) & Frontend Engineers.  
> **Backend Base URL (HTTP/REST)**: `http://16.171.139.116:7777`  
> **WebSocket Base URL (WS)**: `ws://16.171.139.116:7777/api/v1/ws/chat`  
> **Authentication**: All endpoints require a standard JWT User Access Token.

---

## 📑 Table of Contents
1. [Architecture Overview: Hybrid WebSocket + REST](#1-architecture-overview-hybrid-websocket--rest)
2. [WebSocket Connection & Real-Time Protocol](#2-websocket-connection--real-time-protocol)
   - [Connection Handshake & Authentication](#connection-handshake--authentication)
   - [Event 1: Real-Time Message Delivery](#event-1-real-time-message-delivery)
   - [Event 2: Real-Time Typing Indicators](#event-2-real-time-typing-indicators)
   - [Event 3: Real-Time Read Receipts (Seen status)](#event-3-real-time-read-receipts-seen-status)
   - [Event 4: Error Handling](#event-4-error-handling)
3. [REST API Endpoints Reference](#3-rest-api-endpoints-reference)
   - [`GET` /api/v1/messages/users/search](#1-search-users-to-chat)
   - [`POST` /api/v1/messages](#2-send-private-message-text--photo)
   - [`GET` /api/v1/messages/conversations](#3-get-conversations-list)
   - [`GET` /api/v1/messages/conversations/{other_user_id}](#4-get-conversation-messages-history)
   - [`PUT` /api/v1/messages/conversations/{other_user_id}/read](#5-mark-conversation-as-seen)
   - [`DELETE` /api/v1/messages/conversations/{other_user_id}](#6-delete-conversation-history)
   - [`DELETE` /api/v1/messages/{message_id}](#7-delete-single-message)
   - [`POST` /api/v1/messages/presence/ping](#8-ping-active-presence-heartbeat)
4. [Complete App Developer Integration Guide](#4-complete-app-developer-integration-guide)
   - [Step 1: Establishing the Persistent WebSocket](#step-1-establishing-the-persistent-websocket)
   - [Step 2: Sending Text Messages](#step-2-sending-text-messages)
   - [Step 3: Sending Photos / Attachments](#step-3-sending-photos--attachments)
   - [Step 4: Handling Typing Indicators](#step-4-handling-typing-indicators)
   - [Step 5: Handling Seen / Read Receipts](#step-5-handling-seen--read-receipts)
   - [Step 6: User Online Presence Heartbeat](#step-6-user-online-presence-heartbeat)
5. [Client Code Snippets (Flutter / Dart & JavaScript)](#5-client-code-snippets)

---

## 1. Architecture Overview: Hybrid WebSocket + REST

The chat system uses an industry-standard **Hybrid Architecture** combining WebSockets and REST APIs for optimal performance, battery efficiency, and reliability:

```
+-----------------------------------------------------------------------------+
|                                MOBILE APP                                   |
|                                                                             |
|  [ WebSocket Channel ]                                  [ REST API Channel] |
|   - Real-time live incoming messages                     - Image uploads    |
|   - Live typing indicators ("User is typing...")         - Chat history     |
|   - Instant message seen ticks                           - User search      |
|   - Reconnection with exponential backoff                - Presence ping    |
+-----------------------------------------------------------------------------+
               |                                               |
    ws://.../api/v1/ws/chat?token=...               http://.../api/v1/messages
               |                                               |
               v                                               v
+-----------------------------------------------------------------------------+
|                          FASTAPI BACKEND ENGINE                             |
|                                                                             |
|  - Validates JWT tokens & checks Block list (Bidirectional)                 |
|  - Stores messages in MongoDB (`user_messages`)                             |
|  - Auto-resizes photos to 1080px & uploads to AWS S3                        |
|  - Dispatches WebSocket events to recipient's active socket pool            |
|  - Triggers push notifications if recipient is offline / in background     |
+-----------------------------------------------------------------------------+
```

---

## 2. WebSocket Connection & Real-Time Protocol

### Connection Handshake & Authentication
To establish a live WebSocket session, connect using your authenticated user's JWT access token:

```
ws://16.171.139.116:7777/api/v1/ws/chat?token=<YOUR_JWT_ACCESS_TOKEN>
```
*(If connecting over SSL/HTTPS in production, use `wss://`)*

#### Connection Flow:
1. Client connects with query parameter `?token=<JWT_TOKEN>`.
2. If token is invalid or expired, connection is closed with status code `1008 (Policy Violation)`.
3. If token is valid, connection is accepted and the server immediately sends a `connected` greeting:

```json
{
  "event": "connected",
  "user_id": "6a6edb134db9b6b7b33c274b",
  "message": "Connected to chat real-time WebSocket."
}
```

---

### Event 1: Real-Time Message Delivery

#### A. Sending a Text Message via WebSocket:
Client sends JSON to the socket:
```json
{
  "type": "chat_message",
  "recipient_id": "6a966b3258d4209f5cf224f4",
  "content": "Hey Captain! Are we still heading out to the reef tomorrow at 6 AM?"
}
```

#### B. Confirmation to Sender (Server $\rightarrow$ Sender WebSocket):
Server replies to the sender so the app can update the local message state from "sending" to "sent" with its server ID:
```json
{
  "event": "message_sent",
  "message": {
    "id": "66d4592a83ef3b5849cf1234",
    "sender_id": "6a6edb134db9b6b7b33c274b",
    "recipient_id": "6a966b3258d4209f5cf224f4",
    "content": "Hey Captain! Are we still heading out to the reef tomorrow at 6 AM?",
    "image_url": null,
    "status": "sent",
    "created_at": "2026-09-01T12:30:00.000Z",
    "updated_at": "2026-09-01T12:30:00.000Z"
  }
}
```

#### C. Delivery to Recipient (Server $\rightarrow$ Recipient WebSocket):
If the recipient is connected to the WebSocket, their app instantly receives:
```json
{
  "event": "new_message",
  "message": {
    "id": "66d4592a83ef3b5849cf1234",
    "sender_id": "6a6edb134db9b6b7b33c274b",
    "recipient_id": "6a966b3258d4209f5cf224f4",
    "content": "Hey Captain! Are we still heading out to the reef tomorrow at 6 AM?",
    "image_url": null,
    "status": "sent",
    "created_at": "2026-09-01T12:30:00.000Z",
    "updated_at": "2026-09-01T12:30:00.000Z"
  }
}
```
*(Note: If recipient is offline or in background, the server also dispatches an in-app notification via `notification_service`)*.

---

### Event 2: Real-Time Typing Indicators

#### A. Client Starts Typing:
When the user types characters into the chat input bar, send:
```json
{
  "type": "typing",
  "recipient_id": "6a966b3258d4209f5cf224f4",
  "is_typing": true
}
```

#### B. Client Stops Typing:
When the user clears the input or pauses typing for $\ge 2$ seconds, send:
```json
{
  "type": "typing",
  "recipient_id": "6a966b3258d4209f5cf224f4",
  "is_typing": false
}
```

#### C. Recipient Receives Typing Status:
Recipient's socket receives:
```json
{
  "event": "typing_status",
  "sender_id": "6a6edb134db9b6b7b33c274b",
  "is_typing": true
}
```
*App Action: Display "Sadim is typing..." bubble in chat UI while `is_typing == true`.*

---

### Event 3: Real-Time Read Receipts (Seen status)

When a user opens an active chat screen, mark the messages as seen.

#### Option A (Via WebSocket):
Client sends:
```json
{
  "type": "read",
  "other_user_id": "6a966b3258d4209f5cf224f4"
}
```

#### Option B (Via REST API):
Client calls: `PUT /api/v1/messages/conversations/6a966b3258d4209f5cf224f4/read`

#### Delivery to the Other User:
In both cases, the other user receives this event over their WebSocket:
```json
{
  "event": "conversation_read",
  "read_by_user_id": "6a6edb134db9b6b7b33c274b"
}
```
*App Action: Instantly convert all sent checkmarks to double-blue/seen ticks!*

---

### Event 4: Error Handling
If an invalid payload is sent or an error occurs:
```json
{
  "event": "error",
  "detail": "recipient_id and content required."
}
```

---

## 3. REST API Endpoints Reference

### 1. Search Users to Chat
Search other users by name or `@username` before initiating a conversation. Automatically excludes blocked users and yourself.

- **HTTP Method**: `GET`
- **Endpoint**: `/api/v1/messages/users/search`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`
- **Query Parameters**:
  - `q` (string, optional): Search keyword (e.g. `Sadim` or `@Sadim3242`).
  - `page` (int, default `1`): Page number.
  - `size` (int, default `20`, max `100`): Items per page.
  - `offset` (int, optional): Zero-based item offset.

#### Response `200 OK`:
```json
{
  "items": [
    {
      "user_id": "6a966b3258d4209f5cf224f4",
      "full_name": "Captain Jack",
      "username": "@CaptainJack",
      "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/jack.png",
      "city": "Miami",
      "state": "Florida",
      "is_online": true,
      "last_seen": "2026-09-01T12:28:15.000Z"
    }
  ],
  "total": 1,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

---

### 2. Send Private Message (Text & Photo)
Send a message using standard HTTP form-data. **Ideal for photo sharing** because the backend center-crops/resizes images to 1080px and uploads to AWS S3. Once sent, the server **automatically pushes a `new_message` WebSocket event to the recipient in real time**.

- **HTTP Method**: `POST`
- **Endpoint**: `/api/v1/messages`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `recipient_id` (string, **required**): Recipient's 24-char MongoDB ID.
  - `content` (string, optional): Message text content.
  - `file` (file, optional): Image file (`.jpg`, `.jpeg`, `.png`). Auto-resized to max 1080px.

#### Response `201 Created`:
```json
{
  "id": "66d4592a83ef3b5849cf1234",
  "sender_id": "6a6edb134db9b6b7b33c274b",
  "recipient_id": "6a966b3258d4209f5cf224f4",
  "content": "Check out this monster Kingfish I just caught!",
  "image_url": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/chat_images/chat_6a6edb_1788241031.jpg",
  "status": "sent",
  "created_at": "2026-09-01T12:35:10.000Z",
  "updated_at": "2026-09-01T12:35:10.000Z"
}
```

---

### 3. Get Conversations List
Fetches the user's active inbox of conversations with preview of the last message, unread counter, and online presence indicators.

- **HTTP Method**: `GET`
- **Endpoint**: `/api/v1/messages/conversations`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`
- **Query Parameters**: `page` (default 1), `size` (default 20), `offset` (optional).

#### Response `200 OK`:
```json
{
  "total_unread_conversations": 2,
  "total": 5,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "other_user": {
        "user_id": "6a966b3258d4209f5cf224f4",
        "full_name": "Captain Jack",
        "username": "@CaptainJack",
        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/jack.png",
        "city": "Miami",
        "state": "Florida",
        "is_online": true,
        "last_seen": "2026-09-01T12:28:15.000Z"
      },
      "last_message": {
        "id": "66d4592a83ef3b5849cf1234",
        "sender_id": "6a966b3258d4209f5cf224f4",
        "recipient_id": "6a6edb134db9b6b7b33c274b",
        "content": "Sounds great, see you tomorrow!",
        "image_url": null,
        "status": "sent",
        "created_at": "2026-09-01T12:36:00.000Z",
        "updated_at": "2026-09-01T12:36:00.000Z"
      },
      "unread_count": 1,
      "updated_at": "2026-09-01T12:36:00.000Z"
    }
  ]
}
```

---

### 4. Get Conversation Messages (History)
Retrieves paginated chat history with a specific user. Calling this endpoint **automatically marks all incoming messages from that user as seen**.

- **HTTP Method**: `GET`
- **Endpoint**: `/api/v1/messages/conversations/{other_user_id}`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`
- **Query Parameters**: `page` (default 1), `size` (default 20), `offset` (optional).

#### Response `200 OK`:
```json
{
  "other_user": {
    "user_id": "6a966b3258d4209f5cf224f4",
    "full_name": "Captain Jack",
    "username": "@CaptainJack",
    "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/jack.png",
    "city": "Miami",
    "state": "Florida",
    "is_online": true,
    "last_seen": "2026-09-01T12:28:15.000Z"
  },
  "unread_count": 0,
  "total": 42,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "items": [
    {
      "id": "66d4580083ef3b5849cf1001",
      "sender_id": "6a6edb134db9b6b7b33c274b",
      "recipient_id": "6a966b3258d4209f5cf224f4",
      "content": "Hey Jack, what lure should I bring?",
      "image_url": null,
      "status": "seen",
      "created_at": "2026-09-01T12:00:00.000Z",
      "updated_at": "2026-09-01T12:05:00.000Z"
    },
    {
      "id": "66d4592a83ef3b5849cf1234",
      "sender_id": "6a966b3258d4209f5cf224f4",
      "recipient_id": "6a6edb134db9b6b7b33c274b",
      "content": "Bring heavy topwater poppers!",
      "image_url": null,
      "status": "seen",
      "created_at": "2026-09-01T12:06:00.000Z",
      "updated_at": "2026-09-01T12:06:00.000Z"
    }
  ]
}
```

---

### 5. Mark Conversation as Seen
Marks all unread messages from `other_user_id` as seen. Broadcasts a `conversation_read` event to `other_user_id` over WebSocket.

- **HTTP Method**: `PUT`
- **Endpoint**: `/api/v1/messages/conversations/{other_user_id}/read`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`

#### Response `200 OK`:
```json
{
  "message": "Conversation marked as read."
}
```

---

### 6. Delete Conversation History
Deletes the conversation history **only for the authenticated user**. Does not affect the other user's chat history.

- **HTTP Method**: `DELETE`
- **Endpoint**: `/api/v1/messages/conversations/{other_user_id}`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`

#### Response `200 OK`:
```json
{
  "message": "Conversation deleted successfully."
}
```

---

### 7. Delete Single Message
Deletes a specific message from chat history for the authenticated user.

- **HTTP Method**: `DELETE`
- **Endpoint**: `/api/v1/messages/{message_id}`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`

#### Response `200 OK`:
```json
{
  "message": "Message deleted successfully."
}
```

---

### 8. Ping Active Presence (Heartbeat)
Call periodically (e.g. every 30–60 seconds while app is in foreground) to update user's online active status ("Active Now").

- **HTTP Method**: `POST`
- **Endpoint**: `/api/v1/messages/presence/ping`
- **Auth**: `Bearer <JWT_ACCESS_TOKEN>`

#### Response `200 OK`:
```json
{
  "is_online": true,
  "last_seen": "2026-09-01T12:38:00.000Z",
  "message": "Presence updated."
}
```

---

## 4. Complete App Developer Integration Guide

### Recommended Strategy
| Task | Best Approach | Why? |
|:---|:---:|:---|
| **Connecting to chat** | WebSocket (`/ws/chat`) | Persistent, ultra-low latency, bidirectional |
| **Sending text message** | WebSocket (`type: chat_message`) | Instant delivery without HTTP overhead |
| **Sending image/photo** | REST (`POST /api/v1/messages`) | Binary multipart upload + automatic S3 resizing |
| **Receiving incoming message** | WebSocket (`event: new_message`) | Real-time push to client UI |
| **Typing bubble** | WebSocket (`type: typing`) | Zero-storage transient event |
| **Read receipt** | WebSocket (`type: read`) or REST (`PUT /read`) | Real-time status update to checkmarks |
| **Initial screen load** | REST (`GET /conversations/{id}`) | Fetch cached history with pagination |
| **User search** | REST (`GET /messages/users/search`) | Querying users with regex |

---

## 5. Client Code Snippets

### A. Flutter (Dart) Implementation

```dart
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'package:http/http.dart' as http;

class ChatSocketService {
  WebSocketChannel? _channel;
  final String token;
  final Function(Map<String, dynamic>) onNewMessage;
  final Function(String senderId, bool isTyping) onTypingStatus;
  final Function(String readByUserId) onConversationRead;

  ChatSocketService({
    required this.token,
    required this.onNewMessage,
    required this.onTypingStatus,
    required this.onConversationRead,
  });

  void connect() {
    final uri = Uri.parse('ws://16.171.139.116:7777/api/v1/ws/chat?token=$token');
    _channel = WebSocketChannel.connect(uri);

    _channel!.stream.listen((message) {
      final data = jsonDecode(message);
      final event = data['event'];

      if (event == 'new_message') {
        onNewMessage(data['message']);
      } else if (event == 'typing_status') {
        onTypingStatus(data['sender_id'], data['is_typing']);
      } else if (event == 'conversation_read') {
        onConversationRead(data['read_by_user_id']);
      }
    }, onError: (err) {
      print('WebSocket error: $err');
      // Reconnect after 3 seconds
      Future.delayed(Duration(seconds: 3), () => connect());
    }, onDone: () {
      print('WebSocket closed');
    });
  }

  // Send live text message
  void sendTextMessage(String recipientId, String content) {
    _channel?.sink.add(jsonEncode({
      'type': 'chat_message',
      'recipient_id': recipientId,
      'content': content,
    }));
  }

  // Send typing status
  void setTyping(String recipientId, bool isTyping) {
    _channel?.sink.add(jsonEncode({
      'type': 'typing',
      'recipient_id': recipientId,
      'is_typing': isTyping,
    }));
  }

  // Mark conversation read
  void markRead(String otherUserId) {
    _channel?.sink.add(jsonEncode({
      'type': 'read',
      'other_user_id': otherUserId,
    }));
  }

  void disconnect() {
    _channel?.sink.close();
  }
}
```

---

### B. JavaScript / React Native Implementation

```javascript
class ChatSocket {
  constructor(token, callbacks) {
    this.token = token;
    this.callbacks = callbacks;
    this.ws = null;
  }

  connect() {
    this.ws = new WebSocket(`ws://16.171.139.116:7777/api/v1/ws/chat?token=${this.token}`);

    this.ws.onopen = () => console.log('✅ Chat WebSocket connected');

    this.ws.onmessage = (e) => {
      const data = JSON.parse(e.data);
      switch (data.event) {
        case 'new_message':
          this.callbacks.onNewMessage?.(data.message);
          break;
        case 'message_sent':
          this.callbacks.onMessageSent?.(data.message);
          break;
        case 'typing_status':
          this.callbacks.onTyping?.(data.sender_id, data.is_typing);
          break;
        case 'conversation_read':
          this.callbacks.onReadReceipt?.(data.read_by_user_id);
          break;
        default:
          break;
      }
    };

    this.ws.onclose = () => {
      console.log('⚠️ Chat WebSocket disconnected, reconnecting in 3s...');
      setTimeout(() => this.connect(), 3000);
    };
  }

  sendMessage(recipientId, content) {
    this.ws.send(JSON.stringify({
      type: 'chat_message',
      recipient_id: recipientId,
      content: content,
    }));
  }

  sendTyping(recipientId, isTyping) {
    this.ws.send(JSON.stringify({
      type: 'typing',
      recipient_id: recipientId,
      is_typing: isTyping,
    }));
  }

  markAsRead(otherUserId) {
    this.ws.send(JSON.stringify({
      type: 'read',
      other_user_id: otherUserId,
    }));
  }

  close() {
    if (this.ws) this.ws.close();
  }
}
```

---

### 🌟 Key Developer Tips
1. **Photo Uploads**: Always use `POST /api/v1/messages` with `multipart/form-data` for sending image attachments. The backend automatically uploads to AWS S3, center-crops/optimizes to 1080px, and automatically pushes the image message via WebSocket to the recipient!
2. **Double Ticks**: In the UI, render 1 checkmark `✓` when message status is `"sent"`, and 2 blue checkmarks `✓✓` when message status is `"seen"`.
3. **Block Handling**: If User A blocks User B, neither user can send messages or view new conversation updates (`403 Forbidden`).
4. **Heartbeat**: Set a 45-second timer on mobile apps to hit `POST /api/v1/messages/presence/ping` so the user is marked "Active Now" for all their friends.
