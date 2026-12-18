import asyncio
from contextlib import asynccontextmanager
import os
from typing import Optional
import uvicorn
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded


from app.core.dependencies import get_request_timezone

from app.api.v1.router import get_api_router
from app.core.config import settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.rate_limiter import limiter
from app.db.init_db import init_db
from app.services.admin_notification_service import run_seen_notifications_cleanup_worker
from app.services.map_service import run_map_pins_cleanup_worker
from app.services.trip_lifecycle_service import run_trip_lifecycle_worker
from app.services.verification_service import run_rejected_verifications_cleanup_worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to MongoDB & Seed/Update default admin on startup
    await connect_to_mongo()
    await init_db()

    server_mode = (os.getenv("SERVER_MODE") or settings.SERVER_MODE).strip().lower()
    enable_workers = (
        server_mode in ("all", "user")
        and os.getenv("DISABLE_BACKGROUND_WORKERS", "false").strip().lower() != "true"
    )

    tasks_to_cancel = []
    if enable_workers:
        # Start automated background workers:
        # 1) Trip lifecycle (auto-completion & review prompts)
        # 2) Map pins expiry cleanup & WebSocket broadcast (every 10s)
        # 3) Purge seen notifications older than 72 hours (hourly)
        # 4) Purge rejected verification documents older than 3 days (hourly)
        worker_task = asyncio.create_task(run_trip_lifecycle_worker(check_interval_seconds=10))
        pin_worker_task = asyncio.create_task(run_map_pins_cleanup_worker(check_interval_seconds=10))
        notif_worker_task = asyncio.create_task(run_seen_notifications_cleanup_worker(check_interval_seconds=3600))
        verif_worker_task = asyncio.create_task(run_rejected_verifications_cleanup_worker(check_interval_seconds=3600))
        tasks_to_cancel.extend([worker_task, pin_worker_task, notif_worker_task, verif_worker_task])

    yield

    # Clean shutdown of background workers
    for task in tasks_to_cancel:
        task.cancel()
    if tasks_to_cancel:
        try:
            await asyncio.gather(*tasks_to_cancel, return_exceptions=True)
        except Exception:
            pass

    await close_mongo_connection()



def create_app(mode: Optional[str] = None) -> FastAPI:
    server_mode = (mode or os.getenv("SERVER_MODE", settings.SERVER_MODE)).strip().lower()

    if server_mode == "admin":
        title = "Marine Social Navigation Admin API"
        description = "Marine Social Navigation Admin Management & Dashboard API (Port 7778)"
    elif server_mode == "user":
        title = "Marine Social Navigation User API"
        description = "Marine Social Navigation Mobile & Community User API (Port 7777)"
    else:
        server_mode = "all"
        title = "Marine Social Navigation API (All Sections)"
        description = "Marine Social Navigation Complete API with User and Admin Sections (Port 7776)"

    fastapi_app = FastAPI(
        title=title,
        description=description,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Attach slowapi limiter state and error handler
    fastapi_app.state.limiter = limiter
    fastapi_app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # Configure CORS Middleware (set ALLOWED_ORIGINS env var in production)
    _origins_raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173",
    ).strip()
    _allowed_origins = [o.strip() for o in _origins_raw.split(",") if o.strip()]
    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Enable response payload compression (drastically reduces mobile JSON transfer time)
    fastapi_app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Include mode-specific API router under /api/v1 prefix
    fastapi_app.include_router(get_api_router(server_mode), prefix=settings.API_V1_STR)

    @fastapi_app.get("/", tags=["Health Check"], dependencies=[Depends(get_request_timezone)])
    async def root(request: Request):
        return {
            "status": "healthy",
            "message": f"Marine Social Navigation api is running [{server_mode} mode]",
            "mode": server_mode,
            "docs": "/docs",
            "database": settings.MONGO_DB_NAME,
            "client_timezone": getattr(request.state, "timezone", "UTC"),
        }

    return fastapi_app


app = create_app()


if __name__ == "__main__":
    current_mode = os.getenv("SERVER_MODE", "user").strip().lower()
    if current_mode == "admin":
        port = 7778
    elif current_mode == "all":
        port = 7776
    else:
        port = 7777

    uvicorn.run("main:app", host=settings.APP_HOST, port=port, reload=True)
