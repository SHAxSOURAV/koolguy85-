from typing import Optional
from fastapi import Query
from starlette.requests import HTTPConnection
from app.services.trip_datetime_service import resolve_timezone_name


async def get_request_timezone(
    request: HTTPConnection,
    timezone: Optional[str] = Query(
        None,
        description="IANA Timezone (e.g. 'Asia/Dhaka', 'America/New_York', 'Europe/London', 'UTC'). Defaults to 'UTC' if omitted.",
    ),
) -> str:
    """
    Captures client IANA timezone across all endpoints (HTTP and WebSocket) via single query parameter 'timezone'.
    Falls back to HTTP header 'X-Timezone' or 'Timezone' if present, or defaults to 'UTC'.
    Stores resolved timezone in `request.state.timezone`.
    """
    raw_tz = timezone
    if not raw_tz and hasattr(request, "headers"):
        raw_tz = request.headers.get("X-Timezone") or request.headers.get("Timezone")

    resolved_tz = resolve_timezone_name(raw_tz)
    if hasattr(request, "state"):
        request.state.timezone = resolved_tz
    return resolved_tz
