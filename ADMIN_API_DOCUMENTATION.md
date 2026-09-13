# Reel Circle Admin API (Port 7778)

**OpenAPI Specification**: `OAS 3.1`
**Target Environment**: Reel Circle Admin API (Port `7778`)
**Base URL**: `http://16.171.139.116:7778/api/v1` *(Local: `http://localhost:7778/api/v1`)*
**OpenAPI JSON**: [http://16.171.139.116:7778/openapi.json](http://16.171.139.116:7778/openapi.json)
**Interactive Swagger UI**: [http://16.171.139.116:7778/docs](http://16.171.139.116:7778/docs)

---

## 📌 Table of Contents
1. [Authentication](#authentication)
2. [Admin Dashboard Sidebar](#admin-dashboard-sidebar)
3. [Admin Profile Management](#admin-profile-management)
4. [Admin Verification Flow](#admin-verification-flow)
5. [Admin Notifications](#admin-notifications)
6. [Admin CMS & Content Management](#admin-cms-content-management)
7. [Admin Post Moderation](#admin-post-moderation)
8. [Admin Advertisement Management](#admin-advertisement-management)
9. [Health Check](#health-check)

---

## 🔑 Authentication Scheme
Reel Circle API uses standard **Bearer JWT authentication**.
Pass the returned `access_token` in the HTTP Authorization header:

```http
Authorization: Bearer <YOUR_ACCESS_TOKEN>
```

---

## ⚡ WebSocket Endpoints & Proximity Channels

### 1. Map Pins & Live GPS Location Channel
- **URL**: `ws://16.171.139.116:7777/api/v1/ws/maps/pins?token=YOUR_JWT_ACCESS_TOKEN`
- **Purpose**: Real-time live map report pin streaming and GPS location heartbeat updates.
- **Client Frame (Send Live GPS Position)**:
```json
{
  "type": "location_update",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 12.5,
  "heading_degrees": 180.0,
  "accuracy_meters": 4.5
}
```
- **Server Frame (Quarter-Mile Hazard Alert Broadcast)**:
```json
{
  "event": "hazard_proximity_alert",
  "distance_miles": 0.18,
  "distance_meters": 290.0,
  "pin": {
    "id": "64f8a9e102f4a56c7d8e9f99",
    "title": "Submerged Tree Stump",
    "category": "hazard",
    "description": "Large tree stump right beneath surface near channel marker 4",
    "latitude": 25.7620,
    "longitude": -80.1920,
    "address": "Biscayne Bay South Channel",
    "expires_at": "2026-08-30T11:00:00Z",
    "is_my_pin": false,
    "created_at": "2026-08-30T10:00:00Z"
  }
}
```

---

## ⚠️ Standard Error Response Format
```json
{
  "detail": "Error description or failure reason"
}
```
---


# Authentication

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/signin` | Signin | Public |
| `POST` | `/api/v1/auth/refresh` | Refresh Token | Public |
| `POST` | `/api/v1/auth/signout` | Signout | User Bearer |
| `POST` | `/api/v1/auth/forgot-password` | Forgot Password | Public |
| `POST` | `/api/v1/auth/reset-password` | Reset Password | Public |
| `POST` | `/api/v1/auth/change-password` | Change Password | User Bearer |
| `GET` | `/api/v1/auth/me` | Get Me | User Bearer |
| `POST` | `/api/v1/auth/admin/create-admin` | Create Admin User | Secret Key (Parameter / Body) |

---

### `POST` /api/v1/auth/signin
**Summary**: Signin  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Authenticate admin with email and password.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Registered user email |
| `password` | `string` | **Yes** | Account password |
| `onesignal_id` | `string` | No | Optional OneSignal notification player ID |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com",
  "password": "SecurePass123!",
  "onesignal_id": "66cd1234567890abcdef1234"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "role": "Admin",
    "is_verified": true,
    "is_identity_verified": false,
    "is_onboarding_complete": false,
    "is_blocked": false,
    "onesignal_id": "...",
    "created_at": "...",
    "updated_at": "..."
  }
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/auth/refresh
**Summary**: Refresh Token  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Obtain new access token using a valid refresh token.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `refresh_token` | `string` | **Yes** | Valid JWT refresh token |

**Example Request Body (JSON)**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "role": "Admin",
    "is_verified": true,
    "is_identity_verified": false,
    "is_onboarding_complete": false,
    "is_blocked": false,
    "onesignal_id": "...",
    "created_at": "...",
    "updated_at": "..."
  }
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/auth/signout
**Summary**: Signout  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Sign out current admin and revoke authentication token.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

---

### `POST` /api/v1/auth/forgot-password
**Summary**: Forgot Password  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Request a 6-digit OTP for resetting account password.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Registered user email to receive reset OTP |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/auth/reset-password
**Summary**: Reset Password  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Verify OTP and reset password. Returns access token and refresh token.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Registered user email |
| `otp` | `string` | **Yes** | 6-digit reset OTP code |
| `new_password` | `string` | No | Optional new secure password |
| `confirm_new_password` | `string` | No | Optional confirmation of new password |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com",
  "otp": "123456",
  "new_password": "SecurePass123!",
  "confirm_new_password": "SecurePass123!"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "role": "Admin",
    "is_verified": true,
    "is_identity_verified": false,
    "is_onboarding_complete": false,
    "is_blocked": false,
    "onesignal_id": "...",
    "created_at": "...",
    "updated_at": "..."
  }
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/auth/change-password
**Summary**: Change Password  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Change password for currently authenticated admin.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `old_password` | `string` | **Yes** | Current password |
| `new_password` | `string` | **Yes** | New secure password |
| `confirm_new_password` | `string` | **Yes** | Confirmation of new password |

**Example Request Body (JSON)**:
```json
{
  "old_password": "SecurePass123!",
  "new_password": "SecurePass123!",
  "confirm_new_password": "SecurePass123!"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/auth/me
**Summary**: Get Me  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve details of currently authenticated admin.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "email": "admin.roberts@reelcircle.com",
  "role": "Admin",
  "is_verified": true,
  "is_identity_verified": false,
  "is_onboarding_complete": false,
  "is_blocked": false,
  "onesignal_id": "66cd1234567890abcdef1234",
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

---

### `POST` /api/v1/auth/admin/create-admin
**Summary**: Create Admin User  
**Authorization**: `Admin Creation Secret Key (via query parameter ?secret_key=... or JSON body)`

**Description**:  
Create a new Admin user using the `ADMIN_CREATION_SECRET` configured in `.env`. The secret key must be passed via the `secret_key` query parameter or inside the JSON request body.

#### Query Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `secret_key` | `string` | **Optional\*** | Admin creation secret key from `.env` (*Required if not provided in JSON body) |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Admin email address |
| `password` | `string` | **Yes** | Secure password for admin |
| `confirm_password` | `string` | **Yes** | Confirm admin password |
| `secret_key` | `string` | **Optional\*** | Admin creation secret key from `.env` (*Required if not provided in query param) |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com",
  "password": "SecurePass123!",
  "confirm_password": "SecurePass123!",
  "secret_key": "rc_admin_secret_2026_x9k2"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Dashboard Sidebar

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/dashboard/stats` | Get Dashboard Summary Cards Stats | Admin Bearer |
| `GET` | `/api/v1/admin/dashboard/activities` | Get Dashboard Activity Analytics | Admin Bearer |
| `GET` | `/api/v1/admin/dashboard/recent-users` | Get Recently Joined Users (Dashboard Widget) | Admin Bearer |
| `GET` | `/api/v1/admin/users` | List All Users (Admin User Management / View All) | Admin Bearer |
| `GET` | `/api/v1/admin/users/hidden` | List Hidden Users | Admin Bearer |
| `GET` | `/api/v1/admin/users/blocked` | List Blocked Users | Admin Bearer |
| `GET` | `/api/v1/admin/users/{user_id}` | Get Single User Details (Admin View) | Admin Bearer |
| `PATCH` | `/api/v1/admin/users/{user_id}/status` | Update User Account Status (Block / Unblock) | Admin Bearer |
| `PATCH` | `/api/v1/admin/users/{user_id}/hide` | Hide / Unhide User from Dashboard | Admin Bearer |

---

### `GET` /api/v1/admin/dashboard/stats
**Summary**: Get Dashboard Summary Cards Stats  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve live aggregate metrics for the 5 dashboard cards: Total Users, Verified Anglers, Pending Verify, Reported Posts, Help & Support.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "total_users": 12,
  "verified_anglers": 1,
  "pending_verify": 1,
  "reported_posts": 1,
  "help_and_support": 1
}
```

---

### `GET` /api/v1/admin/dashboard/activities
**Summary**: Get Dashboard Activity Analytics  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve activity metrics (Users Joined, New Verifications, New Help & Support) with percentage change comparison against previous period. Supported periods: today, yesterday, last_7_days, last_30_days, this_month.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `period` | `string` | No | `today` | Time period: today, yesterday, last_7_days, last_30_days, this_month |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "period": "Period",
  "users_joined": {
    "count": 12,
    "previous_count": 12,
    "percentage_change": 5.0,
    "trend": "Trend",
    "comparison_text": "Comparison Text"
  },
  "new_verifications": {
    "count": 12,
    "previous_count": 12,
    "percentage_change": 5.0,
    "trend": "Trend",
    "comparison_text": "Comparison Text"
  },
  "new_help_and_support": {
    "count": 12,
    "previous_count": 12,
    "percentage_change": 5.0,
    "trend": "Trend",
    "comparison_text": "Comparison Text"
  }
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/dashboard/recent-users
**Summary**: Get Recently Joined Users (Dashboard Widget)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve recently registered users (excluding hidden accounts) with formatted join date, status badges (Active, Blocked, Unverified), profile picture, and pagination.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Offset skip position |
| `search` | `string` | No | `None` | Search by name, username, or email |
| `status_filter` | `string` | No | `None` | Filter by status: active, blocked, hidden, unverified |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_name": "User Name",
      "full_name": "...",
      "username": "...",
      "email": "admin.roberts@reelcircle.com",
      "profile_picture": "...",
      "joined_on": "Joined On",
      "created_at": "2026-08-30T12:00:00.000Z",
      "status": "active",
      "is_blocked": true,
      "blocked_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "is_identity_verified": true,
      "is_verified": true,
      "is_onboarding_complete": true
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/users
**Summary**: List All Users (Admin User Management / View All)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Full paginated list of all users with search and status filtering for admin user management view.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Offset skip position |
| `search` | `string` | No | `None` | Search by name, username, or email |
| `status_filter` | `string` | No | `None` | Filter by status: active, blocked, hidden, unverified |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_name": "User Name",
      "full_name": "...",
      "username": "...",
      "email": "admin.roberts@reelcircle.com",
      "profile_picture": "...",
      "joined_on": "Joined On",
      "created_at": "2026-08-30T12:00:00.000Z",
      "status": "active",
      "is_blocked": true,
      "blocked_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "is_identity_verified": true,
      "is_verified": true,
      "is_onboarding_complete": true
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/users/hidden
**Summary**: List Hidden Users  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of users hidden from the main dashboard.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Offset skip position |
| `search` | `string` | No | `None` | Search by name, username, or email |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_name": "User Name",
      "full_name": "...",
      "username": "...",
      "email": "admin.roberts@reelcircle.com",
      "profile_picture": "...",
      "joined_on": "Joined On",
      "created_at": "2026-08-30T12:00:00.000Z",
      "status": "active",
      "is_blocked": true,
      "blocked_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "is_identity_verified": true,
      "is_verified": true,
      "is_onboarding_complete": true
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/users/blocked
**Summary**: List Blocked Users  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of all blocked user accounts with their blocked reason.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Offset skip position |
| `search` | `string` | No | `None` | Search by name, username, or email |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_name": "User Name",
      "full_name": "...",
      "username": "...",
      "email": "admin.roberts@reelcircle.com",
      "profile_picture": "...",
      "joined_on": "Joined On",
      "created_at": "2026-08-30T12:00:00.000Z",
      "status": "active",
      "is_blocked": true,
      "blocked_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "is_identity_verified": true,
      "is_verified": true,
      "is_onboarding_complete": true
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/users/{user_id}
**Summary**: Get Single User Details (Admin View)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve comprehensive user details, identity verification info, and platform statistics for viewing a user from the dashboard table.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "email": "admin.roberts@reelcircle.com",
  "role": "admin",
  "is_verified": true,
  "is_identity_verified": true,
  "is_onboarding_complete": true,
  "is_blocked": true,
  "blocked_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "created_at": "2026-08-30T12:00:00.000Z",
  "last_active_at": "2026-08-30T12:00:00.000Z",
  "user_details": {},
  "verification_info": {},
  "stats": {}
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/users/{user_id}/status
**Summary**: Update User Account Status (Block / Unblock)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Block or unblock a user account from the dashboard actions table.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `is_blocked` | `boolean` | **Yes** | True to block user, False to unblock user |
| `reason` | `string` | No | Optional administrative reason for blocking/unblocking |

**Example Request Body (JSON)**:
```json
{
  "is_blocked": true,
  "reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/users/{user_id}/hide
**Summary**: Hide / Unhide User from Dashboard  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Hide user account from displaying on the main dashboard widget, or unhide back to dashboard.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `is_hidden` | `boolean` | **Yes** | True to hide user account from dashboard, False to unhide |
| `reason` | `string` | No | Optional administrative reason for hiding user |

**Example Request Body (JSON)**:
```json
{
  "is_hidden": true,
  "reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Profile Management

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/profile` | Get Logged-in Admin Profile Information (Manage Profile Screen) | Admin Bearer |
| `PATCH` | `/api/v1/admin/profile` | Update Admin Profile (Update Profile Button Action) | Admin Bearer |
| `PATCH` | `/api/v1/admin/profile/password` | Update Admin Password (Update Password Button Action) | Admin Bearer |

---

### `GET` /api/v1/admin/profile
**Summary**: Get Logged-in Admin Profile Information (Manage Profile Screen)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve the authenticated admin's profile information matching the **Manage Profile** screen.

**Fields Returned**:
- `full_name`: Admin Full Name (e.g. `Roberts Junior`).
- `email`: Admin Email Address (e.g. `robert@canalotto.com`).
- `phone_number`: Contact Phone / WhatsApp (e.g. `+1 919 555 0194`).
- `initials`: 2-letter avatar initials badge (e.g. `RJ`).
- `profile_picture`: AWS S3 avatar URL or null.
- `role`: User role (`Admin`).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "email": "admin.roberts@reelcircle.com",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "phone_number": "+1 555 123 4567",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "initials": "JD",
  "role": "admin",
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

---

### `PATCH` /api/v1/admin/profile
**Summary**: Update Admin Profile (Update Profile Button Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update the admin's personal information and avatar picture.

**Supported Fields**:
- `full_name`: Admin Full Name (e.g. `Roberts Junior`).
- `phone_number`: Contact Phone / WhatsApp number (e.g. `+1 919 555 0194`).
- `email`: Admin Email Address.
- `file`: Optional new profile picture image file (JPG, PNG, WebP).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `full_name` | `string` | No | Updated full name (e.g. Roberts Junior) |
| `phone_number` | `string` | No | Contact Phone / WhatsApp (e.g. +1 919 555 0194) |
| `email` | `string` | No | Updated admin email address |
| `file` | `string` | No | Optional profile picture / avatar image |

**Example Request (Multipart / Form-Data)**:
```http
PATCH /api/v1/admin/profile HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

full_name: Roberts Junior
phone_number: +1 555 123 4567
email: admin.roberts@reelcircle.com
file: sample_string
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "email": "admin.roberts@reelcircle.com",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "phone_number": "+1 555 123 4567",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "initials": "JD",
  "role": "admin",
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/profile/password
**Summary**: Update Admin Password (Update Password Button Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Change the logged-in admin's account password.

**Fields**:
- `current_password`: Current account password.
- `new_password`: New password (minimum 8 characters).
- `confirm_password`: Must match `new_password` exactly.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `current_password` | `string` | **Yes** | Current account password for verification |
| `new_password` | `string` | **Yes** | New password (minimum 8 characters) |
| `confirm_password` | `string` | **Yes** | Must match new_password exactly |

**Example Request Body (JSON)**:
```json
{
  "current_password": "SecurePass123!",
  "new_password": "SecurePass123!",
  "confirm_password": "SecurePass123!"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "profile": {
    "id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "full_name": "Roberts Junior",
    "username": "...",
    "phone_number": "...",
    "profile_picture": "...",
    "initials": "JD",
    "role": "admin",
    "created_at": "2026-08-30T12:00:00.000Z",
    "updated_at": "2026-08-30T12:00:00.000Z"
  }
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Verification Flow

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/verifications` | Get Paginated Verification Requests List | Admin Bearer |
| `GET` | `/api/v1/admin/verifications/hidden` | Get Hidden Verification Requests List | Admin Bearer |
| `GET` | `/api/v1/admin/verifications/{verification_id}` | Get Single Verification Request Details | Admin Bearer |
| `PATCH` | `/api/v1/admin/verifications/{verification_id}/approve` | Approve Identity Verification Request | Admin Bearer |
| `PATCH` | `/api/v1/admin/verifications/{verification_id}/reject` | Reject Identity Verification Request | Admin Bearer |
| `PATCH` | `/api/v1/admin/verifications/{verification_id}/hide` | Hide / Unhide Verification Request | Admin Bearer |
| `PATCH` | `/api/v1/admin/verifications/{verification_id}/ban` | Ban / Block User from Verification | Admin Bearer |
| `PATCH` | `/api/v1/admin/verifications/{verification_id}/status` | Approve or Reject Verification Request (Combined Status Endpoint) | Admin Bearer |

---

### `GET` /api/v1/admin/verifications
**Summary**: Get Paginated Verification Requests List  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve a paginated list of identity verification requests for admin review. By default, returns active (non-hidden) verification requests. Each record is populated with the applicant's profile details (full_name, username, email, profile_picture, city, state, is_blocked).

**Supported Status Filter Values**:
- `draft`: Initial step submitted without selfie
- `pending_admin_approval`: Awaiting admin review
- `approved`: Approved identity verifications
- `rejected`: Rejected identity verifications

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number (1-indexed) |
| `size` | `integer` | No | `10` | Items per page (max 100) |
| `offset` | `integer` | No | `None` | Pagination skip offset (alternative to page) |
| `status` | `Enum (`draft`, `pending_admin_approval`, `approved`, `rejected`)` | No | `None` | Filter by status: draft, pending_admin_approval, approved, rejected |
| `is_hidden` | `boolean` | No | `False` | Set True to query hidden requests, False to query active queue (default: False) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "id_type": "nid",
      "id_front_url": "https://example.com/promo",
      "id_back_url": "...",
      "is_agree_accurate": true,
      "selfie_url": "...",
      "status": "draft",
      "rejection_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "user_details": "...",
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/verifications/hidden
**Summary**: Get Hidden Verification Requests List  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve a paginated list of identity verification requests that have been hidden from the main review queue.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number (1-indexed) |
| `size` | `integer` | No | `10` | Items per page (max 100) |
| `offset` | `integer` | No | `None` | Pagination skip offset |
| `status` | `Enum (`draft`, `pending_admin_approval`, `approved`, `rejected`)` | No | `None` | Filter by status: draft, pending_admin_approval, approved, rejected |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "id_type": "nid",
      "id_front_url": "https://example.com/promo",
      "id_back_url": "...",
      "is_agree_accurate": true,
      "selfie_url": "...",
      "status": "draft",
      "rejection_reason": "...",
      "is_hidden": false,
      "hidden_reason": "...",
      "user_details": "...",
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/verifications/{verification_id}
**Summary**: Get Single Verification Request Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve complete verification request document by ID including uploaded document URLs (front, back, selfie), rejection reason, hide status, and applicant profile details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/verifications/{verification_id}/approve
**Summary**: Approve Identity Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Approve the specified identity verification request.
- Sets verification `status` to `approved`.
- Sets `is_identity_verified` to `True` on the applicant's user record in the `users` collection.
- Automatically sends an in-app system push notification to the user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/verifications/{verification_id}/reject
**Summary**: Reject Identity Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Reject the specified identity verification request with a mandatory reason.
- Sets verification `status` to `rejected` and stores `rejection_reason`.
- Sets `is_identity_verified` to `False` on the applicant's user record.
- Sends an in-app system push notification to the applicant containing the rejection reason.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `rejection_reason` | `string` | **Yes** | Reason for rejecting verification request (e.g. 'Blurry document photo', 'Document is expired', 'Selfie does not match photo on ID') |

**Example Request Body (JSON)**:
```json
{
  "rejection_reason": "Rejection Reason"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/verifications/{verification_id}/hide
**Summary**: Hide / Unhide Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Hide this verification request from the main review queue (or unhide back to the active queue).
- Pass `{"is_hidden": true, "reason": "Duplicate attempt"}` to hide.
- Pass `{"is_hidden": false}` to restore to the active review queue.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `is_hidden` | `boolean` | No | True to hide verification request from active queue, False to unhide back to active queue |
| `reason` | `string` | No | Optional administrative reason for hiding the verification request |

**Example Request Body (JSON)**:
```json
{
  "is_hidden": true,
  "reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/verifications/{verification_id}/ban
**Summary**: Ban / Block User from Verification  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Immediately ban/block the applicant account associated with this verification request.
- Sets `is_blocked: True` and stores `blocked_reason` on the `users` collection.
- Marks the verification request status as `rejected` with the ban reason.
- Revokes applicant active sign-in access immediately.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `reason` | `string` | **Yes** | Administrative reason for blocking / banning user (e.g. 'Uploaded fraudulent government documents', 'Fake identity attempt') |

**Example Request Body (JSON)**:
```json
{
  "reason": "Reason"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/verifications/{verification_id}/status
**Summary**: Approve or Reject Verification Request (Combined Status Endpoint)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Approve or reject a user identity verification request via status field.
- Supported status values: `approved`, `rejected`.
- If approved, sets `is_identity_verified` to `True`.
- If rejected, sets `is_identity_verified` to `False` and stores `rejection_reason`.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `status` | `Enum (`draft`, `pending_admin_approval`, `approved`, `rejected`)` | **Yes** | New verification status: 'approved' or 'rejected' |
| `rejection_reason` | `string` | No | Mandatory/optional reason if status is 'rejected' |

**Example Request Body (JSON)**:
```json
{
  "status": "draft",
  "rejection_reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "id_type": "nid",
  "id_front_url": "https://example.com/promo",
  "id_back_url": "https://example.com/promo",
  "is_agree_accurate": true,
  "selfie_url": "https://example.com/promo",
  "status": "draft",
  "rejection_reason": "sample_string",
  "is_hidden": false,
  "hidden_reason": "sample_string",
  "user_details": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "...",
    "username": "...",
    "profile_picture": "...",
    "city": "...",
    "state": "...",
    "is_blocked": false,
    "blocked_reason": "..."
  },
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Notifications

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/notifications` | Get Admin Notifications (Paginated) | Admin Bearer |
| `PATCH` | `/api/v1/admin/notifications/read-all` | Mark All Notifications As Read | Admin Bearer |
| `GET` | `/api/v1/admin/notifications/{notification_id}` | Get Notification Details By ID | Admin Bearer |
| `DELETE` | `/api/v1/admin/notifications/{notification_id}` | Delete Admin Notification | Admin Bearer |
| `PATCH` | `/api/v1/admin/notifications/{notification_id}/read` | Mark Notification As Read | Admin Bearer |

---

### `GET` /api/v1/admin/notifications
**Summary**: Get Admin Notifications (Paginated)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of admin notifications with total, page, size, offset, unread_count, and has_more. Admin access required.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |
| `is_read` | `boolean` | No | `None` | Optional filter by read status (true/false) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "type": "USER_ONBOARDED",
      "title": "Police Speed Check Ahead",
      "message": "Location updated successfully.",
      "user_id": "66cd1234567890abcdef1234",
      "user_details": "...",
      "is_read": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "unread_count": 12,
  "has_more": true
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/notifications/read-all
**Summary**: Mark All Notifications As Read  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark all unread admin notifications as read. Admin access required.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

---

### `GET` /api/v1/admin/notifications/{notification_id}
**Summary**: Get Notification Details By ID  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Get detailed notification info including embedded user details. Automatically marks the notification as read. Admin access required.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `notification_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "type": "USER_ONBOARDED",
  "title": "Police Speed Check Ahead",
  "message": "Location updated successfully.",
  "user_id": "66cd1234567890abcdef1234",
  "user_details": {},
  "is_read": false,
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `DELETE` /api/v1/admin/notifications/{notification_id}
**Summary**: Delete Admin Notification  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete an admin notification by ID. Admin access required.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `notification_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/notifications/{notification_id}/read
**Summary**: Mark Notification As Read  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark a specific admin notification as read by ID. Admin access required.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `notification_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "type": "USER_ONBOARDED",
  "title": "Police Speed Check Ahead",
  "message": "Location updated successfully.",
  "user_id": "66cd1234567890abcdef1234",
  "user_details": {},
  "is_read": false,
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin CMS & Content Management

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/cms/terms-and-conditions` | Get Terms & Conditions (Admin) | Admin Bearer |
| `PUT` | `/api/v1/admin/cms/terms-and-conditions` | Update Terms & Conditions (Admin) | Admin Bearer |
| `GET` | `/api/v1/admin/cms/privacy-policy` | Get Privacy Policy (Admin) | Admin Bearer |
| `PUT` | `/api/v1/admin/cms/privacy-policy` | Update Privacy Policy (Admin) | Admin Bearer |
| `GET` | `/api/v1/admin/cms/legal-company-info` | Get Legal & Company Info (Admin) | Admin Bearer |
| `PUT` | `/api/v1/admin/cms/legal-company-info` | Update Legal & Company Info (Admin) | Admin Bearer |
| `GET` | `/api/v1/admin/cms/faqs` | Get All FAQs (Admin) | Admin Bearer |
| `POST` | `/api/v1/admin/cms/faqs` | Create FAQ (Admin) | Admin Bearer |
| `PUT` | `/api/v1/admin/cms/faqs/{faq_id}` | Update FAQ (Admin) | Admin Bearer |
| `DELETE` | `/api/v1/admin/cms/faqs/{faq_id}` | Delete FAQ (Admin) | Admin Bearer |
| `GET` | `/api/v1/admin/cms/support-tickets` | Get User Support Tickets (Admin) | Admin Bearer |
| `POST` | `/api/v1/admin/cms/support-tickets/{ticket_id}/reply` | Reply to User Support Ticket (Admin) | Admin Bearer |

---

### `GET` /api/v1/admin/cms/terms-and-conditions
**Summary**: Get Terms & Conditions (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current Terms & Conditions document.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "14 March 2026",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

---

### `PUT` /api/v1/admin/cms/terms-and-conditions
**Summary**: Update Terms & Conditions (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update Terms & Conditions document content, title, and last_updated date.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Title of Terms & Conditions page |
| `last_updated` | `string` | No | Last updated date string (e.g. '14 March 2026') |
| `content` | `string` | **Yes** | Full text/markdown content for Terms & Conditions |

**Example Request Body (JSON)**:
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "sample_string",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "14 March 2026",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/cms/privacy-policy
**Summary**: Get Privacy Policy (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current Privacy Policy document.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "14 March 2026",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

---

### `PUT` /api/v1/admin/cms/privacy-policy
**Summary**: Update Privacy Policy (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update Privacy Policy document content, title, and last_updated date.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Title of Privacy Policy page |
| `last_updated` | `string` | No | Last updated date string |
| `content` | `string` | **Yes** | Full text/markdown content for Privacy Policy |

**Example Request Body (JSON)**:
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "sample_string",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "title": "Police Speed Check Ahead",
  "last_updated": "14 March 2026",
  "content": "Police vehicle monitoring speed near boat ramp."
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/cms/legal-company-info
**Summary**: Get Legal & Company Info (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current Legal & Company Info fields.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "company_name": "ReelCircle",
  "business_type": "Fishing Community & Social Networking Platform",
  "registered_address": "100 Ocean Drive, Miami, FL",
  "jurisdiction": "To Be Confirmed",
  "contact_email": "admin.roberts@reelcircle.com",
  "official_website": "https://www.reelcircle.com"
}
```

---

### `PUT` /api/v1/admin/cms/legal-company-info
**Summary**: Update Legal & Company Info (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update company_name, business_type, registered_address, jurisdiction, contact_email, or official_website.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `company_name` | `string` | No | Company name |
| `business_type` | `string` | No | Business type description |
| `registered_address` | `string` | No | Registered business address |
| `jurisdiction` | `string` | No | Legal jurisdiction |
| `contact_email` | `string` | No | Official support contact email |
| `official_website` | `string` | No | Official website URL |

**Example Request Body (JSON)**:
```json
{
  "company_name": "sample_string",
  "business_type": "sample_string",
  "registered_address": "100 Ocean Drive, Miami, FL",
  "jurisdiction": "sample_string",
  "contact_email": "admin.roberts@reelcircle.com",
  "official_website": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "company_name": "ReelCircle",
  "business_type": "Fishing Community & Social Networking Platform",
  "registered_address": "100 Ocean Drive, Miami, FL",
  "jurisdiction": "To Be Confirmed",
  "contact_email": "admin.roberts@reelcircle.com",
  "official_website": "https://www.reelcircle.com"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/cms/faqs
**Summary**: Get All FAQs (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve list of all FAQs sorted by order.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
[
  {
    "id": "66cd1234567890abcdef1234",
    "question": "Question",
    "answer": "Answer",
    "order": 0,
    "created_at": "2026-08-30T12:00:00.000Z",
    "updated_at": "2026-08-30T12:00:00.000Z"
  }
]
```

---

### `POST` /api/v1/admin/cms/faqs
**Summary**: Create FAQ (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Create a new FAQ item.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `question` | `string` | **Yes** | FAQ Question text |
| `answer` | `string` | **Yes** | FAQ Answer text |
| `order` | `integer` | No | Display sort order index |

**Example Request Body (JSON)**:
```json
{
  "question": "Question",
  "answer": "Answer",
  "order": 0
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "question": "Question",
  "answer": "Answer",
  "order": 0,
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PUT` /api/v1/admin/cms/faqs/{faq_id}
**Summary**: Update FAQ (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update an existing FAQ question, answer, or sort order.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `faq_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `question` | `string` | No | Question |
| `answer` | `string` | No | Answer |
| `order` | `integer` | No | Order |

**Example Request Body (JSON)**:
```json
{
  "question": "sample_string",
  "answer": "sample_string",
  "order": 1
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "question": "Question",
  "answer": "Answer",
  "order": 0,
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `DELETE` /api/v1/admin/cms/faqs/{faq_id}
**Summary**: Delete FAQ (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete an FAQ item by faq_id.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `faq_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "message": "Location updated successfully.",
  "data": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/cms/support-tickets
**Summary**: Get User Support Tickets (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of user submitted Help & Support contact messages.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "...",
      "reason_for_contact": "Reason For Contact",
      "description": "Police vehicle monitoring speed near boat ramp.",
      "status": "active",
      "admin_reply": "...",
      "replied_at": "...",
      "created_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/admin/cms/support-tickets/{ticket_id}/reply
**Summary**: Reply to User Support Ticket (Admin)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Admin submits a response to a user support ticket and updates status.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `ticket_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `admin_reply` | `string` | **Yes** | Admin reply text to user ticket |
| `status` | `string` | No | Updated ticket status: 'replied', 'resolved', or 'closed' |

**Example Request Body (JSON)**:
```json
{
  "admin_reply": "Admin Reply",
  "status": "active"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "reason_for_contact": "Reason For Contact",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "status": "active",
  "admin_reply": "sample_string",
  "replied_at": "2026-08-30T12:00:00.000Z",
  "created_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Post Moderation

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/posts/reported` | Get Paginated Reported Posts List (Admin Moderation) | Admin Bearer |
| `GET` | `/api/v1/admin/posts/reported/{report_id}` | Get Single Reported Post Details (Eye Button Action) | Admin Bearer |
| `PATCH` | `/api/v1/admin/posts/reported/{report_id}/ban-user` | Ban Post Author (Temporary or Permanent) | Admin Bearer |
| `PATCH` | `/api/v1/admin/posts/reported/{report_id}/delete-post` | Delete Reported Post (Platform Removal) | Admin Bearer |
| `PATCH` | `/api/v1/admin/posts/reported/{report_id}/hide-post` | Hide Reported Post (Author-Only Visibility) | Admin Bearer |
| `PATCH` | `/api/v1/admin/posts/reported/{report_id}/status` | Resolve or Dismiss Report Directly | Admin Bearer |

---

### `GET` /api/v1/admin/posts/reported
**Summary**: Get Paginated Reported Posts List (Admin Moderation)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve a paginated list of reported community posts matching the Reported Posts screen.

**Features**:
- **Status Filtering**: `pending`, `resolved`, `dismissed`, `all` (default: all)
- **Search**: Search across post title, reporter full name / username, or author name.
- **Populated Fields**: Post image thumbnail, text preview, reporter profile with avatar, report type, formatted date (`Jul 15, 2025`), author ban status, and post visibility flags.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number (1-indexed) |
| `size` | `integer` | No | `10` | Items per page (default: 10) |
| `offset` | `integer` | No | `None` | Pagination skip offset |
| `status` | `string` | No | `None` | Status filter: pending, resolved, dismissed, all |
| `search` | `string` | No | `None` | Search by post text, reporter name, or author name |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "post_id": "66cd1234567890abcdef1234",
      "post_title": "...",
      "post_image_url": "...",
      "post_owner_id": "66cd1234567890abcdef1234",
      "post_owner_name": "...",
      "post_owner_username": "...",
      "post_owner_avatar": "...",
      "is_owner_blocked": false,
      "owner_blocked_reason": "...",
      "owner_blocked_until": "...",
      "reporter_id": "66cd1234567890abcdef1234",
      "reporter_name": "...",
      "reporter_username": "...",
      "reporter_avatar": "...",
      "report_type": "Report Type",
      "description": "...",
      "reported_on": "Reported On",
      "created_at": "2026-08-30T12:00:00.000Z",
      "status": "active",
      "action_taken": "...",
      "is_post_hidden": false,
      "is_post_deleted": false
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/posts/reported/{report_id}
**Summary**: Get Single Reported Post Details (Eye Button Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve full details for a reported post including complete post content, images, comments count, likes count, author profile, and reporter profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `report_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "report": {
    "id": "66cd1234567890abcdef1234",
    "post_id": "66cd1234567890abcdef1234",
    "post_title": "Police Speed Check Ahead",
    "post_image_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "post_owner_id": "66cd1234567890abcdef1234",
    "post_owner_name": "sample_string",
    "post_owner_username": "johnny_angler",
    "post_owner_avatar": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "is_owner_blocked": false,
    "owner_blocked_reason": "sample_string",
    "owner_blocked_until": "2026-08-30T12:00:00.000Z",
    "reporter_id": "66cd1234567890abcdef1234",
    "reporter_name": "sample_string",
    "reporter_username": "johnny_angler",
    "reporter_avatar": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "report_type": "Report Type",
    "description": "Police vehicle monitoring speed near boat ramp.",
    "reported_on": "Reported On",
    "created_at": "2026-08-30T12:00:00.000Z",
    "status": "active",
    "action_taken": "sample_string",
    "is_post_hidden": false,
    "is_post_deleted": false
  },
  "post_details": {},
  "all_reports_on_post_count": 12
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/posts/reported/{report_id}/ban-user
**Summary**: Ban Post Author (Temporary or Permanent)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Immediately ban/block the author of the reported post.

**Parameters**:
- `days`: Number of days for temporary suspension (e.g. `7`, `30`). If null or omitted, bans permanently.
- `reason`: Reason for the ban (e.g. `Posting inappropriate content violating guidelines`).

**Behavior**:
- Post author's `is_blocked` flag is set to `True`.
- Author is immediately prevented from signing in (`HTTP 403 Forbidden` with the ban reason & expiration date).
- For temporary bans, signin access automatically restores after the specified number of days.
- Report status is updated to `Resolved` with action audit trail.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `report_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `days` | `integer` | No | Number of days to ban the post author (e.g. 7, 14, 30, 90). Leave null or empty for permanent ban. |
| `reason` | `string` | **Yes** | Reason for banning the post author (e.g. 'Posting inappropriate or unsafe content in violation of community guidelines') |

**Example Request Body (JSON)**:
```json
{
  "days": 1,
  "reason": "Reason"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/posts/reported/{report_id}/delete-post
**Summary**: Delete Reported Post (Platform Removal)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark the reported post as deleted.

**Behavior**:
- Sets `is_deleted: True` on the post in MongoDB.
- Completely removes the post from all public feeds and user profile feeds.
- Marks the report as `Resolved` with action audit trail.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `report_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `reason` | `string` | No | Optional administrative reason for deleting/removing post from platform |

**Example Request Body (JSON)**:
```json
{
  "reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/posts/reported/{report_id}/hide-post
**Summary**: Hide Reported Post (Author-Only Visibility)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Hide the reported post from the general community feed.

**Behavior**:
- Sets `is_hidden: True` on the post.
- **Visibility rule**: Only the original author who created the post can see it in their feed. No other user can see it in the community or following feeds.
- Pass `{"is_hidden": false}` to unhide the post back to the public feed.
- Marks the report as `Resolved`.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `report_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `is_hidden` | `boolean` | No | True to hide post so ONLY the author can view it in their feed; False to unhide back to community feed. |
| `reason` | `string` | No | Optional administrative reason for hiding post from public feed |

**Example Request Body (JSON)**:
```json
{
  "is_hidden": true,
  "reason": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/posts/reported/{report_id}/status
**Summary**: Resolve or Dismiss Report Directly  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update report status directly to 'resolved' or 'dismissed' with moderation action notes.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `report_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `status` | `string` | **Yes** | New report status: 'resolved' or 'dismissed' |
| `action_taken` | `string` | No | Description of moderation action taken (e.g. 'Reviewed, no violation found' or 'Post warned') |

**Example Request Body (JSON)**:
```json
{
  "status": "active",
  "action_taken": "sample_string"
}
```

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Advertisement Management

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/admin/advertisements` | Create / Publish New Advertisement Campaign | Admin Bearer |
| `GET` | `/api/v1/admin/advertisements` | Get Paginated Advertisements List (Admin Table View) | Admin Bearer |
| `GET` | `/api/v1/admin/advertisements/{ad_id}` | Get Single Advertisement Details (Eye Button Action) | Admin Bearer |
| `PATCH` | `/api/v1/admin/advertisements/{ad_id}` | Update Advertisement Campaign (Pen / Edit Action) | Admin Bearer |
| `DELETE` | `/api/v1/admin/advertisements/{ad_id}` | Delete Advertisement Campaign (Trash Action) | Admin Bearer |
| `GET` | `/api/v1/admin/advertisements/settings` | Get Advertisement Placement & Feed Interval Settings | Admin Bearer |
| `PUT` | `/api/v1/admin/advertisements/settings` | Update Advertisement Placement & Feed Interval Settings | Admin Bearer |

---

### `POST` /api/v1/admin/advertisements
**Summary**: Create / Publish New Advertisement Campaign  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Upload a banner image, define target redirect URL, and schedule campaign duration.

**Fields**:
- `file`: Upload banner image (`JPG`, `PNG`, `WebP`).
- `redirect_url`: Target landing page URL (e.g. `https://example.com/summer-sale`).
- `start_date`: Campaign start timestamp (ISO format, e.g. `2025-07-13T00:00:00Z` or `2025-07-13`).
- `end_date`: Campaign end timestamp (ISO format, e.g. `2025-08-13T23:59:59Z` or `2025-08-13`).
- `title`: Optional campaign title/name.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | **Yes** | Advertisement banner image (JPG, PNG, WebP) |
| `redirect_url` | `string` | **Yes** | Destination landing page URL (e.g. https://example.com) |
| `start_date` | `string (date-time)` | **Yes** | Campaign start date (e.g. 2025-07-13T00:00:00Z) |
| `end_date` | `string (date-time)` | **Yes** | Campaign end date (e.g. 2025-08-13T23:59:59Z) |
| `title` | `string` | No | Optional campaign title |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/admin/advertisements HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: File
redirect_url: https://example.com/promo
start_date: 2026-08-30T12:00:00.000Z
end_date: 2026-08-30T12:00:00.000Z
title: Police Speed Check Ahead
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "serial_no": "Serial No",
  "title": "Police Speed Check Ahead",
  "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "redirect_url": "https://example.com/promo",
  "start_date": "2026-08-30T12:00:00.000Z",
  "end_date": "2026-08-30T12:00:00.000Z",
  "schedule": "Schedule",
  "status": "active",
  "is_active": true,
  "impressions_count": 12,
  "clicks_count": 12,
  "created_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/advertisements
**Summary**: Get Paginated Advertisements List (Admin Table View)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated advertisement records matching the Advertisement admin dashboard table.

**Columns / Response Data**:
- `serial_no`: 2-digit serial number index (`01`, `02`, `03`...).
- `banner_url`: S3 banner image thumbnail URL.
- `schedule`: Formatted schedule date (`Jul 13, 2025` or `Jul 13, 2025 - Aug 13, 2025`).
- `status`: Dynamic campaign status badge (`Active`, `Scheduled`, `Expired`, `Paused`).
- `impressions_count` & `clicks_count`: Engagement metrics.

**Filters**:
- `status`: `all`, `active`, `scheduled`, `expired`, `paused`.
- `search`: Search campaign title or redirect destination URL.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number (1-indexed) |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Pagination skip offset |
| `status` | `string` | No | `None` | Status filter: Active, Scheduled, Expired, Paused, All |
| `search` | `string` | No | `None` | Search by title or redirect URL |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "serial_no": "Serial No",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "start_date": "2026-08-30T12:00:00.000Z",
      "end_date": "2026-08-30T12:00:00.000Z",
      "schedule": "Schedule",
      "status": "active",
      "is_active": true,
      "impressions_count": 12,
      "clicks_count": 12,
      "created_at": "2026-08-30T12:00:00.000Z"
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/advertisements/{ad_id}
**Summary**: Get Single Advertisement Details (Eye Button Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve comprehensive campaign details and engagement analytics including:

- **Engagement Metrics**: `clicks_count` (total clicks), `unique_clicks_count` (distinct users/visitors), `impressions_count`, `ctr` & `ctr_display` (Click-Through Rate e.g. '6.27%').
- **Campaign Timeline**: `days_total`, `days_elapsed`, `days_remaining`.
- **Admin Creator**: Information on the admin who created the campaign.
- **Recent Click History**: List of recent click events with timestamps, user info, and masked IPs.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `ad_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "serial_no": "Serial No",
  "title": "Police Speed Check Ahead",
  "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "redirect_url": "https://example.com/promo",
  "start_date": "2026-08-30T12:00:00.000Z",
  "end_date": "2026-08-30T12:00:00.000Z",
  "schedule": "Schedule",
  "status": "active",
  "is_active": true,
  "impressions_count": 12,
  "clicks_count": 12,
  "unique_clicks_count": 12,
  "ctr": 0.0,
  "ctr_display": "0.00%",
  "days_total": 12,
  "days_elapsed": 0,
  "days_remaining": 0,
  "created_by_admin": {
    "admin_id": "66cd1234567890abcdef1234",
    "email": "...",
    "full_name": "..."
  },
  "recent_clicks": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "...",
      "user_name": "...",
      "user_avatar": "...",
      "ip_address": "...",
      "clicked_at": "2026-08-30T12:00:00.000Z"
    }
  ],
  "created_at": "2026-08-30T12:00:00.000Z",
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `PATCH` /api/v1/admin/advertisements/{ad_id}
**Summary**: Update Advertisement Campaign (Pen / Edit Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update banner image, destination redirect URL, campaign schedule dates, or toggle active status.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `ad_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | No | Optional new banner image |
| `redirect_url` | `string` | No | Optional updated destination URL |
| `start_date` | `string (date-time)` | No | Optional updated start date |
| `end_date` | `string (date-time)` | No | Optional updated end date |
| `title` | `string` | No | Optional updated campaign title |
| `is_active` | `boolean` | No | Optional toggle active status |

**Example Request (Multipart / Form-Data)**:
```http
PATCH /api/v1/admin/advertisements/{ad_id} HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: sample_string
redirect_url: https://example.com/promo
start_date: 2026-08-30T12:00:00.000Z
end_date: 2026-08-30T12:00:00.000Z
title: Police Speed Check Ahead
is_active: True
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "serial_no": "Serial No",
  "title": "Police Speed Check Ahead",
  "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "redirect_url": "https://example.com/promo",
  "start_date": "2026-08-30T12:00:00.000Z",
  "end_date": "2026-08-30T12:00:00.000Z",
  "schedule": "Schedule",
  "status": "active",
  "is_active": true,
  "impressions_count": 12,
  "clicks_count": 12,
  "created_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `DELETE` /api/v1/admin/advertisements/{ad_id}
**Summary**: Delete Advertisement Campaign (Trash Action)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete an advertisement campaign from the system.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `ad_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/advertisements/settings
**Summary**: Get Advertisement Placement & Feed Interval Settings  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve global configuration for sponsored advertisement insertion in community post feeds.

**Fields Returned**:
- `ad_feed_interval`: Number of regular user posts between each sponsored ad card (e.g. `5` means an ad appears after every 5 posts).
- `is_ad_enabled`: Global switch to enable or disable sponsored ads.
- `max_ads_per_page`: Maximum number of ads allowed per feed page (e.g. `3`).
- `updated_at`: Timestamp of the last setting update.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "ad_feed_interval": 5,
  "is_ad_enabled": true,
  "max_ads_per_page": 1,
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

---

### `PUT` /api/v1/admin/advertisements/settings
**Summary**: Update Advertisement Placement & Feed Interval Settings  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Configure how frequently sponsored advertisements appear in user feeds directly from the Admin Dashboard.

**Fields**:
- `ad_feed_interval`: Regular posts between each ad card (`2` to `20`, default `5`).
- `is_ad_enabled`: Enable or disable ads across all feeds (`true` / `false`).
- `max_ads_per_page`: Maximum ads per page (`1` to `10`, default `3`).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `ad_feed_interval` | `integer` | No | Frequency interval: regular posts between each sponsored ad card (min: 2, max: 20) |
| `is_ad_enabled` | `boolean` | No | Enable or disable sponsored ads throughout community feeds |
| `max_ads_per_page` | `integer` | No | Maximum number of ads per page (min: 1, max: 10) |

**Example Request Body (JSON)**:
```json
{
  "ad_feed_interval": 5,
  "is_ad_enabled": true,
  "max_ads_per_page": 1
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "ad_feed_interval": 5,
  "is_ad_enabled": true,
  "max_ads_per_page": 1,
  "updated_at": "2026-08-30T12:00:00.000Z"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---


# Admin Marine Coastline Cache

### `DELETE` /api/v1/admin/marine/coastline
**Summary**: Purge Cached Coastline Tiles  
**Authorization**: `Bearer <ADMIN_JWT_ACCESS_TOKEN>`

**Description**:  


#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ADMIN_ACCESS_TOKEN>` | **Yes** | Admin authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `source` | `Enum (`overpass`, `admin`)` | No | `None` | Limit to a source: overpass or admin |
| `min_lat` | `number` | No | `None` | Bounding box minimum latitude |
| `min_lon` | `number` | No | `None` | Bounding box minimum longitude |
| `max_lat` | `number` | No | `None` | Bounding box maximum latitude |
| `max_lon` | `number` | No | `None` | Bounding box maximum longitude |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "deleted_tiles": 0,
  "message": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `POST` /api/v1/admin/marine/coastline/import
**Summary**: Import Coastline / Exclusion GeoJSON  
**Authorization**: `Bearer <ADMIN_JWT_ACCESS_TOKEN>`

**Description**:  


#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ADMIN_ACCESS_TOKEN>` | **Yes** | Admin authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `geojson` | `object` | **Yes** | A GeoJSON object. Accepts `FeatureCollection`, `Feature`, `GeometryCollection`, `LineString`, `MultiLineString`, `Polygon` and `MultiPolygon`. Coordinates are `[longitude, latitude]` per the GeoJSON standard. Polygon rings are treated as shoreline to route around - that is how you import a landmass, a shallow reef, a marine sanctuary or any other exclusion zone. |
| `label` | `string` | No | Operator note stored with the tiles, e.g. `NOAA ENC US5FL11M - Biscayne Bay`. |
| `replace_existing` | `boolean` | No | `true` overwrites any previous admin geometry in the tiles this upload touches. `false` merges into it. Overpass tiles are never affected either way. |

**Example Request Body (JSON)**:
```json
{
  "geojson": {
    "features": [
      {
        "geometry": {
          "coordinates": [
            [
              [
                -80.2,
                25.7
              ],
              [
                -80.1,
                25.7
              ],
              [
                -80.1,
                25.9
              ],
              [
                -80.2,
                25.9
              ],
              [
                -80.2,
                25.7
              ]
            ]
          ],
          "type": "Polygon"
        },
        "properties": {
          "name": "Restricted zone"
        },
        "type": "Feature"
      }
    ],
    "type": "FeatureCollection"
  },
  "label": "Biscayne Bay restricted zone",
  "replace_existing": true
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "segments_imported": 0,
  "coordinates_rejected": 0,
  "tiles_written": 0,
  "label": "string",
  "replace_existing": true,
  "bounds": {},
  "message": "string"
}
```

##### **Status `422`** - Validation Error
```json
{
  "detail": [
    {
      "loc": [
        {}
      ],
      "msg": "Message",
      "type": "Error Type",
      "input": {},
      "ctx": {}
    }
  ]
}
```

---

### `GET` /api/v1/admin/marine/coastline/stats
**Summary**: Coastline Cache Coverage Stats  
**Authorization**: `Bearer <ADMIN_JWT_ACCESS_TOKEN>`

**Description**:  


#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ADMIN_ACCESS_TOKEN>` | **Yes** | Admin authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "tile_degrees": 0.0,
  "total_tiles": 0,
  "total_segments": 0,
  "by_source": [
    {
      "source": "string",
      "tile_count": 0,
      "segment_count": 0,
      "empty_tile_count": 0,
      "oldest_fetched_at": "2026-08-30T12:00:00.000Z",
      "newest_fetched_at": "2026-08-30T12:00:00.000Z"
    }
  ]
}
```

---


# Health Check

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Root | Public |

---

### `GET` /
**Summary**: Root  
**Authorization**: `None (Public Endpoint)`

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

---
