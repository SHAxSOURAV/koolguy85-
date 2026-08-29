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
    AWS_REGION: str = "eu-north-1"
    AWS_S3_BUCKET_NAME: str = "amzn-s3-bol-automation"

    # OneSignal Configuration
    ONESIGNAL_APP_ID: str = ""
    ONESIGNAL_REST_API_KEY: str = ""

    # AI Computer Vision Fish Identification Configuration
    FISHIAL_API_KEY: str = ""
    FISHIAL_SECRET_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    FISHRULES_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
