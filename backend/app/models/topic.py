"""
Topic models.

Represents topics discovered from articles and assigned to episodes.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.episode import Episode
    from app.models.podcast import Podcast
    from app.models.rss import RSSArticle


class Topic(Base):
    """Discovered topic from classified articles.

    Topics can be created manually by users or automatically discovered by LLM
    from classified articles. Each topic belongs to a specific podcast.
    """

    __tablename__ = "topics"

    # Primary Key
    topic_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False, index=True
    )
    used_in_episode_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # Core Fields
    topic_title: Mapped[str] = mapped_column(String(300), nullable=False)
    topic_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    relevance_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Source and Status Tracking
    topic_source: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="llm", index=True
    )
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="active", index=True
    )

    # Source Tracking
    source_article_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    podcast: Mapped["Podcast"] = relationship("Podcast", back_populates="topics")
    used_in_episode: Mapped["Episode | None"] = relationship(
        "Episode", foreign_keys=[used_in_episode_id]
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "topic_source IN ('manual', 'llm', 'search')", name="ck_topics_topic_source"
        ),
        CheckConstraint("status IN ('active', 'used', 'archived')", name="ck_topics_status"),
    )

    @property
    def title(self) -> str:
        """Alias for topic_title for backward compatibility."""
        return self.topic_title

    @property
    def description(self) -> str:
        """Alias for topic_description for backward compatibility."""
        return self.topic_description or ""

    def __repr__(self) -> str:
        return f"<Topic(id={self.topic_id}, podcast_id={self.podcast_id}, title='{self.topic_title}', source='{self.topic_source}', status='{self.status}')>"


class EpisodeTopic(Base):
    """Topic assignment to episode."""

    __tablename__ = "episode_topics"

    # Primary Key
    episode_topic_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    topic_order: Mapped[int] = mapped_column(Integer, nullable=False)
    time_allocated_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Timestamps
    assigned_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("episode_id", "topic_id", name="uq_episode_topic"),)

    def __repr__(self) -> str:
        return f"<EpisodeTopic(episode_id={self.episode_id}, topic_id={self.topic_id})>"


class PodcastTopic(Base):
    """Podcast-specific topic configuration.

    **DEPRECATED**: This model is deprecated in favor of the enhanced `Topic` model
    which now includes podcast_id and topic_source fields. Manual topics should be
    created directly in the `topics` table with topic_source='manual'.

    This model remains for backwards compatibility but will be removed in a future version.
    """

    __tablename__ = "podcast_topics"

    # Primary Key
    podcast_topic_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    topic_name: Mapped[str] = mapped_column(String(200), nullable=False)
    topic_keywords: Mapped[str] = mapped_column(Text, nullable=False)
    topic_priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("podcast_id", "topic_name", name="uq_podcast_topic_name"),)

    def __repr__(self) -> str:
        return f"<PodcastTopic(id={self.podcast_topic_id}, name='{self.topic_name}')>"


class EpisodeArticle(Base):
    """Articles used in episode generation."""

    __tablename__ = "episode_articles"

    # Primary Key
    episode_article_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )
    article_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), nullable=False
    )

    # Usage Tracking
    used_in_segment: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # F104: Presentation order in news segment (1-based, NULL for non-news or legacy episodes)
    presentation_order: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)

    # Timestamps
    assigned_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (UniqueConstraint("episode_id", "article_id", name="uq_episode_article"),)

    # F103: Relationship to article for easy access
    article: Mapped["RSSArticle"] = relationship(
        "RSSArticle", foreign_keys=[article_id], lazy="joined"
    )

    # F103: Add podcast_id for accessing classifications (via episode)
    @property
    def podcast_id(self) -> int | None:
        """Get podcast_id from related episode for classification lookups."""
        if hasattr(self, "_podcast_id"):
            return int(self._podcast_id)
        return None

    def __repr__(self) -> str:
        return f"<EpisodeArticle(episode_id={self.episode_id}, article_id={self.article_id})>"
