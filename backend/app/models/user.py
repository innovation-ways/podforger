"""
User model.

Represents user accounts for authentication and authorization.
Integrated with FastAPI-Users for authentication flows.
"""

import enum

from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, CheckConstraint
from sqlalchemy.sql import func
from fastapi_users.db import SQLAlchemyBaseUserTable

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User roles for RBAC."""

    ADMIN = "admin"
    USER = "user"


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

    # Custom Fields
    full_name = Column(String(200), nullable=True)
    role = Column(String(20), nullable=False, server_default="user")

    # Password Reset (kept for compatibility)
    verification_token = Column(String(255), nullable=True)
    reset_token = Column(String(255), nullable=True)
    reset_token_exp = Column(TIMESTAMP(timezone=True), nullable=True)

    # Timestamps
    last_login = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_user_role"),
        CheckConstraint("email LIKE '%_@_%.__%'", name="ck_user_email_format"),
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role={self.role})>"

    # Add a property for backward compatibility with code that uses user_id
    @property
    def user_id(self) -> int:
        """Alias for id to support legacy code."""
        return self.id

    @user_id.setter
    def user_id(self, value: int) -> None:
        """Set id via user_id property."""
        self.id = value
