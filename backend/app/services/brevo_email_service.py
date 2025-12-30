"""
Brevo Email Service

Handles transactional email sending via Brevo API for email verification.
Supports webhook tracking for delivery, bounce, and open events.
"""

import html
from typing import Any

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.email_verification_event import EmailVerificationEvent

logger = structlog.get_logger(__name__)


class BrevoEmailService:
    """
    Service for sending transactional emails via Brevo API.

    Features:
    - Send verification emails with custom templates
    - Track email delivery status
    - Handle Brevo webhook events
    - Log all events to email_verification_events table
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Brevo Email Service.

        Args:
            api_key: Brevo API key (default: from settings.BREVO_API_KEY)
        """
        self.api_key = api_key or settings.BREVO_API_KEY
        self.api_url = "https://api.brevo.com/v3/smtp/email"
        self.from_email = settings.BREVO_FROM_EMAIL
        self.from_name = settings.BREVO_FROM_NAME
        self.frontend_url = settings.FRONTEND_URL

        logger.info(
            "brevo_email_service_initialized",
            from_email=self.from_email,
            api_configured=bool(self.api_key),
        )

    async def send_verification_email(
        self,
        user_id: int,
        email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: str | None = None,
        user_agent: str | None = None,
    ) -> bool:
        """
        Send email verification email to user.

        Args:
            user_id: User ID
            email: Email address to send to
            verification_url: Full verification URL with token
            db: Database session
            source_ip: Request IP address (for logging)
            user_agent: User agent string (for logging)

        Returns:
            bool: True if email sent successfully, False otherwise
        """
        subject = "Verify your PodForger email address"
        html_content = self._get_verification_email_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="verification_email_sent",
            db=db,
            source_ip=source_ip,
            user_agent=user_agent,
        )

    async def send_verification_resend_email(
        self,
        user_id: int,
        email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: str | None = None,
    ) -> bool:
        """
        Send verification email resend (user clicked 'Resend').

        Same content as initial verification, but tracks as 'verification_email_resent'.
        """
        subject = "Verify your PodForger email address"
        html_content = self._get_verification_email_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="verification_email_resent",
            db=db,
            source_ip=source_ip,
        )

    async def send_email_change_verification(
        self,
        user_id: int,
        new_email: str,
        verification_url: str,
        db: AsyncSession,
        source_ip: str | None = None,
    ) -> bool:
        """
        Send verification email to NEW email address during email change.

        Args:
            user_id: User ID
            new_email: New email address to verify
            verification_url: Verification URL with token
            db: Database session
            source_ip: Request IP address

        Returns:
            bool: True if sent successfully
        """
        subject = "Verify your new PodForger email address"
        html_content = self._get_email_change_verification_template(verification_url)

        return await self._send_email(
            user_id=user_id,
            to_email=new_email,
            subject=subject,
            html_content=html_content,
            event_type="email_change_verification_sent",
            db=db,
            source_ip=source_ip,
        )

    async def send_password_reset_email(
        self,
        user_id: int,
        email: str,
        reset_url: str,
        db: AsyncSession,
        source_ip: str | None = None,
    ) -> bool:
        """
        Send password reset email to user (F070).

        Args:
            user_id: User ID
            email: Email address to send to
            reset_url: Full password reset URL with token
            db: Database session
            source_ip: Request IP address (for logging)

        Returns:
            bool: True if email sent successfully, False otherwise
        """
        subject = "Reset your PodForger password"
        html_content = self._get_password_reset_template(reset_url)

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="password_reset_email_sent",
            db=db,
            source_ip=source_ip,
        )

    async def send_quota_insufficient_email(
        self,
        user_id: int,
        email: str,
        first_name: str,
        monthly_quota: int,
        monthly_used: int,
        alacarte_balance: int,
        db: AsyncSession,
    ) -> bool:
        """
        Send email when user's quota is exhausted (DD-F060).

        Args:
            user_id: User ID
            email: Email address
            first_name: User's first name
            monthly_quota: Monthly quota in minutes
            monthly_used: Minutes used this month
            alacarte_balance: Remaining a la carte minutes
            db: Database session

        Returns:
            bool: True if sent successfully
        """
        subject = "You've reached your PodForger monthly limit"
        html_content = self._get_quota_insufficient_template(
            first_name=first_name,
            monthly_quota=monthly_quota,
            monthly_used=monthly_used,
            alacarte_balance=alacarte_balance,
        )

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="quota_insufficient_email_sent",
            db=db,
        )

    async def send_schedule_paused_email(
        self,
        user_id: int,
        email: str,
        first_name: str,
        podcast_title: str,
        schedule_description: str,
        pause_reason: str,
        consecutive_failures: int,
        db: AsyncSession,
    ) -> bool:
        """
        Send email when a schedule is automatically paused (DD-F060).

        Args:
            user_id: User ID
            email: Email address
            first_name: User's first name
            podcast_title: Title of the podcast
            schedule_description: Schedule description (e.g., "Daily at 9am")
            pause_reason: Reason for pause (quota_exceeded, max_retries, etc.)
            consecutive_failures: Number of consecutive failures
            db: Database session

        Returns:
            bool: True if sent successfully
        """
        subject = f"Schedule paused: {podcast_title}"
        html_content = self._get_schedule_paused_template(
            first_name=first_name,
            podcast_title=podcast_title,
            schedule_description=schedule_description,
            pause_reason=pause_reason,
            consecutive_failures=consecutive_failures,
        )

        return await self._send_email(
            user_id=user_id,
            to_email=email,
            subject=subject,
            html_content=html_content,
            event_type="schedule_paused_email_sent",
            db=db,
        )

    async def send_email_change_notification(
        self,
        user_id: int,
        old_email: str,
        new_email: str,
        cancellation_url: str,
        db: AsyncSession,
        source_ip: str | None = None,
    ) -> bool:
        """
        Send notification to OLD email address about email change request.

        Args:
            user_id: User ID
            old_email: Current email address
            new_email: Requested new email address
            cancellation_url: URL to cancel email change
            db: Database session
            source_ip: Request IP address

        Returns:
            bool: True if sent successfully
        """
        subject = "Email change requested on your PodForger account"
        html_content = self._get_email_change_notification_template(
            old_email, new_email, cancellation_url
        )

        return await self._send_email(
            user_id=user_id,
            to_email=old_email,
            subject=subject,
            html_content=html_content,
            event_type="email_change_notification_sent",
            db=db,
            source_ip=source_ip,
        )

    async def send_episode_completed_email(
        self,
        user_id: int,
        to_email: str,
        first_name: str,
        podcast_title: str,
        episode_title: str,
        podcast_id: int,
        episode_id: int,
        db: AsyncSession,
    ) -> bool:
        """
        Send email notification when episode generation completes (F097).

        Args:
            user_id: User ID for tracking
            to_email: Recipient email address
            first_name: User's first name for personalization
            podcast_title: Name of the podcast
            episode_title: Title of the completed episode
            podcast_id: ID of the podcast for generating URL
            episode_id: ID for generating episode URL
            db: Database session for event tracking

        Returns:
            True if email sent successfully, False otherwise
        """
        subject = f"Your episode is ready: {episode_title}"
        html_content = self._get_episode_completed_template(
            first_name=first_name,
            podcast_title=podcast_title,
            episode_title=episode_title,
            podcast_id=podcast_id,
            episode_id=episode_id,
        )

        return await self._send_email(
            user_id=user_id,
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            event_type="episode_completed_email_sent",
            db=db,
        )

    async def _send_email(
        self,
        user_id: int,
        to_email: str,
        subject: str,
        html_content: str,
        event_type: str,
        db: AsyncSession,
        source_ip: str | None = None,
        user_agent: str | None = None,
    ) -> bool:
        """
        Internal method to send email via Brevo API and track event.

        Args:
            user_id: User ID
            to_email: Recipient email
            subject: Email subject
            html_content: HTML email body
            event_type: Event type for tracking
            db: Database session
            source_ip: Request IP address
            user_agent: User agent string

        Returns:
            bool: True if sent successfully
        """
        try:
            # Prepare Brevo API request
            headers: dict[str, str] = {
                "accept": "application/json",
                "api-key": self.api_key or "",
                "content-type": "application/json",
            }

            payload: dict[str, Any] = {
                "sender": {
                    "name": self.from_name,
                    "email": self.from_email,
                },
                "to": [
                    {
                        "email": to_email,
                    }
                ],
                "subject": subject,
                "htmlContent": html_content,
            }

            # Send email via Brevo API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=payload,
                    timeout=10.0,
                )
                response.raise_for_status()

                response_data = response.json()
                message_id = response_data.get("messageId")

            # Track successful send
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="success",
                source_ip=source_ip,
                user_agent=user_agent,
                brevo_message_id=message_id,
            )
            db.add(event)
            await db.commit()

            logger.info(
                "email_sent_successfully",
                user_id=user_id,
                email=to_email,
                event_type=event_type,
                message_id=message_id,
            )

            return True

        except httpx.HTTPStatusError as e:
            # Brevo API error (4xx, 5xx)
            error_message = f"Brevo API error: {e.response.status_code} - {e.response.text}"

            # Track failure
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="failure",
                source_ip=source_ip,
                user_agent=user_agent,
                error_message=error_message,
            )
            db.add(event)
            await db.commit()

            logger.error(
                "email_send_failed_brevo_api_error",
                user_id=user_id,
                email=to_email,
                status_code=e.response.status_code,
                error=error_message,
            )

            return False

        except Exception as e:
            # Network error or other exception
            error_message = f"Email send exception: {str(e)}"

            # Track failure
            event = EmailVerificationEvent(
                user_id=user_id,
                email_address=to_email,
                event_type=event_type,
                event_status="failure",
                source_ip=source_ip,
                user_agent=user_agent,
                error_message=error_message,
            )
            db.add(event)
            await db.commit()

            logger.error(
                "email_send_failed_exception",
                user_id=user_id,
                email=to_email,
                error=str(e),
            )

            return False

    async def handle_webhook(
        self,
        webhook_data: dict[str, Any],
        db: AsyncSession,
    ) -> None:
        """
        Handle Brevo webhook events (delivered, bounced, opened, etc.).

        Args:
            webhook_data: Raw webhook payload from Brevo
            db: Database session

        Webhook Event Types:
        - delivered: Email successfully delivered
        - soft_bounce: Temporary delivery failure
        - hard_bounce: Permanent delivery failure
        - opened: Email opened by recipient
        - clicked: Link clicked in email
        """
        try:
            event_name: str | None = webhook_data.get("event")
            email_address: str | None = webhook_data.get("email")
            message_id: str | None = webhook_data.get("message-id")

            # Map Brevo event to our event_status
            status_mapping: dict[str, str] = {
                "delivered": "delivered",
                "soft_bounce": "bounced",
                "hard_bounce": "bounced",
                "opened": "opened",
                "clicked": "opened",  # Treat clicked as opened
            }

            event_status = status_mapping.get(event_name or "", "success")

            # Find original verification event by message_id
            result = await db.execute(
                select(EmailVerificationEvent)
                .where(EmailVerificationEvent.brevo_message_id == message_id)
                .order_by(EmailVerificationEvent.created_at.desc())
                .limit(1)
            )
            original_event = result.scalar_one_or_none()

            if original_event:
                # Create new event for webhook status update
                webhook_event = EmailVerificationEvent(
                    user_id=original_event.user_id,
                    email_address=email_address,
                    event_type=original_event.event_type,
                    event_status=event_status,
                    brevo_message_id=message_id,
                    brevo_event_data=webhook_data,
                )
                db.add(webhook_event)
                await db.commit()

                logger.info(
                    "webhook_event_processed",
                    event_name=event_name,
                    email=email_address,
                    message_id=message_id,
                    status=event_status,
                )
            else:
                logger.warning(
                    "webhook_event_no_original_found",
                    message_id=message_id,
                    email=email_address,
                )

        except Exception as e:
            logger.error(
                "webhook_processing_failed",
                error=str(e),
                webhook_data=webhook_data,
            )

    # ====================================================================
    # Email Templates (Plain HTML)
    # ====================================================================

    def _get_verification_email_template(self, verification_url: str) -> str:
        """
        HTML template for email verification.

        Args:
            verification_url: Full URL with verification token

        Returns:
            HTML email content
        """
        # Escape user inputs to prevent XSS
        safe_url = html.escape(verification_url)

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Your Email</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Verify Your Email</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            Welcome to <strong>PodForger</strong>! We're excited to have you on board.
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            To start creating AI-powered podcasts, please verify your email address by clicking the button below:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="{safe_url}"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Verify Email Address
            </a>
        </div>

        <p style="font-size: 14px; color: #666; margin-top: 30px;">
            If the button doesn't work, copy and paste this link into your browser:
        </p>
        <p style="font-size: 14px; color: #667eea; word-break: break-all;">
            {safe_url}
        </p>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 12px; color: #999;">
            This verification link will expire in <strong>24 hours</strong>.
        </p>

        <p style="font-size: 12px; color: #999;">
            If you didn't create a PodForger account, you can safely ignore this email.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com" style="color: #667eea; text-decoration: none;">Visit our website</a> |
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_email_change_verification_template(self, verification_url: str) -> str:
        """HTML template for email change verification (sent to NEW email)."""
        # Escape user inputs to prevent XSS
        safe_url = html.escape(verification_url)

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Verify Your New Email</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Verify Your New Email</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            You've requested to change your PodForger email address to this email.
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            To complete this email change, please click the button below to verify this email address:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="{safe_url}"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Verify New Email
            </a>
        </div>

        <p style="font-size: 14px; color: #666; margin-top: 30px;">
            If the button doesn't work, copy and paste this link:
        </p>
        <p style="font-size: 14px; color: #667eea; word-break: break-all;">
            {safe_url}
        </p>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #856404;">
                <strong>⚠️ Important:</strong> If you didn't request this email change, someone may be trying to access your account. The request will expire in 24 hours if not verified.
            </p>
        </div>

        <p style="font-size: 12px; color: #999;">
            This verification link expires in <strong>24 hours</strong>.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
    </div>
</body>
</html>
"""

    def _get_email_change_notification_template(
        self, old_email: str, new_email: str, cancellation_url: str
    ) -> str:
        """HTML template for email change notification (sent to OLD email)."""
        # Escape all user inputs to prevent XSS
        safe_old_email = html.escape(old_email)
        safe_new_email = html.escape(new_email)
        safe_cancel_url = html.escape(cancellation_url)

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0;">
    <title>Email Change Request</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #ff6b6b; padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">⚠️ Email Change Request</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            A request has been made to change your PodForger email address:
        </p>

        <div style="background: white; border: 1px solid #ddd; padding: 20px; border-radius: 6px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">
                <strong>Current email:</strong> {safe_old_email}
            </p>
            <p style="margin: 0; font-size: 14px; color: #666;">
                <strong>New email:</strong> {safe_new_email}
            </p>
        </div>

        <div style="background: #f8d7da; border-left: 4px solid #dc3545; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #721c24;">
                <strong>If you made this request:</strong> A verification email has been sent to the new email address. Your current email ({safe_old_email}) will remain active until the new email is verified.
            </p>
        </div>

        <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #856404;">
                <strong>If you did NOT request this change:</strong> Click the button below to cancel this request immediately:
            </p>

            <div style="text-align: center; margin-top: 15px;">
                <a href="{safe_cancel_url}"
                   style="display: inline-block; background: #dc3545; color: white; padding: 12px 25px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 14px;">
                    Cancel Email Change
                </a>
            </div>
        </div>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 12px; color: #999;">
            This request will expire in <strong>24 hours</strong> if the new email is not verified.
        </p>

        <p style="font-size: 12px; color: #999;">
            If you have concerns about your account security, please contact our support team immediately.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Contact Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_password_reset_template(self, reset_url: str) -> str:
        """
        HTML template for password reset email (F070).

        Args:
            reset_url: Full URL with reset token

        Returns:
            HTML email content
        """
        # Escape user inputs to prevent XSS
        safe_url = html.escape(reset_url)

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Reset Your Password</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Reset Your Password</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            You recently requested to reset your password for your <strong>PodForger</strong> account.
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            Click the button below to reset your password:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="{safe_url}"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Reset Password
            </a>
        </div>

        <p style="font-size: 14px; color: #666; margin-top: 30px;">
            If the button doesn't work, copy and paste this link into your browser:
        </p>
        <p style="font-size: 14px; color: #667eea; word-break: break-all;">
            {safe_url}
        </p>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <div style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #856404;">
                <strong>Security Note:</strong> This password reset link will expire in <strong>1 hour</strong>.
            </p>
        </div>

        <p style="font-size: 12px; color: #999;">
            If you didn't request a password reset, you can safely ignore this email. Your password will remain unchanged.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com" style="color: #667eea; text-decoration: none;">Visit our website</a> |
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_quota_insufficient_template(
        self,
        first_name: str,
        monthly_quota: int,
        monthly_used: int,
        alacarte_balance: int,
    ) -> str:
        """
        HTML template for quota insufficient email (DD-F060).

        Args:
            first_name: User's first name
            monthly_quota: Monthly quota in minutes
            monthly_used: Minutes used this month
            alacarte_balance: Remaining a la carte minutes

        Returns:
            HTML email content
        """
        safe_name = html.escape(first_name or "there")

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Monthly Limit Reached</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Monthly Limit Reached</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            Hi {safe_name},
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            You've used all <strong>{monthly_quota} minutes</strong> of your monthly audio generation quota. Your scheduled episode generation has been paused until your quota resets.
        </p>

        <div style="background: white; border: 1px solid #ddd; padding: 20px; border-radius: 6px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">
                <strong>This month:</strong> {monthly_used} / {monthly_quota} minutes used
            </p>
            <p style="margin: 0; font-size: 14px; color: #666;">
                <strong>A la carte balance:</strong> {alacarte_balance} minutes remaining
            </p>
        </div>

        <p style="font-size: 16px; margin-bottom: 20px;">
            <strong>Want to keep creating episodes?</strong> You have two options:
        </p>

        <div style="text-align: center; margin: 30px 0;">
            <a href="https://podforger.com/pricing"
               style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px; margin-right: 10px;">
                Upgrade Your Plan
            </a>
            <a href="https://podforger.com/dashboard/settings/billing"
               style="display: inline-block; background: white; color: #667eea; border: 2px solid #667eea; padding: 12px 28px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                Buy More Minutes
            </a>
        </div>

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 14px; color: #666;">
            Your monthly quota will reset at the start of your next billing period. You can also purchase a la carte minutes that never expire.
        </p>

        <p style="font-size: 12px; color: #999;">
            If you have any questions, please contact our support team.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com" style="color: #667eea; text-decoration: none;">Visit our website</a> |
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_schedule_paused_template(
        self,
        first_name: str,
        podcast_title: str,
        schedule_description: str,
        pause_reason: str,
        consecutive_failures: int,
    ) -> str:
        """
        HTML template for schedule paused email (DD-F060).

        Args:
            first_name: User's first name
            podcast_title: Title of the podcast
            schedule_description: Schedule description
            pause_reason: Reason for pause
            consecutive_failures: Number of consecutive failures

        Returns:
            HTML email content
        """
        safe_name = html.escape(first_name or "there")
        safe_title = html.escape(podcast_title)
        safe_description = html.escape(schedule_description)

        # Map pause reasons to user-friendly messages
        reason_messages = {
            "quota_exceeded": "You've reached your monthly audio generation limit.",
            "max_retries": f"The schedule failed {consecutive_failures} times in a row.",
            "manual": "The schedule was manually paused.",
            "system_error": "A system error occurred during episode generation.",
        }
        reason_message = reason_messages.get(pause_reason, f"Pause reason: {pause_reason}")

        # Determine action based on pause reason
        if pause_reason == "quota_exceeded":
            action_html = """
            <p style="font-size: 16px; margin-bottom: 20px;">
                <strong>To resume your schedule:</strong>
            </p>
            <ul style="font-size: 14px; color: #666; padding-left: 20px;">
                <li>Wait for your monthly quota to reset</li>
                <li>Upgrade your plan for more minutes</li>
                <li>Purchase a la carte minutes</li>
            </ul>
            <div style="text-align: center; margin: 30px 0;">
                <a href="https://podforger.com/pricing"
                   style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                    Upgrade Plan
                </a>
            </div>
            """
        elif pause_reason == "max_retries":
            action_html = f"""
            <p style="font-size: 16px; margin-bottom: 20px;">
                <strong>What happened:</strong> Your schedule failed {consecutive_failures} times consecutively, so we automatically paused it to prevent further issues.
            </p>
            <p style="font-size: 16px; margin-bottom: 20px;">
                <strong>To resume your schedule:</strong>
            </p>
            <ul style="font-size: 14px; color: #666; padding-left: 20px;">
                <li>Check your podcast settings and RSS feed configuration</li>
                <li>Review the error logs in your dashboard</li>
                <li>Once the issue is resolved, manually resume the schedule</li>
            </ul>
            <div style="text-align: center; margin: 30px 0;">
                <a href="https://podforger.com/dashboard/schedules"
                   style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                    View Schedules
                </a>
            </div>
            """
        else:
            action_html = """
            <p style="font-size: 16px; margin-bottom: 20px;">
                <strong>To resume your schedule:</strong> Visit your dashboard and manually resume the schedule when ready.
            </p>
            <div style="text-align: center; margin: 30px 0;">
                <a href="https://podforger.com/dashboard/schedules"
                   style="display: inline-block; background: #667eea; color: white; padding: 14px 30px; text-decoration: none; border-radius: 6px; font-weight: bold; font-size: 16px;">
                    View Schedules
                </a>
            </div>
            """

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Schedule Paused</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: #ff9f43; padding: 30px; text-align: center; border-radius: 8px 8px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">Schedule Paused</h1>
    </div>

    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 8px 8px;">
        <p style="font-size: 16px; margin-bottom: 20px;">
            Hi {safe_name},
        </p>

        <p style="font-size: 16px; margin-bottom: 20px;">
            Your episode generation schedule for <strong>{safe_title}</strong> has been paused.
        </p>

        <div style="background: white; border: 1px solid #ddd; padding: 20px; border-radius: 6px; margin: 20px 0;">
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">
                <strong>Podcast:</strong> {safe_title}
            </p>
            <p style="margin: 0 0 10px 0; font-size: 14px; color: #666;">
                <strong>Schedule:</strong> {safe_description}
            </p>
            <p style="margin: 0; font-size: 14px; color: #666;">
                <strong>Reason:</strong> {reason_message}
            </p>
        </div>

        {action_html}

        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">

        <p style="font-size: 12px; color: #999;">
            If you need help, please contact our support team.
        </p>
    </div>

    <div style="text-align: center; margin-top: 20px; font-size: 12px; color: #999;">
        <p>© 2025 PodForger. All rights reserved.</p>
        <p>
            <a href="https://podforger.com" style="color: #667eea; text-decoration: none;">Visit our website</a> |
            <a href="https://podforger.com/support" style="color: #667eea; text-decoration: none;">Support</a>
        </p>
    </div>
</body>
</html>
"""

    def _get_episode_completed_template(
        self,
        first_name: str,
        podcast_title: str,
        episode_title: str,
        podcast_id: int,
        episode_id: int,
    ) -> str:
        """
        HTML template for episode completion notification (F097).

        Args:
            first_name: User's first name
            podcast_title: Title of the podcast
            episode_title: Title of the completed episode
            podcast_id: Podcast ID for generating URL
            episode_id: Episode ID for generating URL

        Returns:
            HTML email content
        """
        # Sanitize inputs for HTML to prevent XSS
        safe_first_name = html.escape(first_name)
        safe_podcast_title = html.escape(podcast_title)
        safe_episode_title = html.escape(episode_title)

        episode_url = f"{self.frontend_url}/podcasts/{podcast_id}/episodes/{episode_id}"

        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #0a0a0a;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <tr>
            <td style="background: linear-gradient(135deg, #667eea 0%, #1DB954 100%); padding: 30px; border-radius: 12px 12px 0 0;">
                <h1 style="color: white; margin: 0; font-size: 24px;">Episode Ready!</h1>
            </td>
        </tr>
        <tr>
            <td style="background-color: #1a1a1a; padding: 30px; border-radius: 0 0 12px 12px;">
                <p style="color: #e0e0e0; font-size: 16px; line-height: 1.6; margin: 0 0 20px 0;">
                    Hi {safe_first_name},
                </p>
                <p style="color: #e0e0e0; font-size: 16px; line-height: 1.6; margin: 0 0 20px 0;">
                    Great news! Your episode <strong style="color: #1DB954;">"{safe_episode_title}"</strong>
                    for <strong>{safe_podcast_title}</strong> has finished generating and is ready to listen.
                </p>
                <table width="100%" cellpadding="0" cellspacing="0">
                    <tr>
                        <td align="center" style="padding: 20px 0;">
                            <a href="{episode_url}"
                               style="background-color: #1DB954; color: white; padding: 14px 32px;
                                      text-decoration: none; border-radius: 25px; font-weight: 600;
                                      display: inline-block;">
                                Listen Now
                            </a>
                        </td>
                    </tr>
                </table>
                <p style="color: #888; font-size: 14px; margin: 20px 0 0 0; text-align: center;">
                    You can manage your email notifications in your
                    <a href="{self.frontend_url}/dashboard/settings" style="color: #1DB954;">account settings</a>.
                </p>
            </td>
        </tr>
        <tr>
            <td style="padding: 20px; text-align: center;">
                <p style="color: #666; font-size: 12px; margin: 0;">
                    PodForger - AI-Powered Podcast Generation
                </p>
            </td>
        </tr>
    </table>
</body>
</html>
"""
