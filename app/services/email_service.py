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
            from_addr = settings.FROM_EMAIL or settings.SMTP_USER
            msg["From"] = f"Marine Social Navigation Fishing <{from_addr}>"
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
    def _build_otp_email_html(
        headline: str,
        subtitle: str,
        badge_text: str,
        otp_code: str,
        expire_minutes: int,
        security_text: str,
        app_name: str = "Marine Social Navigation Fishing",
        logo_url: Optional[str] = None,
    ) -> str:
        if not logo_url:
            logo_url = getattr(
                settings,
                "BRAND_LOGO_URL",
                "https://your-bucket.s3.us-east-1.amazonaws.com/brand/logo_brand.png",
            )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{headline}</title>
</head>
<body style="margin: 0; padding: 0; background-color: #06111C; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; color: #F8FAFC;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color: #06111C; padding: 36px 12px;">
        <tr>
            <td align="center">
                <!-- Main Card Container -->
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width: 520px; background-color: #0B1D30; border-radius: 20px; overflow: hidden; border: 1px solid #163656; box-shadow: 0 20px 45px rgba(0, 0, 0, 0.6);">
                    
                    <!-- Top Sport Accent Bar (Lime to Ocean Blue Gradient) -->
                    <tr>
                        <td style="height: 5px; background: linear-gradient(90deg, #7ED321 0%, #00B4D8 100%);"></td>
                    </tr>

                    <!-- Brand Header -->
                    <tr>
                        <td style="background-color: #081726; padding: 28px 24px 20px 24px; text-align: center; border-bottom: 1px solid #132E4A;">
                            <table role="presentation" border="0" cellpadding="0" cellspacing="0" align="center">
                                <tr>
                                    <td align="center">
                                        <a href="https://marine-navfishing.com" target="_blank" style="text-decoration: none; display: inline-block;">
                                            <img src="{logo_url}" alt="{app_name}" width="200" height="41" border="0" style="display: block; width: 200px; max-width: 100%; height: auto; margin: 0 auto; outline: none; text-decoration: none; border: 0;" />
                                        </a>
                                        <!-- Connect • Fish • Explore pill -->
                                        <div style="margin-top: 12px;">
                                            <span style="display: inline-block; background-color: rgba(126, 211, 33, 0.12); border: 1px solid rgba(126, 211, 33, 0.3); color: #7ED321; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; padding: 3px 12px; border-radius: 9999px;">
                                                Connect &bull; Fish &bull; Explore
                                            </span>
                                        </div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>

                    <!-- Card Body -->
                    <tr>
                        <td style="padding: 32px 28px 24px 28px;">
                            
                            <!-- Category Badge -->
                            <div style="text-align: center; margin-bottom: 14px;">
                                <span style="display: inline-block; background-color: rgba(56, 189, 248, 0.1); border: 1px solid rgba(56, 189, 248, 0.25); color: #38BDF8; font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.2px; padding: 5px 14px; border-radius: 9999px;">
                                    {badge_text}
                                </span>
                            </div>

                            <!-- Headline -->
                            <h1 style="margin: 0 0 10px 0; font-size: 23px; font-weight: 800; color: #FFFFFF; text-align: center; line-height: 1.3;">
                                {headline}
                            </h1>
                            <p style="margin: 0 0 24px 0; font-size: 14px; color: #94A3B8; text-align: center; line-height: 1.6;">
                                {subtitle}
                            </p>

                            <!-- The Prominent OTP Code Box -->
                            <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin: 0 0 24px 0;">
                                <tr>
                                    <td align="center">
                                        <div style="background-color: #061320; border: 2px solid #7ED321; border-radius: 16px; padding: 24px 18px; text-align: center; box-shadow: 0 0 30px rgba(126, 211, 33, 0.18);">
                                            <div style="font-size: 11px; font-weight: 700; letter-spacing: 2px; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                                                Verification Code
                                            </div>
                                            <!-- Huge Code Digits -->
                                            <div style="font-family: 'SF Pro Display', 'Courier New', Consolas, monospace; font-size: 40px; font-weight: 800; letter-spacing: 12px; color: #7ED321; text-shadow: 0 0 18px rgba(126, 211, 33, 0.5); padding-left: 12px; margin: 8px 0 12px 0;">
                                                {otp_code}
                                            </div>
                                            <!-- Expiration Timer Pill -->
                                            <div>
                                                <span style="display: inline-block; background-color: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.3); color: #38BDF8; font-size: 12px; font-weight: 600; padding: 4px 12px; border-radius: 9999px;">
                                                    ⏱ Code expires in {expire_minutes} minutes
                                                </span>
                                            </div>
                                        </div>
                                    </td>
                                </tr>
                            </table>

                            <!-- Security Alert Box -->
                            <div style="background-color: #081726; border-left: 4px solid #7ED321; border-radius: 10px; padding: 14px 16px; margin-bottom: 20px;">
                                <div style="font-size: 13px; font-weight: 700; color: #F8FAFC; margin-bottom: 4px;">
                                    🔒 Security Notice
                                </div>
                                <div style="font-size: 13px; color: #94A3B8; line-height: 1.5;">
                                    {security_text}
                                </div>
                            </div>

                            <p style="margin: 0; font-size: 12px; color: #64748B; text-align: center; line-height: 1.5;">
                                Never share this code with anyone. Marine Social Navigation will never ask for your verification code.
                            </p>

                        </td>
                    </tr>

                    <!-- Footer Section -->
                    <tr>
                        <td style="background-color: #081726; border-top: 1px solid #132E4A; padding: 24px 20px; text-align: center;">
                            <div style="font-size: 14px; font-weight: 700; color: #FFFFFF; margin-bottom: 4px;">
                                🎣 {app_name}
                            </div>
                            <div style="font-size: 12px; color: #7ED321; font-weight: 600; letter-spacing: 0.5px; margin-bottom: 10px;">
                                Built By Anglers For Anglers
                            </div>
                            <div style="font-size: 12px; color: #64748B; line-height: 1.6;">
                                Need assistance? Reach out to us at 
                                <a href="mailto:support@marine-navfishing.com" style="color: #38BDF8; text-decoration: none; font-weight: 600;">
                                    support@marine-navfishing.com
                                </a>
                            </div>
                            <div style="font-size: 11px; color: #475569; margin-top: 12px;">
                                &copy; 2026 {app_name}. All rights reserved.
                            </div>
                        </td>
                    </tr>

                </table>
            </td>
        </tr>
    </table>
</body>
</html>"""

    @staticmethod
    async def send_verification_otp(email: str, otp: str) -> None:
        """Send verification OTP email asynchronously in background with brand HTML styling."""
        logger.info(f"========== [EMAIL SERVICE: VERIFICATION OTP] ==========")
        logger.info(f"Recipient: {email}")
        logger.info(f"Verification OTP Code: {otp}")
        logger.info(f"=========================================================")

        subject = f"[{settings.PROJECT_NAME}] Email Verification Code"
        plain_text = (
            f"Hello,\n\n"
            f"Your email verification code is: {otp}\n\n"
            f"This code will expire in {settings.OTP_EXPIRE_MINUTES} minutes.\n\n"
            f"If you did not request this verification code, please ignore this email.\n\n"
            f"Best regards,\n"
            f"The Marine Social Navigation Fishing Team"
        )
        html_content = EmailService._build_otp_email_html(
            headline="Verify Your Email Address",
            subtitle="Welcome to Marine Social Navigation! Use the 6-digit verification code below to verify your email address and join the angler community:",
            badge_text="🛡️ Email Verification",
            otp_code=otp,
            expire_minutes=settings.OTP_EXPIRE_MINUTES,
            security_text="If you did not create an account or request this code, you can safely ignore this email. No account will be activated without your confirmation.",
        )

        asyncio.create_task(
            EmailService._send_email_async(
                to_email=email,
                subject=subject,
                body=plain_text,
                html_body=html_content,
            )
        )

    @staticmethod
    async def send_reset_password_otp(email: str, otp: str) -> None:
        """Send password reset OTP email asynchronously in background with brand HTML styling."""
        logger.info(f"========== [EMAIL SERVICE: RESET PASSWORD OTP] ==========")
        logger.info(f"Recipient: {email}")
        logger.info(f"Reset Password OTP Code: {otp}")
        logger.info(f"=========================================================")

        subject = f"[{settings.PROJECT_NAME}] Password Reset Code"
        plain_text = (
            f"Hello,\n\n"
            f"Your password reset code is: {otp}\n\n"
            f"This code will expire in {settings.OTP_EXPIRE_MINUTES} minutes.\n\n"
            f"If you did not request a password reset, please ignore this email.\n\n"
            f"Best regards,\n"
            f"The Marine Social Navigation Fishing Team"
        )
        html_content = EmailService._build_otp_email_html(
            headline="Password Reset Request",
            subtitle="We received a request to reset the password for your Marine Social Navigation account. Use the 6-digit code below to set up a new password:",
            badge_text="🔐 Security Verification",
            otp_code=otp,
            expire_minutes=settings.OTP_EXPIRE_MINUTES,
            security_text="If you did not request a password reset, you can safely ignore this email. Your password will remain unchanged and your account is secure.",
        )

        asyncio.create_task(
            EmailService._send_email_async(
                to_email=email,
                subject=subject,
                body=plain_text,
                html_body=html_content,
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
        app_name = "Marine Social Navigation Fishing"
        logo_url = getattr(
            settings,
            "BRAND_LOGO_URL",
            "https://your-bucket.s3.us-east-1.amazonaws.com/brand/logo_brand.png",
        )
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
                        <td style="background: linear-gradient(135deg, #081726 0%, #0f172a 100%); padding: 26px 32px; text-align: center;">
                            <a href="https://marine-navfishing.com" target="_blank" style="text-decoration: none; display: inline-block;">
                                <img src="{logo_url}" alt="{app_name}" width="200" height="41" border="0" style="display: block; width: 200px; max-width: 100%; height: auto; margin: 0 auto; outline: none; text-decoration: none; border: 0;" />
                            </a>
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

