# Reel Circle Mobile App (React Native) Integration Guide
**Backend API Updates & New Feature Documentation**
*Date: September 29, 2026*  
*Target Audience: React Native Mobile Development Team*

---

## 📋 Table of Contents
1. [Overview of Today's Changes](#1-overview-of-todays-changes)
2. [Profile & Subscription Details (`GET /api/v1/user-details/me`)](#2-profile--subscription-details-get-apiv1user-detailsme)
3. [Identity Verification vs. Email Verification (`is_identity_verified` vs `is_verified`)](#3-identity-verification-vs-email-verification)
4. [Trips Feed & New History Tabs (`GET /api/v1/trips`)](#4-trips-feed--new-history-tabs-get-apiv1trips)
5. [Advance Trip Reminders (Push & WebSocket Events)](#5-advance-trip-reminders-push--websocket-events)
6. [TypeScript Interfaces for React Native](#6-typescript-interfaces-for-react-native)

---

## 1. Overview of Today's Changes

| Feature | Type | What Changed |
| :--- | :--- | :--- |
| **Subscription Object** | Schema / Payload | `GET /api/v1/user-details/me` now returns a structured `subscription` object with status, tier, days remaining, and expiration timestamp. |
| **Identity Blue Badge** | Schema / Field | Verified host and joined member badges are governed by `is_identity_verified` (KYC Government ID) across trip details and user profile. |
| **Trip Feed Cleaning** | Filtering / Logic | `browse`, `buddies`, and `my_trips` strictly exclude past, completed, or cancelled trips. Only active/upcoming trips are returned. |
| **New History Tabs** | Query Param | Added 3 new feed filters to `GET /api/v1/trips`: `completed`, `cancelled`, and `history`. |
| **Advance Reminders** | Push / WebSocket | Background service dispatches 24-hour and 2-hour advance reminders to both Host and confirmed Buddies. |

---

## 2. Profile & Subscription Details (`GET /api/v1/user-details/me`)

### Endpoint
- **Method:** `GET`
- **URL:** `/api/v1/user-details/me`
- **Headers:** `Authorization: Bearer <JWT_ACCESS_TOKEN>`

### New Field: `subscription`
The response now includes a clean, nested `subscription` object reflecting the user's active RevenueCat status.

#### Sample JSON Response
```json
{
  "user_id": "6a6edb134db9b6b7b33c274b",
  "full_name": "Sadim",
  "username": "username",
  "profile_picture": "https://s3.example.com/profile.jpg",
  "city": "Mohakhali",
  "state": "Dhaka",
  "experience_label": "intermediate",
  "favorite_fishing": ["land-based"],
  "followers_count": 3,
  "total_reactions_count": 12,
  "host_rating": 4.8,
  "host_reviews_count": 5,
  "buddy_rating": 4.9,
  "buddy_reviews_count": 8,
  "unread_conversations_count": 0,
  "timezone": "UTC",
  "is_identity_verified": true,
  "is_verified": true,
  "subscription": {
    "is_active": true,
    "status": "active",
    "tier": "pro_monthly",
    "days_remaining": 28,
    "expires_at": "2026-10-27T12:00:00Z"
  }
}
```

### Mobile UI Recommendations
- **Active Subscription:** If `subscription.is_active === true`, display the **"PRO"** or tier badge next to their username.
- **Expiration Warning:** If `subscription.days_remaining !== null && subscription.days_remaining <= 3`, display a renewal prompt.
- **Free / Inactive:** If `subscription.is_active === false`, show the "Upgrade to Pro" banner.

---

## 3. Identity Verification vs. Email Verification

To avoid confusion in mobile UI badges:

| Field Name | Type | Meaning | How to Render in UI |
| :--- | :--- | :--- | :--- |
| `is_verified` | `boolean` | **Email Verification** (User confirmed their signup OTP). | Used for login/account activation guard. |
| `is_identity_verified` | `boolean` | **Government ID / KYC Verification** (Admin approved passport/NID). | **Display the Blue Checkmark Badge** 🔵 next to user's name/avatar. |

---

## 4. Trips Feed & New History Tabs (`GET /api/v1/trips`)

### Endpoint
- **Method:** `GET`
- **URL:** `/api/v1/trips`
- **Headers:** `Authorization: Bearer <JWT_ACCESS_TOKEN>`
- **Query Params:**
  - `filter_type` (string, default: `"browse"`)
  - `search` (string, optional)
  - `page` (number, default: `1`)
  - `size` (number, default: `10`)
  - `timezone` (string, optional, e.g. `"Asia/Dhaka"`)

### Updated Feed Tabs (`filter_type`)

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Fishing Trips Feed Tabs                         │
├─────────────┬─────────────┬─────────────┬─────────────┬────────────────┤
│   browse    │   buddies   │  my_trips   │  completed  │    history     │
│  (Upcoming) │  (Friends)  │ (My Active) │ (Past Done) │ (Full History) │
└─────────────┴─────────────┴─────────────┴─────────────┴────────────────┘
```

| `filter_type` Value | What it Displays | Exclusion Rules |
| :--- | :--- | :--- |
| **`browse`** *(Default)* | Discover open community fishing trips to join. | Excludes trips where user is host, already requested, already accepted, past/completed trips, and full trips (`open_spots <= 0`). |
| **`buddies`** *(or `my_buddies`)* | Upcoming trips hosted by or joined by user's buddies. | Excludes past, completed, and cancelled trips. |
| **`my_trips`** | User's **active upcoming trips** (where user is host OR requested/joined participant). | **STRICTLY EXCLUDES past, completed, and cancelled trips.** |
| **`completed`** *(NEW)* | All trips successfully completed in the past where the user was the **host** or an **accepted participant**. | Excludes pending/declined requests. |
| **`cancelled`** *(or `canceled`) (NEW)* | All trips that were cancelled. | Only includes trips user was part of. |
| **`history`** *(or `past`, `my_history`) (NEW)* | Complete trip history timeline (completed, cancelled, and expired trips). | Ideal for user's profile "Trip History" screen. |

### React Native Query Example
```typescript
import axios from 'axios';

export const fetchTripFeed = async ({
  filterType = 'browse',
  page = 1,
  size = 10,
  search = '',
  timezone = 'Asia/Dhaka',
}: {
  filterType?: 'browse' | 'buddies' | 'my_trips' | 'completed' | 'cancelled' | 'history';
  page?: number;
  size?: number;
  search?: string;
  timezone?: string;
}) => {
  const response = await axios.get('/api/v1/trips', {
    params: {
      filter_type: filterType,
      page,
      size,
      search: search || undefined,
      timezone,
    },
  });
  return response.data; // { items, total, page, size, has_more }
};
```

---

## 5. Advance Trip Reminders (Push & WebSocket Events)

The backend automated lifecycle worker now dispatches advance reminders for upcoming trips.

### Timing Logic
1. **Normal Trips (created ≥ 24 hours ahead):** Dispatched **24 hours** before trip start time.
2. **Short-Notice Trips (created between 2 and 24 hours ahead):** Dispatched **2 hours** before trip start time.
3. **Immediate Trips (created < 2 hours ahead):** No reminder dispatched.

### Notification Channels
1. **Bell Notification:** Stored in `user_notifications` database collection.
2. **OneSignal Mobile Push:** Sent to device.
3. **WebSocket Event:** Sent in real-time if user has an active WebSocket connection.

### WebSocket Payloads

#### Host Reminder Event
```json
{
  "event": "trip_reminder_24h", // or "trip_reminder_2h"
  "trip_id": "675a89b1c2e3f4a5b6c7d8e9",
  "trip_name": "Lake Fishing Expedition",
  "role": "host",
  "route": "/trips/675a89b1c2e3f4a5b6c7d8e9"
}
```

#### Buddy Reminder Event
```json
{
  "event": "trip_reminder_24h", // or "trip_reminder_2h"
  "trip_id": "675a89b1c2e3f4a5b6c7d8e9",
  "trip_name": "Lake Fishing Expedition",
  "role": "buddy",
  "host_name": "Captain John",
  "route": "/trips/675a89b1c2e3f4a5b6c7d8e9"
}
```

### Deep Linking in React Native
When a user taps the Push Notification or in-app bell notification, navigate using `route` or `target_id`:
```typescript
const handleNotificationClick = (notification: any) => {
  if (
    notification.type === 'TRIP_REMINDER_24H' ||
    notification.type === 'TRIP_REMINDER_2H'
  ) {
    navigation.navigate('TripDetailsScreen', { tripId: notification.target_id });
  }
};
```

---

## 6. TypeScript Interfaces for React Native

Copy and paste these updated types directly into your mobile app codebase (e.g. `src/types/api.ts`):

```typescript
// Subscription Object
export interface UserSubscriptionSummary {
  is_active: boolean;
  status: 'none' | 'trial' | 'active' | 'cancelled' | 'expired' | 'billing_issue' | 'lifetime' | string;
  tier: string | null;
  days_remaining: number | null;
  expires_at: string | null;
}

// User Profile Me Response
export interface UserDetailsResponse {
  user_id: string;
  profile_picture: string | null;
  full_name: string;
  username: string;
  city: string;
  state: string;
  experience_label: 'beginner' | 'intermediate' | 'advanced' | string;
  favorite_fishing: string[];
  phone_number?: string | null;
  followers_count: number;
  total_reactions_count: number;
  host_rating: number;
  host_reviews_count: number;
  buddy_rating: number;
  buddy_reviews_count: number;
  unread_conversations_count: number;
  timezone: string;
  is_identity_verified: boolean;
  is_verified: boolean;
  subscription: UserSubscriptionSummary;
  created_at: string;
  updated_at: string;
}

// Trip Feed Filter Type
export type TripFeedFilterType =
  | 'browse'
  | 'buddies'
  | 'my_buddies'
  | 'my_trips'
  | 'completed'
  | 'cancelled'
  | 'canceled'
  | 'history'
  | 'past'
  | 'my_history';

// Trip Feed List Response
export interface TripListResponse {
  items: TripItem[];
  total: number;
  page: number;
  size: number;
  offset: number;
  has_more: boolean;
}

// Individual Trip Item
export interface TripItem {
  id: string;
  trip_name: string;
  trip_cover_photo: string;
  water_type: 'fresh' | 'salt' | 'brackish';
  fishing_from: 'land' | 'boat';
  boat_type?: string | null;
  required_skill_level: 'all' | 'beginner' | 'intermediate' | 'advanced';
  description: string;
  what_to_bring: string[];
  date: string;
  time: string;
  timezone: string;
  venue_date: string;
  venue_time: string;
  venue_timezone: string;
  start_datetime?: string | null;
  rsvp_deadline?: string | null;
  is_rsvp_closed: boolean;
  open_spots: number;
  city?: string | null;
  state?: string | null;
  meeting_address?: string | null;
  status: 'upcoming' | 'completed' | 'cancelled';
  owner: {
    owner_id: string;
    owner_name?: string | null;
    owner_username?: string | null;
    owner_profile_picture?: string | null;
    owner_is_verified: boolean; // KYC Identity Verified
    unread_message_count: number;
    has_unread_messages: boolean;
  };
  joined_members: Array<{
    user_id: string;
    full_name?: string | null;
    username?: string | null;
    profile_picture?: string | null;
    is_identity_verified: boolean; // KYC Identity Verified
    is_verified: boolean;
  }>;
  total_member_already_join: number;
  is_owner: boolean;
  my_join_status: 'none' | 'pending' | 'accepted' | 'declined';
}
```

---
*For any backend questions or edge-case testing, please contact the Backend Team.*
