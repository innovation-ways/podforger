"""
UserEpisodeView model for F083: Public Library Subscriptions.

Tracks user episode views/plays for history and resume functionality.
"""

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    Column,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class UserEpisodeView(Base):
    """
    User episode view/play tracking.

    Records when users view or play episodes, with support for:
    - View count tracking
    - Playback position for resume functionality
    - Episode completion tracking
    """

    __tablename__ = "user_episode_views"

    # Primary Key
    view_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    episode_id = Column(
        Integer,
        ForeignKey("episodes.episode_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    podcast_id = Column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Denormalized for efficient queries",
    )

    # View Tracking
    first_viewed_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When user first viewed/played this episode",
    )
    last_viewed_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When user last viewed/played this episode",
    )
    view_count = Column(
        Integer,
        nullable=False,
        server_default="1",
        comment="Number of times user has viewed/played this episode",
    )

    # Playback Progress
    playback_position_seconds = Column(
        Integer,
        nullable=True,
        comment="Last playback position for resume functionality",
    )
    completed = Column(
        Boolean,
        nullable=False,
        server_default="false",
        comment="Whether user has completed listening to the episode",
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "episode_id", name="uq_user_episode_view"),
    )

    # Relationships
    user = relationship("User", back_populates="episode_views")
    episode = relationship("Episode", back_populates="views")
    podcast = relationship("Podcast", back_populates="episode_views")

    def __repr__(self) -> str:
        return (
            f"<UserEpisodeView("
            f"view_id={self.view_id}, "
            f"user_id={self.user_id}, "
            f"episode_id={self.episode_id}, "
            f"view_count={self.view_count})>"
        )
