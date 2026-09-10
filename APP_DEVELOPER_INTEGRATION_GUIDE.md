# 📱 Reel Circle Mobile App Developer Integration Guide
> **Version**: 1.1.0  
> **Target Audience**: Mobile App Developers (Flutter / React Native / iOS / Android) & Frontend Engineers  
> **API Environment**: User API (`http://localhost:7777/api/v1` or Staging/Production Host)  
> **Swagger UI Docs**: [http://localhost:7777/docs](http://localhost:7777/docs)

---

## 📋 Table of Contents
1. [Authentication & Headers](#1-authentication--headers)
2. [Community Post: New PATCH Endpoint (Partial Update)](#2-community-post-new-patch-endpoint-partial-update)
3. [User Block & Feed / Comment Visibility](#3-user-block--feed--comment-visibility)
4. [Comments & Replies: Cascade Deletion & Live Counts](#4-comments--replies-cascade-deletion--live-counts)
5. [Complete Post Deletion Cascade](#5-complete-post-deletion-cascade)
6. [Fish ID Scan & History: UTC Timezone Guide](#6-fish-id-scan--history-utc-timezone-guide)
7. [Quick Reference: Status Codes & Error Handling](#7-quick-reference-status-codes--error-handling)

---

## 1. Authentication & Headers

All user endpoints require the standard **Bearer JWT token** obtained from `POST /api/v1/auth/signin` or `POST /api/v1/auth/verify-email`.

```http
Authorization: Bearer <your_access_token>
Content-Type: application/json
```

> **Important**: For endpoints that support optional authentication (such as viewing post comments), **always send the Authorization header** if the user is logged in. This allows the backend to filter out comments or content from users that the current user has blocked.

---

## 2. Community Post: New PATCH Endpoint (Partial Update)

Use this endpoint when you need to **partially update** a post (e.g. editing caption, updating city, modifying hashtags, pinning/archiving, or updating the list of retained images) without having to resend a multipart form.

### Endpoint Details
* **Method**: `PATCH`
* **URL**: `/api/v1/posts/{post_id}`
* **Auth**: Required (`Bearer <token>`) — Author or Admin only
* **Content-Type**: `application/json`
* **Swagger Tags**: `User Community Operations`, `User Profile Flow`

### Request Body (`PostPatchRequest`)
All fields are optional. Only send the fields you want to update:

| Field | Type | Description |
| :--- | :--- | :--- |
| `title` | `string` (optional) | Updated caption / title. If empty string is passed, title is cleared (post must still have at least 1 image). |
| `city` | `string` (optional) | Updated city or fishing location. |
| `hashtags` | `array` or `string` (optional) | Array of hashtags (e.g. `["#tarpon", "#saltlife"]`) or comma-separated string. |
| `images` | `array of strings` (optional) | Array of existing image URLs to **keep/reorder**. Any omitted URLs are removed. |
| `is_pinned` | `boolean` (optional) | `true` to pin post to user profile; `false` to unpin. |
| `is_archived`| `boolean` (optional) | `true` to archive post; `false` to unarchive. |

### Example Request (JSON)
```http
PATCH /api/v1/posts/64f8a9e102f4a56c7d8e9f05 HTTP/1.1
Host: localhost:7777
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Monster Tarpon caught at sunset!",
  "city": "Key Largo, Florida",
  "hashtags": ["#tarpon", "#catchandrelease", "#saltlife"],
  "images": [
    "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/posts/img1.jpg"
  ],
  "is_pinned": true,
  "is_archived": false
}
```

### Example cURL
```bash
curl -X PATCH "http://localhost:7777/api/v1/posts/64f8a9e102f4a56c7d8e9f05" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Monster Tarpon caught at sunset!",
    "city": "Key Largo, Florida",
    "hashtags": ["#tarpon", "#catchandrelease"],
    "is_pinned": true
  }'
```

### Example Response (`200 OK`)
```json
{
  "id": "64f8a9e102f4a56c7d8e9f05",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "author": {
    "user_id": "64f8a9e102f4a56c7d8e9f01",
    "full_name": "Sadim Hasan",
    "username": "@Sadim3242",
    "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg"
  },
  "title": "Monster Tarpon caught at sunset!",
  "images": [
    "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/posts/img1.jpg"
  ],
  "city": "Key Largo, Florida",
  "hashtags": ["#tarpon", "#catchandrelease"],
  "likes_count": 12,
  "comments_count": 3,
  "views_count": 45,
  "shares_count": 1,
  "is_liked": false,
  "is_saved": false,
  "is_shared": false,
  "is_hidden_by_me": false,
  "user_reaction": null,
  "reaction_counts": {
    "like": 10,
    "love": 2,
    "fire": 0,
    "haha": 0
  },
  "is_pinned": true,
  "is_archived": false,
  "created_at": "2026-08-02T10:00:00Z",
  "updated_at": "2026-09-10T07:47:36Z"
}
```

---

## 3. User Block & Feed / Comment Visibility

### How Blocking Works:
* **Toggle Block Endpoint**: `POST /api/v1/users/{user_id}/block`
* Returns `{"is_blocked": true, "message": "User blocked successfully."}` or `{"is_blocked": false, "message": "User unblocked successfully."}`.

### What the Mobile App Sees When a User is Blocked:
1. **Community Feed (`GET /api/v1/posts`)**:
   * All posts authored by the blocked user are **immediately and completely hidden** from the blocker's feed.
   * Conversely, the blocked user can no longer see the blocker's posts in their feed.
2. **Direct Post Access (`GET /api/v1/posts/{post_id}`)**:
   * If a user tries to open a direct link to a blocked user's post, the API returns **`403 Forbidden`** with detail: `"You cannot view this post because a user block is active."`
   * App UI should show: *"This content is not available."*
3. **Comments & Replies (`GET /api/v1/posts/{post_id}/comments`)**:
   * Comments or replies written by blocked users are **automatically filtered out** from the comments list.
   * Send the user's `Authorization: Bearer <token>` header when requesting comments so the filter activates.
4. **Commenting**:
   * Blocked users cannot comment on the blocker's posts (returns `403 Forbidden`).

---

## 4. Comments & Replies: Cascade Deletion & Live Counts

### 4.1 Adding Top-Level Comments & Replies
* **Endpoint**: `POST /api/v1/posts/{post_id}/comments`
* **Top-level comment payload**:
  ```json
  { "content": "Great catch!" }
  ```
* **Child reply payload** (include `parent_comment_id` in body or query param):
  ```json
  {
    "content": "Thanks! Used a topwater lure.",
    "parent_comment_id": "6aa260815695d3286a9aa42c"
  }
  ```

### 4.2 Fetching Comments
* **Top-Level Comments**: `GET /api/v1/posts/{post_id}/comments?page=1&size=20`
  * Each item includes `replies_count` (number of active replies to this comment).
* **Child Replies**: `GET /api/v1/posts/{post_id}/comments/{comment_id}/replies?page=1&size=20`
  * Returns paginated replies for that specific parent comment.

### 4.3 Comment Deletion & Counter Recalculation
* **Endpoint**: `DELETE /api/v1/posts/comments/{comment_id}`
* **Deleting a Reply**:
  * The parent comment's `replies_count` is **automatically decremented** on the server.
  * The post's `comments_count` is **automatically decremented**.
* **Deleting a Parent Comment**:
  * The parent comment **and ALL of its child replies** (at any depth) are **automatically deleted** in a single cascade.
  * The post's `comments_count` is **automatically updated** to reflect the exact remaining comments.
  * Any notifications associated with the deleted comments are cleaned up.

---

## 5. Complete Post Deletion Cascade

### Endpoint Details
* **Method**: `DELETE`
* **URL**: `/api/v1/posts/{post_id}`
* **Auth**: Required (Author or Admin only)

### Cascade Cleanup Performed by Backend:
When a post is deleted, the backend automatically performs complete cleanups across all collections:
1. Deletes the post from `posts`.
2. Deletes all comments and replies from `post_comments`.
3. Deletes all reactions/likes from `post_likes`.
4. Deletes bookmarks from `saved_posts`.
5. Deletes shares from `post_shares`.
6. Deletes hidden records from `user_hidden_posts`.
7. Deletes reports from `post_reports`.
8. Deletes all in-app notifications targeting this post or its comments from `user_notifications`.
9. Deletes media files from AWS S3 storage.

> **App Handling**: After calling `DELETE /api/v1/posts/{post_id}`, remove the post from your local state/feed list immediately. Calling `GET /api/v1/posts/{post_id}` afterwards will return `404 Not Found`.

---

## 6. Fish ID Scan & History: UTC Timezone Guide

### The Issue Resolved:
Previously, `scanned_at` timestamps were serialized as naive strings without a timezone offset (e.g. `"2026-09-10T07:34:56"`), causing mobile devices to parse them in the phone's local time instead of UTC.

### New Behavior:
All fish identification and history endpoints now return timestamps strictly in **ISO 8601 UTC format with trailing `Z`**:
```json
{
  "id": "6a92524c3110772566dce5b6",
  "species_name": "Largemouth Bass",
  "confidence_display": "96%",
  "scanned_at": "2026-09-10T07:47:36.860000Z"
}
```

### Endpoints Affected:
* `POST /api/v1/fish-id/scan`
* `GET /api/v1/fish-id/history`
* `GET /api/v1/fish-id/history/{scan_id}`

### Frontend / Mobile Client Parsing Code Snippets:

#### 💙 Flutter / Dart
```dart
// DateTime.parse() automatically detects the trailing 'Z' and creates a UTC DateTime
final utcDateTime = DateTime.parse(scanJson['scanned_at']); 

// Convert to local device time for display
final localDateTime = utcDateTime.toLocal();

// Format using intl package
import 'package:intl/intl.dart';
final formattedDate = DateFormat('MMM dd, yyyy • hh:mm a').format(localDateTime);
print(formattedDate); // e.g. "Sep 10, 2026 • 01:47 PM"
```

#### ⚛️ React Native / JavaScript / TypeScript
```typescript
const scannedAtStr: string = item.scanned_at; // "2026-09-10T07:47:36.860000Z"

// new Date() correctly parses ISO 8601 UTC
const localDate = new Date(scannedAtStr);

// Display in device locale time
const displayString = localDate.toLocaleString([], {
  dateStyle: 'medium',
  timeStyle: 'short',
});
console.log(displayString); // e.g. "Sep 10, 2026, 1:47 PM"
```

#### 🍏 Swift (iOS)
```swift
let isoFormatter = ISO8601DateFormatter()
isoFormatter.formatOptions = [.withInternetDateTime, .withFractionalSeconds]

if let utcDate = isoFormatter.date(from: scan.scannedAt) {
    let displayFormatter = DateFormatter()
    displayFormatter.dateStyle = .medium
    displayFormatter.timeStyle = .short
    displayFormatter.timeZone = TimeZone.current // Convert to local
    let displayString = displayFormatter.string(from: utcDate)
    print(displayString)
}
```

#### 🤖 Kotlin (Android)
```kotlin
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle

val instant = Instant.parse(scan.scannedAt) // Parses UTC ISO 8601 with 'Z'
val localDateTime = instant.atZone(ZoneId.systemDefault())

val formatter = DateTimeFormatter.ofLocalizedDateTime(FormatStyle.MEDIUM, FormatStyle.SHORT)
val displayString = localDateTime.format(formatter)
println(displayString)
```

---

## 7. Quick Reference: Status Codes & Error Handling

| Status Code | Reason | Meaning & UI Action |
| :--- | :--- | :--- |
| `200 OK` | Success | Operation completed successfully. Update local state. |
| `201 Created` | Resource Created | Post, comment, or scan created. Prepend to list. |
| `400 Bad Request` | Validation Error | Example: Post missing caption and image, or > 5 images uploaded. Show user error message. |
| `401 Unauthorized` | Invalid Token | Token expired or missing. Redirect to login screen. |
| `403 Forbidden` | Block Active / Unauthorized | Block between users active, or user is not author of post. Show *"Content unavailable"* or *"Permission denied"*. |
| `404 Not Found` | Not Found | Post, comment, or scan deleted. Remove from UI list. |
| `429 Too Many Requests` | Rate Limited | Rate limit exceeded (3 req/sec). Back off and retry. |

---

*Generated for Reel Circle Mobile App Team • Backend API v1.1.0*
