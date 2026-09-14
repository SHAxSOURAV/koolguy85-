# 📱 Mobile App Developer Integration Guide — Today's API Updates

> **Date**: September 14, 2026  
> **API Version**: `v1`  
> **Base URL**: `http://localhost:7777/api/v1` (or Staging/Production Host)  
> **Swagger UI Documentation**: [http://localhost:7777/docs](http://localhost:7777/docs)  
> **Target Audience**: Mobile App Developers (Flutter / React Native / Swift iOS / Kotlin Android) & Frontend Engineers  

---

## 📋 Table of Contents
1. [Community Post: Image File Upload on PATCH Endpoint](#1-community-post-image-file-upload-on-patch-endpoint)
2. [Comments Ordering: Latest Comments First (Reverse Chronological)](#2-comments-ordering-latest-comments-first-reverse-chronological)
3. [Feed API Performance Optimization & GZip Compression](#3-feed-api-performance-optimization--gzip-compression)

---

## 1. Community Post: Image File Upload on PATCH Endpoint

### 📌 Summary
Previously, `PATCH /api/v1/posts/{post_id}` only accepted a raw JSON body (`application/json`) requiring pre-existing image URL strings (`images: ["https://..."]`). It was impossible to pick new photo files directly from the device's gallery or camera.

The endpoint has now been converted to **`multipart/form-data`** (matching the `POST /api/v1/posts` create post endpoint). Mobile developers can now upload up to 5 image files directly through form data.

### 🛠 Endpoint Details
* **Method**: `PATCH`
* **URL**: `/api/v1/posts/{post_id}`
* **Auth**: Required (`Bearer <access_token>`) — Author or Admin only
* **Content-Type**: `multipart/form-data`
* **Swagger Tag**: `User Profile Flow`

### 📥 Request Parameters (`multipart/form-data`)
All parameters are **optional**. Only pass the fields you want to update:

| Parameter | Type | In | Description |
| :--- | :--- | :---: | :--- |
| `title` | `string` | Form | Updated post caption / title. |
| `city` | `string` | Form | Updated city or location name. |
| `hashtags` | `string` | Form | Updated hashtags (e.g. `'#fishing, #saltlife'` or comma-separated). |
| **`files`** | **`File[]`** | **File** | **Up to 5 image files from the device. The server automatically resizes images to 1080px width (preserving aspect ratio) and uploads them to AWS S3.** |
| `images` | `string` | Form | Optional JSON array (e.g. `'["https://..."]'`) or comma-separated list of existing image URLs to retain. |
| `is_pinned` | `boolean` | Form | `true` to pin post to user profile; `false` to unpin. |
| `is_archived`| `boolean` | Form | `true` to archive post; `false` to unarchive. |

### 💡 Image Update Logic:
* **Replace post images with new files**: Simply send the new files under `files`. Omit `images`. The new uploaded files become the post's photos.
* **Keep existing images and add new files**: Send the existing image URLs in `images` (e.g. `'["https://s3...img1.jpg"]'`) and upload the new files under `files`. The new files will be appended to the retained URLs (up to 5 total).
* **Update text/location/status only**: Do not pass `files` or `images`. Existing images will be preserved completely untouched.
* **Clear all images**: Pass `images="[]"` (the post must still have a title/caption).

### 💻 Mobile Client Examples

#### 💙 Flutter (Dio)
```dart
import 'package:dio/dio.dart';

Future<void> updatePost({
  required String postId,
  required String token,
  String? newCaption,
  String? newCity,
  List<String>? newPhotoPaths,
  bool? isPinned,
}) async {
  List<MultipartFile> fileList = [];
  if (newPhotoPaths != null) {
    for (String path in newPhotoPaths) {
      fileList.add(await MultipartFile.fromFile(path, filename: path.split('/').last));
    }
  }

  FormData formData = FormData.fromMap({
    if (newCaption != null) 'title': newCaption,
    if (newCity != null) 'city': newCity,
    if (fileList.isNotEmpty) 'files': fileList,
    if (isPinned != null) 'is_pinned': isPinned,
  });

  Response response = await Dio().patch(
    'http://localhost:7777/api/v1/posts/$postId',
    data: formData,
    options: Options(
      headers: {
        'Authorization': 'Bearer $token',
        'Accept-Encoding': 'gzip',
      },
    ),
  );

  print("Updated post: ${response.data}");
}
```

#### ⚛️ React Native / JavaScript (FormData)
```javascript
const updatePost = async (postId, token, { title, city, photoAssets, isPinned }) => {
  const formData = new FormData();

  if (title) formData.append('title', title);
  if (city) formData.append('city', city);
  if (isPinned !== undefined) formData.append('is_pinned', String(isPinned));

  if (photoAssets && photoAssets.length > 0) {
    photoAssets.forEach((asset, index) => {
      formData.append('files', {
        uri: asset.uri,
        name: asset.fileName || `photo_${index}.jpg`,
        type: asset.type || 'image/jpeg',
      });
    });
  }

  const response = await fetch(`http://localhost:7777/api/v1/posts/${postId}`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${token}`,
      // Note: Do NOT set Content-Type header manually when using FormData in fetch/axios
    },
    body: formData,
  });

  return await response.json();
};
```

#### 💻 cURL
```bash
curl -X PATCH "http://localhost:7777/api/v1/posts/64f8a9e102f4a56c7d8e9f05" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "title=Monster Snook caught at dawn!" \
  -F "city=Tampa Bay, FL" \
  -F "hashtags=#snook, #inshore" \
  -F "files=@/path/to/my_photo.jpg" \
  -F "is_pinned=true"
```

### 📤 Response Example (`200 OK`)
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
  "title": "Monster Snook caught at dawn!",
  "images": [
    "https://amzn-s3-reelcircle-bucket.s3.eu-north-1.amazonaws.com/posts/64f8a9e102f4a56c7d8e9f01_a91b8f02_my_photo.jpg"
  ],
  "city": "Tampa Bay, FL",
  "hashtags": ["#snook", "#inshore"],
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
  "updated_at": "2026-09-14T07:25:00Z"
}
```

---

## 2. Comments Ordering: Latest Comments First (Reverse Chronological)

### 📌 Summary
Comment ordering has been updated so that the **newest/latest comment appears first** (`items[0]`), providing a familiar modern social media experience (like Instagram / TikTok / Facebook).

### 🛠 Endpoints Affected
1. **Top-Level Comments**: `GET /api/v1/posts/{post_id}/comments`
2. **Child Replies**: `GET /api/v1/posts/{post_id}/comments/{comment_id}/replies`

### 📥 Query Parameters
| Parameter | Type | Default | Options | Description |
| :--- | :--- | :---: | :---: | :--- |
| **`order`** | `string` | **`desc`** | `desc`, `asc` | **`desc` = Latest comment first (Default)**.<br>`asc` = Oldest comment first. |
| `page` | `int` | `1` | `ge=1` | Page number for pagination. |
| `size` | `int` | `20` | `1..100` | Number of comments per page. |
| `offset` | `int` | `null` | `ge=0` | Optional pagination offset (alternative to `page`). |

### 💻 Request Example
```http
GET /api/v1/posts/64f8a9e102f4a56c7d8e9f05/comments?page=1&size=20&order=desc HTTP/1.1
Host: localhost:7777
Authorization: Bearer <your_access_token>
```
*(If you omit `order`, the server automatically defaults to `order=desc`.)*

### 📤 Response Example (`200 OK`)
```json
{
  "items": [
    {
      "id": "6aa521b4351c027ce751d4f1",
      "post_id": "64f8a9e102f4a56c7d8e9f05",
      "parent_comment_id": null,
      "user_id": "64f8a9e102f4a56c7d8e9f02",
      "author": {
        "user_id": "64f8a9e102f4a56c7d8e9f02",
        "full_name": "Jane Fisher",
        "username": "@janefish",
        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user2.jpg"
      },
      "content": "Just saw this! Amazing catch!",
      "replies_count": 0,
      "created_at": "2026-09-14T07:15:00.000000Z"  // <-- NEWEST comment is first
    },
    {
      "id": "6aa5041d351c027ce751d4ef",
      "post_id": "64f8a9e102f4a56c7d8e9f05",
      "parent_comment_id": null,
      "user_id": "64f8a9e102f4a56c7d8e9f03",
      "author": {
        "user_id": "64f8a9e102f4a56c7d8e9f03",
        "full_name": "Mike Bass",
        "username": "@mikeb",
        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user3.jpg"
      },
      "content": "What lure did you use?",
      "replies_count": 2,
      "created_at": "2026-09-12T07:49:49.000000Z"  // <-- OLDER comment follows
    }
  ],
  "total": 2,
  "page": 1,
  "size": 20
}
```

---

## 3. Feed API Performance Optimization & GZip Compression

### 📌 Summary
The Community Feed (`GET /api/v1/posts`) has undergone high-performance optimization:
- **N+1 Query Elimination**: Replaced 40–100 sequential individual queries per page with **4 concurrent batch queries** (`$in: post_ids`). Feed response times dropped to sub-100ms.
- **In-Memory Ad Caching**: Active advertisements are cached in memory (60s TTL) with non-blocking impression writes.
- **GZip Payload Compression**: The backend now compresses API responses on the fly.

### 📱 Action Required by Mobile Developer:
In your HTTP Client (Dio / Axios / Retrofit / URLSession), ensure the `Accept-Encoding` header is present:

```http
Accept-Encoding: gzip
```

#### Why?
* Reduces JSON payload transfer sizes over cellular networks by **70% to 80%**.
* Eliminates network lag when users scroll rapidly through image-heavy feed pages.

### 📋 Recommended Mobile Request Headers
```http
GET /api/v1/posts?page=1&size=20&feed_type=latest HTTP/1.1
Host: localhost:7777
Authorization: Bearer <your_access_token>
Accept-Encoding: gzip
Content-Type: application/json
```

---
