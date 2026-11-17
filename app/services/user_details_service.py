import asyncio
import io
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import UploadFile, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from PIL import Image, UnidentifiedImageError

from app.models.user_details import UserDetailsModel, ExperienceLabel
from app.services.s3_service import s3_service
from app.services.admin_notification_service import admin_notification_service


def parse_favorite_fishing(favorite_fishing_input: Optional[Any]) -> List[str]:
    """
    Parses favorite_fishing input (Python list, JSON string, or comma-separated string) into a list of strings.
    """
    if not favorite_fishing_input:
        return []

    if isinstance(favorite_fishing_input, str):
        s = favorite_fishing_input.strip()
        if not s:
            return []
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except Exception:
                pass
        return [item.strip() for item in s.split(",") if item.strip()]

    if isinstance(favorite_fishing_input, list):
        result = []
        for item in favorite_fishing_input:
            if isinstance(item, str):
                s = item.strip()
                if s.startswith("[") and s.endswith("]"):
                    try:
                        parsed = json.loads(s)
                        if isinstance(parsed, list):
                            result.extend([str(sub).strip() for sub in parsed if str(sub).strip()])
                            continue
                    except Exception:
                        pass
                result.extend([sub.strip() for sub in s.split(",") if sub.strip()])
            elif item is not None:
                result.append(str(item).strip())
        return result

    return []


def process_and_resize_image(file_bytes: bytes, target_size: int = 1080) -> bytes:
    """
    Center-crops an image to 1:1 aspect ratio and resizes it to target_size x target_size (1080x1080).
    """
    try:
        image = Image.open(io.BytesIO(file_bytes))
    except (UnidentifiedImageError, Exception) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image file. Could not process image: {str(e)}",
        )

    format_name = (image.format or "JPEG").upper()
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
    min_dim = min(width, height)
    left = (width - min_dim) // 2
    top = (height - min_dim) // 2
    right = left + min_dim
    bottom = top + min_dim

    cropped_image = image.crop((left, top, right, bottom))
    resized_image = cropped_image.resize((target_size, target_size), Image.Resampling.LANCZOS)

    output = io.BytesIO()
    output_format = "PNG" if format_name == "PNG" else "JPEG"
    resized_image.save(output, format=output_format, quality=90)
    return output.getvalue()


def format_details_doc(doc: dict) -> dict:
    if not doc:
        return None
    if "_id" in doc and isinstance(doc["_id"], ObjectId):
        doc["_id"] = str(doc["_id"])
    now = datetime.now(timezone.utc)
    if not doc.get("created_at"):
        doc["created_at"] = now
    if not doc.get("updated_at"):
        doc["updated_at"] = now
    if "favorite_fishing" not in doc or doc["favorite_fishing"] is None:
        doc["favorite_fishing"] = []
    if "followers_count" not in doc:
        doc["followers_count"] = 0
    if "total_reactions_count" not in doc:
        doc["total_reactions_count"] = 0
    if "total_reaction_count" not in doc:
        doc["total_reaction_count"] = doc["total_reactions_count"]
    if "unread_conversations_count" not in doc:
        doc["unread_conversations_count"] = 0
    if not doc.get("timezone"):
        doc["timezone"] = "UTC"
    if "subscription" not in doc or not doc.get("subscription"):
        doc["subscription"] = {
            "is_active": False,
            "status": "none",
            "tier": None,
            "days_remaining": None,
            "expires_at": None,
        }
    return doc


class UserDetailsService:
    async def create_user_details(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        file: UploadFile,
        full_name: str,
        username: str,
        city: str,
        state: str,
        experience_label: ExperienceLabel,
        favorite_fishing: Optional[Any] = None,
        phone_number: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]
        users_col = db["users"]

        username = username.strip()
        if not username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username cannot be empty.",
            )
        if len(username) > 24:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username cannot exceed 24 characters.",
            )

        # Check username uniqueness across all users (exact match: "Check Done" != "check done")
        existing_username = await user_details_col.find_one({"username": username})
        if existing_username and str(existing_username.get("user_id")) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{username}' is already taken. Please choose another username.",
            )

        # Upload profile picture to AWS S3 (Center cropped 1:1 and resized to 1080x1080)
        try:
            file_bytes = await file.read()
            processed_bytes = process_and_resize_image(file_bytes, target_size=1080)
            filename = file.filename or "profile.jpg"
            object_name = f"profile_pictures/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            s3_url = s3_service.upload_file(file_bytes=processed_bytes, object_name=object_name, content_type=content_type)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload profile picture: {str(e)}",
            )

        now = datetime.now(timezone.utc)
        existing_details = await user_details_col.find_one({"user_id": user_id_str})

        favorite_fishing_list = parse_favorite_fishing(favorite_fishing)

        user_tz = user.get("timezone") or "UTC"

        if existing_details:
            # Update existing user details
            update_data = {
                "profile_picture": s3_url,
                "full_name": full_name,
                "username": username,
                "city": city,
                "state": state,
                "experience_label": experience_label.value if isinstance(experience_label, ExperienceLabel) else experience_label,
                "favorite_fishing": favorite_fishing_list,
                "phone_number": phone_number.strip() if (phone_number and phone_number.strip()) else None,
                "timezone": existing_details.get("timezone") or user_tz,
                "updated_at": now,
            }
            await user_details_col.update_one({"_id": existing_details["_id"]}, {"$set": update_data})
            existing_details.update(update_data)
            details_doc = existing_details

            # Synchronize author info to posts and comments
            posts_author_update = {
                "author.profile_picture": s3_url,
                "author.full_name": full_name,
                "author.username": username,
            }
            await asyncio.gather(
                db["posts"].update_many({"user_id": user_id_str}, {"$set": posts_author_update}),
                db["post_comments"].update_many(
                    {"user_id": user_id_str},
                    {"$set": {"profile_picture": s3_url, "username": username}},
                ),
            )
        else:
            # Insert new user details
            new_details = UserDetailsModel(
                user_id=user_id_str,
                profile_picture=s3_url,
                full_name=full_name,
                username=username,
                city=city,
                state=state,
                experience_label=experience_label,
                favorite_fishing=favorite_fishing_list,
                phone_number=phone_number.strip() if (phone_number and phone_number.strip()) else None,
                timezone=user_tz,
            )
            details_dict = new_details.model_dump(exclude={"id"})
            details_dict["experience_label"] = experience_label.value if isinstance(experience_label, ExperienceLabel) else experience_label
            res = await user_details_col.insert_one(details_dict)
            details_dict["_id"] = res.inserted_id
            details_doc = details_dict

        # Mark user onboarding as completed and sync timezone
        await users_col.update_one(
            {"_id": user["_id"]},
            {"$set": {"is_onboarding_complete": True, "timezone": user_tz, "updated_at": now}},
        )

        # Trigger Admin Notification for onboarding event
        try:
            await admin_notification_service.create_user_onboarded_notification(
                db=db,
                user_id_str=user_id_str,
                full_name=full_name,
                username=username,
            )
        except Exception as e:
            print(f"[Warning] Failed to trigger admin notification: {str(e)}")

        stats, sub_summary = await asyncio.gather(
            self._get_user_stats(db, user_id_str),
            self._get_user_subscription_summary(db, user),
        )
        formatted = format_details_doc(details_doc)
        formatted.update(stats)
        formatted["subscription"] = sub_summary
        return formatted

    async def _get_user_stats(self, db: AsyncIOMotorDatabase, user_id_str: str) -> Dict[str, Any]:
        follows_col = db["user_follows"]
        posts_col = db["posts"]
        reviews_col = db["trip_reviews"]
        messages_col = db["user_messages"]

        followers_task = follows_col.count_documents({"following_id": user_id_str})

        pipeline = [
            {"$match": {"user_id": user_id_str, "is_deleted": {"$ne": True}}},
            {"$group": {"_id": None, "total_likes": {"$sum": "$likes_count"}}}
        ]
        posts_task = posts_col.aggregate(pipeline).to_list(length=1)

        # Calculate Two-Way Review Stats (Host vs Buddy)
        host_rev_pipeline = [
            {"$match": {"reviewee_user_id": user_id_str, "review_type": "host"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        host_task = reviews_col.aggregate(host_rev_pipeline).to_list(length=1)

        buddy_rev_pipeline = [
            {"$match": {"reviewee_user_id": user_id_str, "review_type": "buddy"}},
            {"$group": {"_id": None, "total": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
        ]
        buddy_task = reviews_col.aggregate(buddy_rev_pipeline).to_list(length=1)

        # Calculate Unread Conversations Count (distinct senders with unread incoming messages)
        unread_conv_pipeline = [
            {
                "$match": {
                    "recipient_id": user_id_str,
                    "status": {"$ne": "seen"},
                    "deleted_for": {"$ne": user_id_str},
                }
            },
            {"$group": {"_id": "$sender_id"}},
            {"$count": "total_unread"},
        ]
        unread_task = messages_col.aggregate(unread_conv_pipeline).to_list(length=1)

        followers_count_res, agg_result, host_agg, buddy_agg, unread_agg = await asyncio.gather(
            followers_task, posts_task, host_task, buddy_task, unread_task
        )

        followers_count = max(0, followers_count_res)
        total_reactions = max(0, int(agg_result[0]["total_likes"])) if agg_result and "total_likes" in agg_result[0] else 0
        host_reviews_count = host_agg[0]["total"] if host_agg else 0
        host_rating = round(host_agg[0]["avg_rating"], 1) if host_agg else 0.0
        buddy_reviews_count = buddy_agg[0]["total"] if buddy_agg else 0
        buddy_rating = round(buddy_agg[0]["avg_rating"], 1) if buddy_agg else 0.0
        unread_conversations_count = unread_agg[0]["total_unread"] if unread_agg else 0

        return {
            "followers_count": followers_count,
            "total_reactions_count": total_reactions,
            "total_reaction_count": total_reactions,
            "host_rating": host_rating,
            "host_reviews_count": host_reviews_count,
            "buddy_rating": buddy_rating,
            "buddy_reviews_count": buddy_reviews_count,
            "unread_conversations_count": unread_conversations_count,
        }

    async def _get_user_subscription_summary(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        """
        Resolves the user's active subscription plan, remaining days, and status.
        Gracefully handles auto-expiration healing, timezone awareness, and unconfigured edge cases.
        """
        try:
            from app.services.revenuecat_service import revenuecat_service
            sub_status = await revenuecat_service.get_user_subscription_status(db, user)
            return {
                "is_active": sub_status.is_subscription_active,
                "status": sub_status.subscription_status,
                "tier": sub_status.subscription_tier,
                "days_remaining": sub_status.days_remaining,
                "expires_at": sub_status.subscription_expires_at,
            }
        except Exception:
            # Fallback calculation if revenuecat_service encounters any issue
            now = datetime.now(timezone.utc)
            is_active = bool(user.get("is_subscription_active", False))
            sub_status = str(user.get("subscription_status", "none")).lower()
            sub_tier = user.get("subscription_tier")
            expires_at = user.get("subscription_expires_at")
            if expires_at and isinstance(expires_at, datetime) and expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)

            days_remaining = None
            if is_active and expires_at and isinstance(expires_at, datetime):
                if expires_at > now:
                    delta = expires_at - now
                    days_remaining = max(0, int(delta.total_seconds() // 86400))
                else:
                    is_active = False
                    sub_status = "expired"

            return {
                "is_active": is_active,
                "status": sub_status,
                "tier": sub_tier,
                "days_remaining": days_remaining,
                "expires_at": expires_at,
            }

    async def get_user_details(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]

        details = await user_details_col.find_one({"user_id": user_id_str})
        if not details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User details not found. Please complete onboarding.",
            )

        formatted = format_details_doc(details)
        stats, sub_summary = await asyncio.gather(
            self._get_user_stats(db, user_id_str),
            self._get_user_subscription_summary(db, user),
        )
        formatted.update(stats)
        formatted["subscription"] = sub_summary
        return formatted

    async def update_user_details(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        file: Optional[UploadFile] = None,
        full_name: Optional[str] = None,
        username: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        experience_label: Optional[ExperienceLabel] = None,
        favorite_fishing: Optional[Any] = None,
        phone_number: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]
        users_col = db["users"]

        existing_details = await user_details_col.find_one({"user_id": user_id_str})
        if not existing_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User details not found. Please create user details first.",
            )

        update_fields = {"updated_at": datetime.now(timezone.utc)}

        if username is not None:
            username = username.strip()
            if not username:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username cannot be empty.",
                )
            if len(username) > 24:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username cannot exceed 24 characters.",
                )
            existing_user_with_username = await user_details_col.find_one({"username": username})
            if existing_user_with_username and str(existing_user_with_username.get("user_id")) != user_id_str:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Username '{username}' is already taken. Please choose another username.",
                )
            update_fields["username"] = username

        if full_name is not None:
            update_fields["full_name"] = full_name
        if city is not None:
            update_fields["city"] = city
        if state is not None:
            update_fields["state"] = state
        if experience_label is not None:
            update_fields["experience_label"] = (
                experience_label.value if isinstance(experience_label, ExperienceLabel) else experience_label
            )
        if favorite_fishing is not None:
            update_fields["favorite_fishing"] = parse_favorite_fishing(favorite_fishing)
        if phone_number is not None:
            update_fields["phone_number"] = phone_number.strip() if phone_number.strip() else None

        user_tz = user.get("timezone")
        if user_tz:
            update_fields["timezone"] = user_tz
            await users_col.update_one({"_id": user["_id"]}, {"$set": {"timezone": user_tz, "updated_at": datetime.now(timezone.utc)}})

        if file is not None and file.filename:
            try:
                file_bytes = await file.read()
                processed_bytes = process_and_resize_image(file_bytes, target_size=1080)
                filename = file.filename or "profile.jpg"
                object_name = f"profile_pictures/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
                content_type = file.content_type or "image/jpeg"
                s3_url = s3_service.upload_file(file_bytes=processed_bytes, object_name=object_name, content_type=content_type)
                update_fields["profile_picture"] = s3_url
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to upload new profile picture: {str(e)}",
                )

        await user_details_col.update_one({"_id": existing_details["_id"]}, {"$set": update_fields})
        existing_details.update(update_fields)

        # Synchronize author info to posts and comments
        posts_author_update = {}
        comments_update = {}
        if "profile_picture" in update_fields:
            posts_author_update["author.profile_picture"] = update_fields["profile_picture"]
            comments_update["profile_picture"] = update_fields["profile_picture"]
        if "full_name" in update_fields:
            posts_author_update["author.full_name"] = update_fields["full_name"]
        if "username" in update_fields:
            posts_author_update["author.username"] = update_fields["username"]
            comments_update["username"] = update_fields["username"]

        if posts_author_update:
            await db["posts"].update_many({"user_id": user_id_str}, {"$set": posts_author_update})
        if comments_update:
            await db["post_comments"].update_many({"user_id": user_id_str}, {"$set": comments_update})

        formatted = format_details_doc(existing_details)
        stats, sub_summary = await asyncio.gather(
            self._get_user_stats(db, user_id_str),
            self._get_user_subscription_summary(db, user),
        )
        formatted.update(stats)
        formatted["subscription"] = sub_summary
        return formatted

    async def delete_user_details(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, str]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]
        users_col = db["users"]

        await user_details_col.delete_one({"user_id": user_id_str})
        await users_col.update_one(
            {"_id": user["_id"]},
            {"$set": {"is_onboarding_complete": False, "updated_at": datetime.now(timezone.utc)}},
        )

        return {"message": "User details deleted successfully. Onboarding status reset to false."}


user_details_service = UserDetailsService()
