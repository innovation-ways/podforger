"""
User model.

Represents user accounts for authentication and authorization.
Integrated with FastAPI-Users for authentication flows.
"""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from fastapi_users.db import SQLAlchemyBaseUserTable
from sqlalchemy import (
    CHAR,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Enum,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.billing import Invoice, PaymentMethod, Subscription, UsageRecord
    from app.models.feedback_submission import FeedbackSubmission
    from app.models.user_episode_view import UserEpisodeView
    from app.models.user_notification import UserNotification
    from app.models.user_podcast_subscription import UserPodcastSubscription
    from app.models.user_preference import UserPreference


class UserRole(enum.StrEnum):
    """User roles for RBAC."""

    ADMIN = "admin"
    USER = "user"


class UserStatus(enum.StrEnum):
    """User account status for soft delete (F092)."""

    ACTIVE = "active"
    DELETED = "deleted"
    SUSPENDED = "suspended"


class User(SQLAlchemyBaseUserTable[int], Base):
    """
    User account model integrated with FastAPI-Users.

    Manages authentication, authorization, and user profile data.
    Extends FastAPI-Users base table for authentication flows.
    """

    __tablename__ = "users"

    # Primary Key (FastAPI-Users expects 'id', but database uses 'user_id')
    # Map 'id' attribute to 'user_id' column
    id: Mapped[int] = mapped_column("user_id", Integer, primary_key=True, autoincrement=True)

    # FastAPI-Users Required Fields
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(
        String(1024), nullable=False
    )  # Increased for bcrypt
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_superuser: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Custom Fields - Profile Information
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default="user")

    # OAuth Integration (F070)
    google_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True, unique=True, index=True
    )

    # User Details
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, server_default="UTC")
    country: Mapped[str | None] = mapped_column(CHAR(2), nullable=True)  # ISO 3166-1 alpha-2 codes
    preferred_language: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default="en"
    )  # ISO 639-1 codes

    # Avatar Storage
    avatar_data: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    avatar_mime_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    avatar_updated_date: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )

    # Password Reset (kept for compatibility)
    verification_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reset_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reset_token_exp: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )

    # Timestamps
    last_login: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # F092: User Account Status (soft delete)
    status: Mapped[UserStatus] = mapped_column(
        Enum(UserStatus, name="user_status", values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        server_default="active",
        index=True,
        comment="F092: User account status for soft delete",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
        index=True,
        comment="F092: Timestamp when user was soft deleted",
    )

    # Relationships
    preferences: Mapped["UserPreference | None"] = relationship(
        "UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    # Billing relationships (F047)
    subscription: Mapped["Subscription | None"] = relationship(
        "Subscription", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    payment_methods: Mapped[list["PaymentMethod"]] = relationship(
        "PaymentMethod", back_populates="user", cascade="all, delete-orphan"
    )
    invoices: Mapped[list["Invoice"]] = relationship(
        "Invoice", back_populates="user", cascade="all, delete-orphan"
    )
    usage_records: Mapped[list["UsageRecord"]] = relationship(
        "UsageRecord", back_populates="user", cascade="all, delete-orphan"
    )

    # Notification relationships (DD-F060)
    notifications: Mapped[list["UserNotification"]] = relationship(
        "UserNotification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(UserNotification.created_date)",
    )

    # Feedback relationships (F080)
    feedback_submissions: Mapped[list["FeedbackSubmission"]] = relationship(
        "FeedbackSubmission",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(FeedbackSubmission.created_date)",
    )

    # F083: Public Library Subscription relationships
    podcast_subscriptions: Mapped[list["UserPodcastSubscription"]] = relationship(
        "UserPodcastSubscription",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    episode_views: Mapped[list["UserEpisodeView"]] = relationship(
        "UserEpisodeView",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_user_role"),
        CheckConstraint("email LIKE '%_@_%.__%'", name="ck_user_email_format"),
        CheckConstraint("country IS NULL OR LENGTH(country) = 2", name="check_country_code"),
        CheckConstraint(
            "preferred_language ~ '^[a-z]{2}(-[A-Z]{2})?$'", name="check_language_code"
        ),
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role={self.role})>"

    # Properties
    @property
    def user_id(self) -> int:
        """Alias for id to support legacy code."""
        return self.id

    @user_id.setter
    def user_id(self, value: int) -> None:
        """Set id via user_id property."""
        self.id = value

    @property
    def full_name(self) -> str | None:
        """Construct full name from first and last name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        elif self.last_name:
            return self.last_name
        return None

    @property
    def has_avatar(self) -> bool:
        """Check if user has an avatar uploaded."""
        return self.avatar_data is not None

    @property
    def is_deleted(self) -> bool:
        """Check if user has been soft deleted (F092)."""
        return self.status == UserStatus.DELETED
