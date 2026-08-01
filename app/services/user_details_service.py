import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import UploadFile, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user_details import UserDetailsModel, ExperienceLabel
from app.services.s3_service import s3_service


def format_details_doc(doc: dict) -> dict:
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
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]
        users_col = db["users"]

        username = username.strip()
        if not username.startswith("@"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username must start with '@'. Example: @johndoe",
            )
        if len(username) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username must contain characters after '@'.",
            )

        # Check username uniqueness across all users
        existing_username = await user_details_col.find_one({"username": username})
        if existing_username and str(existing_username.get("user_id")) != user_id_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Username '{username}' is already taken. Please choose another username.",
            )

        # Upload profile picture to AWS S3
        try:
            file_bytes = await file.read()
            filename = file.filename or "profile.jpg"
            object_name = f"profile_pictures/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            s3_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload profile picture: {str(e)}",
            )

        now = datetime.now(timezone.utc)
        existing_details = await user_details_col.find_one({"user_id": user_id_str})

        if existing_details:
            # Update existing user details
            update_data = {
                "profile_picture": s3_url,
                "full_name": full_name,
                "username": username,
                "city": city,
                "state": state,
                "experience_label": experience_label.value if isinstance(experience_label, ExperienceLabel) else experience_label,
                "updated_at": now,
            }
            await user_details_col.update_one({"_id": existing_details["_id"]}, {"$set": update_data})
            existing_details.update(update_data)
            details_doc = existing_details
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
            )
            details_dict = new_details.model_dump(exclude={"id"})
            details_dict["experience_label"] = experience_label.value if isinstance(experience_label, ExperienceLabel) else experience_label
            res = await user_details_col.insert_one(details_dict)
            details_dict["_id"] = res.inserted_id
            details_doc = details_dict

        # Mark user onboarding as completed
        await users_col.update_one(
            {"_id": user["_id"]},
            {"$set": {"is_onboarding_complete": True, "updated_at": now}},
        )

        return format_details_doc(details_doc)

    async def get_user_details(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]

        details = await user_details_col.find_one({"user_id": user_id_str})
        if not details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User details not found. Please complete onboarding.",
            )

        return format_details_doc(details)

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
    ) -> Dict[str, Any]:
        user_id_str = str(user["_id"])
        user_details_col = db["user_details"]

        existing_details = await user_details_col.find_one({"user_id": user_id_str})
        if not existing_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User details not found. Please create user details first.",
            )

        update_fields = {"updated_at": datetime.now(timezone.utc)}

        if username is not None:
            username = username.strip()
            if not username.startswith("@"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username must start with '@'. Example: @johndoe",
                )
            if len(username) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username must contain characters after '@'.",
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

        if file is not None and file.filename:
            try:
                file_bytes = await file.read()
                filename = file.filename or "profile.jpg"
                object_name = f"profile_pictures/{user_id_str}_{uuid.uuid4().hex[:8]}_{filename}"
                content_type = file.content_type or "image/jpeg"
                s3_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
                update_fields["profile_picture"] = s3_url
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to upload new profile picture: {str(e)}",
                )

        await user_details_col.update_one({"_id": existing_details["_id"]}, {"$set": update_fields})
        existing_details.update(update_fields)

        return format_details_doc(existing_details)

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
