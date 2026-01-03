"""
Topic models.

Represents topics discovered from articles and assigned to episodes.
"""

from typing import cast

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Topic(Base):
    """Discovered topic from classified articles.

    Topics can be created manually by users or automatically discovered by LLM
    from classified articles. Each topic belongs to a specific podcast.
    """

    __tablename__ = "topics"

    # Primary Key
    topic_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False, index=True
    )
    used_in_episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # Core Fields
    topic_title = Column(String(300), nullable=False)
    topic_description = Column(Text, nullable=True)
    relevance_score = Column(Integer, nullable=True)

    # Source and Status Tracking
    topic_source = Column(String(20), nullable=False, server_default="llm", index=True)
    is_used = Column(Boolean, nullable=False, server_default="false")
    status = Column(String(20), nullable=False, server_default="active", index=True)

    # Source Tracking
    source_article_count = Column(Integer, nullable=False, server_default="0")

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    podcast = relationship("Podcast", back_populates="topics")
    used_in_episode = relationship("Episode", foreign_keys=[used_in_episode_id])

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
        return cast(str, self.topic_title)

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
    episode_topic_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )
    topic_id = Column(Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=False)

    # Configuration
    topic_order = Column(Integer, nullable=False)
    time_allocated_minutes = Column(Integer, nullable=True)

    # Timestamps
    assigned_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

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
    podcast_topic_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Configuration
    topic_name = Column(String(200), nullable=False)
    topic_keywords = Column(Text, nullable=False)
    topic_priority = Column(Integer, nullable=False, server_default="0")

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Constraints
    __table_args__ = (UniqueConstraint("podcast_id", "topic_name", name="uq_podcast_topic_name"),)

    def __repr__(self) -> str:
        return f"<PodcastTopic(id={self.podcast_topic_id}, name='{self.topic_name}')>"


class EpisodeArticle(Base):
    """Articles used in episode generation."""

    __tablename__ = "episode_articles"

    # Primary Key
    episode_article_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )
    article_id = Column(
        Integer, ForeignKey("rss_articles.article_id", ondelete="CASCADE"), nullable=False
    )

    # Usage Tracking
    used_in_segment = Column(String(50), nullable=True)

    # F104: Presentation order in news segment (1-based, NULL for non-news or legacy episodes)
    presentation_order = Column(Integer, nullable=True, default=None)

    # Timestamps
    assigned_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Constraints
    __table_args__ = (UniqueConstraint("episode_id", "article_id", name="uq_episode_article"),)

    # F103: Relationship to article for easy access
    article = relationship("RSSArticle", foreign_keys=[article_id], lazy="joined")

    # F103: Add podcast_id for accessing classifications (via episode)
    @property
    def podcast_id(self) -> int | None:
        """Get podcast_id from related episode for classification lookups."""
        if hasattr(self, "_podcast_id"):
            return cast(int, self._podcast_id)
        return None

    def __repr__(self) -> str:
        return f"<EpisodeArticle(episode_id={self.episode_id}, article_id={self.article_id})>"
