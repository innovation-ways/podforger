"""
Email Verification Event model.

Tracks all email verification attempts, deliveries, and outcomes for audit and abuse detection.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import TIMESTAMP, CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class EmailVerificationEvent(Base):
    """
    Audit trail for email verification attempts and delivery status.

    Tracks verification email sends, deliveries, bounces, opens, and completions.
    Used for rate limiting, abuse detection, and compliance auditing.

    Attributes:
        event_id: Primary key
        user_id: User who triggered the event
        email_address: Email address where verification was sent
        event_type: Type of verification event (sent, completed, failed, etc.)
        event_status: Status of the event (success, failure, rate_limited, bounced, delivered, opened)
        source_ip: IP address of the request (for abuse detection)
        user_agent: User agent string (for bot detection)
        error_message: Error details if event_status = 'failure'
        brevo_message_id: Brevo API message ID for tracking
        brevo_event_data: Raw Brevo webhook event data (JSONB)
        created_at: Event timestamp

    Example:
        >>> event = EmailVerificationEvent(
        ...     user_id=123,
        ...     email_address="user@example.com",
        ...     event_type="verification_email_sent",
        ...     event_status="success",
        ...     source_ip="203.0.113.1"
        ... )
    """

    __tablename__ = "email_verification_events"

    # Primary Key
    event_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # User & Email
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=True,  # Allow NULL for failed verification attempts with unknown user
        index=True,
    )
    email_address: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Event Details
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Request Context
    source_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Brevo Integration
    brevo_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    brevo_event_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "event_type IN ("
            "'verification_email_sent', "
            "'verification_email_resent', "
            "'verification_completed', "
            "'verification_failed', "
            "'email_change_verification_sent', "
            "'email_change_notification_sent', "
            "'email_change_completed', "
            "'email_change_cancelled', "
            "'password_reset_email_sent', "
            "'quota_insufficient_email_sent', "
            "'schedule_paused_email_sent', "
            "'episode_completed_email_sent'"
            ")",
            name="ck_email_verification_events_event_type",
        ),
        CheckConstraint(
            "event_status IN ('success', 'failure', 'rate_limited', 'bounced', 'delivered', 'opened')",
            name="ck_email_verification_events_event_status",
        ),
        Index("ix_email_verification_events_user_created", "user_id", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<EmailVerificationEvent("
            f"id={self.event_id}, "
            f"user_id={self.user_id}, "
            f"type='{self.event_type}', "
            f"status='{self.event_status}'"
            f")>"
        )
