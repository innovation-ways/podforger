"""
User Notification Model (DD-F060)

In-app notifications for schedule events and system alerts.
"""

from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class UserNotification(Base):
    """
    In-app user notifications.

    Supports notification badge display and notification center functionality.
    Types include schedule events (paused, quota insufficient) and
    episode events (failed, completed).
    """
    __tablename__ = "user_notifications"

    # Primary Key
    notification_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique notification identifier"
    )

    # Foreign Key
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="User who receives this notification"
    )

    # Notification Content
    notification_type = Column(
        String(50),
        nullable=False,
        comment="Type: schedule_paused, quota_insufficient, episode_failed, episode_completed, info"
    )
    title = Column(
        String(200),
        nullable=False,
        comment="Notification title for display"
    )
    message = Column(
        Text,
        nullable=False,
        comment="Notification message body"
    )

    # Related Entity (for linking to podcast/episode/schedule)
    related_entity_type = Column(
        String(50),
        nullable=True,
        comment="Entity type: podcast, episode, schedule"
    )
    related_entity_id = Column(
        Integer,
        nullable=True,
        comment="Entity ID for navigation"
    )

    # State
    is_read = Column(
        Boolean,
        nullable=False,
        server_default="false",
        comment="Whether notification has been read"
    )

    # Action URL (for click-through navigation)
    action_url = Column(
        String(500),
        nullable=True,
        comment="URL to navigate to when clicked"
    )

    # Timestamps
    created_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="Notification creation timestamp"
    )

    # Relationship
    user = relationship("User", back_populates="notifications")

    # Type constants
    TYPE_SCHEDULE_PAUSED = "schedule_paused"
    TYPE_QUOTA_INSUFFICIENT = "quota_insufficient"
    TYPE_EPISODE_FAILED = "episode_failed"
    TYPE_EPISODE_COMPLETED = "episode_completed"
    TYPE_INFO = "info"  # DD-F060: General informational notifications

    # Entity type constants
    ENTITY_PODCAST = "podcast"
    ENTITY_EPISODE = "episode"
    ENTITY_SCHEDULE = "schedule"

    def __repr__(self) -> str:
        return (
            f"<UserNotification(id={self.notification_id}, "
            f"user_id={self.user_id}, "
            f"type='{self.notification_type}', "
            f"read={self.is_read})>"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "notification_id": self.notification_id,
            "user_id": self.user_id,
            "notification_type": self.notification_type,
            "title": self.title,
            "message": self.message,
            "related_entity_type": self.related_entity_type,
            "related_entity_id": self.related_entity_id,
            "is_read": self.is_read,
            "action_url": self.action_url,
            "created_date": self.created_date.isoformat() if self.created_date else None,
        }

    def mark_as_read(self) -> None:
        """Mark notification as read."""
        self.is_read = True

    @classmethod
    def create_schedule_paused(
        cls,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        error_message: str
    ) -> "UserNotification":
        """
        Factory method to create schedule paused notification.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title for display
            error_message: Brief error description

        Returns:
            New UserNotification instance
        """
        return cls(
            user_id=user_id,
            notification_type=cls.TYPE_SCHEDULE_PAUSED,
            title=f"Schedule Paused - {podcast_title}",
            message=f"Episode generation failed: {error_message}. The schedule has been paused. Review and resume when ready.",
            related_entity_type=cls.ENTITY_PODCAST,
            related_entity_id=podcast_id,
            action_url=f"/podcasts/{podcast_id}/settings?tab=schedules"
        )

    @classmethod
    def create_quota_insufficient(
        cls,
        user_id: int,
        podcast_id: int,
        podcast_title: str,
        required_minutes: int,
        available_minutes: int
    ) -> "UserNotification":
        """
        Factory method to create quota insufficient notification.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            podcast_title: Podcast title for display
            required_minutes: Minutes needed for episode
            available_minutes: Minutes currently available

        Returns:
            New UserNotification instance
        """
        return cls(
            user_id=user_id,
            notification_type=cls.TYPE_QUOTA_INSUFFICIENT,
            title=f"Episode Skipped - {podcast_title}",
            message=f"Scheduled episode was skipped due to insufficient credits. Needed: {required_minutes} min, Available: {available_minutes} min.",
            related_entity_type=cls.ENTITY_PODCAST,
            related_entity_id=podcast_id,
            action_url="/dashboard/usage"
        )

    @classmethod
    def create_episode_failed(
        cls,
        user_id: int,
        episode_id: int,
        podcast_title: str,
        error_message: str
    ) -> "UserNotification":
        """
        Factory method to create episode failed notification.

        Args:
            user_id: User ID
            episode_id: Episode ID
            podcast_title: Podcast title for display
            error_message: Brief error description

        Returns:
            New UserNotification instance
        """
        return cls(
            user_id=user_id,
            notification_type=cls.TYPE_EPISODE_FAILED,
            title=f"Episode Failed - {podcast_title}",
            message=f"Episode generation failed: {error_message}",
            related_entity_type=cls.ENTITY_EPISODE,
            related_entity_id=episode_id,
            action_url=f"/episodes/{episode_id}"
        )

    @classmethod
    def create_episode_completed(
        cls,
        user_id: int,
        episode_id: int,
        podcast_title: str,
        episode_title: str
    ) -> "UserNotification":
        """
        Factory method to create episode completed notification.

        Args:
            user_id: User ID
            episode_id: Episode ID
            podcast_title: Podcast title for display
            episode_title: Episode title

        Returns:
            New UserNotification instance
        """
        return cls(
            user_id=user_id,
            notification_type=cls.TYPE_EPISODE_COMPLETED,
            title=f"Episode Ready - {podcast_title}",
            message=f'"{episode_title}" is now available.',
            related_entity_type=cls.ENTITY_EPISODE,
            related_entity_id=episode_id,
            action_url=f"/episodes/{episode_id}"
        )

    @classmethod
    def create_info(
        cls,
        user_id: int,
        title: str,
        message: str,
        action_url: Optional[str] = None,
        related_entity_type: Optional[str] = None,
        related_entity_id: Optional[int] = None
    ) -> "UserNotification":
        """
        Factory method to create general informational notification (DD-F060).

        Args:
            user_id: User ID
            title: Notification title
            message: Notification message
            action_url: Optional URL for click-through
            related_entity_type: Optional entity type
            related_entity_id: Optional entity ID

        Returns:
            New UserNotification instance
        """
        return cls(
            user_id=user_id,
            notification_type=cls.TYPE_INFO,
            title=title,
            message=message,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
            action_url=action_url
        )
