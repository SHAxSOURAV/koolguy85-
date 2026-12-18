import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.trip import JoinRequestStatus
from app.services.notification_service import notification_service

logger = logging.getLogger("trip_lifecycle_service")

# Auto-completion threshold: trip auto-ends 10 hours after scheduled start time
TRIP_AUTO_COMPLETE_MINUTES = 600
TRIP_AUTO_COMPLETE_HOURS = TRIP_AUTO_COMPLETE_MINUTES / 60

# Review prompt notification threshold: 16 hours after scheduled start time
TRIP_REVIEW_PROMPT_MINUTES = 960
TRIP_REVIEW_PROMPT_HOURS = TRIP_REVIEW_PROMPT_MINUTES / 60


def parse_trip_start_datetime(trip: dict) -> Optional[datetime]:
    """
    Safely parses trip start datetime in UTC.
    Prioritizes pre-computed 'start_datetime' UTC ISO field if present,
    otherwise derives it from 'date', 'time', and 'timezone' using trip_datetime_service.
    """
    start_iso = trip.get("start_datetime")
    if start_iso:
        dt = parse_datetime_flexible(start_iso)
        if dt:
            return dt

    date_str = (trip.get("date") or "").strip()
    time_str = (trip.get("time") or "").strip()
    if not date_str:
        return None

    tz_str = trip.get("timezone") or "UTC"
    from app.services.trip_datetime_service import compute_trip_start_datetime
    dt, _ = compute_trip_start_datetime(date_str, time_str, tz_str)
    return dt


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
    Uses trip_datetime_service to evaluate timezone-aware deadlines.
    """
    from app.services.trip_datetime_service import get_effective_rsvp_deadline_dt
    return get_effective_rsvp_deadline_dt(trip)


def is_trip_rsvp_closed(trip: dict, now: Optional[datetime] = None) -> bool:
    """
    Returns True if the trip's RSVP deadline has expired or trip is completed/cancelled:
    1. The trip status is 'completed' or 'cancelled'
    2. Current time is at or past the effective RSVP deadline
    """
    from app.services.trip_datetime_service import evaluate_trip_rsvp_status
    return evaluate_trip_rsvp_status(trip, now=now)


class TripLifecycleService:
    """
    Manages automated trip lifecycle transitions and timed push notifications:
    1. Auto-completes trips 1 minute after start time.
    2. Sends review prompt push notifications 1 minute after completion (or 2 minutes after start time) to host & confirmed buddies.
    """

    async def auto_complete_expired_trips(self, db: AsyncIOMotorDatabase) -> int:
        """
        Finds all upcoming trips where (now >= start_time + 1 minute) and marks them 'completed'.
        Broadcasts WebSocket 'trip_completed' event to the trip room.
        Returns count of auto-completed trips.
        """
        trips_col = db["trips"]
        now = datetime.now(timezone.utc)
        completed_count = 0

        # Query upcoming trips that are not cancelled/deleted (capped at 100 per cycle)
        cursor = trips_col.find({
            "status": "upcoming",
            "is_deleted": {"$ne": True},
        }).limit(100)

        async for trip in cursor:
            start_dt = parse_trip_start_datetime(trip)
            if not start_dt:
                continue

            # Check if 1 minute has passed since scheduled start time
            completion_threshold = start_dt + timedelta(minutes=TRIP_AUTO_COMPLETE_MINUTES)
            if now >= completion_threshold:
                trip_id = str(trip["_id"])
                update_fields = {
                    "status": "completed",
                    "completed_at": now,
                    "auto_completed": True,
                    "updated_at": now,
                }
                # ATOMIC CLAIM: Only update if status is still 'upcoming'
                claim_res = await trips_col.update_one(
                    {"_id": trip["_id"], "status": "upcoming"},
                    {"$set": update_fields}
                )
                if claim_res and getattr(claim_res, "modified_count", 1) == 0:
                    continue
                completed_count += 1
                logger.info(f"Auto-completed trip {trip_id} ('{trip.get('trip_name')}') 1m after start.")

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
        }).limit(100)

        async for trip in cursor:
            start_dt = parse_trip_start_datetime(trip)
            if not start_dt:
                continue

            # Check if review prompt threshold is reached:
            # Dynamic post-completion gap or scheduled threshold after start time
            completed_dt = parse_datetime_flexible(trip.get("completed_at"))
            post_complete_mins = max(1, TRIP_REVIEW_PROMPT_MINUTES - TRIP_AUTO_COMPLETE_MINUTES)
            if completed_dt:
                review_threshold = completed_dt + timedelta(minutes=post_complete_mins)
            else:
                review_threshold = start_dt + timedelta(minutes=TRIP_REVIEW_PROMPT_MINUTES)

            if now < review_threshold:
                continue

            trip_id = str(trip["_id"])
            trip_name = trip.get("trip_name", "Fishing Trip")
            owner_id = str(trip.get("owner_id"))

            # Build member profile summaries for host and accepted buddies
            join_requests = trip.get("join_requests", []) or []
            # Deduplicate buddy IDs and exclude trip owner
            accepted_buddy_ids = list(dict.fromkeys([
                str(r.get("user_id"))
                for r in join_requests
                if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
                and str(r.get("user_id")) != owner_id
            ]))

            # ATOMIC CLAIM: Mark review_prompt_sent = True immediately so no concurrent worker can pick this trip up
            claim_res = await trips_col.update_one(
                {
                    "_id": trip["_id"],
                    "review_prompt_sent": {"$ne": True},
                },
                {
                    "$set": {
                        "review_prompt_sent": True,
                        "review_prompt_sent_at": now,
                        "status": "completed" if trip.get("status") == "upcoming" else trip.get("status"),
                        "updated_at": now,
                    }
                },
            )
            if claim_res and getattr(claim_res, "modified_count", 1) == 0:
                # Already claimed by another concurrent worker/process
                continue

            # If no buddies joined, review prompt is resolved (already marked review_prompt_sent=True above)
            if not accepted_buddy_ids:
                prompts_sent_trips += 1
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

            # Fetch buddies profiles via batch lookup
            buddies_map = {}
            if accepted_buddy_ids:
                try:
                    b_cursor = user_details_col.find({"user_id": {"$in": accepted_buddy_ids}})
                    b_docs = await b_cursor.to_list(length=len(accepted_buddy_ids))
                    for doc in b_docs:
                        if isinstance(doc, dict):
                            buddies_map[str(doc.get("user_id"))] = doc
                except Exception:
                    pass

            buddy_member_items = []
            for b_id in accepted_buddy_ids:
                b_details = buddies_map.get(str(b_id))
                if not b_details and not buddies_map:
                    # Fallback for unit tests mocking find_one
                    try:
                        b_details = await user_details_col.find_one({"user_id": b_id})
                    except Exception:
                        b_details = None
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
                    sender_name="Marine Social Navigation",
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

            prompts_sent_trips += 1
            logger.info(f"Dispatched review prompts for trip {trip_id} ('{trip_name}').")

        return prompts_sent_trips

    async def send_24h_trip_reminders(
        self,
        db: AsyncIOMotorDatabase,
        ref_now: Optional[datetime] = None,
    ) -> int:
        """
        Dispatches advance reminder notifications to trip host and accepted buddies:
        1. Normal trips (created >= 24h before start): Reminded 24 hours before start (now >= start - 24h).
        2. Short-notice trips (created < 24h and >= 2h before start): Reminded 2 hours before start (now >= start - 2h).
        3. Immediate trips (created < 2h before start): Skipped (marked resolved, no reminder dispatched).
        """
        now = ref_now or datetime.now(timezone.utc)
        trips_col = db["trips"]
        user_details_col = db["user_details"]

        cursor = trips_col.find({
            "status": "upcoming",
            "reminder_24h_sent": {"$ne": True},
            "is_deleted": {"$ne": True},
        }).limit(100)

        reminders_sent_trips = 0

        async for trip in cursor:
            start_dt = parse_trip_start_datetime(trip)
            if not start_dt:
                continue

            # Trip must not have already started
            if now >= start_dt:
                continue

            # Check lead time when trip was created
            created_at = parse_datetime_flexible(trip.get("created_at"))
            lead_time = (start_dt - created_at) if created_at else timedelta(hours=48)

            if lead_time >= timedelta(hours=24):
                # Normal trip: 24h reminder
                if now < (start_dt - timedelta(hours=24)):
                    continue
                hours_label = "24 hours"
                notif_type = "TRIP_REMINDER_24H"
                ws_event = "trip_reminder_24h"
                update_fields = {
                    "reminder_24h_sent": True,
                    "reminder_24h_sent_at": now,
                    "updated_at": now,
                }
                claim_filter = {
                    "_id": trip["_id"],
                    "reminder_24h_sent": {"$ne": True},
                }
            elif lead_time >= timedelta(hours=2):
                # Short-notice trip (<24h lead time): 2h reminder
                if now < (start_dt - timedelta(hours=2)):
                    continue
                hours_label = "2 hours"
                notif_type = "TRIP_REMINDER_2H"
                ws_event = "trip_reminder_2h"
                update_fields = {
                    "reminder_2h_sent": True,
                    "reminder_2h_sent_at": now,
                    "reminder_24h_sent": True,
                    "updated_at": now,
                }
                claim_filter = {
                    "_id": trip["_id"],
                    "reminder_2h_sent": {"$ne": True},
                }
            else:
                # Immediate trip (<2h lead time): Skip reminder as just created
                await trips_col.update_one(
                    {"_id": trip["_id"]},
                    {
                        "$set": {
                            "reminder_2h_sent": True,
                            "reminder_24h_sent": True,
                            "updated_at": now,
                        }
                    },
                )
                continue

            # ATOMIC CLAIM: Mark reminder as sent immediately before dispatching notifications
            claim_res = await trips_col.update_one(claim_filter, {"$set": update_fields})
            if claim_res and getattr(claim_res, "modified_count", 1) == 0:
                # Already claimed by another concurrent worker/process
                continue

            trip_id = str(trip["_id"])
            trip_name = trip.get("trip_name", "Fishing Trip")
            owner_id = str(trip.get("owner_id"))

            # Fetch host profile
            host_details = await user_details_col.find_one({"user_id": owner_id})
            host_name = (
                (host_details.get("full_name") or host_details.get("username"))
                if host_details
                else f"Host_{owner_id[:6]}"
            )
            host_avatar = host_details.get("profile_picture") if host_details else None

            # 1. Dispatch reminder notification to Host
            try:
                await notification_service.create_and_send_notification(
                    db=db,
                    recipient_user_id=owner_id,
                    notification_type=notif_type,
                    title="Upcoming Trip Reminder",
                    message=f"Reminder: You are hosting '{trip_name}' in {hours_label}! Make sure everything is ready.",
                    target_id=trip_id,
                    sender_id=None,
                    sender_name="Marine Social Navigation",
                    sender_avatar=None,
                )
                from app.core.websocket import ws_manager
                await ws_manager.send_personal_message(
                    {
                        "event": ws_event,
                        "trip_id": trip_id,
                        "trip_name": trip_name,
                        "role": "host",
                        "route": f"/trips/{trip_id}",
                    },
                    owner_id,
                )
            except Exception as e:
                logger.warning(f"Failed to send {hours_label} reminder to host {owner_id} for trip {trip_id}: {e}")

            # 2. Dispatch reminder notification to Confirmed Buddies
            join_requests = trip.get("join_requests", []) or []
            accepted_buddy_ids = list(dict.fromkeys([
                str(r.get("user_id"))
                for r in join_requests
                if r.get("status") in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted")
                and str(r.get("user_id")) != owner_id
            ]))

            for b_id in accepted_buddy_ids:
                try:
                    await notification_service.create_and_send_notification(
                        db=db,
                        recipient_user_id=b_id,
                        notification_type=notif_type,
                        title="Upcoming Trip Reminder",
                        message=f"Reminder: Trip '{trip_name}' hosted by {host_name} starts in {hours_label}!",
                        target_id=trip_id,
                        sender_id=owner_id,
                        sender_name=host_name,
                        sender_avatar=host_avatar,
                    )
                    from app.core.websocket import ws_manager
                    await ws_manager.send_personal_message(
                        {
                            "event": ws_event,
                            "trip_id": trip_id,
                            "trip_name": trip_name,
                            "role": "buddy",
                            "host_name": host_name,
                            "route": f"/trips/{trip_id}",
                        },
                        b_id,
                    )
                except Exception as e:
                    logger.warning(f"Failed to send {hours_label} reminder to buddy {b_id} for trip {trip_id}: {e}")

            reminders_sent_trips += 1
            logger.info(f"Dispatched {hours_label} advance reminders for trip {trip_id} ('{trip_name}').")

        return reminders_sent_trips


trip_lifecycle_service = TripLifecycleService()


async def run_trip_lifecycle_worker(check_interval_seconds: int = 10) -> None:
    """
    Continuous background loop checking for trip auto-completion (1m),
    24h advance reminders, and review push notifications (1m post-completion / 2m after start).
    Runs inside FastAPI lifespan.
    """
    from app.core.database import get_db

    logger.info("Trip lifecycle background worker started.")
    while True:
        try:
            db = get_db()
            await trip_lifecycle_service.auto_complete_expired_trips(db)
            await trip_lifecycle_service.send_24h_trip_reminders(db)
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

