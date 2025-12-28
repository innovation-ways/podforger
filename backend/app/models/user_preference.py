"""
User preferences model.

Stores user-specific preferences for UI, notifications, and other settings.
"""

from sqlalchemy import TIMESTAMP, Boolean, CheckConstraint, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserPreference(Base):
    """
    User preferences model.

    Stores user-specific settings for theme, notifications, and other preferences.
    Each user has exactly one preferences row (one-to-one relationship).
    """

    __tablename__ = "user_preferences"

    # Primary Key
    preference_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # Display Preferences
    theme = Column(String(20), nullable=False, server_default="system")  # 'light', 'dark', 'system'

    # Timezone Preference (DD-F060)
    timezone = Column(String(50), nullable=False, server_default="UTC")

    # Email Notification Preferences
    email_on_episode_complete = Column(Boolean, nullable=False, server_default="true")
    email_on_episode_error = Column(Boolean, nullable=False, server_default="true")
    email_on_podcast_invite = Column(Boolean, nullable=False, server_default="true")
    email_weekly_digest = Column(Boolean, nullable=False, server_default="false")
    email_marketing = Column(Boolean, nullable=False, server_default="false")

    # Schedule Email Notification Preferences (DD-F060)
    email_on_schedule_paused = Column(Boolean, nullable=False, server_default="true")
    email_on_quota_insufficient = Column(Boolean, nullable=False, server_default="true")

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    user = relationship("User", back_populates="preferences")

    # Constraints
    __table_args__ = (CheckConstraint("theme IN ('light', 'dark', 'system')", name="check_theme"),)

    def __repr__(self) -> str:
        return f"<UserPreference(user_id={self.user_id}, theme='{self.theme}')>"
