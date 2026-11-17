import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from bson import ObjectId
from fastapi import BackgroundTasks, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.models.user import UserModel, UserRole
from app.schemas.auth import (
    ChangePasswordRequest,
    CreateAdminRequest,
    ForgotPasswordRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ResendOtpRequest,
    SigninRequest,
    SignupRequest,
    VerifyEmailRequest,
)
from app.services.email_service import email_service
from app.services.onesignal_service import onesignal_service


def normalize_email(email: str) -> str:
    """Safely strip whitespace and lower-case email addresses."""
    return email.strip().lower() if email else ""


async def find_user_by_email(users_col, email: str) -> Optional[dict]:
    """
    Look up user by email case-insensitively.
    Checks exact normalized match first (O(1) index-backed), falling back to case-insensitive regex.
    """
    norm = normalize_email(email)
    if not norm:
        return None
    return await users_col.find_one(
        {"$or": [{"email": norm}, {"email": {"$regex": f"^{re.escape(norm)}$", "$options": "i"}}]}
    )


def format_user_doc(user_doc: dict) -> dict:
    if not user_doc:
        return None
    user_doc["id"] = str(user_doc.get("_id"))
    if "_id" in user_doc and isinstance(user_doc["_id"], ObjectId):
        user_doc["_id"] = str(user_doc["_id"])
    now = datetime.now(timezone.utc)
    if not user_doc.get("created_at"):
        user_doc["created_at"] = now
    if not user_doc.get("updated_at"):
        user_doc["updated_at"] = now
    if "is_identity_verified" not in user_doc:
        user_doc["is_identity_verified"] = False
    if "is_onboarding_complete" not in user_doc:
        user_doc["is_onboarding_complete"] = False
    if "is_blocked" not in user_doc:
        user_doc["is_blocked"] = False
    if "is_subscription_active" not in user_doc:
        user_doc["is_subscription_active"] = False
    if "subscription_status" not in user_doc:
        user_doc["subscription_status"] = "none"
    if "subscription_cancel_at_period_end" not in user_doc:
        user_doc["subscription_cancel_at_period_end"] = False
    return user_doc


class AuthService:
    async def signup(self, db: AsyncIOMotorDatabase, request: SignupRequest) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)

        # 1. Validate Terms Agreement
        if not request.is_agree:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must agree to the terms and conditions to sign up.",
            )

        # 2. Validate Password Match & Strength
        if request.password != request.confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        validate_password_strength(request.password)

        # 3. Check Existing User (case-insensitive)
        existing_user = await find_user_by_email(users_col, email)

        now = datetime.now(timezone.utc)

        if existing_user:
            if existing_user.get("is_verified"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email is already registered and verified. Please sign in.",
                )

        hashed_pwd = hash_password(request.password)

        if existing_user:
            # Re-signup for unverified user:
            # Check if active OTP exists and was generated recently (< 60s ago).
            # If so, reuse it so rapid re-submits or slow SMTP don't invalidate the code in flight.
            existing_otp = str(existing_user.get("otp_code") or "").strip()
            existing_expires_at = existing_user.get("otp_expires_at")
            if existing_expires_at and existing_expires_at.tzinfo is None:
                existing_expires_at = existing_expires_at.replace(tzinfo=timezone.utc)

            if existing_otp and existing_expires_at and existing_expires_at > now:
                remaining_secs = (existing_expires_at - now).total_seconds()
                if remaining_secs > (settings.OTP_EXPIRE_MINUTES * 60 - 60):
                    otp_code = existing_otp
                    otp_expires_at = existing_expires_at
                else:
                    otp_code = email_service.generate_otp()
                    otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
            else:
                otp_code = email_service.generate_otp()
                otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

            await users_col.update_one(
                {"_id": existing_user["_id"]},
                {
                    "$set": {
                        "email": email,
                        "hashed_password": hashed_pwd,
                        "otp_code": otp_code,
                        "otp_expires_at": otp_expires_at,
                        "updated_at": now,
                    }
                },
            )
            await email_service.send_verification_otp(email, otp_code)
            return {
                "message": "User re-registered successfully. Please verify your email with the OTP sent.",
                "otp_debug": otp_code,
            }

        # 4. Create New User
        otp_code = email_service.generate_otp()
        otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        new_user = UserModel(
            email=email,
            hashed_password=hashed_pwd,
            role=UserRole.USER,
            is_verified=False,
            otp_code=otp_code,
            otp_expires_at=otp_expires_at,
        )
        user_dict = new_user.model_dump(exclude={"id"})
        result = await users_col.insert_one(user_dict)
        user_dict["_id"] = result.inserted_id

        await email_service.send_verification_otp(email, otp_code)
        return {
            "message": "Signup successful. Please verify your email with the OTP sent to your inbox.",
            "otp_debug": otp_code,
        }

    async def verify_email(
        self,
        db: AsyncIOMotorDatabase,
        request: VerifyEmailRequest,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)
        user = await find_user_by_email(users_col, email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        if user.get("is_verified"):
            if request.onesignal_id:
                await users_col.update_one({"_id": user["_id"]}, {"$set": {"onesignal_id": request.onesignal_id}})
                user["onesignal_id"] = request.onesignal_id

            access_token = create_access_token(str(user["_id"]), role=user.get("role", "User"))
            refresh_token = create_refresh_token(str(user["_id"]), role=user.get("role", "User"))
            return {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "user": format_user_doc(user),
            }

        otp_code = str(user.get("otp_code") or "").strip()
        otp_expires_at = user.get("otp_expires_at")
        input_otp = str(request.otp or "").strip()

        # Check expiration first if timestamps exist
        if otp_expires_at:
            if otp_expires_at.tzinfo is None:
                otp_expires_at = otp_expires_at.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > otp_expires_at:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="OTP code has expired. Please request a new one.",
                )

        if not otp_code or otp_code != input_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid OTP verification code.",
            )

        now = datetime.now(timezone.utc)
        update_fields = {
            "email": email,
            "is_verified": True,
            "otp_code": None,
            "otp_expires_at": None,
            "updated_at": now,
        }
        if request.onesignal_id:
            update_fields["onesignal_id"] = request.onesignal_id

        await users_col.update_one({"_id": user["_id"]}, {"$set": update_fields})
        user.update(update_fields)

        # Trigger OneSignal welcome push notification asynchronously
        if request.onesignal_id:
            if background_tasks:
                background_tasks.add_task(
                    onesignal_service.send_notification,
                    player_ids=[request.onesignal_id],
                    title="Email Verified",
                    message="Your email has been verified successfully!",
                )
            else:
                import asyncio
                asyncio.create_task(
                    onesignal_service.send_notification(
                        player_ids=[request.onesignal_id],
                        title="Email Verified",
                        message="Your email has been verified successfully!",
                    )
                )

        access_token = create_access_token(str(user["_id"]), role=user.get("role", "User"))
        refresh_token = create_refresh_token(str(user["_id"]), role=user.get("role", "User"))
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": format_user_doc(user),
        }

    async def resend_otp(self, db: AsyncIOMotorDatabase, request: ResendOtpRequest) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)
        user = await find_user_by_email(users_col, email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        if user.get("is_verified"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is already verified.",
            )

        now = datetime.now(timezone.utc)
        existing_otp = str(user.get("otp_code") or "").strip()
        existing_expires_at = user.get("otp_expires_at")
        if existing_expires_at and existing_expires_at.tzinfo is None:
            existing_expires_at = existing_expires_at.replace(tzinfo=timezone.utc)

        # Reuse recent OTP if generated within the last 60 seconds
        if existing_otp and existing_expires_at and existing_expires_at > now:
            remaining_secs = (existing_expires_at - now).total_seconds()
            if remaining_secs > (settings.OTP_EXPIRE_MINUTES * 60 - 60):
                otp_code = existing_otp
                otp_expires_at = existing_expires_at
            else:
                otp_code = email_service.generate_otp()
                otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
        else:
            otp_code = email_service.generate_otp()
            otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        await users_col.update_one(
            {"_id": user["_id"]},
            {"$set": {"email": email, "otp_code": otp_code, "otp_expires_at": otp_expires_at, "updated_at": now}},
        )

        await email_service.send_verification_otp(email, otp_code)
        return {
            "message": "Verification OTP has been resent successfully.",
            "otp_debug": otp_code,
        }

    async def signin(self, db: AsyncIOMotorDatabase, request: SigninRequest) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)
        user = await find_user_by_email(users_col, email)

        if not user or not verify_password(request.password, user.get("hashed_password", "")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if user.get("is_blocked"):
            now = datetime.now(timezone.utc)
            blocked_until = user.get("blocked_until")
            if blocked_until:
                if blocked_until.tzinfo is None:
                    blocked_until = blocked_until.replace(tzinfo=timezone.utc)
                if now >= blocked_until:
                    # Temporary ban has expired: automatically unblock
                    await users_col.update_one(
                        {"_id": user["_id"]},
                        {"$set": {"is_blocked": False, "blocked_reason": None, "blocked_until": None, "blocked_days": None, "updated_at": now}},
                    )
                    user["is_blocked"] = False
                    user["blocked_reason"] = None
                    user["blocked_until"] = None
                else:
                    reason = user.get("blocked_reason")
                    until_str = blocked_until.strftime("%b %d, %Y at %H:%M UTC")
                    msg = f"User account is suspended until {until_str}. Reason: {reason}" if reason else f"User account is suspended until {until_str}."
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=msg,
                    )
            if user.get("is_blocked"):
                reason = user.get("blocked_reason")
                msg = f"User account is blocked. Reason: {reason}" if reason else "User account is blocked."
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=msg,
                )

        if not user.get("is_verified"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Please verify your email before signing in.",
            )

        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated.",
            )

        if request.onesignal_id:
            await users_col.update_one({"_id": user["_id"]}, {"$set": {"onesignal_id": request.onesignal_id}})
            user["onesignal_id"] = request.onesignal_id

        access_token = create_access_token(str(user["_id"]), role=user.get("role", "User"))
        refresh_token = create_refresh_token(str(user["_id"]), role=user.get("role", "User"))

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": format_user_doc(user),
        }

    async def refresh_token(self, db: AsyncIOMotorDatabase, request: RefreshTokenRequest) -> Dict[str, Any]:
        tokens_col = db["token_blacklist"]
        users_col = db["users"]

        payload = decode_jwt_token(request.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type for refresh.",
            )

        # Check blacklist
        blacklisted = await tokens_col.find_one({"token": request.refresh_token}, {"_id": 1})
        if blacklisted:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked.",
            )

        user_id = payload.get("sub")
        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")

        user = await users_col.find_one({"_id": obj_id})
        if not user or not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User inactive or not found.",
            )

        new_access_token = create_access_token(str(user["_id"]), role=user.get("role", "User"))
        new_refresh_token = create_refresh_token(str(user["_id"]), role=user.get("role", "User"))

        # Blacklist old refresh token
        await tokens_col.insert_one({"token": request.refresh_token, "blacklisted_at": datetime.now(timezone.utc)})

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "user": format_user_doc(user),
        }

    async def signout(self, db: AsyncIOMotorDatabase, token: str) -> Dict[str, str]:
        tokens_col = db["token_blacklist"]
        blacklisted = await tokens_col.find_one({"token": token}, {"_id": 1})
        if not blacklisted:
            await tokens_col.insert_one({"token": token, "blacklisted_at": datetime.now(timezone.utc)})

        return {"message": "Successfully signed out."}

    async def forgot_password(self, db: AsyncIOMotorDatabase, request: ForgotPasswordRequest) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)
        user = await find_user_by_email(users_col, email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Account not found with this email address. Please create an account first.",
            )

        now = datetime.now(timezone.utc)
        existing_otp = str(user.get("reset_otp_code") or "").strip()
        existing_expires_at = user.get("reset_otp_expires_at")
        if existing_expires_at and existing_expires_at.tzinfo is None:
            existing_expires_at = existing_expires_at.replace(tzinfo=timezone.utc)

        # Reuse recent reset OTP if generated within the last 60 seconds
        if existing_otp and existing_expires_at and existing_expires_at > now:
            remaining_secs = (existing_expires_at - now).total_seconds()
            if remaining_secs > (settings.OTP_EXPIRE_MINUTES * 60 - 60):
                otp_code = existing_otp
                reset_otp_expires_at = existing_expires_at
            else:
                otp_code = email_service.generate_otp()
                reset_otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
        else:
            otp_code = email_service.generate_otp()
            reset_otp_expires_at = now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        await users_col.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_otp_code": otp_code, "reset_otp_expires_at": reset_otp_expires_at, "updated_at": now}},
        )

        await email_service.send_reset_password_otp(email, otp_code)
        return {
            "message": "Password reset OTP has been sent to your email address.",
            "otp_debug": otp_code,
        }

    async def reset_password(self, db: AsyncIOMotorDatabase, request: ResetPasswordRequest) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)
        user = await find_user_by_email(users_col, email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        reset_otp_code = str(user.get("reset_otp_code") or "").strip()
        reset_otp_expires_at = user.get("reset_otp_expires_at")
        input_otp = str(request.otp or "").strip()

        # Check expiration first if timestamps exist
        if reset_otp_expires_at:
            if reset_otp_expires_at.tzinfo is None:
                reset_otp_expires_at = reset_otp_expires_at.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > reset_otp_expires_at:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Password reset OTP has expired. Please request a new one.",
                )

        if not reset_otp_code or reset_otp_code != input_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid password reset OTP code.",
            )

        now = datetime.now(timezone.utc)
        update_data = {
            "reset_otp_code": None,
            "reset_otp_expires_at": None,
            "updated_at": now,
        }

        # If new_password is provided, update password
        if request.new_password:
            if request.new_password != request.confirm_new_password:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Passwords do not match.",
                )
            validate_password_strength(request.new_password)
            update_data["hashed_password"] = hash_password(request.new_password)

        await users_col.update_one({"_id": user["_id"]}, {"$set": update_data})
        user.update(update_data)

        access_token = create_access_token(str(user["_id"]), role=user.get("role", "User"))
        refresh_token = create_refresh_token(str(user["_id"]), role=user.get("role", "User"))

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": format_user_doc(user),
        }

    async def change_password(
        self, db: AsyncIOMotorDatabase, user: dict, request: ChangePasswordRequest
    ) -> Dict[str, str]:
        users_col = db["users"]

        if not verify_password(request.old_password, user.get("hashed_password", "")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        if request.new_password != request.confirm_new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New passwords do not match.",
            )

        validate_password_strength(request.new_password)

        await users_col.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "hashed_password": hash_password(request.new_password),
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )

        return {"message": "Password changed successfully."}

    async def create_admin(
        self, db: AsyncIOMotorDatabase, request: CreateAdminRequest
    ) -> Dict[str, Any]:
        users_col = db["users"]
        email = normalize_email(request.email)

        if request.password != request.confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match.",
            )
        validate_password_strength(request.password)

        existing = await find_user_by_email(users_col, email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists.",
            )

        admin_model = UserModel(
            email=email,
            hashed_password=hash_password(request.password),
            role=UserRole.ADMIN,
            is_verified=True,
        )
        admin_dict = admin_model.model_dump(exclude={"id"})
        result = await users_col.insert_one(admin_dict)
        admin_dict["_id"] = result.inserted_id

        return {"message": "Admin user created successfully.", "user": format_user_doc(admin_dict)}

    async def delete_me(self, db: AsyncIOMotorDatabase, user: dict, password: str) -> Dict[str, str]:
        users_col = db["users"]
        user_details_col = db["user_details"]
        posts_col = db["posts"]
        likes_col = db["post_likes"]
        comments_col = db["post_comments"]
        follows_col = db["user_follows"]
        blocks_col = db["user_blocks"]
        saved_col = db["saved_posts"]

        if not password or not password.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password is required to delete your account.",
            )

        if not verify_password(password, user.get("hashed_password", "")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect password. Account deletion failed.",
            )

        user_id_str = str(user["_id"])
        await users_col.delete_one({"_id": user["_id"]})
        await user_details_col.delete_many({"user_id": user_id_str})
        await posts_col.delete_many({"user_id": user_id_str})
        await likes_col.delete_many({"user_id": user_id_str})
        await comments_col.delete_many({"user_id": user_id_str})
        await follows_col.delete_many({"$or": [{"follower_id": user_id_str}, {"following_id": user_id_str}]})
        await blocks_col.delete_many({"$or": [{"blocker_id": user_id_str}, {"blocked_id": user_id_str}]})
        await saved_col.delete_many({"user_id": user_id_str})

        return {"message": "User account deleted successfully."}


auth_service = AuthService()
