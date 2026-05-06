"""
Email Change Request model.

Manages secure email change workflow with double verification (verify new + notify old).
"""

from datetime import datetime

from sqlalchemy import TIMESTAMP, CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, text

from app.core.database import Base


class EmailChangeRequest(Base):
    """
    Pending email change requests awaiting verification.

    Implements "Double Verification" security pattern:
    1. Send verification link to NEW email
    2. Send notification with cancellation link to OLD email
    3. User must verify NEW email to complete change
    4. OLD email can cancel to prevent account takeover

    Attributes:
        request_id: Primary key
        user_id: User requesting email change
        old_email: Current email address
        new_email: Requested new email address
        verification_token: UUID token for verifying new email
        cancellation_token: UUID token for cancelling from old email
        status: Request status (pending, verified, cancelled, expired)
        requested_at: When request was created
        verified_at: When new email was verified
        cancelled_at: When request was cancelled
        expires_at: When request expires (24-48 hours from requested_at)
        source_ip: IP address of request
        completed_at: When request was finalized (verified or cancelled)

    Constraints:
        - old_email must be different from new_email
        - Only one pending request per user (partial unique index)

    Example:
        >>> request = EmailChangeRequest(
        ...     user_id=123,
        ...     old_email="old@example.com",
        ...     new_email="new@example.com",
        ...     verification_token=str(uuid.uuid4()),
        ...     cancellation_token=str(uuid.uuid4()),
        ...     expires_at=datetime.now(UTC) + timedelta(hours=24)
        ... )
    """

    __tablename__ = "email_change_requests"

    # Primary Key
    request_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # User & Emails
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    old_email: Mapped[str] = mapped_column(String(255), nullable=False)
    new_email: Mapped[str] = mapped_column(String(255), nullable=False)

    # Tokens
    verification_token: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    cancellation_token: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # Status
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")

    # Timestamps
    requested_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    verified_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    # Request Context
    source_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'verified', 'cancelled', 'expired')",
            name="ck_email_change_requests_status",
        ),
        CheckConstraint(
            text("old_email <> new_email"), name="ck_email_change_requests_emails_different"
        ),
        Index(
            "ix_email_change_requests_expires",
            "expires_at",
            postgresql_where=text("status = 'pending'"),
        ),
        Index(
            "ix_email_change_requests_active",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<EmailChangeRequest("
            f"id={self.request_id}, "
            f"user_id={self.user_id}, "
            f"old='{self.old_email}', "
            f"new='{self.new_email}', "
            f"status='{self.status}'"
            f")>"
        )
