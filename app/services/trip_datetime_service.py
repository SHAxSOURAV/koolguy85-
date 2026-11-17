import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
import zoneinfo

# Regex for common UTC offset formats like +06:00, -0500, +06, -5
OFFSET_REGEX = re.compile(r"^([+-])(\d{1,2})(?::?(\d{2}))?$")


def parse_timezone_to_tzinfo(tz_input: Optional[str]) -> Any:
    """
    Parses a timezone string into a Python tzinfo object.
    Supports:
    - IANA names: "Asia/Dhaka", "America/New_York", "UTC", etc.
    - Offsets: "+06:00", "-05:00", "+0600", "+6", "-5"
    - Defaults to timezone.utc if None or invalid.
    """
    if not tz_input:
        return timezone.utc

    clean_tz = tz_input.strip()
    if not clean_tz or clean_tz.upper() in ("UTC", "Z", "GMT"):
        return timezone.utc

    # Check for offset pattern e.g. +06:00, -05:00
    match = OFFSET_REGEX.match(clean_tz)
    if match:
        sign, hours_str, mins_str = match.groups()
        hours = int(hours_str)
        mins = int(mins_str) if mins_str else 0
        total_minutes = (hours * 60 + mins) * (-1 if sign == "-" else 1)
        return timezone(timedelta(minutes=total_minutes))

    try:
        return zoneinfo.ZoneInfo(clean_tz)
    except Exception:
        pass

    return timezone.utc


def resolve_timezone_name(tz_input: Optional[str]) -> str:
    """
    Validates and normalizes a timezone input string into a standard timezone representation.
    Supports:
    - IANA names: "Asia/Dhaka", "America/New_York", etc.
    - Offsets: "+06:00", "-05:00", etc.
    - Defaults to "UTC" if None, blank, or invalid.
    """
    if not tz_input:
        return "UTC"

    clean_tz = tz_input.strip()
    if not clean_tz or clean_tz.upper() in ("UTC", "Z", "GMT"):
        return "UTC"

    match = OFFSET_REGEX.match(clean_tz)
    if match:
        sign, hours_str, mins_str = match.groups()
        hours = int(hours_str)
        mins = int(mins_str) if mins_str else 0
        return f"{sign}{hours:02d}:{mins:02d}"

    try:
        zi = zoneinfo.ZoneInfo(clean_tz)
        return zi.key
    except Exception:
        pass

    return "UTC"


def localize_datetime(
    dt: Optional[datetime],
    tz_input: Optional[str] = None,
) -> Optional[datetime]:
    """
    Localizes a datetime object (naive or aware) to the target timezone.
    - If dt is naive, assumes it is UTC.
    - Converts to tz_input timezone (e.g. 'Asia/Dhaka', '+06:00').
    - Returns timezone-aware datetime. If tz_input is UTC or empty/None, returns UTC datetime.
    """
    if not dt:
        return None
    if not isinstance(dt, datetime):
        return dt

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    if not tz_input:
        return dt

    clean_tz = tz_input.strip() if isinstance(tz_input, str) else None
    if not clean_tz or clean_tz.upper() in ("UTC", "Z", "GMT"):
        return dt

    target_tz = parse_timezone_to_tzinfo(clean_tz)
    return dt.astimezone(target_tz)


def compute_trip_start_datetime(
    date_str: str,
    time_str: str,
    tz_input: Optional[str] = None,
) -> Tuple[Optional[datetime], Optional[str]]:
    """
    Combines local date and time strings in the specified timezone,
    converts it to a true UTC datetime, and returns (utc_datetime, utc_iso_string).

    Example:
      compute_trip_start_datetime("2026-09-21", "10:00 PM", "Asia/Dhaka")
      -> (datetime(2026, 9, 21, 16, 0, 0, tzinfo=timezone.utc), "2026-09-21T16:00:00Z")
    """
    d_clean = (date_str or "").strip()
    t_clean = (time_str or "").strip()
    if not d_clean or not t_clean:
        return None, None

    combined_str = f"{d_clean} {t_clean}".strip()
    tz = parse_timezone_to_tzinfo(tz_input)

    parsed_dt = None
    for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed_dt = datetime.strptime(combined_str, fmt)
            break
        except Exception:
            pass

    if not parsed_dt:
        return None, None

    # Attach local timezone and convert to UTC
    local_dt = parsed_dt.replace(tzinfo=tz)
    utc_dt = local_dt.astimezone(timezone.utc)
    utc_iso = utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return utc_dt, utc_iso


def parse_rsvp_deadline_with_tz(
    rsvp_input: Optional[str],
    fallback_tz_input: Optional[str] = None,
) -> Optional[datetime]:
    """
    Parses an RSVP deadline string into a UTC datetime.
    - If offset / 'Z' is embedded (e.g. 2026-09-21T14:45:59+06:00 or 2026-09-21T14:45:59Z),
      it respects that offset and converts to UTC.
    - If no offset is embedded (e.g. 2026-09-21 14:45:59), applies the trip's timezone.
    """
    if not rsvp_input:
        return None

    val_str = str(rsvp_input).strip()
    if not val_str:
        return None

    # 1. Check if ISO string with embedded 'Z' or offset
    has_explicit_offset = (
        val_str.endswith("Z")
        or val_str.endswith("z")
        or ("+" in val_str[10:])
        or ("-" in val_str[10:])
    )

    if has_explicit_offset:
        try:
            iso_clean = val_str.replace("Z", "+00:00").replace("z", "+00:00")
            dt = datetime.fromisoformat(iso_clean)
            if dt.tzinfo is not None:
                return dt.astimezone(timezone.utc)
        except Exception:
            pass

    # 2. Parse common formats and attach fallback timezone
    fallback_tz = parse_timezone_to_tzinfo(fallback_tz_input)
    formats = (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %I:%M %p",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    )
    for fmt in formats:
        try:
            dt = datetime.strptime(val_str, fmt)
            local_dt = dt.replace(tzinfo=fallback_tz)
            return local_dt.astimezone(timezone.utc)
        except Exception:
            pass

    # 3. Fallback to flexible ISO
    try:
        dt = datetime.fromisoformat(val_str)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=fallback_tz).astimezone(timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass

    return None


def resolve_reference_datetime(reference_input: Optional[str]) -> datetime:
    """
    Resolves reference datetime in UTC.
    If 'reference_input' is provided as an ISO string, parses it and returns UTC datetime.
    Otherwise defaults to current server UTC time.
    """
    if reference_input:
        parsed = parse_rsvp_deadline_with_tz(reference_input, fallback_tz_input="UTC")
        if parsed:
            return parsed
    return datetime.now(timezone.utc)


def get_effective_rsvp_deadline_dt(trip: dict) -> Optional[datetime]:
    """
    Determines effective deadline to join a trip in UTC.
    - If 'rsvp_deadline' is specified, parses it with trip's timezone context.
    - Otherwise falls back to 1 hour before trip's start_datetime or date + time.
    """
    trip_tz = trip.get("timezone") or "UTC"
    rsvp_str = trip.get("rsvp_deadline")
    if rsvp_str:
        dt = parse_rsvp_deadline_with_tz(rsvp_str, fallback_tz_input=trip_tz)
        if dt:
            return dt

    # Check pre-computed start_datetime
    start_iso = trip.get("start_datetime")
    if start_iso:
        dt = parse_rsvp_deadline_with_tz(start_iso, fallback_tz_input="UTC")
        if dt:
            return dt - timedelta(hours=1)

    # Derive from date + time
    dt, _ = compute_trip_start_datetime(
        date_str=trip.get("date") or "",
        time_str=trip.get("time") or "",
        tz_input=trip_tz,
    )
    if dt:
        return dt - timedelta(hours=1)
    return None


def evaluate_trip_rsvp_status(trip: dict, now: Optional[datetime] = None) -> bool:
    """
    Returns True if the trip's RSVP deadline is closed relative to 'now':
    1. Trip status is 'completed' or 'cancelled'
    2. 'now' is at or past the effective RSVP deadline
    """
    trip_status = (trip.get("status") or "upcoming").lower()
    if trip_status in ("completed", "cancelled"):
        return True

    now_utc = now or datetime.now(timezone.utc)
    deadline_dt = get_effective_rsvp_deadline_dt(trip)
    if deadline_dt and now_utc >= deadline_dt:
        return True

    return False


def format_trip_datetime_for_viewer(
    trip_doc: dict,
    viewer_tz_input: Optional[str] = None,
) -> Dict[str, Optional[str]]:
    """
    Computes localized date, time, and timezone for a viewer, along with original venue date, time, and timezone.

    Returns a dict with:
    - 'date': viewer's local date (YYYY-MM-DD) if viewer_tz_input provided and valid, else venue date
    - 'time': viewer's local time (HH:MM AM/PM) if viewer_tz_input provided and valid, else venue time
    - 'timezone': viewer's timezone name if viewer_tz_input provided and valid, else venue timezone
    - 'venue_date': trip's original event date at venue
    - 'venue_time': trip's original event time at venue
    - 'venue_timezone': trip's original event timezone at venue
    """
    venue_date = trip_doc.get("date") or ""
    venue_time = trip_doc.get("time") or ""
    venue_tz = trip_doc.get("timezone") or "UTC"

    clean_viewer_tz = (viewer_tz_input or "").strip()
    if not clean_viewer_tz:
        return {
            "date": venue_date,
            "time": venue_time,
            "timezone": venue_tz,
            "venue_date": venue_date,
            "venue_time": venue_time,
            "venue_timezone": venue_tz,
        }

    viewer_tz_name = resolve_timezone_name(clean_viewer_tz)
    venue_tz_name = resolve_timezone_name(venue_tz)

    if viewer_tz_name.upper() == venue_tz_name.upper():
        return {
            "date": venue_date,
            "time": venue_time,
            "timezone": venue_tz,
            "venue_date": venue_date,
            "venue_time": venue_time,
            "venue_timezone": venue_tz,
        }

    start_dt = None
    start_iso = trip_doc.get("start_datetime")
    if start_iso:
        try:
            iso_clean = str(start_iso).replace("Z", "+00:00").replace("z", "+00:00")
            dt = datetime.fromisoformat(iso_clean)
            if dt.tzinfo is None:
                start_dt = dt.replace(tzinfo=timezone.utc)
            else:
                start_dt = dt.astimezone(timezone.utc)
        except Exception:
            pass

    if not start_dt:
        start_dt, _ = compute_trip_start_datetime(venue_date, venue_time, venue_tz)

    if not start_dt:
        return {
            "date": venue_date,
            "time": venue_time,
            "timezone": venue_tz,
            "venue_date": venue_date,
            "venue_time": venue_time,
            "venue_timezone": venue_tz,
        }

    viewer_tz_info = parse_timezone_to_tzinfo(clean_viewer_tz)
    viewer_dt = start_dt.astimezone(viewer_tz_info)
    display_date = viewer_dt.strftime("%Y-%m-%d")
    display_time = viewer_dt.strftime("%I:%M %p")

    return {
        "date": display_date,
        "time": display_time,
        "timezone": viewer_tz_name,
        "venue_date": venue_date,
        "venue_time": venue_time,
        "venue_timezone": venue_tz,
    }

