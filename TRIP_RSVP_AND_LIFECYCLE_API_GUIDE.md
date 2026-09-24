# Fishing Trips API Documentation: RSVP Deadline, Lifecycle & Reviews

> **Target Audience:** Mobile App Developers (iOS / Android / Flutter / React Native)  
> **Last Updated:** September 21, 2026  
> **Backend Version:** v1.2.0  

---

## 1. Overview of Key Updates

1. **Timezone & True UTC Storage:**
   - When creating or updating a trip, client can pass an optional `timezone` field (e.g. `"Asia/Dhaka"`, `"America/New_York"`, or offset `"+06:00"`, defaulting to `"UTC"`).
   - Backend automatically computes exact UTC `start_datetime` (e.g. `"2026-09-21T16:00:00Z"`) from local `date` + `time` + `timezone`.
2. **`is_rsvp_closed` Flag Added:** Every trip object returned by the backend includes `is_rsvp_closed: boolean`. The mobile app can directly use this field to disable the **"Request to Join"** button and display an **"RSVP Closed"** badge.
3. **Strict RSVP Deadline Enforcement:** Users cannot send join requests (`POST /api/v1/trips/{trip_id}/join-requests`) once the RSVP deadline has passed.
4. **Automatic Fallback:** If the host creates a trip without specifying a custom `rsvp_deadline`, it automatically defaults to the trip's scheduled start UTC datetime (`start_datetime`).
5. **Universal Timezone Parameter:** All APIs support a clean, single `?timezone=` query parameter (e.g. `?timezone=Asia/Dhaka`, `?timezone=America/New_York`, or `?timezone=UTC`). If omitted, it cleanly defaults to `"UTC"`. Frontend developers can simply pass any standard IANA timezone name.
6. **Creation & Update Validation:** If `rsvp_deadline` is supplied, it must be in the future and strictly earlier than or equal to the trip start date & time.
7. **Auto-Completion & Lifecycle:** Trips automatically transition to `"status": "completed"` **10 hours** after scheduled start time. At **16 hours**, review prompts are dispatched via push and WebSocket.
8. **Two-Way Reviews & Separate Ratings:** User profiles now maintain separate `host_rating` (rating as a trip host) and `buddy_rating` (rating as an angler buddy).
9. **Automatic Feed Filtering (`browse` & `buddies`):** The `browse` and `buddies` feeds automatically return **only active, upcoming trips where the RSVP deadline is in the future**. Completed, cancelled, or past-RSVP trips are excluded from discovery feeds and only visible in `filter_type=my_trips`.

---

## 2. Updated Trip Model & Feed Response

### New & Updated Fields in `TripResponse`

| Field | Type | Description |
| :--- | :--- | :--- |
| `start_datetime` | `string` | **NEW!** True UTC ISO-8601 string of trip start time (e.g. `"2026-09-21T16:00:00Z"`). |
| `timezone` | `string` | **NEW!** Local timezone specified by creator (e.g. `"Asia/Dhaka"` or `"+06:00"`). Default: `"UTC"`. |
| `rsvp_deadline` | `string \| null` | ISO-8601 UTC string of the join request cutoff time (e.g. `"2026-09-21T14:45:59Z"`). |
| `is_rsvp_closed` | `boolean` | `true` if current UTC time `>= rsvp_deadline` OR if trip is `completed` / `cancelled`. |
| `open_spots` | `integer` | Available spots remaining. If `0`, trip is full. |
| `status` | `string` | `"upcoming"`, `"completed"`, or `"cancelled"`. |
| `my_join_status`| `string` | Current authenticated user's join status: `"none"`, `"pending"`, `"accepted"`, or `"rejected"`. |
| `unread_message_count` | `integer` | **NEW!** Total count of unread incoming private messages between the authenticated user and trip participants (trip owner and confirmed joined buddies). Default: `0`. |
| `has_unread_messages` | `boolean` | **NEW!** `true` if `unread_message_count > 0`, indicating new unread messages exist for this trip. Default: `false`. |

> **Notes on Trip Unread Messages Calculation:**
> - **Who is counted:** 
>   - If the requesting user is the **Trip Host / Owner**, unread messages sent by **confirmed joined buddies** (`status: "accepted"`) are counted.
>   - If the requesting user is a **Confirmed Joined Buddy**, unread messages sent by the **Trip Host** and **other confirmed buddies** are counted.
>   - If the requesting user is a **Visitor / Pending Requester**, unread messages sent by the **Trip Host** and any **confirmed joined buddies** are counted.
>   - The requesting user's own sent messages are never counted.
>   - Messages marked `"status": "seen"` or soft-deleted by the user are excluded.
> - **Supported Values:**
>   - `unread_message_count`: Integer `>= 0` (e.g. `0`, `1`, `5`, etc.).
>   - `has_unread_messages`: Boolean (`true` or `false`).

### Sample Response: `GET /api/v1/trips` & `GET /api/v1/trips/{trip_id}`

```json
{
  "id": "6aaf6cbf15cc14e27c75f76e",
  "trip_name": "Lake Okeechobee Bass Fishing",
  "trip_cover_photo": "https://s3.amazonaws.com/trips/cover.jpg",
  "water_type": "fresh",
  "fishing_from": "boat",
  "boat_type": "Bass Tracker 18ft",
  "required_skill_level": "intermediate",
  "description": "Join us for an exciting early morning bass fishing trip!",
  "what_to_bring": ["Rods", "Lures", "Sunscreen"],
  "date": "2026-09-25",
  "time": "08:30 AM",
  "rsvp_deadline": "2026-09-22T23:59:00Z",
  "is_rsvp_closed": false,
  "open_spots": 3,
  "city": "Okeechobee",
  "state": "Florida",
  "meeting_address": "123 Marina Bay Way",
  "status": "upcoming",
  "completed_at": null,
  "owner": {
    "owner_id": "6a6edb134db9b6b7b33c274b",
    "owner_name": "Captain Mike",
    "owner_username": "@capt_mike",
    "owner_profile_picture": "https://s3.amazonaws.com/profile.jpg",
    "owner_is_verified": true,
    "host_rating": 4.9,
    "buddy_rating": 5.0,
    "unread_message_count": 2,
    "has_unread_messages": true
  },
  "joined_members": [
    {
      "user_id": "6aa0ff055eedf716dad11ed8",
      "name": "Thomas B",
      "username": "koolguy",
      "profile_picture": "https://s3.amazonaws.com/avatar.jpg",
      "is_verified": true,
      "host_rating": 4.8,
      "buddy_rating": 5.0,
      "unread_message_count": 0,
      "has_unread_messages": false
    }
  ],
  "total_member_already_join": 1,
  "is_owner": false,
  "my_join_status": "accepted",
  "created_at": "2026-09-20T05:18:55.108000Z",
  "updated_at": "2026-09-21T07:23:46.843000Z"
}
```

---

## 3. UI/UX Guidelines for the Mobile App

### "Join Trip" Button Logic

Use this decision logic to render the primary action button on the Trip Details screen:

```dart
// Example Flutter / Dart logic:
if (trip.isOwner) {
  // Show "Manage Trip" or "Edit Trip"
} else if (trip.myJoinStatus == 'accepted') {
  // Show "Joined" (Green badge) + "Leave Trip" option
} else if (trip.myJoinStatus == 'pending') {
  // Show "Request Pending" (Yellow badge, disabled) + "Cancel Request" option
} else if (trip.status == 'completed' || trip.status == 'cancelled') {
  // Show disabled button: "Trip Concluded" or "Cancelled"
} else if (trip.isRsvpClosed) {
  // Show disabled button: "RSVP Closed"
} else if (trip.openSpots <= 0) {
  // Show disabled button: "Trip Full"
} else {
  // Show enabled active button: "Request to Join"
}
```

### Unread Messages Badge & Chat Indicator Logic

Use `trip.owner.has_unread_messages` and `trip.owner.unread_message_count` (or for any member `member.has_unread_messages` and `member.unread_message_count`) to display real-time notification badges directly on the host or member avatar/chat icon.

* **Design Aesthetic:** Sleek, modern, and clean with compact subtle border radius (`4px` / subtle rounded corners), matching the app's refined design system.

```dart
// Flutter / Mobile UI Example for Host / Buddy Message Badge
Widget buildParticipantChatBadge({required int unreadCount, required bool hasUnread}) {
  if (!hasUnread || unreadCount <= 0) return const SizedBox.shrink();

  return Container(
    padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
    decoration: BoxDecoration(
      color: const Color(0xFFEF4444), // Vibrant alert red
      borderRadius: BorderRadius.circular(4), // Sleek, small border-radius
      boxShadow: [
        BoxShadow(
          color: Colors.black.withOpacity(0.08),
          blurRadius: 4,
          offset: const Offset(0, 1),
        )
      ],
    ),
    child: Text(
      unreadCount > 99 ? '99+' : '$unreadCount',
      style: const TextStyle(
        color: Colors.white,
        fontSize: 10,
        fontWeight: FontWeight.w700,
        letterSpacing: 0.2,
      ),
    ),
  );
}
```

---

## 4. Endpoints & Request Rules

### 1. Create Trip
* **Method:** `POST /api/v1/trips`
* **Content-Type:** `multipart/form-data`
* **Headers:** `Authorization: Bearer <token>`

| Field | Type | Required | Description / Validation |
| :--- | :--- | :--- | :--- |
| `file` | File | Yes | Trip cover photo |
| `trip_name` | String | Yes | Title of the trip |
| `date` | String | Yes | Format: `YYYY-MM-DD` (e.g. `2026-09-25`). **Must be in the future.** |
| `time` | String | Yes | Format: `HH:MM AM/PM` (e.g. `08:30 AM` or `08:30`). |
| `timezone` | String | Optional | Local timezone (e.g. `"Asia/Dhaka"`, `"America/New_York"`, or UTC offset `"+06:00"`). Default: `"UTC"`. Automatically converts local trip date & time to true UTC `start_datetime`. |
| `rsvp_deadline` | String | Optional | ISO-8601 string (e.g. `2026-09-22T23:59:00Z` or with local offset).<br>• Must be in the future.<br>• Must be **≤ trip start date and time**.<br>• If omitted, defaults to trip start time. |
| `open_spots` | Integer | Yes | Number of participant slots (`>= 1`) |
| `water_type` | String | Yes | `fresh`, `salt`, or `brackish` |
| `fishing_from` | String | Yes | `land` or `boat` |
| `boat_type` | String | If boat | Required if `fishing_from == "boat"` |
| `required_skill_level` | String | Yes | `all`, `beginner`, `intermediate`, `advanced` |
| `description` | String | Yes | Detailed description |
| `what_to_bring` | List / String | Optional | List or comma-separated string of gear |
| `city` | String | Yes | City name |
| `state` | String | Yes | State name |
| `meeting_address` | String | Yes | Meeting address (visible to host and approved buddies only) |

#### Possible Errors (HTTP 400):
- `"Trip start date and time must be in the future."`
- `"Invalid trip date or time format. Please provide date as YYYY-MM-DD and time as HH:MM AM/PM."`
- `"Invalid rsvp_deadline format. Please provide a valid ISO datetime (e.g., '2026-09-22T23:59:59Z')."`
- `"RSVP deadline must be in the future."`
- `"RSVP deadline cannot be later than the trip start date and time."`

---

### 2. Update Trip
* **Method:** `PUT /api/v1/trips/{trip_id}`
* **Content-Type:** `multipart/form-data`
* **Headers:** `Authorization: Bearer <token>`
* All fields from Create Trip are optional (including `timezone`).
* **Special Rule:** If updating `date`, `time`, or `timezone`, existing `rsvp_deadline` will be cross-checked. If the deadline would now exceed the new start time, the API returns HTTP 400 prompting the host to update the deadline too.

---

### 2.1 Get Feed & Trip Details with Optional Time Simulation (`?reference_datetime=`)
* **Endpoints:**
  - `GET /api/v1/trips?filter_type=browse&reference_datetime=2026-09-21T15:00:00Z`
  - `GET /api/v1/trips/{trip_id}?reference_datetime=2026-09-21T15:00:00Z`
  - `GET /api/v1/trips/{trip_id}/show-status?reference_datetime=2026-09-21T15:00:00Z`
* **Description:**
  Passing `?reference_datetime=` lets mobile developers and QA simulate how the app displays trips, countdown timers, and RSVP badges at any past or future timestamp without modifying device clocks or database entries. Defaults to current server UTC if omitted.

---

### 3. Request to Join Trip
* **Method:** `POST /api/v1/trips/{trip_id}/join-requests`
* **Headers:** `Authorization: Bearer <token>`

#### Error Responses to Handle in App (HTTP 400):
```json
// If RSVP deadline has passed:
{
  "detail": "The RSVP deadline for this trip has passed. You can no longer request to join."
}

// If spots are full:
{
  "detail": "No open spots available for this trip."
}

// If trip is already concluded/cancelled:
{
  "detail": "Cannot join a trip that is completed."
}

// If user already requested:
{
  "detail": "You have already submitted a pending request to join this trip."
}
```

---

### 4. Respond to Join Request (Host Only)
* **Method:** `POST /api/v1/trips/{trip_id}/join-requests/{request_id}/respond`
* **Query / Body:** `status=accepted` or `status=rejected`
* **Headers:** `Authorization: Bearer <token>`
* **Safeguards:**
  - Double-accepting is blocked (`"This join request has already been accepted."`).
  - Cannot accept requests on completed/cancelled trips.
  - Concurrency protected: spots cannot decrement below 0.

---

### 5. Trip Status & Countdown Details
* **Method:** `GET /api/v1/trips/{trip_id}/status`
* **Headers:** `Authorization: Bearer <token>`

#### Sample Response:
```json
{
  "trip_id": "6aaf6cbf15cc14e27c75f76e",
  "status": "upcoming",
  "is_completed": false,
  "is_rsvp_closed": false,
  "start_datetime": "2026-09-25T08:30:00Z",
  "remaining_seconds": 324600,
  "formatted_time_remaining": "3 days, 18 hours, 10 mins",
  "completed_at": null
}
```

---

## 5. Two-Way Reviews & Profiles

### 1. Submit Trip Review
* **Method:** `POST /api/v1/trips/{trip_id}/reviews`
* **Headers:** `Authorization: Bearer <token>`
* **Request Body:**
```json
{
  "rating": 5.0,
  "review_text": "Great fishing buddy! Punctual and great technique.",
  "reviewee_user_id": "6a6edb134db9b6b7b33c274b"
}
```
* **Rules:**
  - If Buddy reviews Host: `reviewee_user_id` can be host ID or left empty (defaults to host).
  - If Host reviews Buddy: `reviewee_user_id` must be the buddy's user ID.
  - Self-reviews are blocked.
  - Reviews can only be submitted once the trip is `completed` or after the trip date.

### 2. User Profile Stats
In `GET /api/v1/users/details` and `GET /api/v1/profile/users/{username}`:
```json
{
  "host_rating": 4.8,
  "host_reviews_count": 12,
  "buddy_rating": 5.0,
  "buddy_reviews_count": 7
}
```

---

## 6. WebSocket Events for Real-Time UI Updates

Connect to WebSocket at `ws://<host>:<port>/ws` and join trip room `trip_{trip_id}`:

| Event Name | Sent When | App Action |
| :--- | :--- | :--- |
| `trip_join_requested` | A buddy requests to join | Host sees incoming request badge |
| `join_request_responded` | Host accepts or rejects | Buddy sees updated status dialog |
| `member_joined` | Request accepted | Update participant list & `open_spots` |
| `member_left` | Member leaves / cancels | Update participant list & `open_spots` |
| `trip_completed` | 10h passed / host finished | Update UI to "Completed" badge |
| `trip_review_prompt` | 16h passed | Display Review Dialog prompt |

---

*For any questions or clarification regarding API endpoints, please contact the backend team.*
