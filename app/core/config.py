import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI Modular Auth API"
    API_V1_STR: str = "/api/v1"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 7777
    SERVER_MODE: str = "all"

    # MongoDB Settings
    MONGO_URL: str = "mongodb+srv://new_user_0:Q70h3dmIcznI8hrr@cluster0.f5qcyev.mongodb.net/?appName=Cluster0"
    MONGO_DB_NAME: str = "koolguy85"

    # Security & JWT Settings
    JWT_SECRET_KEY: str = "super-secret-jwt-key-change-this-in-production"
    ADMIN_CREATION_SECRET: str = "rc_admin_secret_2026_x9k2"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Rate Limiting & OTP
    RATE_LIMIT_PER_SECOND: str = "1/second"
    OTP_EXPIRE_MINUTES: int = 10

    # SMTP Email Configuration
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    FROM_EMAIL: str = "noreply@gixy.app"

    # AWS S3 Configuration
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET_NAME: str = "reelcircle-media-us-east-1"
    BRAND_LOGO_URL: str = "https://reelcircle-media-us-east-1.s3.us-east-1.amazonaws.com/brand/logo_brand.png"

    # OneSignal Configuration
    ONESIGNAL_APP_ID: str = ""
    ONESIGNAL_REST_API_KEY: str = ""

    # AI Computer Vision Fish Identification Configuration
    FISHIAL_API_KEY: str = ""
    FISHIAL_SECRET_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    FISHRULES_API_KEY: str = ""

    # -----------------------------------------------------------------
    # Marine Navigation & Ocean Routing Engine
    # -----------------------------------------------------------------
    # Straight-line mode: when True, routes are computed as clean, fast direct
    # straight lines between coordinates without heavy external Overpass / raster queries.
    MARINE_STRAIGHT_LINE_MODE: bool = True

    # Coastline geometry comes from the public OpenStreetMap Overpass API.
    # It needs NO API KEY and costs nothing. Every answer is cached
    # permanently in MongoDB, so a given stretch of coast is fetched once and
    # then served from the database forever after.
    MARINE_ENABLE_OVERPASS: bool = True
    # Comma-separated mirrors, tried in order. Rotating off a rate-limited or
    # overloaded mirror is what keeps routing available on a free service.
    OVERPASS_API_URLS: str = (
        "https://overpass.openstreetmap.fr/api/interpreter,"
        "https://overpass.osm.ch/api/interpreter,"
        "https://overpass-api.de/api/interpreter"
    )
    OVERPASS_TIMEOUT_SECONDS: float = 15.0
    OVERPASS_MAX_ATTEMPTS: int = 3
    OVERPASS_MAX_CONCURRENCY: int = 2
    # Contact string sent in User-Agent, as the Overpass usage policy asks for.
    OVERPASS_USER_AGENT: str = "ReelCircle-Marine-Routing/1.0 (admin@reelcircle.com)"

    # Coastline cache grid. 0.5 deg is roughly 55 km of latitude per cell.
    MARINE_COASTLINE_TILE_DEGREES: float = 0.5
    MARINE_COASTLINE_CACHE_DAYS: int = 90
    MARINE_MAX_TILES_PER_ROUTE: int = 64
    MARINE_MAX_SEGMENTS_PER_TILE: int = 20000

    # Land-avoidance planner limits. These are hard safety rails: exceeding any
    # of them returns a direct track flagged as UNVERIFIED rather than hanging.
    MARINE_MAX_ROUTE_NM_FOR_LAND_AVOIDANCE: float = 300.0
    MARINE_PLANNER_TIMEOUT_SECONDS: float = 4.0
    # Cells the routing raster may hold. This sets its resolution: a wider
    # corridor is searched with coarser cells rather than more of them, so
    # planning time and memory stay flat no matter how far the route runs.
    # Raise it for finer channels at the cost of a slower search.
    MARINE_RASTER_CELL_BUDGET: int = 420000
    MARINE_DEFAULT_SAFETY_MARGIN_METERS: float = 150.0
    MARINE_DEFAULT_CRUISE_SPEED_KNOTS: float = 15.0

    # Live navigation session defaults.
    MARINE_DEFAULT_ARRIVAL_RADIUS_METERS: float = 100.0
    MARINE_DEFAULT_OFF_ROUTE_METERS: float = 250.0
    MARINE_MAX_VESSELS_PER_USER: int = 20
    MARINE_MAX_SAVED_ROUTES_PER_USER: int = 200
    # A fix implying a speed above this is treated as a GPS glitch and excluded
    # from the distance-travelled total.
    MARINE_MAX_PLAUSIBLE_SPEED_KNOTS: float = 200.0

    # -----------------------------------------------------------------
    # RevenueCat In-App Purchases & Subscriptions
    # -----------------------------------------------------------------
    REVENUECAT_PROJECT_ID: str = ""
    REVENUECAT_V2_API_KEY: str = ""
    REVENUECAT_WEBHOOK_AUTH_TOKEN: str = ""
    RC_ENTITLEMENT_ID: str = "gi_premium"
    REVENUECAT_API_TIMEOUT_SECONDS: float = 10.0
    REVENUECAT_MONTHLY_PRODUCT_ID: str = "com.reelcircle.monthly"
    REVENUECAT_ANNUAL_PRODUCT_ID: str = "com.reelcircle.annual"
    REVENUECAT_MONTHLY_PRICE: float = 3.99
    REVENUECAT_ANNUAL_PRICE: float = 34.99
    REVENUECAT_TRIAL_DAYS: int = 14

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
