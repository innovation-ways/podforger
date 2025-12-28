"""
User model.

Represents user accounts for authentication and authorization.
Integrated with FastAPI-Users for authentication flows.
"""

import enum
from typing import cast

from fastapi_users.db import SQLAlchemyBaseUserTable
from sqlalchemy import (
    CHAR,
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    Enum,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User roles for RBAC."""

    ADMIN = "admin"
    USER = "user"


class UserStatus(str, enum.Enum):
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
    id = Column("user_id", Integer, primary_key=True, autoincrement=True)

    # FastAPI-Users Required Fields
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(1024), nullable=False)  # Increased for bcrypt
    is_active = Column(Boolean, nullable=False, server_default="true")
    is_verified = Column(Boolean, nullable=False, server_default="false")
    is_superuser = Column(Boolean, nullable=False, server_default="false")

    # Custom Fields - Profile Information
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    role = Column(String(20), nullable=False, server_default="user")

    # OAuth Integration (F070)
    google_id = Column(String(255), nullable=True, unique=True, index=True)

    # User Details
    timezone = Column(String(50), nullable=False, server_default="UTC")
    country = Column(CHAR(2), nullable=True)  # ISO 3166-1 alpha-2 codes
    preferred_language = Column(String(10), nullable=False, server_default="en")  # ISO 639-1 codes

    # Avatar Storage
    avatar_data = Column(LargeBinary, nullable=True)
    avatar_mime_type = Column(String(50), nullable=True)
    avatar_updated_date = Column(TIMESTAMP(timezone=True), nullable=True)

    # Password Reset (kept for compatibility)
    verification_token = Column(String(255), nullable=True)
    reset_token = Column(String(255), nullable=True)
    reset_token_exp = Column(TIMESTAMP(timezone=True), nullable=True)

    # Timestamps
    last_login = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # F092: User Account Status (soft delete)
    status = Column(
        Enum(UserStatus, name="user_status", values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        server_default="active",
        index=True,
        comment="F092: User account status for soft delete",
    )
    deleted_at = Column(
        TIMESTAMP(timezone=True),
        nullable=True,
        index=True,
        comment="F092: Timestamp when user was soft deleted",
    )

    # Relationships
    preferences = relationship(
        "UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    # Billing relationships (F047)
    subscription = relationship(
        "Subscription", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    payment_methods = relationship(
        "PaymentMethod", back_populates="user", cascade="all, delete-orphan"
    )
    invoices = relationship("Invoice", back_populates="user", cascade="all, delete-orphan")
    usage_records = relationship("UsageRecord", back_populates="user", cascade="all, delete-orphan")

    # Notification relationships (DD-F060)
    notifications = relationship(
        "UserNotification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(UserNotification.created_date)",
    )

    # Feedback relationships (F080)
    feedback_submissions = relationship(
        "FeedbackSubmission",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(FeedbackSubmission.created_date)",
    )

    # F083: Public Library Subscription relationships
    podcast_subscriptions = relationship(
        "UserPodcastSubscription",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    episode_views = relationship(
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
        return cast(int, self.id)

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
            return cast(str, self.first_name)
        elif self.last_name:
            return cast(str, self.last_name)
        return None

    @property
    def has_avatar(self) -> bool:
        """Check if user has an avatar uploaded."""
        return self.avatar_data is not None

    @property
    def is_deleted(self) -> bool:
        """Check if user has been soft deleted (F092)."""
        return cast(bool, self.status == UserStatus.DELETED)
