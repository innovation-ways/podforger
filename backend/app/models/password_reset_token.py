"""
Password Reset Token model.

Stores secure, single-use, time-limited tokens for password reset functionality.
Part of F070: NextAuth.js Migration.
"""

from datetime import UTC

from sqlalchemy import TIMESTAMP, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class PasswordResetToken(Base):
    """
    Password reset token model.

    Tokens are:
    - Single-use (used_at set after first use)
    - Time-limited (expires 1 hour after creation)
    - Securely generated (URL-safe base64)
    """

    __tablename__ = "password_reset_tokens"

    # Primary Key
    token_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key to users
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Token data
    token = Column(String(255), nullable=False, unique=True, index=True)

    # Timestamps
    expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
    used_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Relationships
    user = relationship("User", backref="password_reset_tokens")

    def __repr__(self) -> str:
        return f"<PasswordResetToken(id={self.token_id}, user_id={self.user_id}, used={self.used_at is not None})>"

    @property
    def is_used(self) -> bool:
        """Check if token has been used."""
        return self.used_at is not None

    @property
    def is_expired(self) -> bool:
        """Check if token has expired."""
        from datetime import datetime
        return datetime.now(UTC) > self.expires_at
