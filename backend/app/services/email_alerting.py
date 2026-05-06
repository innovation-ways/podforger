"""
Email Alerting Service

Provides email notifications for critical system events such as episode generation failures.
"""

import os
from dataclasses import dataclass, field
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from enum import Enum
from typing import Any

import aiosmtplib
import structlog

logger = structlog.get_logger(__name__)


class AlertLevel(Enum):
    """Alert severity levels"""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AlertContext:
    """Context information for alerts"""

    episode_id: int | None = None
    podcast_id: int | None = None
    podcast_title: str | None = None
    episode_title: str | None = None
    error_message: str | None = None
    failed_stage: str | None = None
    additional_context: dict[str, Any] = field(default_factory=dict)


class EmailAlertingService:
    """
    Service for sending email alerts for critical system events.

    Supports SMTP configuration via environment variables and provides
    formatted HTML emails with context-rich information.
    """

    def __init__(
        self,
        enabled: bool | None = None,
        smtp_host: str | None = None,
        smtp_port: int | None = None,
        smtp_username: str | None = None,
        smtp_password: str | None = None,
        from_email: str | None = None,
        to_email: str | None = None,
    ):
        """
        Initialize Email Alerting Service.

        Args:
            enabled: Whether email alerts are enabled (default: from ENABLE_EMAIL_ALERTS env)
            smtp_host: SMTP server hostname (default: from SMTP_HOST env)
            smtp_port: SMTP server port (default: from SMTP_PORT env)
            smtp_username: SMTP authentication username (default: from SMTP_USERNAME env)
            smtp_password: SMTP authentication password (default: from SMTP_PASSWORD env)
            from_email: Sender email address (default: from ALERT_FROM_EMAIL env)
            to_email: Recipient email address (default: from ALERT_TO_EMAIL env)
        """
        self.enabled = (
            enabled
            if enabled is not None
            else os.getenv("ENABLE_EMAIL_ALERTS", "false").lower() == "true"
        )
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = smtp_username or os.getenv("SMTP_USERNAME")
        self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD")
        self.from_email: str = (
            from_email
            or os.getenv("ALERT_FROM_EMAIL", "alerts@podforger.local")
            or "alerts@podforger.local"
        )
        self.to_email: str = (
            to_email
            or os.getenv("ALERT_TO_EMAIL", "admin@podforger.local")
            or "admin@podforger.local"
        )

        logger.info(
            "email_alerting_service_initialized",
            enabled=self.enabled,
            smtp_host=self.smtp_host,
            smtp_port=self.smtp_port,
            from_email=self.from_email,
            to_email=self.to_email,
        )

    async def send_alert(
        self,
        level: AlertLevel,
        subject: str,
        context: AlertContext,
    ) -> bool:
        """
        Send email alert for system event.

        Args:
            level: Alert severity level
            subject: Email subject line
            context: Alert context with episode/podcast information

        Returns:
            bool: True if email sent successfully or disabled, False if failed

        Example:
            >>> service = EmailAlertingService()
            >>> context = AlertContext(
            ...     episode_id=123,
            ...     podcast_id=1,
            ...     podcast_title="Tech News Daily",
            ...     error_message="LLM API connection timeout",
            ...     failed_stage="script_generation",
            ... )
            >>> await service.send_alert(
            ...     level=AlertLevel.CRITICAL,
            ...     subject="Episode Generation Failed",
            ...     context=context,
            ... )
        """
        if not self.enabled:
            logger.info(
                "email_alert_skipped",
                reason="Email alerts disabled",
                subject=subject,
            )
            return True

        try:
            # Create MIME message
            message = MIMEMultipart("alternative")
            message["Subject"] = f"[{level.value.upper()}] {subject}"
            message["From"] = self.from_email
            message["To"] = self.to_email

            # Generate HTML body
            html_body = self._format_email_body(level, subject, context)
            html_part = MIMEText(html_body, "html")
            message.attach(html_part)

            # Send via SMTP
            async with aiosmtplib.SMTP(
                hostname=self.smtp_host,
                port=self.smtp_port,
                use_tls=True,
            ) as smtp_client:
                if self.smtp_username and self.smtp_password:
                    await smtp_client.login(self.smtp_username, self.smtp_password)

                await smtp_client.send_message(message)

            logger.info(
                "email_alert_sent",
                level=level.value,
                subject=subject,
                to=self.to_email,
                episode_id=context.episode_id,
            )
            return True

        except Exception as e:
            logger.error(
                "email_alert_failed",
                error=str(e),
                level=level.value,
                subject=subject,
                episode_id=context.episode_id,
            )
            return False

    def _format_email_body(
        self,
        level: AlertLevel,
        subject: str,
        context: AlertContext,
    ) -> str:
        """
        Format HTML email body with alert context.

        Args:
            level: Alert severity level
            subject: Email subject
            context: Alert context information

        Returns:
            str: Formatted HTML email body
        """
        # Color coding by alert level
        level_colors = {
            AlertLevel.INFO: "#2196F3",
            AlertLevel.WARNING: "#FF9800",
            AlertLevel.ERROR: "#F44336",
            AlertLevel.CRITICAL: "#9C27B0",
        }
        color = level_colors.get(level, "#666")

        # Build context details HTML
        context_html = ""
        if context.episode_id:
            context_html += f"<p><strong>Episode ID:</strong> {context.episode_id}</p>\n"
        if context.podcast_id:
            context_html += f"<p><strong>Podcast ID:</strong> {context.podcast_id}</p>\n"
        if context.podcast_title:
            context_html += f"<p><strong>Podcast:</strong> {context.podcast_title}</p>\n"
        if context.episode_title:
            context_html += f"<p><strong>Episode:</strong> {context.episode_title}</p>\n"
        if context.failed_stage:
            context_html += f"<p><strong>Failed Stage:</strong> {context.failed_stage}</p>\n"
        if context.error_message:
            context_html += f"<p><strong>Error Message:</strong></p>\n<pre style='background: #f5f5f5; padding: 10px; border-radius: 4px;'>{context.error_message}</pre>\n"

        # Add additional context if present
        if context.additional_context:
            context_html += "<p><strong>Additional Context:</strong></p>\n<ul>\n"
            for key, value in context.additional_context.items():
                context_html += f"<li><strong>{key}:</strong> {value}</li>\n"
            context_html += "</ul>\n"

        # Generate dashboard link
        dashboard_link = ""
        if context.episode_id:
            base_url = os.getenv("DASHBOARD_BASE_URL", "http://localhost:3000")
            dashboard_link = f"{base_url}/episodes/{context.episode_id}"

        # Complete HTML template
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{subject}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="border-left: 4px solid {color}; padding-left: 20px; margin-bottom: 20px;">
        <h1 style="color: {color}; margin: 0; font-size: 24px;">{subject}</h1>
        <p style="color: #666; margin: 5px 0 0 0;">Alert Level: <strong style="color: {color};">{level.value.upper()}</strong></p>
    </div>

    <div style="background: #f9f9f9; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
        <h2 style="margin-top: 0; font-size: 18px; color: #444;">Details</h2>
        {context_html}
    </div>

    {f'<p><a href="{dashboard_link}" style="display: inline-block; background: {color}; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px;">View in Dashboard</a></p>' if dashboard_link else ""}

    <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
    <p style="color: #999; font-size: 12px;">
        This is an automated alert from PodForger. Please do not reply to this email.
    </p>
</body>
</html>
"""
        return html
