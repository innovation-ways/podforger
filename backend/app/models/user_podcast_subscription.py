"""
UserPodcastSubscription model for F083: Public Library Subscriptions.

Tracks user subscriptions to public podcasts in the library.
"""

from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserPodcastSubscription(Base):
    """
    User subscription to a public podcast.

    Tracks when users subscribe to podcasts in the public library.
    Used to build personalized subscription feeds.
    """

    __tablename__ = "user_podcast_subscriptions"

    # Primary Key
    subscription_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    podcast_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Subscription State
    subscribed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Feed Tracking
    last_viewed_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
        comment="When user last viewed this subscription in their feed",
    )

    # Notification Preferences
    notification_enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        comment="Whether user receives notifications for new episodes",
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "podcast_id", name="uq_user_podcast_subscription"),
    )

    # Relationships
    user = relationship("User", back_populates="podcast_subscriptions")
    podcast = relationship("Podcast", back_populates="subscribers")

    def __repr__(self) -> str:
        return (
            f"<UserPodcastSubscription("
            f"subscription_id={self.subscription_id}, "
            f"user_id={self.user_id}, "
            f"podcast_id={self.podcast_id}, "
            f"is_active={self.is_active})>"
        )
