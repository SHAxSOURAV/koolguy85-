import asyncio
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.advertisement_setting import AdvertisementSettingModel
from app.schemas.advertisement_setting import (
    AdvertisementSettingResponse,
    UpdateAdvertisementSettingRequest,
)


class FeedRankingService:
    """
    Modular Smart Feed Engine providing:
    1. Multi-factor Engagement & Affinity Ranking (Instagram & Facebook style)
    2. Exponential Time-Decay Freshness Modulation
    3. Dashboard-Configurable Advertisement Placement & Interleaving
    """

    _cached_settings: Optional[Dict[str, Any]] = None
    _settings_cache_time: Optional[datetime] = None

    async def get_ad_settings(self, db: AsyncIOMotorDatabase) -> Dict[str, Any]:
        """
        Retrieves global advertisement settings from MongoDB with cache fallback.
        Guarded against database downtime, null values, and out-of-range configurations.
        """
        now = datetime.now(timezone.utc)
        if (
            self._cached_settings is not None
            and self._settings_cache_time is not None
            and (now - self._settings_cache_time).total_seconds() < 60
        ):
            return self._cached_settings

        default_settings = {
            "ad_feed_interval": 12,
            "is_ad_enabled": True,
            "max_ads_per_page": None,
            "updated_at": now,
        }

        try:
            settings_col = db["advertisement_settings"]
            doc = await settings_col.find_one({})

            if not doc:
                default_setting = AdvertisementSettingModel()
                insert_dict = default_setting.model_dump(exclude={"id"})
                insert_dict["ad_feed_interval"] = 12
                res = await settings_col.insert_one(insert_dict)
                doc = await settings_col.find_one({"_id": res.inserted_id})

            raw_interval = doc.get("ad_feed_interval") if doc else 12
            raw_max_ads = doc.get("max_ads_per_page") if doc else None
            raw_enabled = doc.get("is_ad_enabled") if doc else True

            setting_dict = {
                "ad_feed_interval": max(2, min(50, int(raw_interval if raw_interval is not None else 12))),
                "is_ad_enabled": bool(raw_enabled if raw_enabled is not None else True),
                "max_ads_per_page": int(raw_max_ads) if raw_max_ads is not None else None,
                "updated_at": (doc.get("updated_at") if doc else None) or now,
            }
        except Exception:
            setting_dict = default_settings

        self._cached_settings = setting_dict
        self._settings_cache_time = now
        return setting_dict

    async def update_ad_settings(
        self,
        db: AsyncIOMotorDatabase,
        payload: UpdateAdvertisementSettingRequest,
        current_admin: Optional[dict] = None,
    ) -> Dict[str, Any]:
        """
        Updates global advertisement settings from Admin Dashboard.
        Guarded against invalid ranges and null fields.
        """
        settings_col = db["advertisement_settings"]
        now = datetime.now(timezone.utc)
        admin_id = str(current_admin["_id"]) if current_admin else None

        updates: Dict[str, Any] = {"updated_at": now}
        if payload.ad_feed_interval is not None:
            updates["ad_feed_interval"] = max(2, min(50, payload.ad_feed_interval))
        if payload.is_ad_enabled is not None:
            updates["is_ad_enabled"] = payload.is_ad_enabled
        if "max_ads_per_page" in payload.model_fields_set:
            updates["max_ads_per_page"] = payload.max_ads_per_page
        if admin_id:
            updates["updated_by_admin_id"] = admin_id

        await settings_col.update_one({}, {"$set": updates}, upsert=True)
        self._cached_settings = None  # Invalidate cache

        fresh_doc = await settings_col.find_one({})
        raw_interval = fresh_doc.get("ad_feed_interval") if fresh_doc else 12
        raw_max = fresh_doc.get("max_ads_per_page") if fresh_doc else None
        return {
            "ad_feed_interval": max(2, min(50, int(raw_interval if raw_interval is not None else 12))),
            "is_ad_enabled": bool(fresh_doc.get("is_ad_enabled", True) if fresh_doc else True),
            "max_ads_per_page": int(raw_max) if raw_max is not None else None,
            "updated_at": fresh_doc.get("updated_at", now) if fresh_doc else now,
        }


    def compute_post_smart_score(
        self,
        post_doc: dict,
        current_user_id: Optional[str] = None,
        following_user_ids: Optional[Set[str]] = None,
        buddy_user_ids: Optional[Set[str]] = None,
        now: Optional[datetime] = None,
    ) -> float:
        """
        Computes Instagram/Facebook-style Hybrid Smart Score for a post.
        Guarded against None/null fields, negative counters, naive datetimes, and string dates.
        
        Formula:
        Score = (BaseEngagement + AffinityBonus) * TimeDecay + FreshnessBoost + PinnedBonus
        """
        if not post_doc or not isinstance(post_doc, dict):
            return 0.0

        if now is None:
            now = datetime.now(timezone.utc)

        # 1. Base Engagement Metrics (safe int conversion guarding against None or negative)
        likes_count = max(0, int(post_doc.get("likes_count") or 0))
        comments_count = max(0, int(post_doc.get("comments_count") or 0))
        shares_count = max(0, int(post_doc.get("shares_count") or 0))
        views_count = max(0, int(post_doc.get("views_count") or 0))

        # Weighting: Comments (3.0x) & Shares (5.0x) reflect deeper engagement than Likes (1.5x)
        engagement_score = (
            (likes_count * 1.5)
            + (comments_count * 3.0)
            + (shares_count * 5.0)
            + (math.log2(1 + views_count) * 0.75)
        )

        # 2. Social Graph Affinity (Creator Relationship)
        author_id = str(post_doc.get("user_id") or "")
        affinity_bonus = 0.0

        if current_user_id and author_id:
            # Own posts get a slight visibility boost in personal feed
            if author_id == current_user_id:
                affinity_bonus += 20.0
            # Followed creators receive substantial affinity weight (+45)
            if following_user_ids and author_id in following_user_ids:
                affinity_bonus += 45.0
            # Confirmed fishing buddies receive highest personal affinity (+70)
            if buddy_user_ids and author_id in buddy_user_ids:
                affinity_bonus += 70.0

        # Verified author badge signal
        author_data = post_doc.get("author")
        if isinstance(author_data, dict) and author_data.get("is_verified"):
            affinity_bonus += 10.0

        # 3. Time Decay (Exponential Half-Life curve with full datetime string & timezone safety)
        created_at_raw = post_doc.get("created_at")
        if isinstance(created_at_raw, datetime):
            created_at = created_at_raw
        elif isinstance(created_at_raw, str):
            try:
                created_at = datetime.fromisoformat(created_at_raw.replace("Z", "+00:00"))
            except Exception:
                created_at = now
        else:
            created_at = now

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        hours_old = max(0.0, (now - created_at).total_seconds() / 3600.0)

        # Standard 24h decay: Score drops smoothly as post ages
        time_decay = 1.0 / ((1.0 + (hours_old / 24.0)) ** 1.35)

        # Freshness injection: Extra boost for brand-new posts (< 4 hours old) to promote content discovery
        freshness_boost = 0.0
        if hours_old <= 2.0:
            freshness_boost = 35.0
        elif hours_old <= 6.0:
            freshness_boost = 20.0
        elif hours_old <= 12.0:
            freshness_boost = 10.0

        # 4. Pinned Post Priority
        pinned_bonus = 500.0 if bool(post_doc.get("is_pinned")) else 0.0

        # Combined composite score
        final_score = ((engagement_score + affinity_bonus) * time_decay) + freshness_boost + pinned_bonus
        return round(final_score, 4)


    async def interleave_feed_advertisements(
        self,
        db: AsyncIOMotorDatabase,
        post_items: List[dict],
        start_offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Interleaves active sponsored advertisements between regular user posts
        according to the dashboard-configured interval (e.g. after every 12 posts).
        Supports infinite scrolling and round-robin repeating like Facebook.
        """
        settings = await self.get_ad_settings(db)
        is_ad_enabled = bool(settings.get("is_ad_enabled", True))
        interval = max(2, int(settings.get("ad_feed_interval") or 12))

        if not is_ad_enabled or not post_items:
            return {
                "interleaved_items": post_items,
                "injected_advertisements": [],
                "ad_feed_interval": interval,
                "is_ad_enabled": is_ad_enabled,
                "active_advertisements": [],
            }

        max_ads = settings.get("max_ads_per_page")
        max_ads_limit = int(max_ads) if (max_ads is not None and max_ads > 0) else 999999

        from app.services.advertisement_service import advertisement_service
        active_ads = await advertisement_service.get_active_advertisements(db)

        if not active_ads:
            return {
                "interleaved_items": post_items,
                "injected_advertisements": [],
                "ad_feed_interval": interval,
                "is_ad_enabled": is_ad_enabled,
                "active_advertisements": [],
            }

        interleaved: List[dict] = []
        injected_ads: List[dict] = []
        ads_count = len(active_ads)
        injected_in_page = 0

        for idx, post in enumerate(post_items, start=1):
            interleaved.append(post)
            global_post_index = start_offset + idx

            # Milestone reached (e.g. after every 12 posts: 12, 24, 36, 48...)
            if global_post_index % interval == 0 and injected_in_page < max_ads_limit:
                milestone_number = (global_post_index // interval) - 1
                # Deterministic round-robin repeat: cycles through active ads endlessly
                selected_ad = active_ads[milestone_number % ads_count].copy()
                selected_ad["insert_after_post_index"] = global_post_index
                selected_ad["insert_after_slice_index"] = idx
                selected_ad["is_sponsored"] = True
                selected_ad["is_advertisement"] = True

                # Truly non-blocking background impression increment
                async def _inc_ad_impression(ad_oid: ObjectId):
                    try:
                        await db["advertisements"].update_one(
                            {"_id": ad_oid},
                            {"$inc": {"impressions_count": 1}}
                        )
                    except Exception:
                        pass

                try:
                    ad_obj_id = ObjectId(selected_ad["id"])
                    asyncio.create_task(_inc_ad_impression(ad_obj_id))
                except Exception:
                    pass

                injected_ads.append(selected_ad)
                interleaved.append(selected_ad)
                injected_in_page += 1

        return {
            "interleaved_items": interleaved,
            "injected_advertisements": injected_ads,
            "ad_feed_interval": interval,
            "is_ad_enabled": is_ad_enabled,
            "active_advertisements": active_ads,
        }


feed_ranking_service = FeedRankingService()
