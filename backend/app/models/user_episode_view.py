"""
UserEpisodeView model for F083: Public Library Subscriptions.

Tracks user episode views/plays for history and resume functionality.
"""

from datetime import datetime
from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from app.models.episode import Episode
    from app.models.podcast import Podcast
    from app.models.user import User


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
    view_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    episode_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("episodes.episode_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    podcast_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Denormalized for efficient queries",
    )

    # View Tracking
    first_viewed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When user first viewed/played this episode",
    )
    last_viewed_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When user last viewed/played this episode",
    )
    view_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="1",
        comment="Number of times user has viewed/played this episode",
    )

    # Playback Progress
    playback_position_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Last playback position for resume functionality",
    )
    completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false",
        comment="Whether user has completed listening to the episode",
    )

    # Constraints
    __table_args__ = (UniqueConstraint("user_id", "episode_id", name="uq_user_episode_view"),)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="episode_views")
    episode: Mapped["Episode"] = relationship("Episode", back_populates="views")
    podcast: Mapped["Podcast"] = relationship("Podcast", back_populates="episode_views")

    def __repr__(self) -> str:
        return (
            f"<UserEpisodeView("
            f"view_id={self.view_id}, "
            f"user_id={self.user_id}, "
            f"episode_id={self.episode_id}, "
            f"view_count={self.view_count})>"
        )
