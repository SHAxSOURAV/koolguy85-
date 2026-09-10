import io
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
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
    return doc


class PostService:
    async def get_author_summary(self, db: AsyncIOMotorDatabase, user_id_str: str) -> Optional[dict]:
        user_details_col = db["user_details"]
        details = await user_details_col.find_one({"user_id": user_id_str})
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
        blocked_ids: List[str] = []

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        blocked_ids_all: List[Any] = []
        if current_user_id:
            blocked_ids = await community_service.get_blocked_user_ids(db, current_user_id)
            if blocked_ids:
                blocked_ids_all = list(blocked_ids) + [ObjectId(b) for b in blocked_ids if ObjectId.is_valid(b)]

        # Handle feed_type: 'following' vs 'community'
        if feed_type == "following":
            if not current_user_id:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}

            cursor = follows_col.find({"follower_id": current_user_id})
            following_ids = [doc["following_id"] async for doc in cursor]

            allowed_following_ids = [
                uid for uid in following_ids
                if uid not in blocked_ids and (not ObjectId.is_valid(uid) or ObjectId(uid) not in blocked_ids_all)
            ]
            if not allowed_following_ids:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}

            allowed_following_all = list(allowed_following_ids) + [ObjectId(uid) for uid in allowed_following_ids if ObjectId.is_valid(uid)]
            query["user_id"] = {"$in": allowed_following_all}
            # In following feed, only show non-hidden posts
            query["is_hidden"] = {"$ne": True}
        else:
            # 'community' feed: exclude posts from blocked users across user_id and author.user_id
            if blocked_ids_all:
                query["user_id"] = {"$nin": blocked_ids_all}
                query["author.user_id"] = {"$nin": blocked_ids_all}

            # Hidden posts rule: ONLY author who posted can see it in their feed
            if not user_id:
                if current_user_id:
                    # In general feed: show non-hidden posts OR posts created by current user
                    query["$or"] = [{"is_hidden": {"$ne": True}}, {"user_id": current_user_id}]
                else:
                    query["is_hidden"] = {"$ne": True}

        # User-specific hidden posts exclusion (hidden from caller's timeline only, does not affect admin)
        if current_user_id and not user_id:
            from app.services.post_hide_service import post_hide_service
            hidden_pids = await post_hide_service.get_user_hidden_post_ids(db, current_user_id)
            if hidden_pids:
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
            # If viewing someone else's profile, hide hidden posts
            if not current_user_id or current_user_id != uid:
                query["is_hidden"] = {"$ne": True}

        if city:
            query["city"] = {"$regex": f"^{re.escape(city.strip())}$", "$options": "i"}

        # Handle hashtag_id or hashtag filter
        target_hashtag = None
        if hashtag_id and hashtag_id.strip():
            target_hid = hashtag_id.strip().lower()
            all_tags = await posts_col.distinct("hashtags")
            for t in all_tags:
                if t and hashlib.md5(t.lower().strip().encode("utf-8")).hexdigest()[:24] == target_hid:
                    target_hashtag = t
                    break
            if not target_hashtag:
                return {"items": [], "total": 0, "page": page, "size": size, "offset": skip, "has_more": False}
        elif hashtag and hashtag.strip():
            h_str = hashtag.strip()
            if len(h_str) == 24 and all(c in "0123456789abcdefABCDEF" for c in h_str):
                target_hid = h_str.lower()
                all_tags = await posts_col.distinct("hashtags")
                for t in all_tags:
                    if t and hashlib.md5(t.lower().strip().encode("utf-8")).hexdigest()[:24] == target_hid:
                        target_hashtag = t
                        break
            if not target_hashtag:
                target_hashtag = h_str if h_str.startswith("#") else f"#{h_str}"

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
                # Combine safely with existing filters
                existing_query = dict(query)
                query = {"$and": [existing_query, search_clause]}
            else:
                query.update(search_clause)

        # Fetch social graph sets for Smart Affinity scoring
        following_set: Set[str] = set()
        buddy_set: Set[str] = set()
        if current_user_id:
            try:
                following_docs = follows_col.find({"follower_id": current_user_id}, {"following_id": 1})
                following_set = {doc["following_id"] async for doc in following_docs if "following_id" in doc}

                buddies_col = db["buddies"]
                buddy_docs = buddies_col.find(
                    {"$or": [{"user_id": current_user_id}, {"buddy_user_id": current_user_id}]},
                    {"user_id": 1, "buddy_user_id": 1}
                )
                async for b_doc in buddy_docs:
                    if b_doc.get("user_id") == current_user_id:
                        buddy_set.add(str(b_doc.get("buddy_user_id")))
                    else:
                        buddy_set.add(str(b_doc.get("user_id")))
            except Exception:
                pass

        total = await posts_col.count_documents(query)
        selected_algorithm = (algorithm or "smart").strip().lower()

        from app.services.feed_ranking_service import feed_ranking_service

        if selected_algorithm == "smart":
            # Smart Feed: Pull candidate pool within time/engagement bounds, rank using Multi-Factor scoring
            # For large collections, retrieve candidate window up to 300 newest active posts for instant responsiveness
            candidate_cursor = posts_col.find(query).sort("created_at", -1).limit(max(300, skip + size * 3))
            candidate_docs = [doc async for doc in candidate_cursor]

            now_utc = datetime.now(timezone.utc)
            scored_candidates = []
            for doc in candidate_docs:
                score = feed_ranking_service.compute_post_smart_score(
                    post_doc=doc,
                    current_user_id=current_user_id,
                    following_user_ids=following_set,
                    buddy_user_ids=buddy_set,
                    now=now_utc,
                )
                scored_candidates.append((score, doc))

            # Sort candidate pool descending by smart score, then by created_at
            scored_candidates.sort(
                key=lambda x: (
                    x[0],
                    (x[1].get("created_at") or now_utc).timestamp() if hasattr(x[1].get("created_at"), "timestamp") else 0
                ),
                reverse=True
            )

            paged_docs = [item[1] for item in scored_candidates[skip : skip + size]]
        else:
            # Chronological Latest Feed
            cursor = posts_col.find(query).sort("created_at", -1).skip(skip).limit(size)
            paged_docs = [doc async for doc in cursor]

        items = []
        for doc in paged_docs:
            formatted = format_post_doc(doc)
            post_id = formatted["id"]
            if current_user_id:
                liked = await likes_col.find_one({"post_id": post_id, "user_id": current_user_id})
                if liked:
                    formatted["is_liked"] = True
                    formatted["user_reaction"] = liked.get("reaction_type", "like")
                else:
                    formatted["is_liked"] = False
                    formatted["user_reaction"] = None

                saved_doc = await db["saved_posts"].find_one({"post_id": post_id, "user_id": current_user_id})
                formatted["is_saved"] = saved_doc is not None

                shared_doc = await db["post_shares"].find_one({"post_id": post_id, "user_id": current_user_id})
                formatted["is_shared"] = shared_doc is not None

                hidden_doc = await db["user_hidden_posts"].find_one({"post_id": post_id, "user_id": current_user_id})
                formatted["is_hidden_by_me"] = hidden_doc is not None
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

        from app.services.advertisement_service import advertisement_service
        random_ad = await advertisement_service.get_random_active_advertisement(db)

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
            "advertisement": random_ad,
            "injected_advertisements": ad_injection_result.get("injected_advertisements", []),
            "ad_feed_interval": ad_injection_result.get("ad_feed_interval", 5),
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
        if current_user_id:
            liked = await likes_col.find_one({"post_id": post_id, "user_id": current_user_id})
            if liked:
                formatted["is_liked"] = True
                formatted["user_reaction"] = liked.get("reaction_type", "like")
            else:
                formatted["is_liked"] = False
                formatted["user_reaction"] = None

            saved_doc = await db["saved_posts"].find_one({"post_id": post_id, "user_id": current_user_id})
            formatted["is_saved"] = saved_doc is not None

            shared_doc = await db["post_shares"].find_one({"post_id": post_id, "user_id": current_user_id})
            formatted["is_shared"] = shared_doc is not None

            hidden_doc = await db["user_hidden_posts"].find_one({"post_id": post_id, "user_id": current_user_id})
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
        # If 'images' is explicitly provided, it specifies the retained/reordered existing images.
        # Otherwise, existing images are preserved.
        current_images = list(existing_post.get("images") or [])
        retained_images = current_images if images is None else list(images)

        valid_files = [f for f in (files or []) if f and f.filename]
        if len(retained_images) + len(valid_files) > 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Maximum 5 images allowed per post. Current retained ({len(retained_images)}) + new ({len(valid_files)}) exceeds 5.",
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

        final_images = retained_images + new_image_urls
        if images is not None or valid_files:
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
        comments_cursor = db["post_comments"].find({"post_id": {"$in": target_ids}}, {"_id": 1})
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

        # 3. Delete uploaded images from AWS S3
        post_images = existing_post.get("images") or []
        for img_url in post_images:
            if img_url and isinstance(img_url, str):
                try:
                    parsed_path = urlparse(img_url).path.lstrip("/")
                    if parsed_path:
                        s3_service.delete_file(parsed_path)
                except Exception:
                    pass

        # 4. Cascade delete all sub-resources
        await posts_col.delete_one({"_id": obj_id})
        await db["post_likes"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_comments"].delete_many({"post_id": {"$in": target_ids}})
        await db["saved_posts"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_shares"].delete_many({"post_id": {"$in": target_ids}})
        await db["user_hidden_posts"].delete_many({"post_id": {"$in": target_ids}})
        await db["post_reports"].delete_many({"post_id": {"$in": target_ids}})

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
                    if username and not username.startswith("@"):
                        username = f"@{username}"
                    creators.append({
                        "user_id": u_id,
                        "full_name": u_detail.get("full_name"),
                        "username": username or f"@user_{u_id[:6]}",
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
                                "username": f"@{email_name}",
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
            "message": f"Check out this community post on KoolGuy85: '{post_title}'",
            "already_shared": already_shared,
        }


post_service = PostService()
