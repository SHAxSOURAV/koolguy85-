import asyncio
import logging
import random
from email.message import EmailMessage

from typing import Optional
import aiosmtplib
from app.core.config import settings

logger = logging.getLogger("email_service")


class EmailService:
    @staticmethod
    def generate_otp() -> str:
        """Generate a random 6-digit numerical OTP code."""
        return f"{random.randint(100000, 999999)}"

    @staticmethod
    async def _send_email_async(
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
    ) -> None:
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            logger.info(f"SMTP credentials not set; simulated email dispatch to {to_email} (Subject: {subject})")
            return

        try:
            msg = EmailMessage()
            msg["From"] = settings.FROM_EMAIL or settings.SMTP_USER
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.set_content(body)

            if html_body:
                msg.add_alternative(html_body, subtype="html")

            await aiosmtplib.send(
                msg,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                start_tls=True,
                timeout=10,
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

    @staticmethod
    async def send_trip_cancellation_email(
        email: str,
        recipient_name: str,
        owner_name: str,
        trip_title: str,
        trip_date: str,
        trip_time: str,
        location: str,
        reason: Optional[str] = None,
    ) -> None:
        """Send a beautifully designed trip cancellation email to a confirmed participant."""
        app_name = settings.PROJECT_NAME or "Fishing Buddy"
        subject = f"[{app_name}] Trip Cancelled: {trip_title}"
        safe_recipient = recipient_name or "Angler"
        safe_owner = owner_name or "The trip host"
        safe_reason = reason.strip() if (reason and reason.strip()) else "No specific reason provided by host."

        logger.info(f"========== [EMAIL SERVICE: TRIP CANCELLATION] ==========")
        logger.info(f"Recipient: {email} ({safe_recipient})")
        logger.info(f"Trip: {trip_title} (Host: {safe_owner})")
        logger.info(f"Reason: {safe_reason}")
        logger.info(f"=========================================================")

        plain_text = (
            f"Hello {safe_recipient},\n\n"
            f"We are writing to let you know that the fishing trip '{trip_title}' has been cancelled by {safe_owner}.\n\n"
            f"Cancellation Reason: {safe_reason}\n\n"
            f"Trip Details:\n"
            f"- Trip: {trip_title}\n"
            f"- Date: {trip_date}\n"
            f"- Time: {trip_time}\n"
            f"- Location: {location or 'Not specified'}\n"
            f"- Host: {safe_owner}\n\n"
            f"We apologize for any inconvenience caused. You can browse other upcoming trips or connect with fellow anglers anytime on {app_name}.\n\n"
            f"Best regards,\n"
            f"The {app_name} Team"
        )

        reason_html = (
            f"""
            <div style="background-color: #fff1f2; border-left: 4px solid #f43f5e; padding: 14px 18px; margin: 20px 0; border-radius: 6px;">
                <p style="margin: 0 0 6px 0; font-size: 13px; font-weight: 700; color: #9f1239; text-transform: uppercase; letter-spacing: 0.5px;">Host's Cancellation Reason</p>
                <p style="margin: 0; font-size: 15px; color: #881337; line-height: 1.5;">{safe_reason}</p>
            </div>
            """
            if (reason and reason.strip())
            else ""
        )

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1e293b;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #f1f5f9; padding: 30px 15px;">
        <tr>
            <td align="center">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width: 580px; background-color: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.03);">
                    <!-- Brand Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); padding: 28px 32px; text-align: center;">
                            <span style="display: inline-block; font-size: 22px; font-weight: 800; color: #38bdf8; letter-spacing: 0.5px; text-decoration: none;">
                                🎣 {app_name}
                            </span>
                        </td>
                    </tr>

                    <!-- Status Pill & Title -->
                    <tr>
                        <td style="padding: 32px 32px 10px 32px; text-align: center;">
                            <span style="display: inline-block; background-color: #fee2e2; color: #ef4444; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; padding: 6px 14px; border-radius: 9999px; margin-bottom: 12px;">
                                Trip Cancelled
                            </span>
                            <h1 style="margin: 8px 0 0 0; font-size: 24px; font-weight: 700; color: #0f172a; line-height: 1.3;">
                                Trip Cancellation Notice
                            </h1>
                        </td>
                    </tr>

                    <!-- Main Content -->
                    <tr>
                        <td style="padding: 16px 32px 24px 32px; font-size: 15px; line-height: 1.6; color: #475569;">
                            <p style="margin: 0 0 16px 0;">
                                Hi <strong>{safe_recipient}</strong>,
                            </p>
                            <p style="margin: 0 0 16px 0;">
                                We are writing to let you know that the fishing trip <strong style="color: #0f172a;">"{trip_title}"</strong> has been cancelled by host <strong style="color: #0f172a;">{safe_owner}</strong>.
                            </p>

                            {reason_html}

                            <!-- Trip Details Box -->
                            <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin: 24px 0;">
                                <h3 style="margin: 0 0 14px 0; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px; color: #64748b;">
                                    Cancelled Trip Details
                                </h3>
                                <table width="100%" cellspacing="0" cellpadding="0" border="0" style="font-size: 14px;">
                                    <tr>
                                        <td style="padding: 6px 0; color: #64748b; width: 35%; font-weight: 500;">Trip Name:</td>
                                        <td style="padding: 6px 0; color: #0f172a; font-weight: 600;">{trip_title}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 6px 0; color: #64748b; font-weight: 500;">Date & Time:</td>
                                        <td style="padding: 6px 0; color: #0f172a; font-weight: 600;">{trip_date} &bull; {trip_time}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 6px 0; color: #64748b; font-weight: 500;">Location:</td>
                                        <td style="padding: 6px 0; color: #0f172a; font-weight: 600;">{location or 'Not specified'}</td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 6px 0; color: #64748b; font-weight: 500;">Host:</td>
                                        <td style="padding: 6px 0; color: #0f172a; font-weight: 600;">{safe_owner}</td>
                                    </tr>
                                </table>
                            </div>

                            <p style="margin: 0 0 12px 0; color: #64748b; font-size: 14px;">
                                We apologize for any inconvenience this may cause to your plans. You can check the app to explore other upcoming fishing trips or plan a new one with buddy anglers!
                            </p>
                        </td>
                    </tr>

                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #f8fafc; border-top: 1px solid #e2e8f0; padding: 24px 32px; text-align: center; font-size: 12px; color: #94a3b8; line-height: 1.5;">
                            <p style="margin: 0 0 4px 0;">This is an automated notification from <strong>{app_name}</strong>.</p>
                            <p style="margin: 0;">&copy; 2026 {app_name}. All rights reserved.</p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>"""

        asyncio.create_task(
            email_service._send_email_async(
                to_email=email,
                subject=subject,
                body=plain_text,
                html_body=html_content,
            )
        )


email_service = EmailService()

