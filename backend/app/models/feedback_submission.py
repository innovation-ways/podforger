"""
FeedbackSubmission Model (F080).

User feedback, newsletter subscriptions, waitlists, and issue reports.
Supports both authenticated and anonymous submissions with rate limiting.

See: docs/design/DD-F080-Feedback-System.md
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class FeedbackSubmission(Base):
    """
    User feedback, newsletter subscriptions, waitlists, and issue reports.

    Supports both authenticated and anonymous submissions.
    Rate limiting is enforced via ip_address for anonymous users
    or user_id for authenticated users.
    """

    __tablename__ = "feedback_submissions"

    # Primary Key
    feedback_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique feedback submission identifier",
    )

    # User Association (nullable for anonymous)
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="User ID if authenticated, NULL for anonymous",
    )

    # Core Fields
    feedback_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="Type: feedback, newsletter, waitlist, contact, issue"
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True, comment="Contact email address"
    )
    subject: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Optional subject line"
    )
    message: Mapped[str] = mapped_column(Text, nullable=False, comment="Feedback message content")
    product_interest: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Product interest for waitlist (e.g., 'creator_tier')",
    )

    # Admin Management
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="new",
        server_default="new",
        index=True,
        comment="Workflow status: new, in_review, responded, resolved, archived, spam",
    )
    admin_notes: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Admin notes and comments"
    )

    # Rate Limiting & Debugging
    ip_address: Mapped[str] = mapped_column(
        String(45), nullable=False, comment="Client IP address (supports IPv6)"
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Browser user agent string"
    )
    source_page: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="Page URL where feedback was submitted"
    )

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="Submission timestamp",
    )
    updated_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="Last update timestamp",
    )

    # Relationship
    user: Mapped["User | None"] = relationship("User", back_populates="feedback_submissions")

    # Type constants (common values, not enforced - free string)
    TYPE_FEEDBACK = "feedback"
    TYPE_NEWSLETTER = "newsletter"
    TYPE_WAITLIST = "waitlist"
    TYPE_CONTACT = "contact"
    TYPE_ISSUE = "issue"

    # Status constants
    STATUS_NEW = "new"
    STATUS_IN_REVIEW = "in_review"
    STATUS_RESPONDED = "responded"
    STATUS_RESOLVED = "resolved"
    STATUS_ARCHIVED = "archived"
    STATUS_SPAM = "spam"

    VALID_STATUSES = [
        STATUS_NEW,
        STATUS_IN_REVIEW,
        STATUS_RESPONDED,
        STATUS_RESOLVED,
        STATUS_ARCHIVED,
        STATUS_SPAM,
    ]

    def __init__(
        self,
        feedback_type: str,
        email: str,
        message: str,
        ip_address: str,
        feedback_id: int | None = None,
        user_id: int | None = None,
        subject: str | None = None,
        product_interest: str | None = None,
        status: str = "new",
        admin_notes: str | None = None,
        user_agent: str | None = None,
        source_page: str | None = None,
        created_date: Any | None = None,
        updated_date: Any | None = None,
        **kwargs: Any,
    ):
        """Initialize a FeedbackSubmission with Python-level defaults."""
        super().__init__(
            feedback_id=feedback_id,
            user_id=user_id,
            feedback_type=feedback_type,
            email=email,
            subject=subject,
            message=message,
            product_interest=product_interest,
            status=status,
            admin_notes=admin_notes,
            ip_address=ip_address,
            user_agent=user_agent,
            source_page=source_page,
            created_date=created_date,
            updated_date=updated_date,
            **kwargs,
        )

    def __repr__(self) -> str:
        return (
            f"<FeedbackSubmission(id={self.feedback_id}, "
            f"type='{self.feedback_type}', "
            f"status='{self.status}')>"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "feedback_id": self.feedback_id,
            "user_id": self.user_id,
            "feedback_type": self.feedback_type,
            "email": self.email,
            "subject": self.subject,
            "message": self.message,
            "product_interest": self.product_interest,
            "status": self.status,
            "admin_notes": self.admin_notes,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "source_page": self.source_page,
            "created_date": self.created_date.isoformat() if self.created_date else None,
            "updated_date": self.updated_date.isoformat() if self.updated_date else None,
        }
