import asyncio
import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from PIL import Image, UnidentifiedImageError

from app.models.community import PostShareModel
from app.models.post import PostAuthorSummary, PostModel
from app.services.s3_service import s3_service


def resize_image_width_1080(file_bytes: bytes, target_width: int = 1080) -> bytes:
    """
    Resizes image width to target_width (1080px) while maintaining original aspect ratio.
    """
    try:
        image = Image.open(io.BytesIO(file_bytes))
    except (UnidentifiedImageError, Exception) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image file. Could not process image: {str(e)}",
        )

    format_name = (image.format or "JPEG").upper()

    # Handle color channels
    if image.mode in ("RGBA", "P"):
        background = Image.new("RGB", image.size, (255, 255, 255))
        if image.mode == "RGBA":
            background.paste(image, mask=image.split()[3])
        else:
            background.paste(image)
        image = background
    elif image.mode != "RGB":
        image = image.convert("RGB")

    width, height = image.size

    # Calculate height maintaining original aspect ratio
    new_width = target_width
    new_height = max(1, int(height * (target_width / width)))

    resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

    output = io.BytesIO()
    output_format = "PNG" if format_name == "PNG" else "JPEG"
    resized_image.save(output, format=output_format, quality=90)
    return output.getvalue()


def parse_hashtags(hashtags_input: Optional[Any]) -> List[str]:
    """
    Parses hashtags input into a clean list of '#hashtag' strings.
    """
    if not hashtags_input:
        return []
    
    raw_list = []
    if isinstance(hashtags_input, str):
        # Split by comma or whitespace
        raw_list = [item.strip() for item in hashtags_input.replace(",", " ").split() if item.strip()]
    elif isinstance(hashtags_input, list):
        for item in hashtags_input:
            if isinstance(item, str):
                raw_list.extend([sub.strip() for sub in item.replace(",", " ").split() if sub.strip()])

    cleaned = []
    for tag in raw_list:
        if not tag.startswith("#"):
            tag = f"#{tag}"
        if tag not in cleaned:
            cleaned.append(tag)
    return cleaned


def format_post_doc(doc: dict) -> dict:
    if not doc:
        return None
    doc["id"] = str(doc.get("_id"))
    if "_id" in doc and isinstance(doc["_id"], ObjectId):
        doc["_id"] = str(doc["_id"])
    now = datetime.now(timezone.utc)
    if not doc.get("created_at"):
        doc["created_at"] = now
    if not doc.get("updated_at"):
        doc["updated_at"] = now
    raw_rc = doc.get("reaction_counts", {}) or {}
    doc["reaction_counts"] = {
        "like": max(0, int(raw_rc.get("like") or 0)),
        "love": max(0, int(raw_rc.get("love") or 0)),
        "fire": max(0, int(raw_rc.get("fire") or 0)),
        "haha": max(0, int(raw_rc.get("haha") or 0)),
    }
    doc["likes_count"] = max(0, int(doc.get("likes_count") or 0))
    doc["comments_count"] = max(0, int(doc.get("comments_count") or 0))
    doc["views_count"] = max(0, int(doc.get("views_count") or 0))
    doc["shares_count"] = max(0, int(doc.get("shares_count") or 0))
    doc["is_advertisement"] = False
    return doc


class PostService:
    _hashtag_hash_cache: Dict[str, str] = {}
    _hashtag_cache_time: Optional[datetime] = None

    async def get_author_summary(self, db: AsyncIOMotorDatabase, user_id_str: str) -> Optional[dict]:
        user_details_col = db["user_details"]
        details = await user_details_col.find_one(
            {"user_id": user_id_str},
            {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1},
        )
        if not details:
            return {
                "user_id": user_id_str,
                "full_name": None,
                "username": None,
                "profile_picture": None,
            }
        return {
            "user_id": user_id_str,
            "full_name": details.get("full_name"),
            "username": details.get("username"),
            "profile_picture": details.get("profile_picture"),
        }

    async def create_post(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        title: Optional[str] = None,
        files: Optional[List[UploadFile]] = None,
        city: Optional[str] = None,
        hashtags: Optional[Any] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]

        # Validate maximum 5 images
        valid_files = [f for f in (files or []) if f and f.filename]
        if len(valid_files) > 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 5 images allowed per post.",
            )

        clean_title = title.strip() if (title and title.strip()) else None

        if not clean_title and not valid_files:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A post must contain either a caption/title or at least one image.",
            )

        # Process and upload images to AWS S3
        image_urls: List[str] = []
        for file in valid_files:
            try:
                file_bytes = await file.read()
                processed_bytes = resize_image_width_1080(file_bytes, target_width=1080)
                filename = file.filename or "post_img.jpg"
                object_name = f"posts/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
                content_type = file.content_type or "image/jpeg"
                s3_url = s3_service.upload_file(file_bytes=processed_bytes, object_name=object_name, content_type=content_type)
                image_urls.append(s3_url)
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to process and upload image '{file.filename}': {str(e)}",
                )

        parsed_tags = parse_hashtags(hashtags)
        author_summary = await self.get_author_summary(db, user_id_str)

        new_post = PostModel(
            user_id=user_id_str,
            author=PostAuthorSummary(**author_summary) if author_summary else None,
            title=clean_title,
            images=image_urls,
            city=city.strip() if city else None,
            hashtags=parsed_tags,
        )

        post_dict = new_post.model_dump(exclude={"id"})
        result = await posts_col.insert_one(post_dict)
        post_dict["_id"] = result.inserted_id

        return format_post_doc(post_dict)

    async def get_posts(
        self,
        db: AsyncIOMotorDatabase,
        current_user: Optional[dict] = None,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        feed_type: str = "community",
        algorithm: str = "smart",
        city: Optional[str] = None,
        hashtag: Optional[str] = None,
        hashtag_id: Optional[str] = None,
        user_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Dict[str, Any]:
        import hashlib
        import re
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        follows_col = db["user_follows"]
        from app.services.community_service import community_service

        query: Dict[str, Any] = {
            "is_deleted": {"$ne": True},
        }
        current_user_id = str(current_user["_id"]) if current_user else None

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        # Fast parallel pre-fetch of user social graph & relations
        blocked_ids: List[str] = []
        blocked_ids_all: List[Any] = []
        hidden_pids: List[str] = []
        following_list: List[str] = []
        following_set: Set[str] = set()
        buddy_set: Set[str] = set()

        if current_user_id:
            from app.services.post_hide_service import post_hide_service

            async def _fetch_follows():
                try:
                    f_cursor = follows_col.find({"follower_id": current_user_id}, {"following_id": 1}).limit(1000)
                    return [doc["following_id"] async for doc in f_cursor if "following_id" in doc]
                except Exception:
                    return []

            async def _fetch_buddies():
                try:
                    b_col = db["buddies"]
                    b_cursor = b_col.find(
                        {"$or": [{"user_id": current_user_id}, {"buddy_user_id": current_user_id}]},
                        {"user_id": 1, "buddy_user_id": 1}
                    ).limit(1000)
                    b_set = set()
                    async for b_doc in b_cursor:
                        if b_doc.get("user_id") == current_user_id:
                            b_set.add(str(b_doc.get("buddy_user_id")))
                        else:
                            b_set.add(str(b_doc.get("user_id")))
                    return b_set
                except Exception:
                    return set()

            b_res, h_res, f_res, bud_res = await asyncio.gather(
                community_service.get_blocked_user_ids(db, current_user_id),
                post_hide_service.get_user_hidden_post_ids(db, current_user_id),
                _fetch_follows(),
                _fetch_buddies(),
                return_exceptions=True,
            )

            blocked_ids = b_res if isinstance(b_res, list) else []
            hidden_pids = h_res if isinstance(h_res, list) else []
            following_list = f_res if isinstance(f_res, list) else []
            following_set = set(following_list)
            buddy_set = bud_res if isinstance(bud_res, set) else set()

            if blocked_ids:
                blocked_ids_all = list(blocked_ids) + [ObjectId(b) for b in blocked_ids if ObjectId.is_valid(b)]

        # Handle feed_type: 'following' vs 'community'
        if feed_type == "following":
            if not current_user_id:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}

            allowed_following_ids = [
                uid for uid in following_list
                if uid not in blocked_ids and (not ObjectId.is_valid(uid) or ObjectId(uid) not in blocked_ids_all)
            ]
            if not allowed_following_ids:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}

            allowed_following_all = list(allowed_following_ids) + [ObjectId(uid) for uid in allowed_following_ids if ObjectId.is_valid(uid)]
            query["user_id"] = {"$in": allowed_following_all}
            query["is_hidden"] = {"$ne": True}
        else:
            # 'community' feed: exclude posts from blocked users across user_id and author.user_id
            if blocked_ids_all:
                query["user_id"] = {"$nin": blocked_ids_all}
                query["author.user_id"] = {"$nin": blocked_ids_all}

            # Hidden posts rule: ONLY author who posted can see it in their feed
            if not user_id:
                if current_user_id:
                    query["$or"] = [{"is_hidden": {"$ne": True}}, {"user_id": current_user_id}]
                else:
                    query["is_hidden"] = {"$ne": True}

        # User-specific hidden posts exclusion (hidden from caller's timeline only, does not affect admin)
        if current_user_id and not user_id and hidden_pids:
            hidden_obj_ids = [ObjectId(p) for p in hidden_pids if ObjectId.is_valid(p)]
            if hidden_obj_ids:
                query["_id"] = {"$nin": hidden_obj_ids}

        # Specific user_id filter if provided (e.g. Profile posts)
        if user_id:
            uid = user_id.strip()
            if current_user_id and (uid in blocked_ids or (ObjectId.is_valid(uid) and ObjectId(uid) in blocked_ids_all)):
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}
            if feed_type == "following" and "user_id" in query and isinstance(query["user_id"], dict) and "$in" in query["user_id"]:
                if uid not in query["user_id"]["$in"]:
                    return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}
            query["user_id"] = uid
            if not current_user_id or current_user_id != uid:
                query["is_hidden"] = {"$ne": True}

        if city:
            query["city"] = {"$regex": f"^{re.escape(city.strip())}$", "$options": "i"}

        # Handle hashtag_id or hashtag filter with memory cache
        target_hashtag = None
        target_hid = None
        if hashtag_id and hashtag_id.strip():
            target_hid = hashtag_id.strip().lower()
        elif hashtag and hashtag.strip():
            h_str = hashtag.strip()
            if len(h_str) == 24 and all(c in "0123456789abcdefABCDEF" for c in h_str):
                target_hid = h_str.lower()
            else:
                target_hashtag = h_str if h_str.startswith("#") else f"#{h_str}"

        if target_hid:
            now_dt = datetime.now(timezone.utc)
            if (
                self._hashtag_hash_cache
                and self._hashtag_cache_time
                and (now_dt - self._hashtag_cache_time).total_seconds() < 300
            ):
                target_hashtag = self._hashtag_hash_cache.get(target_hid)
            else:
                all_tags = await posts_col.distinct("hashtags")
                new_cache = {}
                for t in all_tags:
                    if t:
                        h_hash = hashlib.md5(t.lower().strip().encode("utf-8")).hexdigest()[:24]
                        new_cache[h_hash] = t
                self._hashtag_hash_cache = new_cache
                self._hashtag_cache_time = now_dt
                target_hashtag = self._hashtag_hash_cache.get(target_hid)

            if not target_hashtag:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}

        if target_hashtag:
            query["hashtags"] = {"$regex": f"^{re.escape(target_hashtag)}$", "$options": "i"}

        if search and search.strip():
            s_term = search.strip()
            s_regex = {"$regex": re.escape(s_term), "$options": "i"}
            search_clause = {
                "$or": [
                    {"title": s_regex},
                    {"city": s_regex},
                    {"hashtags": s_regex},
                    {"author.username": s_regex},
                    {"author.full_name": s_regex},
                ]
            }
            if "$or" in query or "$in" in query or "$nin" in query:
                existing_query = dict(query)
                query = {"$and": [existing_query, search_clause]}
            else:
                query.update(search_clause)

        selected_algorithm = (algorithm or "smart").strip().lower()

        async def _fetch_feed_docs():
            if selected_algorithm == "smart":
                cursor = posts_col.find(query).sort("created_at", -1).limit(max(300, skip + size * 3))
                return [doc async for doc in cursor]
            else:
                cursor = posts_col.find(query).sort("created_at", -1).skip(skip).limit(size)
                return [doc async for doc in cursor]

        # Execute count_documents and post candidate retrieval concurrently
        total, raw_feed_docs = await asyncio.gather(
            posts_col.count_documents(query),
            _fetch_feed_docs(),
        )

        from app.services.feed_ranking_service import feed_ranking_service

        if selected_algorithm == "smart":
            now_utc = datetime.now(timezone.utc)
            scored_candidates = []
            for doc in raw_feed_docs:
                score = feed_ranking_service.compute_post_smart_score(
                    post_doc=doc,
                    current_user_id=current_user_id,
                    following_user_ids=following_set,
                    buddy_user_ids=buddy_set,
                    now=now_utc,
                )
                scored_candidates.append((score, doc))

            scored_candidates.sort(
                key=lambda x: (
                    x[0],
                    (x[1].get("created_at") or now_utc).timestamp() if hasattr(x[1].get("created_at"), "timestamp") else 0
                ),
                reverse=True
            )

            paged_docs = [item[1] for item in scored_candidates[skip : skip + size]]
        else:
            paged_docs = raw_feed_docs

        # High-performance batch decoration (Eliminating N+1 queries)
        items = []
        post_ids = [str(doc["_id"]) for doc in paged_docs if "_id" in doc]

        liked_map: Dict[str, str] = {}
        saved_set: Set[str] = set()
        shared_set: Set[str] = set()
        hidden_set: Set[str] = set()

        if current_user_id and post_ids:
            likes_task = likes_col.find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1, "reaction_type": 1},
            ).to_list(length=len(post_ids))

            saved_task = db["saved_posts"].find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1}
            ).to_list(length=len(post_ids))

            shares_task = db["post_shares"].find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1}
            ).to_list(length=len(post_ids))

            hidden_task = db["user_hidden_posts"].find(
                {"post_id": {"$in": post_ids}, "user_id": current_user_id},
                {"post_id": 1}
            ).to_list(length=len(post_ids))

            likes_docs, saved_docs, shared_docs, hidden_docs = await asyncio.gather(
                likes_task, saved_task, shares_task, hidden_task
            )

            liked_map = {d["post_id"]: d.get("reaction_type", "like") for d in likes_docs if "post_id" in d}
            saved_set = {str(d["post_id"]) for d in saved_docs if "post_id" in d}
            shared_set = {str(d["post_id"]) for d in shared_docs if "post_id" in d}
            hidden_set = {str(d["post_id"]) for d in hidden_docs if "post_id" in d}

        # Batch fetch fresh author details for posts
        user_ids = list({doc.get("user_id") for doc in paged_docs if doc.get("user_id")})
        author_map = {}
        if user_ids:
            details_docs = await db["user_details"].find(
                {"user_id": {"$in": user_ids}},
                {"user_id": 1, "full_name": 1, "username": 1, "profile_picture": 1},
            ).to_list(length=len(user_ids))
            for ud in details_docs:
                u_id = ud.get("user_id")
                username = ud.get("username", "")
                author_map[u_id] = {
                    "user_id": u_id,
                    "full_name": ud.get("full_name"),
                    "username": username or None,
                    "profile_picture": ud.get("profile_picture"),
                }

        for doc in paged_docs:
            formatted = format_post_doc(doc)
            post_uid = formatted.get("user_id")
            if post_uid in author_map:
                formatted["author"] = author_map[post_uid]
            post_id = formatted["id"]
            if current_user_id:
                formatted["is_liked"] = post_id in liked_map
                formatted["user_reaction"] = liked_map.get(post_id)
                formatted["is_saved"] = post_id in saved_set
                formatted["is_shared"] = post_id in shared_set
                formatted["is_hidden_by_me"] = post_id in hidden_set
            else:
                formatted["is_liked"] = False
                formatted["is_saved"] = False
                formatted["is_shared"] = False
                formatted["is_hidden_by_me"] = False
                formatted["user_reaction"] = None
            items.append(formatted)

        # Interleave active sponsored advertisements according to dashboard-configured interval
        ad_injection_result = await feed_ranking_service.interleave_feed_advertisements(
            db=db,
            post_items=items,
            start_offset=skip,
        )

        is_ad_enabled = ad_injection_result.get("is_ad_enabled", True)
        active_ads = ad_injection_result.get("active_advertisements") or []
        if is_ad_enabled and active_ads:
            import random
            random_ad = random.choice(active_ads)
        else:
            random_ad = None

        has_more = (skip + len(items)) < total
        return {
            "items": ad_injection_result.get("interleaved_items", items),
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "advertisement": random_ad,
            "injected_advertisements": ad_injection_result.get("injected_advertisements", []),
            "ad_feed_interval": ad_injection_result.get("ad_feed_interval", 12),
            "algorithm_used": selected_algorithm if selected_algorithm in ["smart", "latest"] else "smart",
        }


    async def get_post_by_id(self, db: AsyncIOMotorDatabase, post_id: str, current_user: Optional[dict] = None) -> Dict[str, Any]:
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        from app.services.community_service import community_service

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id})
        if not post or post.get("is_deleted"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found or has been removed.",
            )

        current_user_id = str(current_user["_id"]) if current_user else None
        if post.get("is_hidden") and (not current_user_id or current_user_id != str(post.get("user_id"))):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post is not available.",
            )

        if current_user_id and await community_service.is_blocked_between(db, current_user_id, post.get("user_id")):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view this post because a user block is active.",
            )

        # Increment views count
        await posts_col.update_one({"_id": obj_id}, {"$inc": {"views_count": 1}})
        post["views_count"] = post.get("views_count", 0) + 1

        formatted = format_post_doc(post)
        author_summary = await self.get_author_summary(db, post.get("user_id"))
        if author_summary:
            formatted["author"] = author_summary
        if current_user_id:
            likes_task = likes_col.find_one({"post_id": post_id, "user_id": current_user_id}, {"reaction_type": 1})
            saved_task = db["saved_posts"].find_one({"post_id": post_id, "user_id": current_user_id}, {"_id": 1})
            shares_task = db["post_shares"].find_one({"post_id": post_id, "user_id": current_user_id}, {"_id": 1})
            hidden_task = db["user_hidden_posts"].find_one({"post_id": post_id, "user_id": current_user_id}, {"_id": 1})

            liked, saved_doc, shared_doc, hidden_doc = await asyncio.gather(
                likes_task, saved_task, shares_task, hidden_task
            )

            if liked:
                formatted["is_liked"] = True
                formatted["user_reaction"] = liked.get("reaction_type", "like")
            else:
                formatted["is_liked"] = False
                formatted["user_reaction"] = None

            formatted["is_saved"] = saved_doc is not None
            formatted["is_shared"] = shared_doc is not None
            formatted["is_hidden_by_me"] = hidden_doc is not None
        else:
            formatted["is_liked"] = False
            formatted["is_saved"] = False
            formatted["is_shared"] = False
            formatted["is_hidden_by_me"] = False
            formatted["user_reaction"] = None

        return formatted

    async def update_post(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        post_id: str,
        title: Optional[str] = None,
        city: Optional[str] = None,
        hashtags: Optional[Any] = None,
        files: Optional[List[UploadFile]] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        existing_post = await posts_col.find_one({"_id": obj_id})
        if not existing_post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Check authorization (only author can update post)
        if existing_post.get("user_id") != user_id_str and user.get("role") != "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to update this post.",
            )

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}

        if title is not None and title.strip():
            update_fields["title"] = title.strip()
        if city is not None:
            update_fields["city"] = city.strip() if city else None
        if hashtags is not None:
            update_fields["hashtags"] = parse_hashtags(hashtags)

        # Process new images if provided
        valid_files = [f for f in (files or []) if f and f.filename]
        if valid_files:
            if len(valid_files) > 5:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Maximum 5 images allowed per post.",
                )
            new_image_urls: List[str] = []
            for file in valid_files:
                file_bytes = await file.read()
                processed_bytes = resize_image_width_1080(file_bytes, target_width=1080)
                filename = file.filename or "post_img.jpg"
                object_name = f"posts/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
                content_type = file.content_type or "image/jpeg"
                s3_url = s3_service.upload_file(file_bytes=processed_bytes, object_name=object_name, content_type=content_type)
                new_image_urls.append(s3_url)
            update_fields["images"] = new_image_urls

        await posts_col.update_one({"_id": obj_id}, {"$set": update_fields})
        existing_post.update(update_fields)
        author_summary = await self.get_author_summary(db, user_id_str)
        if author_summary:
            existing_post["author"] = author_summary

        return format_post_doc(existing_post)

    async def patch_post(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        post_id: str,
        title: Optional[str] = None,
        city: Optional[str] = None,
        hashtags: Optional[Any] = None,
        images: Optional[List[str]] = None,
        files: Optional[List[UploadFile]] = None,
        is_pinned: Optional[bool] = None,
        is_archived: Optional[bool] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        existing_post = await posts_col.find_one({"_id": obj_id})
        if not existing_post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Check authorization (only author or admin can update post)
        if existing_post.get("user_id") != user_id_str and user.get("role") != "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to update this post.",
            )

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}

        # Image management:
        # 1. If 'images' is explicitly provided:
        #    - If it's a JSON array or comma-separated list of URLs, those URLs are retained/reordered.
        #    - If it's empty array ('[]'), all prior images are cleared.
        #    - If new 'files' are also uploaded, they are merged with the retained images.
        # 2. If 'images' is omitted (None or "") and new 'files' are uploaded:
        #    - The new uploaded files become the post's images (replacing existing images, like POST/PUT).
        # 3. If neither 'images' nor 'files' is provided:
        #    - The post's existing images are preserved unchanged.
        current_images = list(existing_post.get("images") or [])
        images_specified = False
        retained_images: List[str] = []

        if images is not None:
            if isinstance(images, str):
                s = images.strip()
                if s == "[]":
                    images_specified = True
                    retained_images = []
                elif s:
                    images_specified = True
                    import json
                    try:
                        loaded = json.loads(s)
                        if isinstance(loaded, list):
                            retained_images = [str(x) for x in loaded if x]
                        else:
                            retained_images = [s]
                    except Exception:
                        retained_images = [x.strip() for x in s.split(",") if x.strip()]
                # If s is empty string "", we treat it as not specified (e.g. empty form input in Swagger UI)
            elif isinstance(images, list):
                images_specified = True
                retained_images = [str(x) for x in images if x]

        valid_files = [f for f in (files or []) if f and f.filename]

        if images_specified:
            base_images = retained_images
        elif valid_files:
            # If files are uploaded without specifying retained images, new files replace existing images
            base_images = []
        else:
            # Neither files nor images provided -> preserve existing images
            base_images = current_images

        if len(base_images) + len(valid_files) > 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum 5 images allowed per post. Retained images ({len(base_images)}) + new uploads ({len(valid_files)}) exceeds 5.",
            )

        new_image_urls: List[str] = []
        if valid_files:
            for file in valid_files:
                try:
                    file_bytes = await file.read()
                    processed_bytes = resize_image_width_1080(file_bytes, target_width=1080)
                    filename = file.filename or "post_img.jpg"
                    object_name = f"posts/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
                    content_type = file.content_type or "image/jpeg"
                    s3_url = s3_service.upload_file(file_bytes=processed_bytes, object_name=object_name, content_type=content_type)
                    new_image_urls.append(s3_url)
                except HTTPException:
                    raise
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Failed to process and upload image '{file.filename}': {str(e)}",
                    )

        final_images = base_images + new_image_urls
        if images_specified or valid_files:
            update_fields["images"] = final_images

        # Title management
        final_title = existing_post.get("title")
        if title is not None:
            clean_title = title.strip() if title.strip() else None
            update_fields["title"] = clean_title
            final_title = clean_title

        # Validate that post contains either a title/caption or at least one image
        if not final_title and not final_images:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A post must contain either a caption/title or at least one image.",
            )

        if city is not None:
            update_fields["city"] = city.strip() if city.strip() else None

        if hashtags is not None:
            update_fields["hashtags"] = parse_hashtags(hashtags)

        if is_pinned is not None:
            update_fields["is_pinned"] = bool(is_pinned)

        if is_archived is not None:
            update_fields["is_archived"] = bool(is_archived)

        await posts_col.update_one({"_id": obj_id}, {"$set": update_fields})
        existing_post.update(update_fields)
        author_summary = await self.get_author_summary(db, user_id_str)
        if author_summary:
            existing_post["author"] = author_summary

        return format_post_doc(existing_post)

    async def delete_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str) -> Dict[str, str]:
        from urllib.parse import urlparse
        user_id_str = str(user["_id"])
        posts_col = db["posts"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        existing_post = await posts_col.find_one({"_id": obj_id})
        if not existing_post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        # Check authorization (only author or admin can delete post)
        if existing_post.get("user_id") != user_id_str and user.get("role") != "Admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to delete this post.",
            )

        target_ids = [post_id, obj_id, str(obj_id)]

        # 1. Collect all comment IDs belonging to this post
        comments_cursor = db["post_comments"].find({"post_id": {"$in": target_ids}}, {"_id": 1}).limit(5000)
        comment_ids_list = [str(c["_id"]) async for c in comments_cursor]

        # 2. Delete all notifications associated with this post and its comments
        notif_query: Dict[str, Any] = {
            "$or": [
                {"target_id": {"$in": target_ids}},
            ]
        }
        if comment_ids_list:
            notif_query["$or"].extend([
                {"comment_id": {"$in": comment_ids_list}},
                {"target_id": {"$in": comment_ids_list}},
            ])
        try:
            await db["user_notifications"].delete_many(notif_query)
        except Exception:
            pass

        # 3. Commit database deletion first
        await posts_col.delete_one({"_id": obj_id})
        await db["post_likes"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_comments"].delete_many({"post_id": {"$in": target_ids}})
        if len(comment_ids_list) > 500:
            await db["comment_reactions"].delete_many({"post_id": {"$in": target_ids}})
            for i in range(0, len(comment_ids_list), 500):
                sub_chunk = comment_ids_list[i : i + 500]
                await db["comment_reactions"].delete_many({"comment_id": {"$in": sub_chunk}})
        else:
            await db["comment_reactions"].delete_many({"$or": [{"post_id": {"$in": target_ids}}, {"comment_id": {"$in": comment_ids_list}}]})
        await db["saved_posts"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_shares"].delete_many({"post_id": {"$in": target_ids}})
        await db["user_hidden_posts"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_reports"].delete_many({"post_id": {"$in": target_ids}})

        # 4. Safely delete uploaded images from AWS S3 after database deletion succeeds
        post_images = existing_post.get("images") or []
        for img_url in post_images:
            if img_url and isinstance(img_url, str):
                try:
                    parsed_path = urlparse(img_url).path.lstrip("/")
                    if parsed_path:
                        s3_service.delete_file(parsed_path)
                except Exception:
                    pass

        return {"message": "Post deleted successfully."}

    async def get_trending_hashtags(self, db: AsyncIOMotorDatabase, limit: int = 10) -> Dict[str, Any]:
        import hashlib
        posts_col = db["posts"]
        user_details_col = db["user_details"]
        users_col = db["users"]

        pipeline = [
            {"$match": {"hashtags": {"$exists": True, "$ne": []}}},
            {"$unwind": "$hashtags"},
            {
                "$group": {
                    "_id": "$hashtags",
                    "posts_count": {"$sum": 1},
                    "user_ids": {"$addToSet": "$user_id"},
                }
            },
            {"$sort": {"posts_count": -1}},
            {"$limit": limit},
            {
                "$project": {
                    "_id": 1,
                    "posts_count": 1,
                    "user_ids": {"$slice": ["$user_ids", 5]},
                }
            },
        ]

        results = await posts_col.aggregate(pipeline).to_list(length=limit)

        items = []
        for doc in results:
            tag_name = str(doc["_id"])
            posts_count = doc["posts_count"]
            user_ids = doc.get("user_ids", [])

            # Generate deterministic 24-char hex ID for hashtag
            tag_id = hashlib.md5(tag_name.lower().strip().encode("utf-8")).hexdigest()[:24]

            # Fetch creator profile details for user_ids
            creators = []
            if user_ids:
                details_cursor = user_details_col.find({"user_id": {"$in": user_ids}})
                found_user_ids = set()
                async for u_detail in details_cursor:
                    u_id = u_detail.get("user_id")
                    found_user_ids.add(u_id)
                    username = u_detail.get("username", "")
                    creators.append({
                        "user_id": u_id,
                        "full_name": u_detail.get("full_name"),
                        "username": username or f"user_{u_id[:6]}",
                        "profile_picture": u_detail.get("profile_picture"),
                    })

                # Fallback for users without user_details
                missing_user_ids = [uid for uid in user_ids if uid not in found_user_ids]
                for m_id in missing_user_ids:
                    try:
                        u_doc = await users_col.find_one({"_id": ObjectId(m_id)})
                        if u_doc:
                            email_name = u_doc.get("email", "").split("@")[0]
                            creators.append({
                                "user_id": m_id,
                                "full_name": email_name,
                                "username": email_name,
                                "profile_picture": None,
                            })
                    except Exception:
                        pass

            items.append({
                "id": tag_id,
                "name": tag_name,
                "posts_count": posts_count,
                "creators": creators,
            })

        return {
            "items": items,
            "total": len(items),
        }

    async def share_post(self, db: AsyncIOMotorDatabase, user: dict, post_id: str, base_url: str) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        posts_col = db["posts"]
        shares_col = db["post_shares"]

        try:
            obj_id = ObjectId(post_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid post ID format.",
            )

        post = await posts_col.find_one({"_id": obj_id, "is_deleted": {"$ne": True}})
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found or has been removed.",
            )

        # Check if user has already shared this post (strictly 1 share per user per post)
        existing_share = await shares_col.find_one({"post_id": post_id, "user_id": user_id_str})
        already_shared = existing_share is not None

        if not existing_share:
            new_share = PostShareModel(post_id=post_id, user_id=user_id_str)
            await shares_col.insert_one(new_share.model_dump(exclude={"id"}))

        # Recompute exact unique shares count from post_shares collection
        unique_shares = await shares_col.count_documents({"post_id": post_id})
        await posts_col.update_one({"_id": obj_id}, {"$set": {"shares_count": unique_shares}})

        share_url = f"{base_url}/api/v1/posts/{post_id}"
        post_title = post.get("title", "Community Post")

        return {
            "post_id": post_id,
            "share_url": share_url,
            "shares_count": unique_shares,
            "title": post_title,
            "message": f"Check out this community post on Marine Social Navigation: '{post_title}'",
            "already_shared": already_shared,
        }


post_service = PostService()
