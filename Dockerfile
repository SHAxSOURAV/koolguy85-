# Multi-stage production Dockerfile for FastAPI + Astral UV
FROM python:3.11-slim-bookworm AS base

# Install system dependencies (curl, SSL certificates, build essentials for image libraries)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install Astral UV (ultra-fast package installer)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy dependency files first for layer caching
COPY pyproject.toml uv.lock* ./

# Install project dependencies into virtual environment
RUN uv sync --frozen --no-cache || uv sync --no-cache

# Copy application source code
COPY . .

# Expose backend ports
EXPOSE 7777 7778 7776

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Dynamic health check supporting User (7777), Admin (7778), and All (7776)
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:7777/docs || curl -sf http://localhost:7778/docs || curl -sf http://localhost:7776/docs || exit 1

# Launch FastAPI with production Uvicorn server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7777", "--workers", "2", "--proxy-headers"]
