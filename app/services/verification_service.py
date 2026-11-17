import asyncio
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import BackgroundTasks, HTTPException, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.verification import IDType, VerificationRequestModel, VerificationStatus
from app.services.s3_service import s3_service
from app.services.admin_notification_service import admin_notification_service
from app.services.notification_service import notification_service

logger = logging.getLogger(__name__)


def format_verification_doc(doc: dict) -> dict:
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
    if "is_hidden" not in doc:
        doc["is_hidden"] = False
    if "hidden_reason" not in doc:
        doc["hidden_reason"] = None
    if "files_purged" not in doc:
        doc["files_purged"] = False
    if "files_purged_at" not in doc:
        doc["files_purged_at"] = None
    if "rejected_at" not in doc:
        doc["rejected_at"] = None
    return doc


class VerificationService:
    async def submit_id_document(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        id_type: IDType,
        front_file: UploadFile,
        back_file: Optional[UploadFile] = None,
        is_agree_accurate: bool = True,
    ) -> Dict[str, Any]:
        """
        Step 1 of User Verification: Submits ID document front (and optional back) image files.
        Saves record with draft status and returns unique verification document ID.
        """
        user_id_str = str(user["_id"])
        verifications_col = db["user_verifications"]

        if not is_agree_accurate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must confirm that the provided ID information is accurate.",
            )

        # Upload front file to AWS S3
        try:
            front_bytes = await front_file.read()
            front_filename = front_file.filename or "id_front.jpg"
            front_object_name = f"verifications/{user_id_str}_front_{uuid.uuid4().hex[:8]}_{front_filename}"
            front_content_type = front_file.content_type or "image/jpeg"
            id_front_url = s3_service.upload_file(file_bytes=front_bytes, object_name=front_object_name, content_type=front_content_type)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload front ID document image: {str(e)}",
            )

        # Upload back file to AWS S3 if provided
        id_back_url: Optional[str] = None
        if back_file and back_file.filename:
            try:
                back_bytes = await back_file.read()
                back_filename = back_file.filename or "id_back.jpg"
                back_object_name = f"verifications/{user_id_str}_back_{uuid.uuid4().hex[:8]}_{back_filename}"
                back_content_type = back_file.content_type or "image/jpeg"
                id_back_url = s3_service.upload_file(file_bytes=back_bytes, object_name=back_object_name, content_type=back_content_type)
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to upload back ID document image: {str(e)}",
                )

        now = datetime.now(timezone.utc)
        verification_data = VerificationRequestModel(
            user_id=user_id_str,
            id_type=id_type,
            id_front_url=id_front_url,
            id_back_url=id_back_url,
            is_agree_accurate=is_agree_accurate,
            status=VerificationStatus.DRAFT,
            created_at=now,
            updated_at=now,
        )

        doc_dict = verification_data.model_dump(by_alias=True, exclude={"id"})

        # Upsert: Replace previous draft or create new
        result = await verifications_col.update_one(
            {"user_id": user_id_str},
            {"$set": doc_dict},
            upsert=True,
        )

        saved_doc = await verifications_col.find_one({"user_id": user_id_str})
        return format_verification_doc(saved_doc)

    async def submit_selfie(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        verification_id: str,
        selfie_file: UploadFile,
    ) -> Dict[str, Any]:
        """
        Step 2 of User Verification: Attaches selfie image with ID and submits the verification request for admin review.
        """
        user_id_str = str(user["_id"])
        verifications_col = db["user_verifications"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification ID format.",
            )

        verification = await verifications_col.find_one({"_id": obj_id, "user_id": user_id_str})
        if not verification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found for this user.",
            )

        # Upload selfie file to AWS S3
        try:
            selfie_bytes = await selfie_file.read()
            selfie_filename = selfie_file.filename or "selfie.jpg"
            selfie_object_name = f"verifications/{user_id_str}_selfie_{uuid.uuid4().hex[:8]}_{selfie_filename}"
            selfie_content_type = selfie_file.content_type or "image/jpeg"
            selfie_url = s3_service.upload_file(file_bytes=selfie_bytes, object_name=selfie_object_name, content_type=selfie_content_type)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload selfie image: {str(e)}",
            )

        now = datetime.now(timezone.utc)
        update_fields = {
            "selfie_url": selfie_url,
            "status": VerificationStatus.PENDING_ADMIN_APPROVAL.value,
            "updated_at": now,
        }

        await verifications_col.update_one({"_id": obj_id}, {"$set": update_fields})
        verification.update(update_fields)

        # Notify Admins of new identity verification submission
        try:
            user_details_col = db["user_details"]
            u_details = await user_details_col.find_one({"user_id": user_id_str})
            full_name = u_details.get("full_name") if u_details else None
            username = u_details.get("username") if u_details else None
            await admin_notification_service.create_verification_submitted_notification(
                db=db,
                user_id_str=user_id_str,
                full_name=full_name,
                username=username,
            )
        except Exception:
            pass

        return format_verification_doc(verification)

    async def get_my_verification(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        """
        Retrieves the authenticated user's current identity verification request.
        """
        user_id_str = str(user["_id"])
        verifications_col = db["user_verifications"]

        verification = await verifications_col.find_one({"user_id": user_id_str})
        if not verification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No verification request found for this user.",
            )

        return format_verification_doc(verification)

    async def update_my_verification(
        self,
        db: AsyncIOMotorDatabase,
        user: dict,
        id_type: Optional[IDType] = None,
        front_file: Optional[UploadFile] = None,
        back_file: Optional[UploadFile] = None,
        selfie_file: Optional[UploadFile] = None,
        is_agree_accurate: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Allows a user to update or resubmit their verification request (e.g. if rejected or updating details).
        """
        user_id_str = str(user["_id"])
        verifications_col = db["user_verifications"]

        verification = await verifications_col.find_one({"user_id": user_id_str})
        if not verification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existing verification request found to update.",
            )

        update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}

        if id_type is not None:
            update_fields["id_type"] = id_type.value if isinstance(id_type, IDType) else id_type
        if is_agree_accurate is not None:
            update_fields["is_agree_accurate"] = is_agree_accurate

        if front_file and front_file.filename:
            front_bytes = await front_file.read()
            front_filename = front_file.filename or "id_front.jpg"
            front_object_name = f"verifications/{user_id_str}_front_{uuid.uuid4().hex[:8]}_{front_filename}"
            front_content_type = front_file.content_type or "image/jpeg"
            update_fields["id_front_url"] = s3_service.upload_file(file_bytes=front_bytes, object_name=front_object_name, content_type=front_content_type)

        if back_file and back_file.filename:
            back_bytes = await back_file.read()
            back_filename = back_file.filename or "id_back.jpg"
            back_object_name = f"verifications/{user_id_str}_back_{uuid.uuid4().hex[:8]}_{back_filename}"
            back_content_type = back_file.content_type or "image/jpeg"
            update_fields["id_back_url"] = s3_service.upload_file(file_bytes=back_bytes, object_name=back_object_name, content_type=back_content_type)

        if selfie_file and selfie_file.filename:
            selfie_bytes = await selfie_file.read()
            selfie_filename = selfie_file.filename or "selfie.jpg"
            selfie_object_name = f"verifications/{user_id_str}_selfie_{uuid.uuid4().hex[:8]}_{selfie_filename}"
            selfie_content_type = selfie_file.content_type or "image/jpeg"
            update_fields["selfie_url"] = s3_service.upload_file(file_bytes=selfie_bytes, object_name=selfie_object_name, content_type=selfie_content_type)
            update_fields["status"] = VerificationStatus.PENDING_ADMIN_APPROVAL.value

        await verifications_col.update_one({"_id": verification["_id"]}, {"$set": update_fields})
        verification.update(update_fields)
        return format_verification_doc(verification)

    async def delete_my_verification(self, db: AsyncIOMotorDatabase, user: dict) -> Dict[str, Any]:
        """
        Deletes the authenticated user's verification request.
        """
        user_id_str = str(user["_id"])
        verifications_col = db["user_verifications"]

        await verifications_col.delete_one({"user_id": user_id_str})
        return {"message": "Verification request deleted successfully."}

    # --- Admin Verification Operations ---

    async def get_admin_verifications_list(
        self,
        db: AsyncIOMotorDatabase,
        page: int = 1,
        size: int = 10,
        offset: Optional[int] = None,
        status_filter: Optional[VerificationStatus] = None,
        is_hidden: Optional[bool] = False,
    ) -> Dict[str, Any]:
        verifications_col = db["user_verifications"]
        users_col = db["users"]
        user_details_col = db["user_details"]

        query: Dict[str, Any] = {}
        if status_filter is not None:
            query["status"] = status_filter.value if isinstance(status_filter, VerificationStatus) else status_filter

        if is_hidden is True:
            query["is_hidden"] = True
        elif is_hidden is False:
            query["is_hidden"] = {"$ne": True}

        if offset is not None:
            skip = max(0, offset)
            page = (skip // size) + 1 if size > 0 else 1
        else:
            page = max(1, page)
            skip = (page - 1) * size

        total_task = verifications_col.count_documents(query)
        docs_task = verifications_col.find(query).sort("updated_at", -1).skip(skip).limit(size).to_list(length=size)
        total, raw_docs = await asyncio.gather(total_task, docs_task)

        items = []
        if raw_docs:
            formatted_docs = [format_verification_doc(d) for d in raw_docs]
            uids = [f.get("user_id") for f in formatted_docs if f and f.get("user_id")]
            unique_uids = list(set(uids))

            obj_ids = [ObjectId(uid) for uid in unique_uids if ObjectId.is_valid(uid)]
            users_task = users_col.find({"_id": {"$in": obj_ids}}).to_list(length=len(obj_ids))
            details_task = user_details_col.find({"user_id": {"$in": unique_uids}}).to_list(length=len(unique_uids))

            users_docs, details_docs = await asyncio.gather(users_task, details_task)
            users_map = {str(u["_id"]): u for u in users_docs}
            details_map = {d["user_id"]: d for d in details_docs if "user_id" in d}

            for formatted in formatted_docs:
                user_id_str = formatted.get("user_id")
                user_acc = users_map.get(user_id_str)
                details = details_map.get(user_id_str)

                formatted["user_details"] = {
                    "user_id": user_id_str,
                    "email": user_acc.get("email") if user_acc else None,
                    "full_name": details.get("full_name") if details else None,
                    "username": details.get("username") if details else None,
                    "profile_picture": details.get("profile_picture") if details else None,
                    "city": details.get("city") if details else None,
                    "state": details.get("state") if details else None,
                    "is_blocked": bool(user_acc.get("is_blocked", False)) if user_acc else False,
                    "blocked_reason": user_acc.get("blocked_reason") if user_acc else None,
                }
                items.append(formatted)

        has_more = (skip + len(items)) < total
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "offset": skip,
            "has_more": has_more,
        }

    async def get_admin_verification_by_id(self, db: AsyncIOMotorDatabase, verification_id: str) -> Dict[str, Any]:
        verifications_col = db["user_verifications"]
        users_col = db["users"]
        user_details_col = db["user_details"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification request ID format.",
            )

        doc = await verifications_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found.",
            )

        formatted = format_verification_doc(doc)
        user_id_str = formatted.get("user_id")

        user_acc = None
        details = None
        if user_id_str:
            user_task = users_col.find_one({"_id": ObjectId(user_id_str)}) if ObjectId.is_valid(user_id_str) else asyncio.sleep(0, result=None)
            details_task = user_details_col.find_one({"user_id": user_id_str})
            user_acc, details = await asyncio.gather(user_task, details_task)

        formatted["user_details"] = {
            "user_id": user_id_str,
            "email": user_acc.get("email") if user_acc else None,
            "full_name": details.get("full_name") if details else None,
            "username": details.get("username") if details else None,
            "profile_picture": details.get("profile_picture") if details else None,
            "city": details.get("city") if details else None,
            "state": details.get("state") if details else None,
            "is_blocked": bool(user_acc.get("is_blocked", False)) if user_acc else False,
            "blocked_reason": user_acc.get("blocked_reason") if user_acc else None,
        }
        return formatted

    async def approve_verification(self, db: AsyncIOMotorDatabase, verification_id: str) -> Dict[str, Any]:
        """Approve verification request and set is_identity_verified=True on the user."""
        return await self.update_verification_status(
            db=db,
            verification_id=verification_id,
            new_status=VerificationStatus.APPROVED,
            rejection_reason=None,
        )

    async def reject_verification(
        self,
        db: AsyncIOMotorDatabase,
        verification_id: str,
        rejection_reason: str,
    ) -> Dict[str, Any]:
        """Reject verification request with a mandatory reason."""
        if not rejection_reason or not rejection_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rejection reason is required.",
            )
        return await self.update_verification_status(
            db=db,
            verification_id=verification_id,
            new_status=VerificationStatus.REJECTED,
            rejection_reason=rejection_reason.strip(),
        )

    async def hide_verification(
        self,
        db: AsyncIOMotorDatabase,
        verification_id: str,
        is_hidden: bool,
        reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Hide or unhide a verification request from the active verification queue."""
        verifications_col = db["user_verifications"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification request ID format.",
            )

        doc = await verifications_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found.",
            )

        now = datetime.now(timezone.utc)
        update_fields = {
            "is_hidden": is_hidden,
            "hidden_reason": reason.strip() if (is_hidden and reason) else None,
            "updated_at": now,
        }

        await verifications_col.update_one({"_id": obj_id}, {"$set": update_fields})
        return await self.get_admin_verification_by_id(db, verification_id)

    async def ban_user_from_verification(
        self,
        db: AsyncIOMotorDatabase,
        verification_id: str,
        reason: str,
    ) -> Dict[str, Any]:
        """Bans / blocks the user associated with this verification and marks request as rejected."""
        verifications_col = db["user_verifications"]
        users_col = db["users"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification request ID format.",
            )

        doc = await verifications_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found.",
            )

        user_id_str = doc["user_id"]
        user_acc = await users_col.find_one({"_id": ObjectId(user_id_str)})
        if not user_acc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User account not found.")

        if str(user_acc.get("role", "")).lower() == "admin":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Admin accounts cannot be banned.")

        now = datetime.now(timezone.utc)
        clean_reason = reason.strip() if reason else "Administrative ban from verification review"

        # Block user account
        await users_col.update_one(
            {"_id": ObjectId(user_id_str)},
            {"$set": {
                "is_blocked": True,
                "blocked_reason": clean_reason,
                "is_identity_verified": False,
                "updated_at": now,
            }},
        )

        # Mark verification rejected
        await verifications_col.update_one(
            {"_id": obj_id},
            {"$set": {
                "status": VerificationStatus.REJECTED.value,
                "rejection_reason": f"Account blocked: {clean_reason}",
                "rejected_at": now,
                "files_purged": False,
                "updated_at": now,
            }},
        )

        return await self.get_admin_verification_by_id(db, verification_id)

    async def update_verification_status(
        self,
        db: AsyncIOMotorDatabase,
        verification_id: str,
        new_status: VerificationStatus,
        rejection_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        verifications_col = db["user_verifications"]
        users_col = db["users"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification request ID format.",
            )

        doc = await verifications_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found.",
            )

        user_id_str = doc["user_id"]
        now = datetime.now(timezone.utc)
        status_val = new_status.value if isinstance(new_status, VerificationStatus) else new_status

        update_fields = {
            "status": status_val,
            "rejection_reason": rejection_reason if status_val == VerificationStatus.REJECTED.value else None,
            "updated_at": now,
        }
        if status_val == VerificationStatus.REJECTED.value:
            update_fields["rejected_at"] = now
            update_fields["files_purged"] = False

        await verifications_col.update_one({"_id": obj_id}, {"$set": update_fields})
        doc.update(update_fields)

        # If approved, update user's is_identity_verified flag in users collection
        if status_val == VerificationStatus.APPROVED.value:
            await users_col.update_one(
                {"_id": ObjectId(user_id_str)},
                {"$set": {"is_identity_verified": True, "updated_at": now}},
            )
            # Notify user
            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=user_id_str,
                notification_type="VERIFICATION_APPROVED",
                title="Identity Verification Approved",
                message="Your identity verification request has been approved by admin!",
                target_id=verification_id,
            )
        elif status_val == VerificationStatus.REJECTED.value:
            await users_col.update_one(
                {"_id": ObjectId(user_id_str)},
                {"$set": {"is_identity_verified": False, "updated_at": now}},
            )
            reason_msg = f" Reason: {rejection_reason}" if rejection_reason else ""
            await notification_service.create_and_send_notification(
                db=db,
                recipient_user_id=user_id_str,
                notification_type="VERIFICATION_REJECTED",
                title="Identity Verification Rejected",
                message=f"Your identity verification request was rejected.{reason_msg}",
                target_id=verification_id,
            )

        return await self.get_admin_verification_by_id(db, verification_id)

    async def get_user_verification(
        self,
        db: AsyncIOMotorDatabase,
        user_id: str,
    ) -> Dict[str, Any]:
        """
        Ultra-fast retrieval of identity verification data for a specific user ID.
        Runs user account, profile details, and verification document lookups concurrently.

        Returns:
            Dict containing has_verification (bool), user_id, is_identity_verified,
            verification (VerificationResponse dict or None), and summary message.
        """
        if not user_id or not user_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User ID is required.",
            )

        clean_user_id = user_id.strip()
        if not ObjectId.is_valid(clean_user_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user ID format.",
            )

        obj_id = ObjectId(clean_user_id)
        users_col = db["users"]
        user_details_col = db["user_details"]
        verifications_col = db["user_verifications"]

        # Run concurrent lookups with minimal field projections for maximum performance
        user_task = users_col.find_one(
            {"_id": obj_id},
            {"email": 1, "role": 1, "is_identity_verified": 1, "is_blocked": 1, "blocked_reason": 1, "is_verified": 1}
        )
        ver_task = verifications_col.find_one({"user_id": clean_user_id}, sort=[("created_at", -1)])
        details_task = user_details_col.find_one(
            {"user_id": clean_user_id},
            {"full_name": 1, "username": 1, "profile_picture": 1, "city": 1, "state": 1}
        )

        user_doc, ver_doc, details_doc = await asyncio.gather(user_task, ver_task, details_task)

        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        # Fallback check on legacy identity_verifications collection if missing from user_verifications
        if not ver_doc:
            ver_doc = await db["identity_verifications"].find_one({"user_id": clean_user_id}, sort=[("created_at", -1)])

        is_identity_verified = bool(user_doc.get("is_identity_verified", False))

        if not ver_doc:
            return {
                "has_verification": False,
                "user_id": clean_user_id,
                "is_identity_verified": is_identity_verified,
                "verification": None,
                "message": "No identity verification request submitted by this user.",
            }

        formatted = format_verification_doc(ver_doc)
        formatted["user_details"] = {
            "user_id": clean_user_id,
            "email": user_doc.get("email"),
            "full_name": details_doc.get("full_name") if details_doc else None,
            "username": details_doc.get("username") if details_doc else None,
            "profile_picture": details_doc.get("profile_picture") if details_doc else None,
            "city": details_doc.get("city") if details_doc else None,
            "state": details_doc.get("state") if details_doc else None,
            "is_blocked": bool(user_doc.get("is_blocked", False)),
            "blocked_reason": user_doc.get("blocked_reason"),
        }

        return {
            "has_verification": True,
            "user_id": clean_user_id,
            "is_identity_verified": is_identity_verified,
            "verification": formatted,
            "message": "User verification data retrieved successfully.",
        }

    async def purge_verification_documents(
        self,
        db: AsyncIOMotorDatabase,
        verification_id: str,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> Dict[str, Any]:
        """
        Manually purge NID/document files (front, back, selfie) from AWS S3 and database.
        Crucial: This does NOT affect user verification status (e.g. approved users remain approved
        and is_identity_verified remains True). Only the document file assets and their URLs are deleted.
        """
        verifications_col = db["user_verifications"]

        try:
            obj_id = ObjectId(verification_id)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification request ID format.",
            )

        doc = await verifications_col.find_one({"_id": obj_id})
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Verification request not found.",
            )

        # Batch delete files from S3 asynchronously in the background
        urls_to_delete = [
            u for u in [
                doc.get("id_front_url"),
                doc.get("id_back_url"),
                doc.get("selfie_url"),
            ] if u
        ]
        if urls_to_delete:
            if background_tasks:
                background_tasks.add_task(s3_service.delete_files_batch, urls_to_delete)
            else:
                asyncio.create_task(s3_service.delete_files_batch_async(urls_to_delete))

        now = datetime.now(timezone.utc)
        update_fields = {
            "id_front_url": None,
            "id_back_url": None,
            "selfie_url": None,
            "files_purged": True,
            "files_purged_at": now,
            "updated_at": now,
        }

        await verifications_col.update_one({"_id": obj_id}, {"$set": update_fields})

        result = await self.get_admin_verification_by_id(db, verification_id)
        result["message"] = "NID document files and selfie were successfully purged from storage and database. Verification status was not affected."
        return result

    async def cleanup_rejected_verifications_after_3_days(
        self,
        db: AsyncIOMotorDatabase,
    ) -> int:
        """
        Automatically purges document files (front, back, selfie) from AWS S3 and database
        for rejected verifications that were rejected 3 or more days ago (72 hours).
        Returns the number of verifications purged.
        """
        verifications_col = db["user_verifications"]
        now = datetime.now(timezone.utc)
        cutoff_time = now - timedelta(days=3)

        query = {
            "status": VerificationStatus.REJECTED.value,
            "files_purged": {"$ne": True},
            "$or": [
                {"rejected_at": {"$lte": cutoff_time}},
                {"rejected_at": None, "updated_at": {"$lte": cutoff_time}},
            ],
        }

        cursor = verifications_col.find(query).limit(100)
        purged_ids = []
        all_urls_to_delete = []
        async for doc in cursor:
            for field in ("id_front_url", "id_back_url", "selfie_url"):
                u = doc.get(field)
                if u:
                    all_urls_to_delete.append(u)
            purged_ids.append(doc["_id"])

        if all_urls_to_delete:
            asyncio.create_task(s3_service.delete_files_batch_async(all_urls_to_delete))

        if purged_ids:
            await verifications_col.update_many(
                {"_id": {"$in": purged_ids}},
                {"$set": {
                    "id_front_url": None,
                    "id_back_url": None,
                    "selfie_url": None,
                    "files_purged": True,
                    "files_purged_at": now,
                    "updated_at": now,
                }}
            )

        return len(purged_ids)


verification_service = VerificationService()


async def run_rejected_verifications_cleanup_worker(check_interval_seconds: int = 3600):
    """
    Background worker that runs periodically (e.g. hourly) to clean up
    sensitive ID documents from rejected verifications older than 3 days.
    """
    from app.core.database import get_database
    while True:
        try:
            db = get_database()
            if db is not None:
                purged = await verification_service.cleanup_rejected_verifications_after_3_days(db)
                if purged > 0:
                    logger.info(f"Auto-purged files for {purged} rejected verifications older than 3 days.")
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.warning(f"Error in rejected verifications cleanup worker: {e}")
        await asyncio.sleep(check_interval_seconds)

