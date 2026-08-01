import asyncio
import logging
import random
from email.message import EmailMessage

import aiosmtplib
from app.core.config import settings

logger = logging.getLogger("email_service")


class EmailService:
    @staticmethod
    def generate_otp() -> str:
        """Generate a random 6-digit numerical OTP code."""
        return f"{random.randint(100000, 999999)}"

    @staticmethod
    async def _send_email_async(to_email: str, subject: str, body: str) -> None:
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            return

        try:
            msg = EmailMessage()
            msg["From"] = settings.FROM_EMAIL or settings.SMTP_USER
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.set_content(body)

            await aiosmtplib.send(
                msg,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                start_tls=True,
                timeout=2,
            )
            logger.info(f"Successfully sent email to {to_email}")
        except Exception as e:
            logger.error(f"SMTP delivery background notice for {to_email}: {e}")

    @staticmethod
    async def send_verification_otp(email: str, otp: str) -> None:
        """Send verification OTP email asynchronously in background."""
        logger.info(f"========== [EMAIL SERVICE: VERIFICATION OTP] ==========")
        logger.info(f"Recipient: {email}")
        logger.info(f"Verification OTP Code: {otp}")
        logger.info(f"=========================================================")

        asyncio.create_task(
            EmailService._send_email_async(
                email,
                f"[{settings.PROJECT_NAME}] Email Verification Code",
                f"Hello,\n\nYour email verification code is: {otp}\n\nThis code will expire in {settings.OTP_EXPIRE_MINUTES} minutes.\n\nThank you!",
            )
        )

    @staticmethod
    async def send_reset_password_otp(email: str, otp: str) -> None:
        """Send password reset OTP email asynchronously in background."""
        logger.info(f"========== [EMAIL SERVICE: RESET PASSWORD OTP] ==========")
        logger.info(f"Recipient: {email}")
        logger.info(f"Reset Password OTP Code: {otp}")
        logger.info(f"=========================================================")

        asyncio.create_task(
            EmailService._send_email_async(
                email,
                f"[{settings.PROJECT_NAME}] Password Reset Code",
                f"Hello,\n\nYour password reset code is: {otp}\n\nThis code will expire in {settings.OTP_EXPIRE_MINUTES} minutes.\n\nIf you did not request a password reset, please ignore this email.",
            )
        )


email_service = EmailService()
