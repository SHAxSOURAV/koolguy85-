# 🎣 Marine Social Navigation — FastAPI Backend

High-performance, async FastAPI backend powering the **Marine Social Navigation** marine navigation, GPS tracking, social community, and GPS tracking mobile application and administrative portal.

---

## 🌟 Key Features

* **Authentication & Profiles:** Secure JWT-based auth, email OTP verification, identity verification, onboarding flows, and social follow networks.
* **Marine Navigation & GPS Tracking:**
  * Real-time GPS breadcrumb tracking sessions (`POST /tracks/start`, `POST /tracks/{id}/point`, `POST /tracks/{id}/stop`).
  * High-frequency WebSocket streaming (`wss://.../ws/tracks/{id}`).
  * Automated marine metric calculations: Nautical Miles (`NM`), statute miles, kilometers, and average/maximum speeds via the Haversine formula.
  * Navigable waterway routing with coastline collision-avoidance graphs.
* **Real-time Messaging & Notifications:**
  * Direct messaging with unread badges and live presence indicators.
  * Timezone-aware timestamp localization (`timezone` query param & `X-Timezone` header).
  * Push notification delivery via OneSignal (targeted device dispatch and broadcast support).
* **Social Feed & Community:**
  * Angler posts, photos, comments, reactions, and community boards.
  * Post reporting, moderation, and feed ranking algorithms.
* **Fish Identification:**
  * AI-powered fish species classification and catch logging powered by Google Gemini Vision.
* **Administrative Controls:**
  * Comprehensive admin dashboard, CMS management, verification queues, and role-based access control.

---

## 🏗️ Architecture & Directory Structure

```text
Backend/
├── app/
│   ├── api/v1/endpoints/    # REST API route handlers
│   ├── core/                # App config, database connections, security, geo math
│   ├── db/                  # Database initialization and indexing
│   ├── models/              # Pydantic & Motor MongoDB document schemas
│   ├── schemas/             # Request & Response DTO validation schemas
│   └── services/            # Core business logic and external integrations
│       ├── marine/          # Coastline, waterway, and marine pathfinding
│       └── navigation/      # Live progress, routing events, and trajectory
├── scripts/                 # Utility scripts (push notification runner, etc.)
├── tests/                   # 460+ automated unit & integration tests
│   ├── admin/               # Admin panel endpoint tests
│   └── user/                # Mobile user & navigation endpoint tests
├── GPS_TRACK_DEVELOPER_GUIDE.md        # Mobile integration guide for GPS tracking
├── GPS_TRACK_API_DOCUMENTATION.md      # Full REST & WebSocket GPS tracking spec
├── MARINE_ROUTE_API_DOCUMENTATION.md   # Marine navigation and routing reference
├── WEBSOCKET_UNREAD_COUNTERS_API_DOC.md# Realtime unread counter specs
├── main.py                  # FastAPI application entry point
├── Dockerfile               # Container build definition
└── docker-compose.yml       # Local stack orchestration
```

---

## 🚀 Getting Started

### Prerequisites
* **Python:** 3.11+ (or 3.14)
* **MongoDB:** 6.0+ (running locally or via MongoDB Atlas)
* **Package Manager:** `uv` or `pip`

### 1. Environment Configuration
Copy the sample environment file and configure your credentials:
```bash
cp .env.example .env
```

Key environment variables:
* `MONGO_URL`: MongoDB connection string
* `SECRET_KEY`: JWT signing secret
* `ONESIGNAL_APP_ID` & `ONESIGNAL_REST_API_KEY`: Push notification credentials
* `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_BUCKET_NAME`: Media storage

### 2. Install Dependencies
```bash
# Using uv (recommended)
uv sync

# Or using standard pip with virtual environment
python -m venv .venv
.\.venv\Scripts\activate      # Windows
pip install -r pyproject.toml
```

### 3. Launch Development Server
```bash
# Windows PowerShell shortcut
.\start

# Or standard uvicorn
uvicorn main:app --host 0.0.0.0 --port 7777 --reload
```

The interactive Swagger UI will be available at:
👉 **`http://localhost:7777/docs`**

---

## 🧪 Testing

Run the full automated test suite (468 tests):

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v
```

---

## 🛠️ Utility Scripts

Administrative and operational tools are organized in `scripts/`:

* **Send Push Notifications:**
  ```powershell
  # Check subscriber status
  .\scripts\send_push.ps1 --status

  # Send test push notification to all devices
  .\scripts\send_push.ps1 --title "Tournament Alert" --message "New weekend event live!"
  ```

* **Create Admin Account:**
  ```powershell
  .\create_admin.ps1
  ```

---

## 📚 API Integration Guides

* [GPS Track Developer Guide (Mobile)](GPS_TRACK_DEVELOPER_GUIDE.md)
* [GPS Track API Full Reference](GPS_TRACK_API_DOCUMENTATION.md)
* [Marine Route Planning API](MARINE_ROUTE_API_DOCUMENTATION.md)
* [WebSocket Unread Counters](WEBSOCKET_UNREAD_COUNTERS_API_DOC.md)
