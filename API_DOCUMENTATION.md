# Reel Circle Combined API (Port 7776)

**OpenAPI Specification**: `OAS 3.1`
**Target Environment**: Reel Circle Combined API (Port `7776`)
**Base URL**: `http://16.171.139.116:7776/api/v1` *(Local: `http://localhost:7776/api/v1`)*
**OpenAPI JSON**: [http://16.171.139.116:7776/openapi.json](http://16.171.139.116:7776/openapi.json)
**Interactive Swagger UI**: [http://16.171.139.116:7776/docs](http://16.171.139.116:7776/docs)

---

## 📌 Table of Contents
1. [Authentication](#authentication)
2. [Admin Dashboard Sidebar](#admin-dashboard-sidebar)
3. [Admin Profile Management](#admin-profile-management)
4. [User Onboarding Setup](#user-onboarding-setup)
5. [User Profile Flow](#user-profile-flow)
6. [User Community Operations](#user-community-operations)
7. [Admin Post Moderation](#admin-post-moderation)
8. [Admin Advertisement Management](#admin-advertisement-management)
9. [User Buddy Operation Flow](#user-buddy-operation-flow)
10. [Maps & Saved Locations](#maps-saved-locations)
11. [Fish ID & Regulations](#fish-id-regulations)
12. [User Verification Flow](#user-verification-flow)
13. [Admin Verification Flow](#admin-verification-flow)
14. [User Messaging Flow](#user-messaging-flow)
15. [User In-App Notifications](#user-in-app-notifications)
16. [Admin Notifications](#admin-notifications)
17. [Admin CMS & Content Management](#admin-cms-content-management)
18. [Health Check](#health-check)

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
| `POST` | `/api/v1/auth/signup` | Signup new user | Public |
| `POST` | `/api/v1/auth/verify-email` | Verify Email with OTP | Public |
| `POST` | `/api/v1/auth/resend-otp` | Resend OTP | Public |
| `GET` | `/api/v1/auth/me` | Get Me | User Bearer |
| `DELETE` | `/api/v1/auth/me` | Delete Me | User Bearer |
| `POST` | `/api/v1/auth/signin` | Signin | Public |
| `POST` | `/api/v1/auth/refresh` | Refresh Token | Public |
| `POST` | `/api/v1/auth/signout` | Signout | User Bearer |
| `POST` | `/api/v1/auth/forgot-password` | Forgot Password | Public |
| `POST` | `/api/v1/auth/reset-password` | Reset Password | Public |
| `POST` | `/api/v1/auth/change-password` | Change Password | User Bearer |
| `POST` | `/api/v1/auth/admin/create-admin` | Create Admin User | Secret Key (Parameter / Body) |

---

### `POST` /api/v1/auth/signup
**Summary**: Signup new user  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Register a new user with email, password, confirm_password, and terms agreement. Unverified users can re-signup.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Valid email address |
| `password` | `string` | **Yes** | Secure password (8-32 chars) |
| `confirm_password` | `string` | **Yes** | Password confirmation |
| `is_agree` | `boolean` | **Yes** | Must agree to terms and conditions |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com",
  "password": "SecurePass123!",
  "confirm_password": "SecurePass123!",
  "is_agree": true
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

### `POST` /api/v1/auth/verify-email
**Summary**: Verify Email with OTP  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Verify email address using the 6-digit OTP. Accepts optional OneSignal ID.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Registered email address |
| `otp` | `string` | **Yes** | 6-digit verification OTP code |
| `onesignal_id` | `string` | No | Optional OneSignal notification player ID |

**Example Request Body (JSON)**:
```json
{
  "email": "admin.roberts@reelcircle.com",
  "otp": "123456",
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

### `POST` /api/v1/auth/resend-otp
**Summary**: Resend OTP  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Resend verification OTP email to an unverified registered user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `email` | `string (email)` | **Yes** | Registered email address |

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

### `GET` /api/v1/auth/me
**Summary**: Get Me  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve details of currently authenticated user.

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

### `DELETE` /api/v1/auth/me
**Summary**: Delete Me  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Permanently delete the authenticated user's account by verifying current password.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `password` | `string` | **Yes** | Current account password for confirmation |

**Example Request Body (JSON)**:
```json
{
  "password": "SecurePass123!"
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

### `POST` /api/v1/auth/signin
**Summary**: Signin  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Authenticate user with email and password. Accepts optional OneSignal ID.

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
Sign out current user and revoke authentication token.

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
Change password for currently authenticated user.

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


# User Onboarding Setup

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/user-details` | Create User Details (Onboarding) | User Bearer |
| `GET` | `/api/v1/user-details/me` | Get My User Details | User Bearer |
| `GET` | `/api/v1/user-details/me` | Get My User Details | User Bearer |
| `PUT` | `/api/v1/user-details/me` | Update My User Details | User Bearer |
| `PUT` | `/api/v1/user-details/me` | Update My User Details | User Bearer |
| `DELETE` | `/api/v1/user-details/me` | Delete My User Details | User Bearer |

---

### `POST` /api/v1/user-details
**Summary**: Create User Details (Onboarding)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Upload profile picture to AWS S3 and save user profile details. Completes user onboarding (sets is_onboarding_complete = True).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | **Yes** | Profile picture image file |
| `full_name` | `string` | **Yes** | Full Name |
| `username` | `string` | **Yes** | Username (must start with @, e.g. @johndoe) |
| `city` | `string` | **Yes** | City |
| `state` | `string` | **Yes** | State |
| `experience_label` | `Enum (`beginner`, `intermediate`, `advanced`)` | **Yes** | Experience level: beginner, intermediate, advanced |
| `favorite_fishing` | `Array[string]` | No | Optional list of favorite fishing styles/spots |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/user-details HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: File
full_name: Roberts Junior
username: johnny_angler
city: 100 Ocean Drive, Miami, FL
state: State
experience_label: beginner
favorite_fishing: ['sample_string']
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "city": "100 Ocean Drive, Miami, FL",
  "state": "State",
  "experience_label": "beginner",
  "favorite_fishing": [
    "sample_string"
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

### `GET` /api/v1/user-details/me
**Summary**: Get My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current user's profile details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "6a6edb134db9b6b7b33c274b",
  "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user.png",
  "full_name": "Sadim Hasan",
  "username": "@Sadim3242",
  "city": "Mohakhali",
  "state": "Dhaka",
  "experience_label": "intermediate",
  "favorite_fishing": [
    "Alu",
    "potol"
  ],
  "followers_count": 15,
  "total_reactions_count": 142,
  "total_reaction_count": 142,
  "created_at": "2026-08-02T05:54:22.220000",
  "updated_at": "2026-08-05T04:06:17.205000"
}
```

---

### `GET` /api/v1/user-details/me
**Summary**: Get My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current user's profile details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "6a6edb134db9b6b7b33c274b",
  "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user.png",
  "full_name": "Sadim Hasan",
  "username": "@Sadim3242",
  "city": "Mohakhali",
  "state": "Dhaka",
  "experience_label": "intermediate",
  "favorite_fishing": [
    "Alu",
    "potol"
  ],
  "followers_count": 15,
  "total_reactions_count": 142,
  "total_reaction_count": 142,
  "created_at": "2026-08-02T05:54:22.220000",
  "updated_at": "2026-08-05T04:06:17.205000"
}
```

---

### `PUT` /api/v1/user-details/me
**Summary**: Update My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update user profile details and optionally replace profile picture.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | No | Optional new profile picture image file |
| `full_name` | `string` | No | Optional updated full name |
| `username` | `string` | No | Optional updated username (must start with @) |
| `city` | `string` | No | Optional updated city |
| `state` | `string` | No | Optional updated state |
| `experience_label` | `Enum (`beginner`, `intermediate`, `advanced`)` | No | Optional updated experience level |
| `favorite_fishing` | `Array[string]` | No | Optional updated list of favorite fishing styles/spots |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/user-details/me HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: sample_string
full_name: Roberts Junior
username: johnny_angler
city: 100 Ocean Drive, Miami, FL
state: sample_string
experience_label: beginner
favorite_fishing: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "city": "100 Ocean Drive, Miami, FL",
  "state": "State",
  "experience_label": "beginner",
  "favorite_fishing": [
    "sample_string"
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

### `PUT` /api/v1/user-details/me
**Summary**: Update My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update user profile details and optionally replace profile picture.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | No | Optional new profile picture image file |
| `full_name` | `string` | No | Optional updated full name |
| `username` | `string` | No | Optional updated username (must start with @) |
| `city` | `string` | No | Optional updated city |
| `state` | `string` | No | Optional updated state |
| `experience_label` | `Enum (`beginner`, `intermediate`, `advanced`)` | No | Optional updated experience level |
| `favorite_fishing` | `Array[string]` | No | Optional updated list of favorite fishing styles/spots |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/user-details/me HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: sample_string
full_name: Roberts Junior
username: johnny_angler
city: 100 Ocean Drive, Miami, FL
state: sample_string
experience_label: beginner
favorite_fishing: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "city": "100 Ocean Drive, Miami, FL",
  "state": "State",
  "experience_label": "beginner",
  "favorite_fishing": [
    "sample_string"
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

### `DELETE` /api/v1/user-details/me
**Summary**: Delete My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete user details profile and reset onboarding completion status to false.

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


# User Profile Flow

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/user-details/me` | Get My User Details | User Bearer |
| `PUT` | `/api/v1/user-details/me` | Update My User Details | User Bearer |
| `GET` | `/api/v1/profile/user-profile-view-count` | Get User Profile Stats & Counters | User Bearer |
| `GET` | `/api/v1/profile/posts` | Get User Posts (Paginated) | User Bearer |
| `GET` | `/api/v1/profile/terms-and-conditions` | Get Terms & Conditions Page | Public |
| `GET` | `/api/v1/profile/privacy-policy` | Get Privacy Policy Page | Public |
| `GET` | `/api/v1/profile/legal-company-info` | Get Legal & Company Info Page | Public |
| `GET` | `/api/v1/profile/help-and-support` | Get Help & Support Page | Public |
| `POST` | `/api/v1/profile/help-and-support/contact` | Submit Contact Support Message | User Bearer |
| `GET` | `/api/v1/profile/help-and-support/my-tickets` | Get My Support Tickets & Admin Replies | User Bearer |
| `GET` | `/api/v1/profile/reviews` | Get My Profile Reviews (Host & Buddy Summary) | User Bearer |
| `POST` | `/api/v1/posts` | Create Community Post | User Bearer |
| `GET` | `/api/v1/posts/saved` | Get My Saved Posts | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/save` | Save Post to Profile | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}/save` | Unsave Post from Profile | User Bearer |
| `PUT` | `/api/v1/posts/{post_id}` | Update Community Post | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}` | Delete Community Post | User Bearer |

---

### `GET` /api/v1/user-details/me
**Summary**: Get My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current user's profile details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "6a6edb134db9b6b7b33c274b",
  "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user.png",
  "full_name": "Sadim Hasan",
  "username": "@Sadim3242",
  "city": "Mohakhali",
  "state": "Dhaka",
  "experience_label": "intermediate",
  "favorite_fishing": [
    "Alu",
    "potol"
  ],
  "followers_count": 15,
  "total_reactions_count": 142,
  "total_reaction_count": 142,
  "created_at": "2026-08-02T05:54:22.220000",
  "updated_at": "2026-08-05T04:06:17.205000"
}
```

---

### `PUT` /api/v1/user-details/me
**Summary**: Update My User Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update user profile details and optionally replace profile picture.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | No | Optional new profile picture image file |
| `full_name` | `string` | No | Optional updated full name |
| `username` | `string` | No | Optional updated username (must start with @) |
| `city` | `string` | No | Optional updated city |
| `state` | `string` | No | Optional updated state |
| `experience_label` | `Enum (`beginner`, `intermediate`, `advanced`)` | No | Optional updated experience level |
| `favorite_fishing` | `Array[string]` | No | Optional updated list of favorite fishing styles/spots |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/user-details/me HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: sample_string
full_name: Roberts Junior
username: johnny_angler
city: 100 Ocean Drive, Miami, FL
state: sample_string
experience_label: beginner
favorite_fishing: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "city": "100 Ocean Drive, Miami, FL",
  "state": "State",
  "experience_label": "beginner",
  "favorite_fishing": [
    "sample_string"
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

### `GET` /api/v1/profile/user-profile-view-count
**Summary**: Get User Profile Stats & Counters  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve user profile details including username, full_name, profile_picture, followers_count, total_post_count, and total_reaction_count.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "username": "johnny_angler",
  "full_name": "Roberts Junior",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "followers_count": 12,
  "total_post_count": 12,
  "total_reaction_count": 12
}
```

---

### `GET` /api/v1/profile/posts
**Summary**: Get User Posts (Paginated)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of all posts created by the current user with reaction_count, top_3_reactions, comment_count, and share_count.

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

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "reaction_count": 12,
      "top_3_reactions": [
        {}
      ],
      "reaction_counts": {},
      "comment_count": 12,
      "share_count": 12,
      "views_count": 12,
      "is_saved": false,
      "created_at": "...",
      "updated_at": "..."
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

### `GET` /api/v1/profile/terms-and-conditions
**Summary**: Get Terms & Conditions Page  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Retrieve Terms & Conditions title, last_updated date, and full content.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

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

### `GET` /api/v1/profile/privacy-policy
**Summary**: Get Privacy Policy Page  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Retrieve Privacy Policy title, last_updated date, and full content.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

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

### `GET` /api/v1/profile/legal-company-info
**Summary**: Get Legal & Company Info Page  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Retrieve Legal & Company Information including company_name, business_type, registered_address, jurisdiction, contact_email, and official_website.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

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

### `GET` /api/v1/profile/help-and-support
**Summary**: Get Help & Support Page  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Retrieve list of Frequently Asked Questions (FAQs) and support contact details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "faqs": [
    {
      "id": "66cd1234567890abcdef1234",
      "question": "Question",
      "answer": "Answer",
      "order": 0,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "contact_email": "admin.roberts@reelcircle.com",
  "official_website": "https://www.reelcircle.com"
}
```

---

### `POST` /api/v1/profile/help-and-support/contact
**Summary**: Submit Contact Support Message  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Submit a support inquiry or report an issue.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `reason_for_contact` | `string` | **Yes** | Reason for contact (e.g. Account Issue, Bug Report) |
| `description` | `string` | **Yes** | Detailed description of issue or inquiry |

**Example Request Body (JSON)**:
```json
{
  "reason_for_contact": "Reason For Contact",
  "description": "Police vehicle monitoring speed near boat ramp."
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

### `GET` /api/v1/profile/help-and-support/my-tickets
**Summary**: Get My Support Tickets & Admin Replies  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of user submitted Help & Support tickets along with admin replies.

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

### `GET` /api/v1/profile/reviews
**Summary**: Get My Profile Reviews (Host & Buddy Summary)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve reviews received by the currently authenticated user with separate metrics for **Trip Host** vs **Fishing Buddy**.

**Filter Options**:
- `review_type`: `all` (default), `host` (reviews received as host), or `buddy` (reviews received as participant).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `review_type` | `string` | No | `all` | Review type filter: 'all', 'host', or 'buddy' |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "host_summary": {
    "total_reviews": 12,
    "average_rating": 4.9
  },
  "buddy_summary": {
    "total_reviews": 12,
    "average_rating": 4.9
  },
  "filter_applied": "host",
  "items": [
    {
      "review_id": "r66cd987654321",
      "trip_id": "66cd1234567890abcdef1234",
      "review_type": "host",
      "reviewer": {},
      "reviewee": {},
      "rating": 4.9,
      "review_text": "Outstanding trip host! Knowledgeable, punctual, and provided great gear.",
      "created_at": "..."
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

### `POST` /api/v1/posts
**Summary**: Create Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Create a new community post. Accepts title, optional city, optional hashtags, and up to 5 optional images. Images are automatically resized to 1080px width while maintaining their original aspect ratio.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional post title/caption |
| `city` | `string` | No | Optional city name |
| `hashtags` | `string` | No | Optional hashtags (e.g. '#travel, #reels' or comma-separated) |
| `files` | `Array[string]` | No | Optional list of image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/posts HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `GET` /api/v1/posts/saved
**Summary**: Get My Saved Posts  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of posts saved by the current user on their profile.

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

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "likes_count": 12,
      "comments_count": 12,
      "views_count": 12,
      "shares_count": 12,
      "is_liked": false,
      "is_saved": false,
      "user_reaction": "...",
      "reaction_counts": {},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "advertisement": {
    "id": "66cd1234567890abcdef1234",
    "title": "...",
    "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "redirect_url": "https://example.com/promo",
    "is_sponsored": true,
    "is_advertisement": true,
    "insert_after_post_index": "..."
  },
  "injected_advertisements": [
    {
      "id": "66cd1234567890abcdef1234",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "is_sponsored": true,
      "is_advertisement": true,
      "insert_after_post_index": "..."
    }
  ],
  "ad_feed_interval": 5,
  "algorithm_used": "smart"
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

### `POST` /api/v1/posts/{post_id}/save
**Summary**: Save Post to Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Save/bookmark a post to the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `DELETE` /api/v1/posts/{post_id}/save
**Summary**: Unsave Post from Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a saved/bookmarked post from the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `PUT` /api/v1/posts/{post_id}
**Summary**: Update Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update an existing post title, city, hashtags, or images (Author only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional updated post title |
| `city` | `string` | No | Optional updated city name |
| `hashtags` | `string` | No | Optional updated hashtags |
| `files` | `Array[string]` | No | Optional new image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/posts/{post_id} HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `DELETE` /api/v1/posts/{post_id}
**Summary**: Delete Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a community post by post_id (Author or Admin only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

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


# User Community Operations

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/posts/{post_id}/reactions` | Get All Post Reactions & Users | User Bearer |
| `GET` | `/api/v1/posts/hashtags/trending` | Get Top 10 Most Used Hashtags | User Bearer |
| `POST` | `/api/v1/posts` | Create Community Post | User Bearer |
| `POST` | `/api/v1/posts` | Create Community Post | User Bearer |
| `GET` | `/api/v1/posts` | Get Community Posts Feed (Smart & Chronological) | User Bearer |
| `GET` | `/api/v1/posts/saved` | Get My Saved Posts | User Bearer |
| `GET` | `/api/v1/posts/hidden` | Get My Hidden Posts | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/save` | Save Post to Profile | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}/save` | Unsave Post from Profile | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/hide` | Hide Community Post (User Timeline Only) | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}/hide` | Unhide Community Post | User Bearer |
| `GET` | `/api/v1/posts/{post_id}` | Get Post By ID | User Bearer |
| `PUT` | `/api/v1/posts/{post_id}` | Update Community Post | User Bearer |
| `PUT` | `/api/v1/posts/{post_id}` | Update Community Post | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}` | Delete Community Post | User Bearer |
| `DELETE` | `/api/v1/posts/{post_id}` | Delete Community Post | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/share` | Share Community Post | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/react` | React to Post (Emoji Reaction) | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/comments` | Add Comment or Reply to Post | User Bearer |
| `GET` | `/api/v1/posts/{post_id}/comments` | Get Post Top-Level Comments | User Bearer |
| `GET` | `/api/v1/posts/{post_id}/comments/{comment_id}/replies` | Get Child Comments (Replies) | User Bearer |
| `DELETE` | `/api/v1/posts/comments/{comment_id}` | Delete Post Comment | User Bearer |
| `POST` | `/api/v1/posts/{post_id}/report` | Report Inappropriate Community Post | User Bearer |
| `GET` | `/api/v1/advertisements/random` | Get Random Active Advertisement Banner | Public |
| `POST` | `/api/v1/advertisements/{ad_id}/click` | Track Advertisement Click Event | User Bearer |
| `GET` | `/api/v1/users/blocked` | Get Blocked Users List | User Bearer |
| `GET` | `/api/v1/users/followers` | Get My Followers (Users Who Follow Me) | User Bearer |
| `GET` | `/api/v1/users/following` | Get My Following List (Users I Follow) | User Bearer |
| `GET` | `/api/v1/users/{user_id}/followers` | Get User Followers (Paginated) | User Bearer |
| `GET` | `/api/v1/users/{user_id}/following` | Get User Following List (Paginated) | User Bearer |
| `GET` | `/api/v1/users/{user_id}/profile` | Get User Public Profile | User Bearer |
| `GET` | `/api/v1/users/{user_id}/posts` | Get User Posts (Paginated) | User Bearer |
| `POST` | `/api/v1/users/{user_id}/follow` | Follow / Unfollow User | User Bearer |
| `POST` | `/api/v1/users/{user_id}/block` | Block / Unblock User | User Bearer |
| `GET` | `/api/v1/users/{user_id}/reviews` | Get User Profile Reviews (Separated Host vs Buddy Reviews) | User Bearer |

---

### `GET` /api/v1/posts/{post_id}/reactions
**Summary**: Get All Post Reactions & Users  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of users who reacted to a post, along with overall reaction counts.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `reaction_type` | `string` | No | `None` | Optional filter by reaction type ('like', 'love', 'fire', 'haha') |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "reaction_counts": {},
  "total_reactions": 12,
  "items": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "username": "johnny_angler",
      "full_name": "...",
      "profile_picture": "...",
      "reaction_type": "\ud83d\udd25",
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

### `GET` /api/v1/posts/hashtags/trending
**Summary**: Get Top 10 Most Used Hashtags  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieves the top 10 most used hashtags across all community posts. Each hashtag includes a unique ID, tag name, post usage count, and creator profiles.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `limit` | `integer` | No | `10` | Top N hashtags to fetch (default 10) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "name": "Name",
      "posts_count": 12,
      "creators": [
        {}
      ]
    }
  ],
  "total": 12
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

### `POST` /api/v1/posts
**Summary**: Create Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Create a new community post. Accepts title, optional city, optional hashtags, and up to 5 optional images. Images are automatically resized to 1080px width while maintaining their original aspect ratio.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional post title/caption |
| `city` | `string` | No | Optional city name |
| `hashtags` | `string` | No | Optional hashtags (e.g. '#travel, #reels' or comma-separated) |
| `files` | `Array[string]` | No | Optional list of image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/posts HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `POST` /api/v1/posts
**Summary**: Create Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Create a new community post. Accepts title, optional city, optional hashtags, and up to 5 optional images. Images are automatically resized to 1080px width while maintaining their original aspect ratio.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional post title/caption |
| `city` | `string` | No | Optional city name |
| `hashtags` | `string` | No | Optional hashtags (e.g. '#travel, #reels' or comma-separated) |
| `files` | `Array[string]` | No | Optional list of image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/posts HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `GET` /api/v1/posts
**Summary**: Get Community Posts Feed (Smart & Chronological)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of community posts with **Instagram/Facebook-grade Smart Ranking** and **Dashboard-Configurable Sponsored Advertisement Interleaving**.

### 🧠 Smart Feed Ranking Algorithm (`algorithm='smart'`):
Multi-factor engagement & social affinity scoring formula:
- **Social Affinity**: Boosted for followed anglers (+45 pts) and confirmed fishing buddies (+70 pts).
- **Engagement Weighting**: Likes (1.5x) + Comments (3.0x) + Shares (5.0x) + Log Views (0.75x).
- **Exponential Time Decay**: $1 / (1 + (\text{hours} / 24))^{1.35}$ prevents feed stagnation.
- **Freshness Discovery Boost**: Brand-new catches (< 4 hrs) receive up to +35 pts to promote discovery.

### 📢 Sponsored Advertisement Placement:
- Sponsored ad cards are dynamically interleaved according to the **Admin Dashboard Configured Interval** (e.g., every 5 posts: after post #5, #10, #15).
- Returned in `injected_advertisements` with exact milestone positions (`insert_after_post_index`), and in `advertisement` for single-banner backward compatibility.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number for pagination |
| `size` | `integer` | No | `10` | Items per page (1 to 100) |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |
| `algorithm` | `string` | No | `smart` | Feed ranking algorithm mode: 'smart' (Instagram/Facebook hybrid engagement & affinity) or 'latest' (reverse chronological order) |
| `feed_type` | `string` | No | `community` | Feed filter tab: 'community' (all public posts) or 'following' (posts from users you follow) |
| `hashtag` | `string` | No | `None` | Filter by hashtag name (e.g. '#BassFishing' or 'Saltwater') |
| `hashtag_id` | `string` | No | `None` | Filter by hashtag ID from trending list (e.g. 'b822d64a22b07e7ef8ad4f00') |
| `search` | `string` | No | `None` | Search keyword for post titles, captions, angler names, or locations |
| `city` | `string` | No | `None` | Filter by city / fishing location name |
| `user_id` | `string` | No | `None` | Filter by specific post author user ID |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "likes_count": 12,
      "comments_count": 12,
      "views_count": 12,
      "shares_count": 12,
      "is_liked": false,
      "is_saved": false,
      "user_reaction": "...",
      "reaction_counts": {},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "advertisement": {
    "id": "66cd1234567890abcdef1234",
    "title": "...",
    "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "redirect_url": "https://example.com/promo",
    "is_sponsored": true,
    "is_advertisement": true,
    "insert_after_post_index": "..."
  },
  "injected_advertisements": [
    {
      "id": "66cd1234567890abcdef1234",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "is_sponsored": true,
      "is_advertisement": true,
      "insert_after_post_index": "..."
    }
  ],
  "ad_feed_interval": 5,
  "algorithm_used": "smart"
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

### `GET` /api/v1/posts/saved
**Summary**: Get My Saved Posts  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of posts saved by the current user on their profile.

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

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "likes_count": 12,
      "comments_count": 12,
      "views_count": 12,
      "shares_count": 12,
      "is_liked": false,
      "is_saved": false,
      "user_reaction": "...",
      "reaction_counts": {},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "advertisement": {
    "id": "66cd1234567890abcdef1234",
    "title": "...",
    "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "redirect_url": "https://example.com/promo",
    "is_sponsored": true,
    "is_advertisement": true,
    "insert_after_post_index": "..."
  },
  "injected_advertisements": [
    {
      "id": "66cd1234567890abcdef1234",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "is_sponsored": true,
      "is_advertisement": true,
      "insert_after_post_index": "..."
    }
  ],
  "ad_feed_interval": 5,
  "algorithm_used": "smart"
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

### `GET` /api/v1/posts/saved
**Summary**: Get My Saved Posts  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of posts saved by the current user on their profile.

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

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "likes_count": 12,
      "comments_count": 12,
      "views_count": 12,
      "shares_count": 12,
      "is_liked": false,
      "is_saved": false,
      "user_reaction": "...",
      "reaction_counts": {},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "advertisement": {
    "id": "66cd1234567890abcdef1234",
    "title": "...",
    "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "redirect_url": "https://example.com/promo",
    "is_sponsored": true,
    "is_advertisement": true,
    "insert_after_post_index": "..."
  },
  "injected_advertisements": [
    {
      "id": "66cd1234567890abcdef1234",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "is_sponsored": true,
      "is_advertisement": true,
      "insert_after_post_index": "..."
    }
  ],
  "ad_feed_interval": 5,
  "algorithm_used": "smart"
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

### `GET` /api/v1/posts/hidden
**Summary**: Get My Hidden Posts  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve a paginated list of posts that the authenticated user has hidden from their personal timeline feed.

#### Query Parameters
| Parameter | Type | Required | Default | Description |
|:---|:---|:---:|:---|:---|
| `page` | integer | No | `1` | Page number (default: 1). |
| `size` | integer | No | `10` | Items per page (default: 10, max: 100). |
| `offset` | integer | No | None | Zero-based item offset (alternative to `page`). |

#### Headers
| Header | Value | Required | Description |
|:---|:---|:---:|:---|
| `Authorization` | `Bearer <ACCESS_TOKEN>` | Yes | User JWT Access Token |

#### Response `200 OK`
```json
{
  "items": [
    {
      "id": "64f8a9e102f4a56c7d8e9f05",
      "user_id": "64f8a9e102f4a56c7d8e9f01",
      "author": {
        "user_id": "64f8a9e102f4a56c7d8e9f01",
        "username": "@CaptainJack",
        "full_name": "Jack Dawson",
        "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg"
      },
      "title": "Deep Sea Marlin Catch",
      "images": [],
      "city": "Miami",
      "hashtags": ["#fishing", "#marlin"],
      "likes_count": 5,
      "comments_count": 2,
      "views_count": 42,
      "shares_count": 1,
      "is_liked": false,
      "is_saved": false,
      "is_shared": false,
      "is_hidden_by_me": true,
      "user_reaction": null,
      "reaction_counts": {"like": 5, "love": 0, "fire": 0, "haha": 0},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "2026-08-20T10:00:00Z",
      "updated_at": "2026-08-20T10:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "size": 10,
  "offset": 0,
  "has_more": false
}
```

---

### `POST` /api/v1/posts/{post_id}/save
**Summary**: Save Post to Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Save/bookmark a post to the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `POST` /api/v1/posts/{post_id}/save
**Summary**: Save Post to Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Save/bookmark a post to the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `DELETE` /api/v1/posts/{post_id}/save
**Summary**: Unsave Post from Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a saved/bookmarked post from the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `DELETE` /api/v1/posts/{post_id}/save
**Summary**: Unsave Post from Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a saved/bookmarked post from the current user's profile.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_saved": true,
  "message": "Location updated successfully."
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

### `POST` /api/v1/posts/{post_id}/hide
**Summary**: Hide Community Post (User Timeline Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Hide a community post from the authenticated user's personal timeline feed (`GET /api/v1/posts`).

#### 📌 Notes:
- **User-Specific Timeline**: The post will no longer appear in the caller's community or following feeds (`GET /api/v1/posts`).
- **No Admin Impact**: Does NOT modify the post globally or send data to the admin section. Other users continue to see the post normally.
- **Toggle Behavior**: If the post is already hidden by the user, calling this again will unhide it.
- Returns `is_hidden: true` when newly hidden, or `is_hidden: false` when unhidden.

#### Headers
| Header | Value | Required | Description |
|:---|:---|:---:|:---|
| `Authorization` | `Bearer <ACCESS_TOKEN>` | Yes | User JWT Access Token |

#### Path Parameters
| Parameter | Type | Required | Description |
|:---|:---|:---:|:---|
| `post_id` | string | Yes | 24-character hexadecimal MongoDB Post ID |

#### Response `200 OK`
```json
{
  "post_id": "64f8a9e102f4a56c7d8e9f05",
  "is_hidden": true,
  "message": "Post hidden from your feed successfully."
}
```

---

### `DELETE` /api/v1/posts/{post_id}/hide
**Summary**: Unhide Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Explicitly unhide a previously hidden community post so it reappears on the authenticated user's timeline feed.

#### Headers
| Header | Value | Required | Description |
|:---|:---|:---:|:---|
| `Authorization` | `Bearer <ACCESS_TOKEN>` | Yes | User JWT Access Token |

#### Path Parameters
| Parameter | Type | Required | Description |
|:---|:---|:---:|:---|
| `post_id` | string | Yes | 24-character hexadecimal MongoDB Post ID |

#### Response `200 OK`
```json
{
  "post_id": "64f8a9e102f4a56c7d8e9f05",
  "is_hidden": false,
  "message": "Post unhidden from your feed."
}
```

---

### `GET` /api/v1/posts/{post_id}
**Summary**: Get Post By ID  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Fetch single community post by post_id. Automatically increments views count.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `PUT` /api/v1/posts/{post_id}
**Summary**: Update Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update an existing post title, city, hashtags, or images (Author only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional updated post title |
| `city` | `string` | No | Optional updated city name |
| `hashtags` | `string` | No | Optional updated hashtags |
| `files` | `Array[string]` | No | Optional new image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/posts/{post_id} HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `PUT` /api/v1/posts/{post_id}
**Summary**: Update Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update an existing post title, city, hashtags, or images (Author only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | No | Optional updated post title |
| `city` | `string` | No | Optional updated city name |
| `hashtags` | `string` | No | Optional updated hashtags |
| `files` | `Array[string]` | No | Optional new image files (Maximum 5 images) |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/posts/{post_id} HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

title: Police Speed Check Ahead
city: 100 Ocean Drive, Miami, FL
hashtags: sample_string
files: ['sample_string']
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "author": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "...",
    "username": "...",
    "profile_picture": "..."
  },
  "title": "Police Speed Check Ahead",
  "images": [
    "sample_string"
  ],
  "city": "100 Ocean Drive, Miami, FL",
  "hashtags": [
    "sample_string"
  ],
  "likes_count": 12,
  "comments_count": 12,
  "views_count": 12,
  "shares_count": 12,
  "is_liked": false,
  "is_saved": false,
  "user_reaction": "\ud83d\udd25",
  "reaction_counts": {},
  "is_pinned": false,
  "is_archived": false,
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

### `DELETE` /api/v1/posts/{post_id}
**Summary**: Delete Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a community post by post_id (Author or Admin only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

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

### `DELETE` /api/v1/posts/{post_id}
**Summary**: Delete Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a community post by post_id (Author or Admin only).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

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

### `POST` /api/v1/posts/{post_id}/share
**Summary**: Share Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Track post share, increment shares_count, and return share_url for deep linking or social sharing.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "post_id": "66cd1234567890abcdef1234",
  "share_url": "https://example.com/promo",
  "shares_count": 12,
  "title": "Police Speed Check Ahead",
  "message": "Location updated successfully."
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

### `POST` /api/v1/posts/{post_id}/react
**Summary**: React to Post (Emoji Reaction)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Toggle or update emoji reaction on a post. Supported reactions: 'like', 'love', 'fire', 'haha' (default: 'like'). If same reaction is clicked again, it unreacts. If a different reaction is clicked, it updates the reaction.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `reaction_type` | `string` | No | `like` | Reaction emoji type: 'like', 'love', 'fire', or 'haha' |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "is_liked": true,
  "user_reaction": "\ud83d\udd25",
  "likes_count": 12,
  "reaction_counts": {}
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

### `POST` /api/v1/posts/{post_id}/comments
**Summary**: Add Comment or Reply to Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Add a comment or reply to a post. User is displayed by username.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `parent_comment_id` | `string` | No | `None` | Optional parent comment ID for replies |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `content` | `string` | **Yes** | Comment content |
| `parent_comment_id` | `string` | No | Optional parent comment ID for replies |

**Example Request Body (JSON)**:
```json
{
  "content": "Police vehicle monitoring speed near boat ramp.",
  "parent_comment_id": "66cd1234567890abcdef1234"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "post_id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "username": "johnny_angler",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "content": "Police vehicle monitoring speed near boat ramp.",
  "parent_comment_id": "66cd1234567890abcdef1234",
  "replies_count": 12,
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

### `GET` /api/v1/posts/{post_id}/comments
**Summary**: Get Post Top-Level Comments  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated top-level comments for a post. Each comment includes replies_count.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |
| `order` | `string` | No | `desc` | Sort order: `desc` (latest comment first) or `asc` (oldest comment first) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "post_id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "username": "johnny_angler",
      "profile_picture": "...",
      "content": "Police vehicle monitoring speed near boat ramp.",
      "parent_comment_id": "...",
      "replies_count": 12,
      "created_at": "...",
      "updated_at": "..."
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

### `GET` /api/v1/posts/{post_id}/comments/{comment_id}/replies
**Summary**: Get Child Comments (Replies)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of child replies for a specific parent comment.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |
| `comment_id` | `string` | **Yes** | Unique identifier |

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
      "post_id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "username": "johnny_angler",
      "profile_picture": "...",
      "content": "Police vehicle monitoring speed near boat ramp.",
      "parent_comment_id": "...",
      "replies_count": 12,
      "created_at": "...",
      "updated_at": "..."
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

### `DELETE` /api/v1/posts/comments/{comment_id}
**Summary**: Delete Post Comment  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a comment by comment_id. Allowed for Comment Author, Post Owner, or Admin.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `comment_id` | `string` | **Yes** | Unique identifier |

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

### `POST` /api/v1/posts/{post_id}/report
**Summary**: Report Inappropriate Community Post  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Submit a user report against an inappropriate or guideline-violating community post.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `post_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `reason` | `string` | **Yes** | Reason for reporting post. Supported values include: 'Inappropriate Content', 'Spam', 'Unsafe Content', 'False Information', 'Harassment or Bullying', 'Dangerous Location' |
| `description` | `string` | No | Optional additional context or details regarding the report |

**Example Request Body (JSON)**:
```json
{
  "reason": "Reason",
  "description": "Police vehicle monitoring speed near boat ramp."
}
```

#### Responses

##### **Status `201`** - Successful Response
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

### `GET` /api/v1/advertisements/random
**Summary**: Get Random Active Advertisement Banner  
**Authorization**: `None (Public Endpoint)`

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "title": "Police Speed Check Ahead",
  "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "redirect_url": "https://example.com/promo",
  "is_sponsored": true,
  "is_advertisement": true,
  "insert_after_post_index": 5
}
```

---

### `POST` /api/v1/advertisements/{ad_id}/click
**Summary**: Track Advertisement Click Event  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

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

### `GET` /api/v1/users/blocked
**Summary**: Get Blocked Users List  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of users blocked by the current user.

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
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "full_name": "...",
      "username": "johnny_angler",
      "profile_picture": "...",
      "blocked_at": "..."
    }
  ]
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

### `GET` /api/v1/users/followers
**Summary**: Get My Followers (Users Who Follow Me)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve a paginated list of users who are following the authenticated user.

#### 📋 Features & Fields:
- **Mutual Follow Status**: `is_following` indicates if you follow this user back. `is_mutual` indicates mutual friendship.
- **Profile Information**: Returns `username`, `full_name`, `profile_picture`, `city`, `state`, and `experience_label`.
- **Counters**: Returns each follower's total `followers_count` and `total_posts_count`.
- **Search**: Supports optional keyword search filtering by `@username` or `full_name`.
- **Safety & Privacy**: Automatically excludes users involved in active block relationships.

#### Query Parameters
| Parameter | Type | Required | Default | Description |
|:---|:---|:---:|:---|:---|
| `page` | integer | No | `1` | Page number for pagination (minimum: 1). |
| `size` | integer | No | `20` | Items per page (minimum: 1, maximum: 100). |
| `offset` | integer | No | None | Zero-based item offset (alternative to `page`). |
| `search` | string | No | None | Optional keyword to search followers by username or full name. |

#### Headers
| Header | Value | Required | Description |
|:---|:---|:---:|:---|
| `Authorization` | `Bearer <ACCESS_TOKEN>` | Yes | User JWT Access Token |

#### Response `200 OK`
```json
{
  "total": 1,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "user_id": "64f8a9e102f4a56c7d8e9f01",
      "username": "@CaptainJack",
      "full_name": "Jack Dawson",
      "profile_picture": "https://amzn-s3-bol-automation.s3.eu-north-1.amazonaws.com/profile_pictures/user123.jpg",
      "city": "Miami",
      "state": "Florida",
      "experience_label": "Pro Angler",
      "is_following": true,
      "is_mutual": true,
      "followers_count": 240,
      "total_posts_count": 35,
      "followed_at": "2026-08-15T09:30:00Z"
    }
  ]
}
```

---

### `GET` /api/v1/users/{user_id}/profile
**Summary**: Get User Public Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Fetch public profile of any user. Returns full_name, username, profile_picture, city, state, experience_label, followers_count, total_posts_count, total_reactions_count, and is_following status. Fails with 403 if user is blocked.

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
  "full_name": "Roberts Junior",
  "username": "johnny_angler",
  "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
  "city": "100 Ocean Drive, Miami, FL",
  "state": "sample_string",
  "experience_label": "sample_string",
  "followers_count": 12,
  "following_count": 12,
  "total_posts_count": 12,
  "total_reactions_count": 12,
  "host_rating": 4.9,
  "host_reviews_count": 12,
  "buddy_rating": 4.9,
  "buddy_reviews_count": 12,
  "is_following": false,
  "is_blocked": false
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

### `GET` /api/v1/users/{user_id}/posts
**Summary**: Get User Posts (Paginated)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Fetch all posts of a specific user in a proper paginated way with like count, comment count, and is_liked status. Fails with 403 if user is blocked.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "author": "...",
      "title": "Police Speed Check Ahead",
      "images": [
        {}
      ],
      "city": "...",
      "hashtags": [
        {}
      ],
      "likes_count": 12,
      "comments_count": 12,
      "views_count": 12,
      "shares_count": 12,
      "is_liked": false,
      "is_saved": false,
      "user_reaction": "...",
      "reaction_counts": {},
      "is_pinned": false,
      "is_archived": false,
      "created_at": "...",
      "updated_at": "..."
    }
  ],
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": true,
  "advertisement": {
    "id": "66cd1234567890abcdef1234",
    "title": "...",
    "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
    "redirect_url": "https://example.com/promo",
    "is_sponsored": true,
    "is_advertisement": true,
    "insert_after_post_index": "..."
  },
  "injected_advertisements": [
    {
      "id": "66cd1234567890abcdef1234",
      "title": "...",
      "banner_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "redirect_url": "https://example.com/promo",
      "is_sponsored": true,
      "is_advertisement": true,
      "insert_after_post_index": "..."
    }
  ],
  "ad_feed_interval": 5,
  "algorithm_used": "smart"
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

### `POST` /api/v1/users/{user_id}/follow
**Summary**: Follow / Unfollow User  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Toggle follow or unfollow status for a target user.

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
  "is_following": true,
  "followers_count": 12,
  "message": "Location updated successfully."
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

### `POST` /api/v1/users/{user_id}/block
**Summary**: Block / Unblock User  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Toggle block or unblock status for a target user.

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
  "is_blocked": true,
  "message": "Location updated successfully."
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

### `GET` /api/v1/users/{user_id}/reviews
**Summary**: Get User Profile Reviews (Separated Host vs Buddy Reviews)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve reviews received by an angler with separate metrics for their role as **Trip Host** vs **Fishing Buddy**.

### 🏷️ Two Separate Review Sections:
- `host_summary`: Total reviews & average rating when this user **hosted trips**.
- `buddy_summary`: Total reviews & average rating when this user **joined trips as a participant**.

**Filter Options**:
- `review_type`: `all` (default), `host` (only reviews as host), or `buddy` (only reviews as buddy).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `review_type` | `string` | No | `all` | Review type filter: 'all', 'host' (reviews as trip host), or 'buddy' (reviews as fishing buddy) |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "host_summary": {
    "total_reviews": 12,
    "average_rating": 4.9
  },
  "buddy_summary": {
    "total_reviews": 12,
    "average_rating": 4.9
  },
  "filter_applied": "host",
  "items": [
    {
      "review_id": "r66cd987654321",
      "trip_id": "66cd1234567890abcdef1234",
      "review_type": "host",
      "reviewer": {},
      "reviewee": {},
      "rating": 4.9,
      "review_text": "Outstanding trip host! Knowledgeable, punctual, and provided great gear.",
      "created_at": "..."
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


# User Buddy Operation Flow

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/trips` | Create Fishing Trip (Buddy Up) | User Bearer |
| `GET` | `/api/v1/trips` | Get Fishing Trips Feed (Buddy Up Screen) | User Bearer |
| `GET` | `/api/v1/trips/{trip_id}` | Get Single Trip Details | User Bearer |
| `PUT` | `/api/v1/trips/{trip_id}` | Update Trip Details (Owner Only) | User Bearer |
| `DELETE` | `/api/v1/trips/{trip_id}` | Delete Trip (Owner Only) | User Bearer |
| `POST` | `/api/v1/trips/{trip_id}/join-requests` | Request to Join Trip | User Bearer |
| `GET` | `/api/v1/trips/{trip_id}/join-requests` | Get Trip Join Requests (Owner Only - Paginated) | User Bearer |
| `GET` | `/api/v1/trips/{trip_id}/members` | Get Confirmed Member List of a Trip (Owner Only) | User Bearer |
| `PATCH` | `/api/v1/trips/{trip_id}/join-requests/{request_id}` | Accept or Reject Join Request (Owner Only) | User Bearer |
| `DELETE` | `/api/v1/trips/{trip_id}/join-requests/me` | Cancel / Leave Trip Request | User Bearer |
| `GET` | `/api/v1/trips/{trip_id}/show-status` | Get Trip Status & Countdown Timer | User Bearer |
| `PATCH` | `/api/v1/trips/{trip_id}/complete` | Mark Trip as Completed (Owner Only) | User Bearer |
| `POST` | `/api/v1/trips/{trip_id}/reviews` | Submit Trip Review (Two-Way: Buddy -> Host & Host -> Buddy) | User Bearer |
| `GET` | `/api/v1/trips/{trip_id}/reviews` | Get Trip Reviews (Paginated & Filterable) | User Bearer |
| `GET` | `/api/v1/buddies/me` | Get My Buddies List | User Bearer |
| `DELETE` | `/api/v1/buddies/{buddy_user_id}` | Remove Buddy | User Bearer |
| `GET` | `/api/v1/buddies/check/{target_user_id}` | Check Is Buddy | User Bearer |

---

### `POST` /api/v1/trips
**Summary**: Create Fishing Trip (Buddy Up)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Create a new fishing trip / invitation. REQUIRES USER TO BE IDENTITY VERIFIED (is_identity_verified == true). If not verified, returns 403 Forbidden with instruction message. Uploads trip cover photo to AWS S3. what_to_bring accepts a list of items or comma-separated string.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | **Yes** | Trip cover image file |
| `trip_name` | `string` | **Yes** | Trip name/title |
| `water_type` | `Enum (`fresh`, `salt`, `brackish`)` | **Yes** | Water type: fresh, salt, brackish |
| `fishing_from` | `Enum (`land`, `boat`)` | **Yes** | Fishing from: land or boat |
| `boat_type` | `string` | No | Boat type (required if fishing_from == boat) |
| `required_skill_level` | `Enum (`all`, `beginner`, `intermediate`, `advanced`)` | **Yes** | Required skill level: all, beginner, intermediate, advanced |
| `description` | `string` | **Yes** | Trip detailed description |
| `what_to_bring` | `Array[string]` | No | List of items to bring (or comma-separated string e.g. 'Rods, Sunblock, Tackle') |
| `date` | `string` | **Yes** | Trip date (e.g. 2026-08-20) |
| `time` | `string` | **Yes** | Start time (e.g. 06:30 AM) |
| `rsvp_deadline` | `string` | No | Optional RSVP deadline to join request |
| `open_spots` | `integer` | **Yes** | Number of available participant spots |
| `meeting_address` | `string` | **Yes** | Meeting point location address |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/trips HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: File
trip_name: Trip Name
water_type: fresh
fishing_from: land
boat_type: sample_string
required_skill_level: all
description: Police vehicle monitoring speed near boat ramp.
what_to_bring: ['sample_string']
date: Date
time: Time
rsvp_deadline: sample_string
open_spots: 1
meeting_address: 100 Ocean Drive, Miami, FL
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `GET` /api/v1/trips
**Summary**: Get Fishing Trips Feed (Buddy Up Screen)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of fishing trips for mobile screens. Supports filter_type parameter: 'browse' (all public trips), 'buddies' / 'my_buddies' (trips created by buddies or joined by buddies), and 'my_trips' (trips created by current user or requested/joined). Supports multi-field keyword search across trip name, meeting address, creator name/username, or joined member name.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `filter_type` | `string` | No | `browse` | Filter tab: browse, buddies (or my_buddies), my_trips |
| `search` | `string` | No | `None` | Optional search term by trip name, address, owner name, or joined member name |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "trip_name": "Trip Name",
      "trip_cover_photo": "Trip Cover Photo",
      "water_type": "fresh",
      "fishing_from": "land",
      "boat_type": "...",
      "required_skill_level": "all",
      "description": "Police vehicle monitoring speed near boat ramp.",
      "what_to_bring": [
        {}
      ],
      "date": "Date",
      "time": "Time",
      "rsvp_deadline": "...",
      "open_spots": 1,
      "meeting_address": "100 Ocean Drive, Miami, FL",
      "status": "active",
      "completed_at": "...",
      "owner": {},
      "joined_members": [
        {}
      ],
      "total_member_already_join": 12,
      "is_owner": false,
      "my_join_status": "...",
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

### `GET` /api/v1/trips/{trip_id}
**Summary**: Get Single Trip Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve full details of a specific fishing trip including owner info, joined members list, open spots, and current user's join status.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `PUT` /api/v1/trips/{trip_id}
**Summary**: Update Trip Details (Owner Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update trip parameters or cover photo. Only allowed for the trip creator/owner.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_name` | `string` | No | Optional updated trip name |
| `water_type` | `Enum (`fresh`, `salt`, `brackish`)` | No | Optional updated water type |
| `fishing_from` | `Enum (`land`, `boat`)` | No | Optional updated fishing from |
| `boat_type` | `string` | No | Optional updated boat type |
| `required_skill_level` | `Enum (`all`, `beginner`, `intermediate`, `advanced`)` | No | Optional updated skill level |
| `description` | `string` | No | Optional updated description |
| `what_to_bring` | `Array[string]` | No | Optional updated list of items to bring |
| `date` | `string` | No | Optional updated date |
| `time` | `string` | No | Optional updated time |
| `rsvp_deadline` | `string` | No | Optional updated RSVP deadline |
| `open_spots` | `integer` | No | Optional updated open spots count |
| `meeting_address` | `string` | No | Optional updated meeting address |
| `file` | `string` | No | Optional new trip cover photo file |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/trips/{trip_id} HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

trip_name: sample_string
water_type: fresh
fishing_from: land
boat_type: sample_string
required_skill_level: all
description: Police vehicle monitoring speed near boat ramp.
what_to_bring: ['sample_string']
date: sample_string
time: sample_string
rsvp_deadline: sample_string
open_spots: 1
meeting_address: 100 Ocean Drive, Miami, FL
file: sample_string
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `DELETE` /api/v1/trips/{trip_id}
**Summary**: Delete Trip (Owner Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a fishing trip. Only allowed for the trip owner. Sends push notifications with deep link payload to all confirmed participants.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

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

### `POST` /api/v1/trips/{trip_id}/join-requests
**Summary**: Request to Join Trip  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Submit a request to join a fishing trip. REQUIRES USER TO BE IDENTITY VERIFIED (is_identity_verified == true). If not verified, returns 403 Forbidden. Sends notification to trip owner.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `GET` /api/v1/trips/{trip_id}/join-requests
**Summary**: Get Trip Join Requests (Owner Only - Paginated)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of join requests for a trip. Accessible only by the trip owner.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |
| `status` | `Enum (`pending`, `accepted`, `rejected`)` | No | `None` | Optional filter by request status: pending, accepted, rejected |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "request_id": "66cd1234567890abcdef1234",
      "user": {},
      "status": "pending",
      "requested_at": "..."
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

### `GET` /api/v1/trips/{trip_id}/members
**Summary**: Get Confirmed Member List of a Trip (Owner Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of confirmed/accepted participants of a trip mapped with user profile details.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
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

### `PATCH` /api/v1/trips/{trip_id}/join-requests/{request_id}
**Summary**: Accept or Reject Join Request (Owner Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Trip owner accepts or rejects a join request. If accepted, open_spots is reduced by 1 and user becomes an accepted joined member. Sends notification to user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |
| `request_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `status` | `Enum (`pending`, `accepted`, `rejected`)` | **Yes** | Action: accepted or rejected |

**Example Request Body (JSON)**:
```json
{
  "status": "pending"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `DELETE` /api/v1/trips/{trip_id}/join-requests/me
**Summary**: Cancel / Leave Trip Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Current user cancels their pending join request or leaves an accepted trip (restoring open_spots by 1).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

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

### `GET` /api/v1/trips/{trip_id}/show-status
**Summary**: Get Trip Status & Countdown Timer  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve current trip status (upcoming, completed, cancelled) and countdown timer. Calculates remaining seconds and formatted countdown time string for upcoming trips.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "trip_id": "66cd1234567890abcdef1234",
  "status": "active",
  "is_completed": false,
  "start_datetime": "sample_string",
  "remaining_seconds": 0,
  "formatted_time_remaining": "sample_string",
  "completed_at": "2026-08-30T12:00:00.000Z"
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

### `PATCH` /api/v1/trips/{trip_id}/complete
**Summary**: Mark Trip as Completed (Owner Only)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Trip owner marks the fishing trip as completed.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "trip_name": "Trip Name",
  "trip_cover_photo": "Trip Cover Photo",
  "water_type": "fresh",
  "fishing_from": "land",
  "boat_type": "sample_string",
  "required_skill_level": "all",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "what_to_bring": [
    "sample_string"
  ],
  "date": "Date",
  "time": "Time",
  "rsvp_deadline": "sample_string",
  "open_spots": 1,
  "meeting_address": "100 Ocean Drive, Miami, FL",
  "status": "active",
  "completed_at": "2026-08-30T12:00:00.000Z",
  "owner": {
    "owner_id": "66cd1234567890abcdef1234",
    "owner_name": "sample_string",
    "owner_username": "johnny_angler",
    "owner_profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "owner_is_verified": false
  },
  "joined_members": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "joined_at": "..."
    }
  ],
  "total_member_already_join": 12,
  "is_owner": false,
  "my_join_status": "active",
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

### `POST` /api/v1/trips/{trip_id}/reviews
**Summary**: Submit Trip Review (Two-Way: Buddy -> Host & Host -> Buddy)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Submit a 1.0 to 5.0 star rating and feedback comment for a concluded fishing trip.

### 🔄 Two-Way Review Logic:
1. **Buddy reviewing the Host**:
   - `reviewee_user_id` is optional (automatically targets the trip host/creator).
   - Creates a **Host Review** for the host's profile.
2. **Host reviewing a Buddy**:
   - `reviewee_user_id` is **REQUIRED** (must be a confirmed participant in this trip).
   - Creates a **Buddy Review** for the participant's profile.

### 🛡️ Constraints & Rules:
- Trip must be `completed` (or scheduled date must have passed).
- Only confirmed trip members and the host can review.
- Users cannot review themselves (`reviewer != reviewee`).
- Submitting again updates your existing review instead of creating duplicate records.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `reviewee_user_id` | `string` | No | Target user ID being reviewed. Required when Host is reviewing a Buddy. Optional when Buddy reviews Host (defaults to trip owner). |
| `rating` | `number` | **Yes** | Star rating from 1.0 to 5.0 |
| `review_text` | `string` | **Yes** | Detailed review feedback comment |

**Example Request Body (JSON)**:
```json
{
  "reviewee_user_id": "66cd1234567890abcdef1234",
  "rating": 4.9,
  "review_text": "Outstanding trip host! Knowledgeable, punctual, and provided great gear."
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "review_id": "r66cd987654321",
  "trip_id": "66cd1234567890abcdef1234",
  "review_type": "host",
  "reviewer": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "full_name": "Roberts Junior",
    "username": "johnny_angler",
    "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "city": "100 Ocean Drive, Miami, FL",
    "state": "sample_string",
    "joined_at": "2026-08-30T12:00:00.000Z"
  },
  "reviewee": {
    "user_id": "66cd1234567890abcdef1234",
    "email": "admin.roberts@reelcircle.com",
    "full_name": "Roberts Junior",
    "username": "johnny_angler",
    "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "city": "100 Ocean Drive, Miami, FL",
    "state": "sample_string",
    "joined_at": "2026-08-30T12:00:00.000Z"
  },
  "rating": 4.9,
  "review_text": "Outstanding trip host! Knowledgeable, punctual, and provided great gear.",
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

### `GET` /api/v1/trips/{trip_id}/reviews
**Summary**: Get Trip Reviews (Paginated & Filterable)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated reviews submitted for a specific fishing trip.

**Filter Options**:
- `review_type`: `all` (default), `host` (reviews received by the host), or `buddy` (reviews received by participants).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `trip_id` | `string` | **Yes** | Unique identifier |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `review_type` | `string` | No | `all` | Review type filter: 'all', 'host', or 'buddy' |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "review_id": "r66cd987654321",
      "trip_id": "66cd1234567890abcdef1234",
      "review_type": "host",
      "reviewer": {},
      "reviewee": {},
      "rating": 4.9,
      "review_text": "Outstanding trip host! Knowledgeable, punctual, and provided great gear.",
      "created_at": "..."
    }
  ],
  "total": 12,
  "average_rating": 4.9,
  "host_average_rating": 4.9,
  "buddy_average_rating": 4.9,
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

### `GET` /api/v1/buddies/me
**Summary**: Get My Buddies List  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of saved buddies for current user. Buddy records are automatically synced when users follow each other.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "email": "...",
      "full_name": "...",
      "username": "...",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "experience_label": "...",
      "favorite_fishing": [
        {}
      ],
      "is_identity_verified": false,
      "added_at": "..."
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

### `DELETE` /api/v1/buddies/{buddy_user_id}
**Summary**: Remove Buddy  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a target user from current user's saved buddies list and unfollow them.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `buddy_user_id` | `string` | **Yes** | Unique identifier |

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

### `GET` /api/v1/buddies/check/{target_user_id}
**Summary**: Check Is Buddy  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Check if target user is in current user's saved buddies list.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `target_user_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "target_user_id": "66cd1234567890abcdef1234",
  "is_buddy": true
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


# Maps & Saved Locations

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/maps/pins` | Drop / Report Community Map Pin | User Bearer |
| `GET` | `/api/v1/maps/pins` | Get Active Map Pins (Bounding Box or Radius Query) | User Bearer |
| `GET` | `/api/v1/maps/pins/{pin_id}` | Get Single Map Pin Details | User Bearer |
| `DELETE` | `/api/v1/maps/pins/{pin_id}` | Delete Map Pin | User Bearer |
| `POST` | `/api/v1/maps/pins/{pin_id}/comments` | Verify / Comment on Map Pin (3 False Votes Auto-Removes) | User Bearer |
| `GET` | `/api/v1/maps/pins/{pin_id}/comments` | Get Map Pin Comments & Verifications | User Bearer |
| `GET` | `/api/v1/maps/categories` | Get Pin Categories List | Public |
| `POST` | `/api/v1/maps/saved-locations` | Save Location (Quick Access) | User Bearer |
| `GET` | `/api/v1/maps/saved-locations` | Get User Saved Locations (Paginated & Searchable) | User Bearer |
| `GET` | `/api/v1/maps/saved-locations/{saved_id}` | Get Single Saved Location Details | User Bearer |
| `PUT` | `/api/v1/maps/saved-locations/{saved_id}` | Edit Saved Location | User Bearer |
| `DELETE` | `/api/v1/maps/saved-locations/{saved_id}` | Delete Saved Location | User Bearer |
| `GET` | `/api/v1/maps/route` | Calculate Route Navigation & ETA | User Bearer |
| `GET` | `/api/v1/maps/locations/me` | Get My Last Known GPS Location | User Bearer |
| `POST` | `/api/v1/maps/locations/me` | Update My Current GPS Location | User Bearer |

---

### `POST` /api/v1/maps/pins
**Summary**: Drop / Report Community Map Pin  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Drop a temporary community map report pin (e.g. Police, Hazard, Danger Zone, Shallow Water, Debris). Pins auto-expire after 1 hour. Automatically dispatches real-time proximity push notifications to users within 500m radius.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | `string` | **Yes** | Pin title or report label (e.g. Police Ahead, Shallow Sandbar) |
| `category` | `Enum (`hazard`, `debris`, `shallow_water`, `disabled_boat`, `accident`, `diver_down`, `drinking_water`, `parking_full`, `bait_fishing`, `wildlife_officer`, `police`, `coast_guard`)` | **Yes** | Report category |
| `latitude` | `number` | **Yes** | Latitude coordinate |
| `longitude` | `number` | **Yes** | Longitude coordinate |
| `description` | `string` | No | Optional detail note for map report |
| `address` | `string` | No | Optional street address or location name |
| `expires_in_hours` | `integer` | No | Expiration time in hours (default 1 hour) |

**Example Request Body (JSON)**:
```json
{
  "title": "Police Speed Check Ahead",
  "category": "hazard",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "description": "Police vehicle monitoring speed near boat ramp.",
  "address": "100 Ocean Drive, Miami, FL",
  "expires_in_hours": 1
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "title": "Police Speed Check Ahead",
  "category": "hazard",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "expires_at": "2026-08-30T12:00:00.000Z",
  "is_my_pin": false,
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

### `GET` /api/v1/maps/pins
**Summary**: Get Active Map Pins (Bounding Box or Radius Query)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated active community map pins matching geospatial bounding box (min_lat, min_lng, max_lat, max_lng) or radius query (lat, lng, radius_miles). Supports optional category filter.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `min_lat` | `number` | No | `None` | Minimum latitude bounding box boundary |
| `min_lng` | `number` | No | `None` | Minimum longitude bounding box boundary |
| `max_lat` | `number` | No | `None` | Maximum latitude bounding box boundary |
| `max_lng` | `number` | No | `None` | Maximum longitude bounding box boundary |
| `lat` | `number` | No | `None` | Center latitude for radius query |
| `lng` | `number` | No | `None` | Center longitude for radius query |
| `radius_miles` | `number` | No | `None` | Radius distance in miles |
| `category` | `Enum (`hazard`, `camping`, `drinking_water`, `parking_spot`, `no_fishing`, `restroom`, `bait_shop`, `wildlife_hotspot`, `police`, `danger_zone`, `private_property`, `custom`)` | No | `None` | Optional category filter (e.g. police, hazard, camping) |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "title": "Police Speed Check Ahead",
      "category": "hazard",
      "description": "...",
      "latitude": 25.7617,
      "longitude": -80.1918,
      "address": "...",
      "expires_at": "2026-08-30T12:00:00.000Z",
      "is_my_pin": false,
      "created_at": "..."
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

### `GET` /api/v1/maps/pins/{pin_id}
**Summary**: Get Single Map Pin Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve details of a specific community map report pin.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `pin_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "title": "Police Speed Check Ahead",
  "category": "hazard",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "expires_at": "2026-08-30T12:00:00.000Z",
  "is_my_pin": false,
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

### `DELETE` /api/v1/maps/pins/{pin_id}
**Summary**: Delete Map Pin  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a community map report pin. Only allowed for the pin creator or an admin.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `pin_id` | `string` | **Yes** | Unique identifier |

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

### `GET` /api/v1/maps/categories
**Summary**: Get Pin Categories List  
**Authorization**: `None (Public Endpoint)`

**Description**:  
Retrieve list of available report pin categories along with UI icon asset keys and descriptions.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "key": "Key",
      "label": "Label",
      "icon_name": "Icon Name",
      "description": "Police vehicle monitoring speed near boat ramp."
    }
  ],
  "total": 12
}
```

---

### `POST` /api/v1/maps/saved-locations
**Summary**: Save Location (Quick Access)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Save a custom location (e.g. Hidden Gem, Scenic Viewpoint) to user's saved list for quick access.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `location_name` | `string` | **Yes** | Custom location name (e.g. Hidden Gem) |
| `latitude` | `number` | **Yes** | Latitude coordinate |
| `longitude` | `number` | **Yes** | Longitude coordinate |
| `category` | `string` | No | Category tag (favorite_spot, scenic_viewpoint, prime_location) |
| `address` | `string` | No | Optional address |
| `notes` | `string` | No | Personal quick notes |

**Example Request Body (JSON)**:
```json
{
  "location_name": "100 Ocean Drive, Miami, FL",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "category": "police",
  "address": "100 Ocean Drive, Miami, FL",
  "notes": "sample_string"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "location_name": "100 Ocean Drive, Miami, FL",
  "category": "police",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "notes": "sample_string",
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

### `GET` /api/v1/maps/saved-locations
**Summary**: Get User Saved Locations (Paginated & Searchable)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of user's saved locations. Supports keyword search by location name or notes.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `search` | `string` | No | `None` | Optional search term by location name or notes |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "location_name": "100 Ocean Drive, Miami, FL",
      "category": "...",
      "latitude": 25.7617,
      "longitude": -80.1918,
      "address": "...",
      "notes": "...",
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

### `GET` /api/v1/maps/saved-locations/{saved_id}
**Summary**: Get Single Saved Location Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve full details of a specific saved location.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `saved_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "location_name": "100 Ocean Drive, Miami, FL",
  "category": "police",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "notes": "sample_string",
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

### `PUT` /api/v1/maps/saved-locations/{saved_id}
**Summary**: Edit Saved Location  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update location name, category tag, or personal notes of a saved location.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `saved_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `location_name` | `string` | No | Updated location name |
| `category` | `string` | No | Updated category tag |
| `notes` | `string` | No | Updated personal notes |
| `address` | `string` | No | Updated address |

**Example Request Body (JSON)**:
```json
{
  "location_name": "100 Ocean Drive, Miami, FL",
  "category": "police",
  "notes": "sample_string",
  "address": "100 Ocean Drive, Miami, FL"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "location_name": "100 Ocean Drive, Miami, FL",
  "category": "police",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "address": "100 Ocean Drive, Miami, FL",
  "notes": "sample_string",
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

### `DELETE` /api/v1/maps/saved-locations/{saved_id}
**Summary**: Delete Saved Location  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a location from user's saved list.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `saved_id` | `string` | **Yes** | Unique identifier |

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

### `GET` /api/v1/maps/route
**Summary**: Calculate Route Navigation & ETA  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Calculate distance, estimated travel time (ETA formatted string e.g. '15 Min Away'), and polyline waypoints between origin and destination.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `origin_lat` | `number` | **Yes** | `None` | Origin latitude |
| `origin_lng` | `number` | **Yes** | `None` | Origin longitude |
| `dest_lat` | `number` | **Yes** | `None` | Destination latitude |
| `dest_lng` | `number` | **Yes** | `None` | Destination longitude |
| `travel_mode` | `Enum (`boat`, `drive`, `walk`)` | No | `boat` | Travel mode: boat, drive, walk |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "dest_latitude": 25.7617,
  "dest_longitude": -80.1918,
  "travel_mode": "boat",
  "distance_miles": 0.18,
  "distance_km": 5.0,
  "estimated_duration_seconds": 1,
  "formatted_eta": "Formatted Eta",
  "waypoints": [
    [
      0.0
    ]
  ]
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

### `GET` /api/v1/maps/locations/me
**Summary**: Get My Last Known GPS Location  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve the last recorded GPS coordinates for the current authenticated user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 12.5,
  "heading_degrees": 180.0,
  "accuracy_meters": 4.5,
  "updated_at": "2026-08-30T12:00:00.000Z",
  "message": "Location updated successfully."
}
```

---

### `POST` /api/v1/maps/locations/me
**Summary**: Update My Current GPS Location  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Send periodic GPS location heartbeat coordinates for the authenticated user. Coordinates are indexed using a MongoDB **2dsphere spherical index** to power real-time **Quarter-Mile (0.25 mi / 402m)** Hazard & Police Proximity Alerts.

**Fields**:
- `latitude`: GPS latitude (-90.0 to 90.0).
- `longitude`: GPS longitude (-180.0 to 180.0).
- `speed_mph`: Current speed in mph (optional, e.g. `12.5`).
- `heading_degrees`: Bearing direction (0-360 degrees, optional).
- `accuracy_meters`: GPS accuracy estimate in meters (optional).

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `latitude` | `number` | **Yes** | Current GPS latitude coordinate |
| `longitude` | `number` | **Yes** | Current GPS longitude coordinate |
| `speed_mph` | `number` | No | Current movement speed in mph (optional) |
| `heading_degrees` | `number` | No | Direction heading in degrees 0-360 (optional) |
| `accuracy_meters` | `number` | No | GPS accuracy in meters (optional) |

**Example Request Body (JSON)**:
```json
{
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 12.5,
  "heading_degrees": 180.0,
  "accuracy_meters": 4.5
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "user_id": "66cd1234567890abcdef1234",
  "latitude": 25.7617,
  "longitude": -80.1918,
  "speed_mph": 12.5,
  "heading_degrees": 180.0,
  "accuracy_meters": 4.5,
  "updated_at": "2026-08-30T12:00:00.000Z",
  "message": "Location updated successfully."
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


# Fish ID & Regulations

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/fish-id/scan` | Scan & Identify Fish Species (AI Vision) | User Bearer |
| `GET` | `/api/v1/fish-id/history` | Get User Fish Scan History (Paginated) | User Bearer |
| `GET` | `/api/v1/fish-id/history/{scan_id}` | Get Single Scan History Details | User Bearer |
| `DELETE` | `/api/v1/fish-id/history/{scan_id}` | Delete Scan History Record | User Bearer |
| `GET` | `/api/v1/fish-id/regulations` | Search / Browse US Regulations Library | User Bearer |

---

### `POST` /api/v1/fish-id/scan
**Summary**: Scan & Identify Fish Species (AI Vision)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Upload a fish photo to automatically run AI Computer Vision species identification (Fishial.AI / GPT-4o Vision). Retrieves US State and Federal fishing regulation cards (Size limits, Bag limits, Vessel limits, Aggregate limits, Season status, Edibility) and saves the result to user scan history.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `file` | `string` | **Yes** | Fish photo captured from camera or selected from gallery |
| `us_state` | `string` | No | US State for regulations (default Florida) |
| `latitude` | `number` | No | Optional GPS latitude coordinate |
| `longitude` | `number` | No | Optional GPS longitude coordinate |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/fish-id/scan HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

file: File
us_state: sample_string
latitude: 25.7617
longitude: -80.1918
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "image_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "species_name": "Largemouth Bass",
  "scientific_name": "Scientific Name",
  "confidence_score": 5.0,
  "confidence_display": "96%",
  "edibility": "Excellent",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "local_water": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "size_limit_subtitle": "Police Speed Check Ahead",
    "measurement_type": "FORK LENGTH",
    "measurement_subtitle": "Police Speed Check Ahead",
    "how_to_measure": "Tip Of Snout \u2192 Fork Of Tail",
    "bag_limit": "Bag Limit",
    "bag_limit_subtitle": "Police Speed Check Ahead",
    "vessel_limit": "Vessel Limit",
    "vessel_limit_subtitle": "Police Speed Check Ahead",
    "aggregate_limit": "\u2014",
    "season": "Open",
    "season_subtitle": "Police Speed Check Ahead",
    "season_duration": "All Year",
    "edibility": "Excellent",
    "is_restricted": false
  },
  "federal_water": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "size_limit_subtitle": "Police Speed Check Ahead",
    "measurement_type": "FORK LENGTH",
    "measurement_subtitle": "Police Speed Check Ahead",
    "how_to_measure": "Tip Of Snout \u2192 Fork Of Tail",
    "bag_limit": "Bag Limit",
    "bag_limit_subtitle": "Police Speed Check Ahead",
    "vessel_limit": "Vessel Limit",
    "vessel_limit_subtitle": "Police Speed Check Ahead",
    "aggregate_limit": "\u2014",
    "season": "Open",
    "season_subtitle": "Police Speed Check Ahead",
    "season_duration": "All Year",
    "edibility": "Excellent",
    "is_restricted": false
  },
  "state_rules": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "measurement_type": "Fork Length",
    "bag_limit": "Bag Limit",
    "vessel_limit": "Vessel Limit",
    "aggregate_limit": "Aggregate Limit",
    "season": "Season",
    "is_restricted": true
  },
  "federal_rules": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "measurement_type": "Fork Length",
    "bag_limit": "Bag Limit",
    "vessel_limit": "Vessel Limit",
    "aggregate_limit": "Aggregate Limit",
    "season": "Season",
    "is_restricted": true
  },
  "disclaimer": "Regulations Displayed Are For Guidance Only. Always Check The Latest Local And Federal Rules Before Fishing.",
  "scanned_at": "2026-08-30T12:00:00.000Z"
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

### `GET` /api/v1/fish-id/history
**Summary**: Get User Fish Scan History (Paginated)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of past fish identification scans for the authenticated user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "image_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
      "species_name": "Largemouth Bass",
      "scientific_name": "...",
      "confidence_display": "...",
      "edibility": "...",
      "is_restricted": false,
      "is_restricted_local": false,
      "is_restricted_federal": false,
      "scanned_at": "..."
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

### `GET` /api/v1/fish-id/history/{scan_id}
**Summary**: Get Single Scan History Details  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve complete details and regulation cards of a specific past fish scan from user history.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `scan_id` | `string` | **Yes** | Unique identifier |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "user_id": "66cd1234567890abcdef1234",
  "image_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "species_name": "Largemouth Bass",
  "scientific_name": "Scientific Name",
  "confidence_score": 5.0,
  "confidence_display": "96%",
  "edibility": "Excellent",
  "description": "Police vehicle monitoring speed near boat ramp.",
  "local_water": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "size_limit_subtitle": "Police Speed Check Ahead",
    "measurement_type": "FORK LENGTH",
    "measurement_subtitle": "Police Speed Check Ahead",
    "how_to_measure": "Tip Of Snout \u2192 Fork Of Tail",
    "bag_limit": "Bag Limit",
    "bag_limit_subtitle": "Police Speed Check Ahead",
    "vessel_limit": "Vessel Limit",
    "vessel_limit_subtitle": "Police Speed Check Ahead",
    "aggregate_limit": "\u2014",
    "season": "Open",
    "season_subtitle": "Police Speed Check Ahead",
    "season_duration": "All Year",
    "edibility": "Excellent",
    "is_restricted": false
  },
  "federal_water": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "size_limit_subtitle": "Police Speed Check Ahead",
    "measurement_type": "FORK LENGTH",
    "measurement_subtitle": "Police Speed Check Ahead",
    "how_to_measure": "Tip Of Snout \u2192 Fork Of Tail",
    "bag_limit": "Bag Limit",
    "bag_limit_subtitle": "Police Speed Check Ahead",
    "vessel_limit": "Vessel Limit",
    "vessel_limit_subtitle": "Police Speed Check Ahead",
    "aggregate_limit": "\u2014",
    "season": "Open",
    "season_subtitle": "Police Speed Check Ahead",
    "season_duration": "All Year",
    "edibility": "Excellent",
    "is_restricted": false
  },
  "state_rules": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "measurement_type": "Fork Length",
    "bag_limit": "Bag Limit",
    "vessel_limit": "Vessel Limit",
    "aggregate_limit": "Aggregate Limit",
    "season": "Season",
    "is_restricted": true
  },
  "federal_rules": {
    "jurisdiction": "Jurisdiction",
    "size_limit": "Size Limit",
    "measurement_type": "Fork Length",
    "bag_limit": "Bag Limit",
    "vessel_limit": "Vessel Limit",
    "aggregate_limit": "Aggregate Limit",
    "season": "Season",
    "is_restricted": true
  },
  "disclaimer": "Regulations Displayed Are For Guidance Only. Always Check The Latest Local And Federal Rules Before Fishing.",
  "scanned_at": "2026-08-30T12:00:00.000Z"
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

### `DELETE` /api/v1/fish-id/history/{scan_id}
**Summary**: Delete Scan History Record  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Remove a scan history record from user history.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `scan_id` | `string` | **Yes** | Unique identifier |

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

### `GET` /api/v1/fish-id/regulations
**Summary**: Search / Browse US Regulations Library  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Search and browse North American fish species regulations library by species name or US state without taking a photo.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `search` | `string` | No | `None` | Optional species common or scientific name search term |
| `state` | `string` | No | `None` | Optional US State filter |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `10` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "species_name": "Largemouth Bass",
      "scientific_name": "Scientific Name",
      "state": "...",
      "edibility": "Edibility",
      "description": "Police vehicle monitoring speed near boat ramp.",
      "confidence_display": "...",
      "local_water": "...",
      "federal_water": "...",
      "state_rules": {},
      "federal_rules": {}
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


# User Verification Flow

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/verifications/id-document` | Submit ID Document (Step 1 of Verification) | User Bearer |
| `POST` | `/api/v1/verifications/{verification_id}/selfie` | Attach Selfie & Submit Verification for Admin Review (Step 2 of Verification) | User Bearer |
| `GET` | `/api/v1/verifications/me` | Get My Verification Request | User Bearer |
| `PUT` | `/api/v1/verifications/me` | Update / Re-verify My Verification Request | User Bearer |
| `DELETE` | `/api/v1/verifications/me` | Delete My Verification Request | User Bearer |

---

### `POST` /api/v1/verifications/id-document
**Summary**: Submit ID Document (Step 1 of Verification)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Step 1 of 2-step verification: Upload identity document (front side required, back side optional) and select ID type (nid, passport, driving_license). Saves a draft verification request returning a unique verification document ID.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `id_type` | `Enum (`nid`, `passport`, `driving_license`)` | **Yes** | Type of ID document: nid, passport, driving_license |
| `front` | `string` | **Yes** | Front side image file of ID document |
| `back` | `string` | No | Optional back side image file of ID document |
| `is_agree_accurate` | `boolean` | No | User confirmation that provided information is accurate |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/verifications/id-document HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

id_type: nid
front: Front
back: sample_string
is_agree_accurate: True
```

#### Responses

##### **Status `201`** - Successful Response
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

### `POST` /api/v1/verifications/{verification_id}/selfie
**Summary**: Attach Selfie & Submit Verification for Admin Review (Step 2 of Verification)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Step 2 of 2-step verification: Upload selfie image attached with the ID. Updates verification status to pending_admin_approval and triggers notification to admin for verification check.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `verification_id` | `string` | **Yes** | Unique identifier |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `selfie` | `string` | **Yes** | Selfie image file attached with ID |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/verifications/{verification_id}/selfie HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

selfie: Selfie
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

### `GET` /api/v1/verifications/me
**Summary**: Get My Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve status and submitted details of current user's identity verification request.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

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

---

### `PUT` /api/v1/verifications/me
**Summary**: Update / Re-verify My Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Update or re-submit ID document files or selfie image if previous verification request was rejected or in draft status.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `id_type` | `Enum (`nid`, `passport`, `driving_license`)` | No | Optional updated ID document type |
| `front` | `string` | No | Optional updated front image file of ID document |
| `back` | `string` | No | Optional updated back image file of ID document |
| `selfie` | `string` | No | Optional updated selfie image file |

**Example Request (Multipart / Form-Data)**:
```http
PUT /api/v1/verifications/me HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

id_type: nid
front: sample_string
back: sample_string
selfie: sample_string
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

### `DELETE` /api/v1/verifications/me
**Summary**: Delete My Verification Request  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete current user's identity verification request document.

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


# User Messaging Flow

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/messages/users/search` | Search Users to Chat | User Bearer |
| `POST` | `/api/v1/messages` | Send Private Message | User Bearer |
| `GET` | `/api/v1/messages/conversations` | Get Conversations List | User Bearer |
| `GET` | `/api/v1/messages/conversations/{other_user_id}` | Get Conversation Messages | User Bearer |
| `DELETE` | `/api/v1/messages/conversations/{other_user_id}` | Delete Conversation | User Bearer |
| `PUT` | `/api/v1/messages/conversations/{other_user_id}/read` | Mark Conversation as Seen | User Bearer |
| `DELETE` | `/api/v1/messages/{message_id}` | Delete Single Message | User Bearer |
| `POST` | `/api/v1/messages/presence/ping` | Ping Active Presence | User Bearer |

---

### `GET` /api/v1/messages/users/search
**Summary**: Search Users to Chat  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Search other users by full_name or username to initiate a private chat conversation.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `q` | `string` | No | `None` | Search term for full_name or username |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Items per page |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "user_id": "66cd1234567890abcdef1234",
      "full_name": "...",
      "username": "johnny_angler",
      "profile_picture": "...",
      "city": "...",
      "state": "...",
      "is_online": false,
      "last_seen": "..."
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

### `POST` /api/v1/messages
**Summary**: Send Private Message  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Send a text or photo message to another user. Uploaded images are automatically processed and resized to max 1080px resolution.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`multipart/form-data`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `recipient_id` | `string` | **Yes** | Target user ID to receive the message |
| `content` | `string` | No | Optional message text content |
| `file` | `string` | No | Optional image file (auto resized to max 1080px) |

**Example Request (Multipart / Form-Data)**:
```http
POST /api/v1/messages HTTP/1.1
Content-Type: multipart/form-data
Authorization: Bearer <ACCESS_TOKEN>

recipient_id: 66cd1234567890abcdef1234
content: Police vehicle monitoring speed near boat ramp.
file: sample_string
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "id": "66cd1234567890abcdef1234",
  "sender_id": "66cd1234567890abcdef1234",
  "recipient_id": "66cd1234567890abcdef1234",
  "content": "Police vehicle monitoring speed near boat ramp.",
  "image_url": "https://reelcircle-media.s3.amazonaws.com/advertisements/summer_promo.jpg",
  "status": "active",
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

### `GET` /api/v1/messages/conversations
**Summary**: Get Conversations List  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of active conversations with unread_count, last_message summary, and recipient online/last_seen status.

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
  "total_unread_conversations": 12,
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "other_user": {},
      "last_message": "...",
      "unread_count": 12,
      "updated_at": "..."
    }
  ]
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

### `GET` /api/v1/messages/conversations/{other_user_id}
**Summary**: Get Conversation Messages  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated message history with a specific user. Automatically marks unread incoming messages as seen.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `other_user_id` | `string` | **Yes** | Unique identifier |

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
  "other_user": {
    "user_id": "66cd1234567890abcdef1234",
    "full_name": "Roberts Junior",
    "username": "johnny_angler",
    "profile_picture": "https://reelcircle-media.s3.amazonaws.com/avatars/user_avatar.jpg",
    "city": "100 Ocean Drive, Miami, FL",
    "state": "sample_string",
    "is_online": false,
    "last_seen": "2026-08-30T12:00:00.000Z"
  },
  "unread_count": 12,
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "sender_id": "66cd1234567890abcdef1234",
      "recipient_id": "66cd1234567890abcdef1234",
      "content": "...",
      "image_url": "...",
      "status": "active",
      "created_at": "...",
      "updated_at": "..."
    }
  ]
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

### `DELETE` /api/v1/messages/conversations/{other_user_id}
**Summary**: Delete Conversation  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete an entire chat conversation history for the current user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `other_user_id` | `string` | **Yes** | Unique identifier |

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

### `PUT` /api/v1/messages/conversations/{other_user_id}/read
**Summary**: Mark Conversation as Seen  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark all incoming messages in a conversation as seen.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `other_user_id` | `string` | **Yes** | Unique identifier |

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

### `DELETE` /api/v1/messages/{message_id}
**Summary**: Delete Single Message  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a specific message from chat history for the current user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `message_id` | `string` | **Yes** | Unique identifier |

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

### `POST` /api/v1/messages/presence/ping
**Summary**: Ping Active Presence  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Heartbeat endpoint to update user's online active status ('Active Now').

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
*Empty body response.*

---


# User In-App Notifications

| Method | Path | Summary | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/notifications` | Get My Bell Notifications | User Bearer |
| `PUT` | `/api/v1/notifications/{notification_id}/read` | Mark Notification as Read | User Bearer |
| `PUT` | `/api/v1/notifications/read-all` | Mark All Notifications as Read | User Bearer |
| `DELETE` | `/api/v1/notifications/{notification_id}` | Delete Notification | User Bearer |

---

### `GET` /api/v1/notifications
**Summary**: Get My Bell Notifications  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Retrieve paginated list of in-app bell notifications for the current user including unread_count, offset, and deep-link payload details.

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
  "unread_count": 12,
  "total": 12,
  "page": 1,
  "size": 20,
  "offset": 0,
  "has_more": false,
  "items": [
    {
      "id": "66cd1234567890abcdef1234",
      "user_id": "66cd1234567890abcdef1234",
      "type": "Type",
      "title": "Police Speed Check Ahead",
      "message": "Location updated successfully.",
      "target_id": "66cd1234567890abcdef1234",
      "comment_id": "...",
      "sender_id": "...",
      "sender_name": "...",
      "sender_avatar": "...",
      "is_read": false,
      "created_at": "..."
    }
  ]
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

### `PUT` /api/v1/notifications/{notification_id}/read
**Summary**: Mark Notification as Read  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark a specific notification as read by notification_id.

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

### `PUT` /api/v1/notifications/read-all
**Summary**: Mark All Notifications as Read  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Mark all in-app notifications for the current user as read.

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

### `DELETE` /api/v1/notifications/{notification_id}
**Summary**: Delete Notification  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Delete a specific notification from bell list.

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


# Marine Navigation & Ocean Routing

### `POST` /api/v1/marine/route/plan
**Summary**: Plan Marine Route (Full Detail)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Plans a full ocean route and returns everything a chartplotter screen needs: distance in nautical miles, true bearing with cardinal label, ETA from the boat's speed in knots, a fuel estimate, per-leg headings, a densified drawing polyline, and every community hazard pin near the track.

### How the ocean routing works
With `avoid_land: true` (the default) the direct track is tested against **OpenStreetMap coastline data**. If land is in the way, a water-only path is found using a visibility-graph A* search that holds a safety margin off the shore, and the extra waypoints come back in `waypoints` with `is_generated: true`.

Coastline is fetched from the free Overpass API and cached permanently in MongoDB by grid tile. The **first** request over a new stretch of coast takes a second or two; every later request over the same water is served from the database.

### Reading the result honestly
**Check `land_avoidance.verified` before telling a skipper a route is safe.** When it is `false` the waypoints are still returned, but they are a direct line that was never checked against a shoreline. `land_avoidance.status` says exactly why:
- `clear` - checked, direct track is clear of land.
- `rerouted` - land was in the way, track redrawn through water.
- `no_data` - no coastline data for this area. **Unverified.**
- `blocked` - land in the way, no water route found. **Unverified.**
- `skipped_disabled` - you passed `avoid_land: false`.
- `skipped_too_long` - passage exceeds the 300 NM land-avoidance limit.
- `skipped_polar` - beyond +/-85 degrees latitude.
- `timeout` - the search ran out of time. **Unverified.**

### Limits
Land avoidance runs for passages up to **300 NM** and is given a **4 second** budget. Beyond either, a direct great-circle track is returned with the matching status.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `origin_latitude` | `number` | **Yes** | Start latitude, e.g. `25.7617`. |
| `origin_longitude` | `number` | **Yes** | Start longitude, e.g. `-80.1918`. |
| `dest_latitude` | `number` | **Yes** | Destination latitude, e.g. `25.7950`. |
| `dest_longitude` | `number` | **Yes** | Destination longitude, e.g. `-80.1450`. |
| `origin_label` | `string` | No | Name for the start, e.g. `Home Marina`. |
| `dest_label` | `string` | No | Name for the destination, e.g. `Sandbar Reef`. |
| `vessel_profile_id` | `string` | No | Vessel to plan for. Omit to use your default vessel. Its cruise speed sets the ETA, its draft widens the shore clearance, its burn rate produces the fuel estimate. |
| `cruise_speed_knots` | `number` | No | Override the vessel's cruise speed for this one calculation, in knots. |
| `travel_mode` | `Enum (`boat`, `drive`, `walk`)` | No | Mode of travel. Supported values: `boat` (default), `drive`, `walk`. |
| `routing_strategy` | `Enum (`rhumb_line`, `great_circle`)` | No | How the track between two points is drawn.

* ``rhumb_line``    - constant compass heading. What a helm actually steers,
  and the correct default for the short inshore hops this app is built for.
* ``great_circle``  - shortest path over the sphere. Only meaningfully
  different from a rhumb line on long, high-latitude ocean passages. |
| `avoid_land` | `boolean` | No | Route around land using OpenStreetMap coastline data. The first request over a new stretch of coast fetches and caches it (a second or two); later requests over the same water are served from the database. Set `false` for a plain direct line. |
| `safety_margin_meters` | `number` | No | Clearance to hold off the shore, in metres. Defaults to 150 m plus 30 m per foot of the vessel's draft. |
| `include_hazards` | `boolean` | No | Include community hazard pins found near the track. |
| `hazard_scan_meters` | `number` | No | Half-width of the hazard sweep either side of the track, in metres. Default 926 m (0.5 NM). |
| `polyline_resolution_meters` | `number` | No | Spacing of the densified drawing polyline, in metres. Smaller means a smoother curve on the map and a larger response. |

**Example Request Body (JSON)**:
```json
{
  "avoid_land": true,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "include_hazards": true,
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line",
  "travel_mode": "boat"
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "bearing_cardinal": "NE",
  "bearing_degrees": 51.7,
  "bearing_formatted": "052 deg NE",
  "calculated_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "detour_nautical_miles": 0.0,
  "direct_distance_nautical_miles": 3.225,
  "distance_km": 5.97,
  "distance_meters": 5972.4,
  "distance_miles": 3.71,
  "distance_nautical_miles": 3.225,
  "estimated_duration_seconds": 528,
  "eta_utc": "2026-08-30T10:08:48Z",
  "formatted_eta": "8 Min Away",
  "fuel": {
    "burn_rate_gph": 14.0,
    "capacity_gallons": 120.0,
    "estimated_gallons": 2.05,
    "note": "One-way estimate at cruising speed. Excludes current, wind, sea state and manoeuvring.",
    "percent_of_capacity": 1.7,
    "round_trip_feasible": true
  },
  "hazards_along_route": [],
  "hazards_detected_along_route": 0,
  "land_avoidance": {
    "achieved_safety_margin_meters": 225.0,
    "coastline_segments_checked": 418,
    "coastline_source": "overpass",
    "coastline_tiles_cached": 2,
    "coastline_tiles_fetched": 0,
    "corridor_half_width_meters": 3583.4,
    "planner_seconds": 0.012,
    "safety_margin_meters": 225.0,
    "status": "clear",
    "status_message": "Coastline checked - the direct track is clear of land.",
    "verified": true,
    "warnings": []
  },
  "legs": [
    {
      "bearing_cardinal": "NE",
      "bearing_degrees": 51.7,
      "bearing_formatted": "052 deg NE",
      "distance_meters": 5972.4,
      "distance_nautical_miles": 3.225,
      "duration_seconds": 528,
      "formatted_duration": "8 Min Away",
      "from_latitude": 25.7617,
      "from_longitude": -80.1918,
      "leg_index": 0,
      "to_latitude": 25.795,
      "to_longitude": -80.145
    }
  ],
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "polyline": [
    [
      25.7617,
      -80.1918
    ],
    [
      25.7728,
      -80.1762
    ],
    [
      25.7839,
      -80.1606
    ],
    [
      25.795,
      -80.145
    ]
  ],
  "routing_strategy": "rhumb_line",
  "travel_mode": "boat",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoint_details": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ],
  "waypoints": [
    [
      25.7617,
      -80.1918
    ],
    [
      25.795,
      -80.145
    ]
  ]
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

### `POST` /api/v1/marine/vessels
**Summary**: Create Vessel Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Register a boat. Its cruising speed in **knots** becomes the basis of every ETA the app shows, its **draft** widens the clearance held off the shore when routing, and its **fuel burn** produces the fuel and range estimates.

**Fields**:
- `name` (required): boat name, e.g. `Reel Deal`. Minimum 2 characters.
- `cruise_speed_knots` (required): normal cruising speed in knots, `0` to `80`. Typical: bass boat `25`, center console `22`, pontoon `10`, sailboat `6`, kayak `3`.
- `vessel_type`: `center_console`, `bay_boat`, `bass_boat`, `flats_skiff`, `pontoon`, `cabin_cruiser`, `sportfish`, `sailboat`, `kayak`, `canoe`, `jet_ski`, `inflatable`, `yacht`, `other`. Default `center_console`.
- `max_speed_knots`: wide-open-throttle speed. Must be >= `cruise_speed_knots`.
- `draft_feet`: depth of hull below the waterline, in feet.
- `beam_feet`, `length_feet`: hull dimensions in feet.
- `fuel_capacity_gallons`, `fuel_burn_gph`: US gallons. Supply **both** for range.
- `is_default`: use this boat when a request names none. Your first boat is set as the default automatically.

Limited to 20 vessels per user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `name` | `string` | **Yes** | Boat name shown in the app, e.g. `Reel Deal`. |
| `cruise_speed_knots` | `number` | **Yes** | Normal cruising speed in **knots** (1 knot = 1.15078 mph = 1.852 km/h). This drives every ETA the app shows. Typical: bass boat `25`, center console `22`, pontoon `10`, sailboat `6`, kayak `3`. |
| `vessel_type` | `Enum (`center_console`, `bay_boat`, `bass_boat`, `flats_skiff`, `pontoon`, `cabin_cruiser`, `sportfish`, `sailboat`, `kayak`, `canoe`, `jet_ski`, `inflatable`, `yacht`, `other`)` | No | Hull class of the user's boat. Drives nothing but display today. |
| `max_speed_knots` | `number` | No | Wide-open-throttle speed in knots. Must be >= `cruise_speed_knots` if given. |
| `draft_feet` | `number` | No | Depth of hull below the waterline, in feet. Widens the shore clearance used when routing (about 30 m of extra offing per foot of draft). |
| `beam_feet` | `number` | No | Widest point of the hull, in feet. |
| `length_feet` | `number` | No | Length overall, in feet. |
| `fuel_capacity_gallons` | `number` | No | Usable fuel capacity in US gallons. |
| `fuel_burn_gph` | `number` | No | Fuel burn at cruise, US gallons per hour. Supply this **and** `fuel_capacity_gallons` to get fuel and range estimates on routes. |
| `is_default` | `boolean` | No | Make this the vessel used when a request names none. Your first boat becomes the default automatically. |

**Example Request Body (JSON)**:
```json
{
  "beam_feet": 8.5,
  "cruise_speed_knots": 22.0,
  "draft_feet": 2.5,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "vessel_type": "center_console"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "beam_feet": 8.5,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "draft_feet": 2.5,
  "estimated_range_nautical_miles": 188.6,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "id": "64f8a9e102f4a56c7d8e9f10",
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_type": "center_console"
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

### `GET` /api/v1/marine/vessels
**Summary**: List My Vessel Profiles  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Paginated list of your boats, **default first** then newest.

**Query parameters**:
- `search`: filter by boat name (case-insensitive substring).
- `page`: page number, from `1`. Default `1`.
- `size`: results per page, `1` to `100`. Default `20`.
- `offset`: pagination offset, an alternative to `page`.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `search` | `string` | No | `None` | Filter by boat name, e.g. 'reel' |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "beam_feet": 8.5,
      "created_at": "2026-08-30T10:00:00Z",
      "cruise_speed_knots": 22.0,
      "cruise_speed_mph": 25.32,
      "draft_feet": 2.5,
      "estimated_range_nautical_miles": 188.6,
      "fuel_burn_gph": 14.0,
      "fuel_capacity_gallons": 120.0,
      "id": "64f8a9e102f4a56c7d8e9f10",
      "is_default": true,
      "length_feet": 24.0,
      "max_speed_knots": 42.0,
      "name": "Reel Deal",
      "updated_at": "2026-08-30T10:00:00Z",
      "user_id": "64f8a9e102f4a56c7d8e9f01",
      "vessel_type": "center_console"
    }
  ],
  "total": 0,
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

### `GET` /api/v1/marine/vessels/default
**Summary**: Get My Default Vessel  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
The boat used when a route request names no vessel. Returns `null` when you have not created any vessel yet - routing then falls back to a generic 15-knot assumption.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "beam_feet": 8.5,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "draft_feet": 2.5,
  "estimated_range_nautical_miles": 188.6,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "id": "64f8a9e102f4a56c7d8e9f10",
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_type": "center_console"
}
```

---

### `GET` /api/v1/marine/vessels/{vessel_id}
**Summary**: Get Vessel Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Full details of one of your boats, including its estimated full-tank range.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `vessel_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "beam_feet": 8.5,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "draft_feet": 2.5,
  "estimated_range_nautical_miles": 188.6,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "id": "64f8a9e102f4a56c7d8e9f10",
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_type": "center_console"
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

### `PUT` /api/v1/marine/vessels/{vessel_id}
**Summary**: Update Vessel Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Partial update - send only the fields that changed.

Sending `is_default: false` for your current default is rejected with **409**: promote a different boat instead, so you are never left without a default.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `vessel_id` | `string` | **Yes** |  |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `name` | `string` | No | Updated boat name. |
| `vessel_type` | `Enum (`center_console`, `bay_boat`, `bass_boat`, `flats_skiff`, `pontoon`, `cabin_cruiser`, `sportfish`, `sailboat`, `kayak`, `canoe`, `jet_ski`, `inflatable`, `yacht`, `other`)` | No | Hull class of the user's boat. Drives nothing but display today. |
| `cruise_speed_knots` | `number` | No | Updated cruising speed in knots. |
| `max_speed_knots` | `number` | No | Updated top speed in knots. |
| `draft_feet` | `number` | No | Updated draft in feet. |
| `beam_feet` | `number` | No | Updated beam in feet. |
| `length_feet` | `number` | No | Updated length in feet. |
| `fuel_capacity_gallons` | `number` | No | Updated fuel capacity in US gallons. |
| `fuel_burn_gph` | `number` | No | Updated burn rate, gallons per hour. |
| `is_default` | `boolean` | No | Set `true` to make this the default vessel. Sending `false` for the current default is rejected - promote another vessel instead. |

**Example Request Body (JSON)**:
```json
{
  "cruise_speed_knots": 24.0,
  "fuel_burn_gph": 15.5
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "beam_feet": 8.5,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "draft_feet": 2.5,
  "estimated_range_nautical_miles": 188.6,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "id": "64f8a9e102f4a56c7d8e9f10",
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_type": "center_console"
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

### `DELETE` /api/v1/marine/vessels/{vessel_id}
**Summary**: Delete Vessel Profile  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Deletes a boat. If it was your default, your most recently created remaining boat is promoted automatically and the response message says which one.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `vessel_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "data": {
    "email": "x1@yopmail.com"
  },
  "message": "Operation completed successfully."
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

### `POST` /api/v1/marine/vessels/{vessel_id}/set-default
**Summary**: Set Default Vessel  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Makes this boat the one used when a route request names no vessel.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `vessel_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "beam_feet": 8.5,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "cruise_speed_mph": 25.32,
  "draft_feet": 2.5,
  "estimated_range_nautical_miles": 188.6,
  "fuel_burn_gph": 14.0,
  "fuel_capacity_gallons": 120.0,
  "id": "64f8a9e102f4a56c7d8e9f10",
  "is_default": true,
  "length_feet": 24.0,
  "max_speed_knots": 42.0,
  "name": "Reel Deal",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_type": "center_console"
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

### `POST` /api/v1/navigation/routes
**Summary**: Save a Route  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Saves a planned passage so it can be re-opened and run again without re-planning.

**Two ways to use this**:
1. **Let the backend plan it** - send the four coordinates and omit `waypoints`. The route is planned around land (unless `avoid_land: false`) and the resulting track is stored.
2. **Store your own track** - send `waypoints`. The track is stored **verbatim and is NOT checked against land**; your turns are respected exactly as given, and `land_avoidance_verified` comes back `false`.

**Fields**:
- `name` (required): route name, minimum 2 characters.
- `origin_latitude` / `origin_longitude` / `dest_latitude` / `dest_longitude` (required).
- `origin_label` / `dest_label`: friendly names, e.g. `Home Marina`, `Sandbar Reef`.
- `notes`: free-form skipper notes, up to 2000 characters.
- `vessel_profile_id`: vessel to plan for. Omit to use your default vessel.
- `routing_strategy`: `rhumb_line` (default) or `great_circle`.
- `avoid_land`: `true` (default) or `false`. Ignored when `waypoints` is supplied.
- `safety_margin_meters`: shore clearance. Defaults to 150 m plus 30 m per foot of draft.
- `waypoints`: optional explicit track, `[[lat, lng], ...]` or `[{"latitude": .., "longitude": ..}, ...]`. 2 to 100 points.

Limited to 200 saved routes per user.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `name` | `string` | **Yes** | Route name, e.g. `Marina to Sandbar`. |
| `origin_latitude` | `number` | **Yes** | Start latitude. |
| `origin_longitude` | `number` | **Yes** | Start longitude. |
| `dest_latitude` | `number` | **Yes** | Destination latitude. |
| `dest_longitude` | `number` | **Yes** | Destination longitude. |
| `origin_label` | `string` | No | Name for the start, e.g. `Home Marina`. |
| `dest_label` | `string` | No | Name for the destination, e.g. `Sandbar Reef`. |
| `notes` | `string` | No | Free-form skipper notes. |
| `vessel_profile_id` | `string` | No | Vessel to plan for. Omit to use your default vessel. |
| `routing_strategy` | `Enum (`rhumb_line`, `great_circle`)` | No | How the track between two points is drawn.

* ``rhumb_line``    - constant compass heading. What a helm actually steers,
  and the correct default for the short inshore hops this app is built for.
* ``great_circle``  - shortest path over the sphere. Only meaningfully
  different from a rhumb line on long, high-latitude ocean passages. |
| `avoid_land` | `boolean` | No | Route around land when planning. Ignored if `waypoints` is supplied. |
| `safety_margin_meters` | `number` | No | Shore clearance in metres. Defaults to 150 m plus 30 m per foot of draft. |
| `waypoints` | `array[object]` | No | Optional explicit track. Accepts `[[lat, lng], ...]` or `[{"latitude": .., "longitude": ..}, ...]` - so you can post back exactly what a plan response returned. **When supplied the track is stored verbatim and is NOT checked against land**: your turns are respected as given. Minimum 2 points, maximum 100. Omit to have the route planned for you. |

**Example Request Body (JSON)**:
```json
{
  "avoid_land": true,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "name": "Marina to Sandbar",
  "notes": "Run at first light, watch the shoal off the point.",
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "bearing_cardinal": "NE",
  "bearing_degrees": 51.7,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "distance_miles": 3.71,
  "distance_nautical_miles": 3.225,
  "estimated_duration_seconds": 528,
  "formatted_eta": "8 Min Away",
  "id": "64f8a9e102f4a56c7d8e9f20",
  "land_avoidance_status": "clear",
  "land_avoidance_verified": true,
  "name": "Marina to Sandbar",
  "notes": "Run at first light.",
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoint_count": 2,
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `GET` /api/v1/navigation/routes
**Summary**: List My Saved Routes  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Paginated list of your saved routes, newest first.

**Query parameters**:
- `search`: matches route name, notes, origin label or destination label.
- `page`: page number, from `1`. Default `1`.
- `size`: results per page, `1` to `100`. Default `20`.
- `offset`: pagination offset, an alternative to `page`.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `search` | `string` | No | `None` | Search route name, notes or endpoint labels |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "bearing_cardinal": "NE",
      "bearing_degrees": 51.7,
      "created_at": "2026-08-30T10:00:00Z",
      "cruise_speed_knots": 22.0,
      "dest_label": "Sandbar Reef",
      "dest_latitude": 25.795,
      "dest_longitude": -80.145,
      "distance_miles": 3.71,
      "distance_nautical_miles": 3.225,
      "estimated_duration_seconds": 528,
      "formatted_eta": "8 Min Away",
      "id": "64f8a9e102f4a56c7d8e9f20",
      "land_avoidance_status": "clear",
      "land_avoidance_verified": true,
      "name": "Marina to Sandbar",
      "notes": "Run at first light.",
      "origin_label": "Home Marina",
      "origin_latitude": 25.7617,
      "origin_longitude": -80.1918,
      "routing_strategy": "rhumb_line",
      "updated_at": "2026-08-30T10:00:00Z",
      "user_id": "64f8a9e102f4a56c7d8e9f01",
      "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
      "waypoint_count": 2,
      "waypoints": [
        {
          "is_generated": false,
          "latitude": 25.7617,
          "longitude": -80.1918,
          "name": "Home Marina"
        },
        {
          "is_generated": false,
          "latitude": 25.795,
          "longitude": -80.145,
          "name": "Sandbar Reef"
        }
      ]
    }
  ],
  "total": 0,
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

### `GET` /api/v1/navigation/routes/{route_id}
**Summary**: Get Saved Route  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Full details of one saved route, including its stored waypoint track.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `route_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "bearing_cardinal": "NE",
  "bearing_degrees": 51.7,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "distance_miles": 3.71,
  "distance_nautical_miles": 3.225,
  "estimated_duration_seconds": 528,
  "formatted_eta": "8 Min Away",
  "id": "64f8a9e102f4a56c7d8e9f20",
  "land_avoidance_status": "clear",
  "land_avoidance_verified": true,
  "name": "Marina to Sandbar",
  "notes": "Run at first light.",
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoint_count": 2,
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `PUT` /api/v1/navigation/routes/{route_id}
**Summary**: Rename / Annotate Saved Route  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Updates the name, notes or endpoint labels.

Geometry is deliberately **not** editable here - moving an endpoint would invalidate the stored waypoints and the land-avoidance verdict attached to them. Use `POST /navigation/routes/{route_id}/recalculate` for that.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `route_id` | `string` | **Yes** |  |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `name` | `string` | No | Updated route name. |
| `notes` | `string` | No | Updated notes. Send an empty string to clear. |
| `origin_label` | `string` | No | Updated name for the start. |
| `dest_label` | `string` | No | Updated name for the destination. |

**Example Request Body (JSON)**:
```json
{
  "name": "Marina to Sandbar (dawn run)",
  "notes": "Best on an incoming tide."
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "bearing_cardinal": "NE",
  "bearing_degrees": 51.7,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "distance_miles": 3.71,
  "distance_nautical_miles": 3.225,
  "estimated_duration_seconds": 528,
  "formatted_eta": "8 Min Away",
  "id": "64f8a9e102f4a56c7d8e9f20",
  "land_avoidance_status": "clear",
  "land_avoidance_verified": true,
  "name": "Marina to Sandbar",
  "notes": "Run at first light.",
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoint_count": 2,
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `DELETE` /api/v1/navigation/routes/{route_id}
**Summary**: Delete Saved Route  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Deletes a saved route. An active navigation session holds its own frozen copy of the waypoints, so this cannot strand a boat that is already under way on it.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `route_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "data": {
    "email": "x1@yopmail.com"
  },
  "message": "Operation completed successfully."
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

### `POST` /api/v1/navigation/routes/{route_id}/recalculate
**Summary**: Recalculate Saved Route  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Re-plans a saved route against **current** coastline data and the current vessel, then overwrites the stored track.

A saved route is a frozen snapshot and can go out of date - a corrected chart, a new vessel with a deeper draft. The response carries a `changes` block showing the old and new distance and waypoint count, so you can show the skipper what moved instead of silently swapping the track under them.

**Fields**:
- `vessel_profile_id`: re-plan for a different vessel. Omit to keep the saved one.
- `avoid_land`: `true` (default) or `false`.
- `safety_margin_meters`: shore clearance override, in metres.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `route_id` | `string` | **Yes** |  |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `vessel_profile_id` | `string` | No | Re-plan for a different vessel. Omit to keep the one the route was saved with. |
| `avoid_land` | `boolean` | No | Route around land using current coastline data. |
| `safety_margin_meters` | `number` | No | Shore clearance in metres. |

**Example Request Body (JSON)**:
```json
{
  "avoid_land": true
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "bearing_cardinal": "NE",
  "bearing_degrees": 51.7,
  "created_at": "2026-08-30T10:00:00Z",
  "cruise_speed_knots": 22.0,
  "dest_label": "Sandbar Reef",
  "dest_latitude": 25.795,
  "dest_longitude": -80.145,
  "distance_miles": 3.71,
  "distance_nautical_miles": 3.225,
  "estimated_duration_seconds": 528,
  "formatted_eta": "8 Min Away",
  "id": "64f8a9e102f4a56c7d8e9f20",
  "land_avoidance_status": "clear",
  "land_avoidance_verified": true,
  "name": "Marina to Sandbar",
  "notes": "Run at first light.",
  "origin_label": "Home Marina",
  "origin_latitude": 25.7617,
  "origin_longitude": -80.1918,
  "routing_strategy": "rhumb_line",
  "updated_at": "2026-08-30T10:00:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoint_count": 2,
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `GET` /api/v1/navigation/sessions
**Summary**: List My Navigation Sessions (History)  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Paginated passage history, newest first.

**Query parameters**:
- `session_status`: filter by `active`, `arrived`, `completed` or `cancelled`.
- `page`: page number, from `1`. Default `1`.
- `size`: results per page, `1` to `100`. Default `20`.
- `offset`: pagination offset, an alternative to `page`.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Query Parameters
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `session_status` | `Enum (`active`, `arrived`, `completed`, `cancelled`)` | No | `None` | Filter by status: active, arrived, completed, cancelled |
| `page` | `integer` | No | `1` | Page number |
| `size` | `integer` | No | `20` | Page size |
| `offset` | `integer` | No | `None` | Pagination offset (alternative to page) |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "items": [
    {
      "arrival_radius_meters": 100.0,
      "cruise_speed_knots": 22.0,
      "current_leg_index": 0,
      "distance_remaining_nautical_miles": 2.221,
      "distance_travelled_nautical_miles": 1.004,
      "id": "64f8a9e102f4a56c7d8e9f30",
      "is_off_route": false,
      "land_avoidance": {
        "status": "clear",
        "status_message": "Coastline checked - the direct track is clear of land.",
        "verified": true
      },
      "last_position": {
        "accuracy_meters": 4.5,
        "heading_degrees": 52.0,
        "latitude": 25.77,
        "longitude": -80.18,
        "recorded_at": "2026-08-30T10:05:00Z",
        "speed_knots": 18.5
      },
      "max_speed_knots_observed": 21.3,
      "off_route_threshold_meters": 250.0,
      "position_count": 42,
      "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
      "started_at": "2026-08-30T10:00:00Z",
      "status": "active",
      "total_distance_nautical_miles": 3.225,
      "updated_at": "2026-08-30T10:05:00Z",
      "user_id": "64f8a9e102f4a56c7d8e9f01",
      "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
      "waypoints": [
        {
          "is_generated": false,
          "latitude": 25.7617,
          "longitude": -80.1918,
          "name": "Home Marina"
        },
        {
          "is_generated": false,
          "latitude": 25.795,
          "longitude": -80.145,
          "name": "Sandbar Reef"
        }
      ]
    }
  ],
  "total": 0,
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

### `GET` /api/v1/navigation/sessions/active
**Summary**: Get My Active Navigation Session  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
The passage currently under way, or `null` when none is running. Call this on app launch to restore the navigation screen after the app was backgrounded or killed.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "arrival_radius_meters": 100.0,
  "cruise_speed_knots": 22.0,
  "current_leg_index": 0,
  "distance_remaining_nautical_miles": 2.221,
  "distance_travelled_nautical_miles": 1.004,
  "id": "64f8a9e102f4a56c7d8e9f30",
  "is_off_route": false,
  "land_avoidance": {
    "status": "clear",
    "status_message": "Coastline checked - the direct track is clear of land.",
    "verified": true
  },
  "last_position": {
    "accuracy_meters": 4.5,
    "heading_degrees": 52.0,
    "latitude": 25.77,
    "longitude": -80.18,
    "recorded_at": "2026-08-30T10:05:00Z",
    "speed_knots": 18.5
  },
  "max_speed_knots_observed": 21.3,
  "off_route_threshold_meters": 250.0,
  "position_count": 42,
  "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
  "started_at": "2026-08-30T10:00:00Z",
  "status": "active",
  "total_distance_nautical_miles": 3.225,
  "updated_at": "2026-08-30T10:05:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
}
```

---

### `POST` /api/v1/navigation/sessions/start
**Summary**: Start Navigation Session  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Begins a passage. Post GPS fixes to `/navigation/sessions/{session_id}/position` while under way.

**Start from either**:
- a saved route: send `saved_route_id`, or
- a fresh passage: send `origin_latitude`, `origin_longitude`, `dest_latitude` and `dest_longitude` (all four required), which are planned around land on the spot.

**Fields**:
- `vessel_profile_id`: vessel in use. Omit to use your default vessel.
- `avoid_land`: route around land for an ad-hoc passage. Ignored with `saved_route_id`.
- `arrival_radius_meters`: how close counts as reaching a waypoint. Default `100`. Raise it for a fast boat that cuts corners.
- `off_route_threshold_meters`: cross-track error that triggers the off-track warning. Default `250`.
- `replace_active`: see below.

**One session at a time.** Starting a second returns **409** with the running session's ID. Send `replace_active: true` to abandon that one and start this instead.

The session stores a **frozen copy** of the waypoints, so deleting or recalculating the saved route mid-passage cannot change the track under you.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `saved_route_id` | `string` | No | Saved route to follow. When set, the coordinate fields are ignored. |
| `origin_latitude` | `number` | No | Start latitude. Required if no `saved_route_id`. |
| `origin_longitude` | `number` | No | Start longitude. Required if no `saved_route_id`. |
| `dest_latitude` | `number` | No | Destination latitude. Required if no `saved_route_id`. |
| `dest_longitude` | `number` | No | Destination longitude. Required if no `saved_route_id`. |
| `vessel_profile_id` | `string` | No | Vessel being used. Omit to use your default vessel. |
| `avoid_land` | `boolean` | No | Route around land when planning an ad-hoc passage. Ignored with `saved_route_id`. |
| `arrival_radius_meters` | `number` | No | How close counts as reaching a waypoint or the destination, in metres. Default 100 m. Raise it for a fast boat that cuts corners. |
| `off_route_threshold_meters` | `number` | No | Cross-track error beyond which you are warned you are off track, in metres. Default 250 m. |
| `replace_active` | `boolean` | No | You may run only one session at a time. Starting a second returns **409** with the existing session ID. Set `true` to abandon that one and start this instead. |

**Example Request Body (JSON)**:
```json
{
  "arrival_radius_meters": 100.0,
  "off_route_threshold_meters": 250.0,
  "replace_active": false,
  "saved_route_id": "64f8a9e102f4a56c7d8e9f20"
}
```

#### Responses

##### **Status `201`** - Successful Response
```json
{
  "arrival_radius_meters": 100.0,
  "cruise_speed_knots": 22.0,
  "current_leg_index": 0,
  "distance_remaining_nautical_miles": 2.221,
  "distance_travelled_nautical_miles": 1.004,
  "id": "64f8a9e102f4a56c7d8e9f30",
  "is_off_route": false,
  "land_avoidance": {
    "status": "clear",
    "status_message": "Coastline checked - the direct track is clear of land.",
    "verified": true
  },
  "last_position": {
    "accuracy_meters": 4.5,
    "heading_degrees": 52.0,
    "latitude": 25.77,
    "longitude": -80.18,
    "recorded_at": "2026-08-30T10:05:00Z",
    "speed_knots": 18.5
  },
  "max_speed_knots_observed": 21.3,
  "off_route_threshold_meters": 250.0,
  "position_count": 42,
  "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
  "started_at": "2026-08-30T10:00:00Z",
  "status": "active",
  "total_distance_nautical_miles": 3.225,
  "updated_at": "2026-08-30T10:05:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `GET` /api/v1/navigation/sessions/{session_id}
**Summary**: Get Navigation Session  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Full details of one session, including its frozen waypoint track and final stats.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `session_id` | `string` | **Yes** |  |

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "arrival_radius_meters": 100.0,
  "cruise_speed_knots": 22.0,
  "current_leg_index": 0,
  "distance_remaining_nautical_miles": 2.221,
  "distance_travelled_nautical_miles": 1.004,
  "id": "64f8a9e102f4a56c7d8e9f30",
  "is_off_route": false,
  "land_avoidance": {
    "status": "clear",
    "status_message": "Coastline checked - the direct track is clear of land.",
    "verified": true
  },
  "last_position": {
    "accuracy_meters": 4.5,
    "heading_degrees": 52.0,
    "latitude": 25.77,
    "longitude": -80.18,
    "recorded_at": "2026-08-30T10:05:00Z",
    "speed_knots": 18.5
  },
  "max_speed_knots_observed": 21.3,
  "off_route_threshold_meters": 250.0,
  "position_count": 42,
  "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
  "started_at": "2026-08-30T10:00:00Z",
  "status": "active",
  "total_distance_nautical_miles": 3.225,
  "updated_at": "2026-08-30T10:05:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `POST` /api/v1/navigation/sessions/{session_id}/end
**Summary**: End Navigation Session  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
Closes a session.

- `cancelled: false` (default) marks it `completed` - the passage finished normally.
- `cancelled: true` marks it `cancelled` - the passage was abandoned.

Ending an already-closed session is harmless and returns it unchanged, so a retry from a flaky connection cannot fail.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `session_id` | `string` | **Yes** |  |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `cancelled` | `boolean` | No | `false` marks the passage `completed` (finished normally). `true` marks it `cancelled` (abandoned), which keeps the trip history honest. |

**Example Request Body (JSON)**:
```json
{
  "cancelled": false
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "arrival_radius_meters": 100.0,
  "cruise_speed_knots": 22.0,
  "current_leg_index": 0,
  "distance_remaining_nautical_miles": 2.221,
  "distance_travelled_nautical_miles": 1.004,
  "id": "64f8a9e102f4a56c7d8e9f30",
  "is_off_route": false,
  "land_avoidance": {
    "status": "clear",
    "status_message": "Coastline checked - the direct track is clear of land.",
    "verified": true
  },
  "last_position": {
    "accuracy_meters": 4.5,
    "heading_degrees": 52.0,
    "latitude": 25.77,
    "longitude": -80.18,
    "recorded_at": "2026-08-30T10:05:00Z",
    "speed_knots": 18.5
  },
  "max_speed_knots_observed": 21.3,
  "off_route_threshold_meters": 250.0,
  "position_count": 42,
  "saved_route_id": "64f8a9e102f4a56c7d8e9f20",
  "started_at": "2026-08-30T10:00:00Z",
  "status": "active",
  "total_distance_nautical_miles": 3.225,
  "updated_at": "2026-08-30T10:05:00Z",
  "user_id": "64f8a9e102f4a56c7d8e9f01",
  "vessel_profile_id": "64f8a9e102f4a56c7d8e9f10",
  "waypoints": [
    {
      "is_generated": false,
      "latitude": 25.7617,
      "longitude": -80.1918,
      "name": "Home Marina"
    },
    {
      "is_generated": false,
      "latitude": 25.795,
      "longitude": -80.145,
      "name": "Sandbar Reef"
    }
  ]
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

### `POST` /api/v1/navigation/sessions/{session_id}/position
**Summary**: Post GPS Fix & Get Live Progress  
**Authorization**: `Bearer <JWT_ACCESS_TOKEN>`

**Description**:  
The hot path while under way - post one of these every few seconds. Returns everything the running-navigation screen shows.

**What comes back**:
- `distance_to_next_waypoint_nautical_miles` and `bearing_to_next_waypoint_degrees` - the heading to steer right now.
- `cross_track_error_meters` - **XTE**, how far off the drawn track you are. Negative is left of track, positive is right of track. `is_off_route` is `true` once it passes this session's threshold.
- `distance_remaining_nautical_miles`, `progress_percent`, `formatted_eta`, `eta_utc`.
- `waypoints_reached` - waypoints passed on this fix. Usually empty; may hold several at once if a corner was cut at speed.
- `hazards_ahead` - hazard pins within 5 NM ahead on the remaining track.

**ETA speed**: when `speed_knots` is above `0.5` it is used for the ETA in place of the planned cruise speed, so the ETA reflects what the boat is really doing. `eta_speed_source` tells you which was used.

**Automatic behaviour**:
- Waypoints advance on their own once inside `arrival_radius_meters`, or once clearly past the mark.
- Reaching the last waypoint sets the session to `arrived` and closes it.
- A fix older than the last recorded one is ignored: `position_accepted` comes back `false` and progress reflects the last good fix, so a delayed packet cannot rewind you.
- A fix implying an impossible speed sets `gps_anomaly: true`. It is still used for display but excluded from the distance-travelled total.

**WebSocket**: `navigation_progress`, `navigation_off_route`, `navigation_back_on_route`, `navigation_waypoint_reached`, `navigation_hazard_ahead` and `navigation_arrived` are pushed to your personal channel. Off-track warnings fire on the **transition** only, not on every fix.

#### Headers
| Header | Value | Required | Description |
| :--- | :--- | :--- | :--- |
| `Authorization` | `Bearer <ACCESS_TOKEN>` | **Yes** | Authentication JWT token |

#### Path Parameters
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `session_id` | `string` | **Yes** |  |

#### Request Body (`application/json`)

**Request Fields**:
| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `latitude` | `number` | **Yes** | Current latitude, e.g. `25.7700`. |
| `longitude` | `number` | **Yes** | Current longitude, e.g. `-80.1800`. |
| `speed_knots` | `number` | No | Speed over ground in **knots**. When above 0.5 it is used for the live ETA in place of the planned cruise speed, which makes the ETA reflect what the boat is really doing. Convert from mph by dividing by 1.15078. |
| `heading_degrees` | `number` | No | Course over ground, 0-360 degrees from true north. |
| `accuracy_meters` | `number` | No | GPS accuracy radius in metres, as reported by the device. |
| `recorded_at` | `string` | No | When the fix was taken, ISO-8601 UTC. Defaults to now. A fix older than the last one recorded is ignored (the response says so) so a delayed packet cannot rewind your progress. |
| `include_hazards` | `boolean` | No | Include hazard pins lying ahead on the remaining track. |

**Example Request Body (JSON)**:
```json
{
  "accuracy_meters": 4.5,
  "heading_degrees": 52.0,
  "include_hazards": true,
  "latitude": 25.77,
  "longitude": -80.18,
  "recorded_at": "2026-08-30T10:05:00Z",
  "speed_knots": 18.5
}
```

#### Responses

##### **Status `200`** - Successful Response
```json
{
  "bearing_to_next_waypoint_cardinal": "NE",
  "bearing_to_next_waypoint_degrees": 51.9,
  "bearing_to_next_waypoint_formatted": "052 deg NE",
  "cross_track_error_meters": -38.4,
  "cross_track_error_side": "left",
  "current_leg_index": 0,
  "distance_remaining_meters": 4113.2,
  "distance_remaining_nautical_miles": 2.221,
  "distance_to_next_waypoint_meters": 4113.2,
  "distance_to_next_waypoint_nautical_miles": 2.221,
  "distance_travelled_nautical_miles": 1.004,
  "eta_seconds": 432,
  "eta_speed_knots": 18.5,
  "eta_speed_source": "observed_speed_over_ground",
  "eta_utc": "2026-08-30T10:12:12Z",
  "formatted_eta": "7 Min Away",
  "gps_anomaly": false,
  "hazards_ahead": [],
  "is_off_route": false,
  "latitude": 25.77,
  "longitude": -80.18,
  "next_waypoint_index": 1,
  "next_waypoint_latitude": 25.795,
  "next_waypoint_longitude": -80.145,
  "next_waypoint_name": "Sandbar Reef",
  "position_accepted": true,
  "position_count": 42,
  "progress_percent": 31.1,
  "recorded_at": "2026-08-30T10:05:00Z",
  "session_id": "64f8a9e102f4a56c7d8e9f30",
  "speed_knots": 18.5,
  "status": "active",
  "total_legs": 1,
  "waypoints_reached": []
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
