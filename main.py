from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.rate_limiter import limiter
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to MongoDB & Seed/Update default admin on startup
    await connect_to_mongo()
    await init_db()
    yield
    await close_mongo_connection()


app = FastAPI(
    title="Reel Circle API",
    description="Modular FastAPI Authentication API with MongoDB (koolguy85), Argon2id, JWT, Rate Limiting, OneSignal, SMTP, & AWS S3.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Attach slowapi limiter state and error handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router under /api/v1 prefix
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["Health Check"])
async def root():
    return {
        "status": "healthy",
        "message": "Reel Circle api is running",
        "docs": "/docs",
        "database": settings.MONGO_DB_NAME,
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)
