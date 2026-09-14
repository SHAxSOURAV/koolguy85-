import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.security import hash_password, verify_password
from app.schemas.admin_profile import (
    AdminProfileResponse,
    UpdateAdminPasswordRequest,
)
from app.services.s3_service import s3_service


def compute_initials(full_name: Optional[str], email: Optional[str]) -> str:
    if full_name and full_name.strip():
        parts = [p for p in full_name.strip().split() if p]
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        elif len(parts) == 1 and len(parts[0]) >= 2:
            return parts[0][:2].upper()
        elif len(parts) == 1:
            return parts[0][0].upper()
    if email and email.strip():
        handle = email.strip().split("@")[0]
        if len(handle) >= 2:
            return handle[:2].upper()
        return handle[:1].upper()
    return "AD"


class AdminProfileService:
    async def get_admin_profile(self, db: AsyncIOMotorDatabase, current_admin: dict) -> Dict[str, Any]:
        admin_id = str(current_admin["_id"])
        users_col = db["users"]
        user_details_col = db["user_details"]

        u_task = users_col.find_one({"_id": ObjectId(admin_id)})
        ud_task = user_details_col.find_one({"user_id": admin_id})
        admin_u, ud = await asyncio.gather(u_task, ud_task)

        if not admin_u:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin account not found.")

        email = admin_u.get("email", "")
        full_name = ud.get("full_name") if ud else email.split("@")[0].capitalize()
        username = ud.get("username") if ud else f"@{email.split('@')[0]}"
        phone_number = ud.get("phone_number") if ud else None
        profile_picture = ud.get("profile_picture") if ud else None

        initials = compute_initials(full_name, email)
        now = datetime.now(timezone.utc)

        return {
            "id": admin_id,
            "email": email,
            "full_name": full_name,
            "username": username,
            "phone_number": phone_number,
            "profile_picture": profile_picture,
            "initials": initials,
            "role": "Admin",
            "created_at": admin_u.get("created_at") or now,
            "updated_at": admin_u.get("updated_at") or now,
        }

    async def update_admin_profile(
        self,
        db: AsyncIOMotorDatabase,
        current_admin: dict,
        full_name: Optional[str] = None,
        phone_number: Optional[str] = None,
        email: Optional[str] = None,
        file: Optional[UploadFile] = None,
    ) -> Dict[str, Any]:
        admin_id = str(current_admin["_id"])
        users_col = db["users"]
        user_details_col = db["user_details"]
        now = datetime.now(timezone.utc)

        # 1. Update email in users collection if provided
        if email and email.strip():
            clean_email = email.strip().lower()
            if clean_email != current_admin.get("email", "").lower():
                existing = await users_col.find_one({"email": clean_email, "_id": {"$ne": ObjectId(admin_id)}})
                if existing:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="An account with this email address already exists.",
                    )
                await users_col.update_one(
                    {"_id": ObjectId(admin_id)},
                    {"$set": {"email": clean_email, "updated_at": now}},
                )

        # 2. Upload avatar image if provided
        new_avatar_url: Optional[str] = None
        if file and file.filename:
            file_bytes = await file.read()
            filename = file.filename or "admin_avatar.jpg"
            object_name = f"profile_pictures/admin_{admin_id}_{uuid.uuid4().hex[:8]}_{filename}"
            content_type = file.content_type or "image/jpeg"
            try:
                new_avatar_url = s3_service.upload_file(file_bytes=file_bytes, object_name=object_name, content_type=content_type)
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to upload profile picture to S3: {str(e)}",
                )

        # 3. Update user_details collection
        ud_updates: Dict[str, Any] = {"updated_at": now}
        if full_name is not None and full_name.strip():
            ud_updates["full_name"] = full_name.strip()
        if phone_number is not None:
            ud_updates["phone_number"] = phone_number.strip() if phone_number.strip() else None
        if new_avatar_url:
            ud_updates["profile_picture"] = new_avatar_url

        existing_ud = await user_details_col.find_one({"user_id": admin_id})
        if existing_ud:
            await user_details_col.update_one({"user_id": admin_id}, {"$set": ud_updates})
        else:
            # Create user_details doc if first time
            admin_email = email.strip().lower() if (email and email.strip()) else current_admin.get("email", "")
            init_name = full_name.strip() if (full_name and full_name.strip()) else admin_email.split("@")[0].capitalize()
            init_username = f"@{admin_email.split('@')[0]}"
            new_ud = {
                "user_id": admin_id,
                "full_name": init_name,
                "username": init_username,
                "profile_picture": new_avatar_url or "",
                "phone_number": phone_number.strip() if (phone_number and phone_number.strip()) else None,
                "city": "Austin",
                "state": "TX",
                "experience_label": "advanced",
                "created_at": now,
                "updated_at": now,
            }
            await user_details_col.insert_one(new_ud)

        # Return updated profile
        updated_admin_u = await users_col.find_one({"_id": ObjectId(admin_id)})
        return await self.get_admin_profile(db=db, current_admin=updated_admin_u)

    async def update_admin_password(
        self,
        db: AsyncIOMotorDatabase,
        current_admin: dict,
        payload: UpdateAdminPasswordRequest,
    ) -> Dict[str, Any]:
        admin_id = str(current_admin["_id"])
        users_col = db["users"]

        # Verify current password
        stored_hash = current_admin.get("hashed_password", "")
        if not verify_password(payload.current_password, stored_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        if payload.current_password == payload.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from current password.",
            )

        now = datetime.now(timezone.utc)
        new_hashed = hash_password(payload.new_password)

        await users_col.update_one(
            {"_id": ObjectId(admin_id)},
            {"$set": {"hashed_password": new_hashed, "updated_at": now}},
        )

        return {
            "message": "Password updated successfully.",
        }


admin_profile_service = AdminProfileService()
