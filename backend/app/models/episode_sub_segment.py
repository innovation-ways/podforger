"""
Episode Sub-Segment Model for F111 - TTS Parallelization.

Represents individual sub-segments within a news segment for parallel TTS processing.
Each news article becomes a separate sub-segment with its own TTS job, enabling
concurrent audio generation instead of sequential processing.
"""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.episode import EpisodeSegment
    from app.models.rss import RSSArticle
    from app.models.tts_job import TTSJob


class SubSegmentType(enum.StrEnum):
    """Sub-segment types for news segments."""

    NEWS_INTRO = "news_intro"
    ARTICLE = "article"
    ARTICLE_TRANSITION = "article_transition"
    NEWS_OUTRO = "news_outro"


class SubSegmentStatus(enum.StrEnum):
    """Sub-segment processing status."""

    PENDING = "pending"
    AUDIO_GENERATING = "audio_generating"
    AUDIO_GENERATED = "audio_generated"
    FAILED = "failed"


class EpisodeSubSegment(Base):
    """
    Individual sub-segment within a news segment for parallel TTS.

    F111: Enables parallel TTS processing for news articles.
    Each article becomes a separate sub-segment with its own TTS job.
    After all sub-segments complete, their audio is concatenated into
    the parent segment's audio.

    Sub-segment types:
    - news_intro: Opening of the news segment
    - article: Individual news article content
    - article_transition: Brief transition between articles
    - news_outro: Closing of the news segment
    """

    __tablename__ = "episode_sub_segments"

    # Primary Key
    sub_segment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key to Parent Segment
    segment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Ordering
    sub_segment_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Type
    sub_segment_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="F111: Type of sub-segment (news_intro, article, article_transition, news_outro)",
    )

    # Content
    script_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Article Reference (for type='article')
    article_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("rss_articles.article_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="F111: Reference to source article for article-type sub-segments",
    )

    # Audio Output
    audio_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    audio_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
        comment="F111: Processing status (pending, audio_generating, audio_generated, failed)",
    )

    # Error Handling
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("segment_id", "sub_segment_order", name="uq_sub_segment_order"),
        CheckConstraint(
            "sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro')",
            name="ck_sub_segment_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'audio_generating', 'audio_generated', 'failed')",
            name="ck_sub_segment_status",
        ),
        Index("idx_sub_segments_segment_id", "segment_id"),
        Index("idx_sub_segments_status", "status"),
        Index("idx_sub_segments_article_id", "article_id"),
    )

    # Relationships
    segment: Mapped["EpisodeSegment"] = relationship(
        "EpisodeSegment",
        back_populates="sub_segments",
    )
    article: Mapped["RSSArticle | None"] = relationship(
        "RSSArticle",
        lazy="joined",
    )
    tts_jobs: Mapped[list["TTSJob"]] = relationship(
        "TTSJob",
        back_populates="sub_segment",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<EpisodeSubSegment("
            f"id={self.sub_segment_id}, "
            f"segment_id={self.segment_id}, "
            f"type={self.sub_segment_type}, "
            f"order={self.sub_segment_order}, "
            f"status={self.status}"
            f")>"
        )

    @property
    def is_terminal(self) -> bool:
        """Check if sub-segment is in terminal state."""
        return self.status in (
            SubSegmentStatus.AUDIO_GENERATED.value,
            SubSegmentStatus.FAILED.value,
        )

    @property
    def is_article_type(self) -> bool:
        """Check if this is an article sub-segment."""
        return bool(self.sub_segment_type == SubSegmentType.ARTICLE.value)

    def mark_as_generating(self) -> None:
        """Transition sub-segment to audio_generating status."""
        self.status = SubSegmentStatus.AUDIO_GENERATING.value

    def mark_as_completed(
        self,
        audio_file_path: str,
        audio_duration_seconds: float,
    ) -> None:
        """Mark sub-segment as completed with audio metadata."""
        self.status = SubSegmentStatus.AUDIO_GENERATED.value
        self.audio_file_path = audio_file_path
        self.audio_duration_seconds = audio_duration_seconds
        self.error_message = None

    def mark_as_failed(self, error_message: str) -> None:
        """Mark sub-segment as failed with error message."""
        self.status = SubSegmentStatus.FAILED.value
        self.error_message = error_message
