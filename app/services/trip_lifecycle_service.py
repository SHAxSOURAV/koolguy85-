import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.trip import JoinRequestStatus
from app.services.notification_service import notification_service

logger = logging.getLogger("trip_lifecycle_service")

# Auto-completion threshold: 10 hours after scheduled start time
TRIP_AUTO_COMPLETE_HOURS = 10

# Review prompt notification threshold: 16 hours after scheduled start time
TRIP_REVIEW_PROMPT_HOURS = 16


def parse_trip_start_datetime(trip: dict) -> Optional[datetime]:
    """
    Safely parses trip start datetime from 'date' and 'time' strings in UTC.
    Supported formats:
    - "%Y-%m-%d %I:%M %p" (e.g. 2026-08-20 06:30 AM)
    - "%Y-%m-%d %H:%M"    (e.g. 2026-08-20 06:30)
    - "%Y-%m-%d"          (e.g. 2026-08-20)
    """
    date_str = (trip.get("date") or "").strip()
    time_str = (trip.get("time") or "").strip()
    if not date_str:
        return None

    combined_str = f"{date_str} {time_str}".strip()
    for fmt in ("%Y-%m-%d %I:%M %p", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(combined_str, fmt).replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return None


def parse_datetime_flexible(val: Any) -> Optional[datetime]:
    """
    Safely parses an ISO datetime string, date string, or datetime object into a UTC-aware datetime.
    """
    if not val:
        return None
    if isinstance(val, datetime):
        if val.tzinfo is None:
            return val.replace(tzinfo=timezone.utc)
        return val.astimezone(timezone.utc)
    if not isinstance(val, str):
        val = str(val)
    val_str = val.strip()
    if not val_str:
        return None

    # Handle standard ISO-8601 strings (e.g. 2026-09-22T23:59:59Z or with offset)
    iso_clean = val_str.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso_clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception:
        pass

    # Try common formats
    formats = (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %I:%M %p",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    )
    for fmt in formats:
        try:
            return datetime.strptime(val_str, fmt).replace(tzinfo=timezone.utc)
        except Exception:
            pass

    return None


def get_effective_rsvp_deadline(trip: dict) -> Optional[datetime]:
    """
    Determines the effective deadline to join a trip in UTC.
    If 'rsvp_deadline' is specified, parses and returns it.
    Otherwise, defaults to the trip's scheduled start datetime.
    """
    rsvp_str = trip.get("rsvp_deadline")
    if rsvp_str:
        parsed_rsvp = parse_datetime_flexible(rsvp_str)
        if parsed_rsvp:
            return parsed_rsvp

    return parse_trip_start_datetime(trip)


def is_trip_rsvp_closed(trip: dict, now: Optional[datetime] = None) -> bool:
    """
    Returns True if the trip's RSVP deadline has expired or trip is completed/cancelled:
    1. The trip status is 'completed' or 'cancelled'
    2. Current time is at or past the effective RSVP deadline
    """
    trip_status = (trip.get("status") or "upcoming").lower()
    if trip_status in ("completed", "cancelled"):
        return True

    now_utc = now or datetime.now(timezone.utc)
    deadline = get_effective_rsvp_deadline(trip)
    if deadline and now_utc >= deadline:
        return True

    return False


class TripLifecycleService:
    """
    Manages automated trip lifecycle transitions and timed push notifications:
    1. Auto-completes trips 10 hours after start time.
    2. Sends review prompt push notifications 16 hours after start time to host & confirmed buddies.
    """

    async def auto_complete_expired_trips(self, db: AsyncIOMotorDatabase) -> int:
        """
        Finds all upcoming trips where (now >= start_time + 10 hours) and marks them 'completed'.
        Broadcasts WebSocket 'trip_completed' event to the trip room.
        Returns count of auto-completed trips.
        """
        trips_col = db["trips"]
        now = datetime.now(timezone.utc)
        completed_count = 0

        # Query upcoming trips that are not cancelled/deleted
        cursor = trips_col.find({
            "status": "upcoming",
            "is_deleted": {"$ne": True},
        })

        async for trip in cursor:
            start_dt = parse_trip_start_datetime(trip)
            if not start_dt:
                continue

            # Check if 10 hours have passed since scheduled start time
            completion_threshold = start_dt + timedelta(hours=TRIP_AUTO_COMPLETE_HOURS)
            if now >= completion_threshold:
                trip_id = str(trip["_id"])
                update_fields = {
                    "status": "completed",
                    "completed_at": now,
                    "auto_completed": True,
                    "updated_at": now,
                }
                await trips_col.update_one({"_id": trip["_id"]}, {"$set": update_fields})
                completed_count += 1
                logger.info(f"Auto-completed trip {trip_id} ('{trip.get('trip_name')}') 10h after start.")

                # Broadcast WebSocket event to room
                try:
                    from app.core.websocket import ws_manager
                    await ws_manager.broadcast_to_room(
                        {
                            "event": "trip_completed",
                            "trip_id": trip_id,
                            "completed_at": now.isoformat(),
                            "auto_completed": True,
                        },
                        f"trip_{trip_id}",
                    )
                except Exception as e:
                    logger.warning(f"Failed to broadcast trip_completed for {trip_id}: {e}")

        return completed_count

    async def send_trip_review_prompts(self, db: AsyncIOMotorDatabase) -> int:
        """
        Finds trips where (now >= start_time + 16 hours), status != 'cancelled',
        and review_prompt_sent is not True.
        Dispatches in-app, push, and WebSocket review prompt notifications with full member details.
        Returns count of trips processed.
        """
        trips_col = db["trips"]
        users_col = db["users"]
        user_details_col = db["user_details"]
        now = datetime.now(timezone.utc)
        prompts_sent_trips = 0

        cursor = trips_col.find({
            "status": {"$in": ["upcoming", "completed"]},
            "review_prompt_sent": {"$ne": True},
            "is_deleted": {"$ne": True},
        })

        async for trip in cursor:
            start_dt = parse_trip_start_datetime(trip)
            if not start_dt:
                continue

            # Check if 16 hours have passed since scheduled start time
            review_threshold = start_dt + timedelta(hours=TRIP_REVIEW_PROMPT_HOURS)
            if now < review_threshold:
                continue

            trip_id = str(trip["_id"])
            trip_name = trip.get("trip_name", "Fishing Trip")
            owner_id = str(trip.get("owner_id"))

            # Build member profile summaries for host and accepted buddies
            join_requests = trip.get("join_requests", [])
            accepted_buddy_ids = [
                str(r.get("user_id"))
                for r in join_requests
                if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
            ]

            # If no buddies joined, skip review prompts (no one to review)
            if not accepted_buddy_ids:
                await trips_col.update_one(
                    {"_id": trip["_id"]},
                    {"$set": {"review_prompt_sent": True, "review_prompt_sent_at": now, "updated_at": now}},
                )
                continue

            # Fetch host profile
            host_details = await user_details_col.find_one({"user_id": owner_id})
            host_name = (
                (host_details.get("full_name") or host_details.get("username"))
                if host_details
                else f"Host_{owner_id[:6]}"
            )
            host_avatar = host_details.get("profile_picture") if host_details else None

            host_member_item = {
                "user_id": owner_id,
                "full_name": host_name,
                "username": host_details.get("username") if host_details else f"@{owner_id[:6]}",
                "profile_picture": host_avatar,
                "role": "host",
            }

            # Fetch buddies profiles
            buddy_member_items = []
            for b_id in accepted_buddy_ids:
                b_details = await user_details_col.find_one({"user_id": b_id})
                b_name = (
                    (b_details.get("full_name") or b_details.get("username"))
                    if b_details
                    else f"Angler_{b_id[:6]}"
                )
                buddy_member_items.append({
                    "user_id": b_id,
                    "full_name": b_name,
                    "username": b_details.get("username") if b_details else f"@{b_id[:6]}",
                    "profile_picture": b_details.get("profile_picture") if b_details else None,
                    "role": "buddy",
                })

            # 1. Dispatch Review Prompt to Confirmed Buddies
            for buddy in buddy_member_items:
                b_uid = buddy["user_id"]
                # Reviewees for this buddy: host + all fellow buddies (excluding self)
                eligible_reviewees = [host_member_item] + [
                    other for other in buddy_member_items if other["user_id"] != b_uid
                ]

                notif_title = "How was your fishing trip?"
                notif_message = f"How was your trip '{trip_name}'? Leave a review for host {host_name} and your fellow anglers!"

                try:
                    await notification_service.create_and_send_notification(
                        db=db,
                        recipient_user_id=b_uid,
                        notification_type="TRIP_REVIEW_PROMPT",
                        title=notif_title,
                        message=notif_message,
                        target_id=trip_id,
                        sender_id=owner_id,
                        sender_name=host_name,
                        sender_avatar=host_avatar,
                    )
                    # Broadcast detailed review prompt payload over WebSocket
                    from app.core.websocket import ws_manager
                    await ws_manager.send_personal_message(
                        {
                            "event": "trip_review_prompt",
                            "trip_id": trip_id,
                            "trip_name": trip_name,
                            "role": "buddy",
                            "reviewees": eligible_reviewees,
                            "route": f"/trips/{trip_id}/reviews",
                        },
                        b_uid,
                    )
                except Exception as e:
                    logger.warning(f"Failed to send review prompt to buddy {b_uid}: {e}")

            # 2. Dispatch Review Prompt to Host
            # Reviewees for host: all confirmed buddies
            host_reviewees = list(buddy_member_items)
            host_notif_title = "How was your fishing trip?"
            host_notif_message = f"How was your trip '{trip_name}'? Rate and review your buddy anglers!"

            try:
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=owner_id,
                    notification_type="TRIP_REVIEW_PROMPT",
                    title=host_notif_title,
                    message=host_notif_message,
                    target_id=trip_id,
                    sender_id=None,
                    sender_name="Reel Circle",
                    sender_avatar=None,
                )
                from app.core.websocket import ws_manager
                await ws_manager.send_personal_message(
                    {
                        "event": "trip_review_prompt",
                        "trip_id": trip_id,
                        "trip_name": trip_name,
                        "role": "host",
                        "reviewees": host_reviewees,
                        "route": f"/trips/{trip_id}/reviews",
                    },
                    owner_id,
                )
            except Exception as e:
                logger.warning(f"Failed to send review prompt to host {owner_id}: {e}")

            # Mark trip as having sent the review prompt
            await trips_col.update_one(
                {"_id": trip["_id"]},
                {
                    "$set": {
                        "review_prompt_sent": True,
                        "review_prompt_sent_at": now,
                        "status": "completed" if trip.get("status") == "upcoming" else trip.get("status"),
                        "updated_at": now,
                    }
                },
            )
            prompts_sent_trips += 1
            logger.info(f"Dispatched 16h review prompts for trip {trip_id} ('{trip_name}').")

        return prompts_sent_trips


trip_lifecycle_service = TripLifecycleService()


async def run_trip_lifecycle_worker(check_interval_seconds: int = 60) -> None:
    """
    Continuous background loop checking for trip auto-completion (10h)
    and review push notifications (16h). Runs inside FastAPI lifespan.
    """
    from app.core.database import get_db

    logger.info("Trip lifecycle background worker started.")
    while True:
        try:
            db = get_db()
            await trip_lifecycle_service.auto_complete_expired_trips(db)
            await trip_lifecycle_service.send_trip_review_prompts(db)
        except asyncio.CancelledError:
            logger.info("Trip lifecycle background worker cancelled.")
            break
        except Exception as e:
            logger.error(f"Error in trip lifecycle worker iteration: {e}", exc_info=True)

        try:
            await asyncio.sleep(check_interval_seconds)
        except asyncio.CancelledError:
            logger.info("Trip lifecycle background worker sleeping cancelled.")
            break
