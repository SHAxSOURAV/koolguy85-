import asyncio
import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.trip import JoinRequestStatus

logger = logging.getLogger("trip_unread_service")


class TripUnreadService:
    """
    High-performance modular service calculating unread private chat messages
    between the requesting user and individual trip participants (the trip owner
    and each confirmed joined buddy).

    Performance Features:
    - Single O(1) batched query for all owners and joined members across a whole feed page.
    - Fast-path direct equality check when looking up a single participant.
    - Background task concurrent execution via asyncio.gather (zero serial delay).
    - Database compound index assurance for sub-millisecond execution.
    """

    _indexes_ensured: bool = False

    async def ensure_indexes(self, db: AsyncIOMotorDatabase) -> None:
        """Ensures compound indexes exist on user_messages for instant unread lookups."""
        if self._indexes_ensured:
            return
        try:
            messages_col = db["user_messages"]
            await asyncio.gather(
                messages_col.create_index([("recipient_id", 1), ("status", 1), ("sender_id", 1)], background=True),
                messages_col.create_index([("sender_id", 1), ("recipient_id", 1), ("created_at", -1)], background=True),
                messages_col.create_index([("recipient_id", 1), ("deleted_for", 1)], background=True),
            )
            self._indexes_ensured = True
        except Exception as e:
            logger.debug(f"Index creation note: {e}")

    def extract_participant_ids_from_trip(
        self,
        trip_doc: dict,
        current_user_id: Optional[str] = None,
    ) -> Set[str]:
        """
        Extracts all participant user IDs from a trip document:
        - The owner (owner_id)
        - All confirmed joined buddies (status == 'accepted')
        Excludes current_user_id.
        """
        partner_ids: Set[str] = set()

        owner_id = str(trip_doc.get("owner_id", "") or "").strip()
        if owner_id:
            partner_ids.add(owner_id)

        join_requests: List[dict] = trip_doc.get("join_requests") or []
        for req in join_requests:
            if not isinstance(req, dict):
                continue
            req_status = req.get("status")
            if req_status in (JoinRequestStatus.ACCEPTED.value, JoinRequestStatus.ACCEPTED, "accepted"):
                req_uid = str(req.get("user_id", "") or "").strip()
                if req_uid:
                    partner_ids.add(req_uid)

        if current_user_id:
            partner_ids.discard(str(current_user_id).strip())

        return partner_ids

    async def get_user_unread_counts_map(
        self,
        db: AsyncIOMotorDatabase,
        sender_ids: Set[str],
        current_user_id: Optional[str] = None,
    ) -> Dict[str, Tuple[int, bool]]:
        """
        Calculates unread message counts for a collection of sender user IDs
        targeted to current_user_id in a single O(1) query.
        Returns:
            Dict[str, Tuple[int, bool]]: Mapping of user_id -> (unread_message_count, has_unread_messages)
        """
        results: Dict[str, Tuple[int, bool]] = {}
        if not sender_ids or not current_user_id:
            return results

        curr_uid = str(current_user_id).strip()
        target_ids = {s for s in sender_ids if s and s != curr_uid}
        if not target_ids:
            return results

        try:
            messages_col = db["user_messages"]

            # Fast-path for single participant
            if len(target_ids) == 1:
                single_id = next(iter(target_ids))
                cnt = await messages_col.count_documents({
                    "recipient_id": curr_uid,
                    "sender_id": single_id,
                    "status": {"$ne": "seen"},
                    "deleted_for": {"$ne": curr_uid},
                })
                results[single_id] = (cnt, cnt > 0)
                return results

            # Batch aggregation for multiple participants
            pipeline = [
                {
                    "$match": {
                        "recipient_id": curr_uid,
                        "sender_id": {"$in": list(target_ids)},
                        "status": {"$ne": "seen"},
                        "deleted_for": {"$ne": curr_uid},
                    }
                },
                {
                    "$group": {
                        "_id": "$sender_id",
                        "count": {"$sum": 1},
                    }
                },
            ]
            agg_results = await messages_col.aggregate(pipeline).to_list(length=len(target_ids))
            for item in agg_results:
                uid = str(item.get("_id", ""))
                c = int(item.get("count", 0))
                results[uid] = (c, c > 0)

        except Exception as e:
            logger.error(f"Error calculating participant unread counts map: {e}", exc_info=True)

        return results


trip_unread_service = TripUnreadService()
