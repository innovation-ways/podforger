"""
Episode and EpisodeSegment models.

Represents podcast episodes and their audio segments.
"""

import enum

from sqlalchemy import (
    ARRAY,
    DECIMAL,
    NUMERIC,
    TIMESTAMP,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class EpisodeStatus(str, enum.Enum):
    """Episode lifecycle status."""

    PENDING = "pending"
    SCRIPT_GENERATION = "script_generation"
    AUDIO_GENERATION = "audio_generation"
    COMPLETED = "completed"
    FAILED = "failed"
    GENERATING_CONTENT = "generating_content"
    GENERATING_TOPICS = "generating_topics"
    WRITING_SCRIPT = "writing_script"
    GENERATING_AUDIO = "generating_audio"
    PROCESSING_AUDIO = "processing_audio"
    CONCATENATING_AUDIO = "concatenating_audio"


class Episode(Base):
    """
    Podcast episode with state machine tracking.

    Episodes progress through multiple states from creation to completion,
    generating content, topics, scripts, and audio along the way.
    """

    __tablename__ = "episodes"

    # Primary Key
    episode_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    podcast_id = Column(
        Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False
    )

    # Core Fields
    episode_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)

    # State Machine
    status = Column(String(20), nullable=False, server_default="pending")

    # Soft Delete (F058 - Episode Archiving)
    is_active = Column(Boolean, nullable=False, server_default="true")
    archived_at = Column(TIMESTAMP(timezone=True), nullable=True)

    # Publishing Control (F025 - Public/Private Episodes)
    is_public = Column(Boolean, nullable=False, server_default=text("false"))
    # F025: Timestamp when episode was first published publicly (renamed from published_at for clarity)
    public_published_date = Column(TIMESTAMP(timezone=True), nullable=True)

    # Content
    script_content = Column(Text, nullable=True)

    # Audio
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Integer, nullable=True)
    audio_file_size_bytes = Column(BigInteger, nullable=True)

    # Cost Tracking
    total_cost_usd = Column(DECIMAL(10, 4), nullable=False, server_default="0.0000")

    # F083: Play count tracking (denormalized for performance)
    play_count = Column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Number of times this episode has been played",
    )

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    completed_date = Column(TIMESTAMP(timezone=True), nullable=True)
    # F106: Scheduled visibility time - episodes visible when NOW() >= published_date
    # NULL = immediate visibility (set to NOW() at creation)
    # For scheduled episodes, set to scheduled launch time
    published_date = Column(TIMESTAMP(timezone=True), nullable=True)
    updated_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("podcast_id", "episode_number", name="uq_podcast_episode_number"),
        CheckConstraint(
            "status IN ('pending', 'script_generation', 'audio_generation', 'completed', 'failed', 'generating_content', 'generating_topics', 'writing_script', 'generating_audio', 'processing_audio', 'concatenating_audio')",
            name="ck_episode_status",
        ),
        CheckConstraint(
            "(is_public = false AND public_published_date IS NULL) OR (is_public = true)",
            name="check_public_published_date_requires_public",
        ),
    )

    # Relationships
    podcast = relationship("Podcast", back_populates="episodes")

    segments = relationship(
        "EpisodeSegment",
        back_populates="episode",
        cascade="all, delete-orphan",
    )

    topics = relationship(
        "Topic",
        secondary="episode_topics",
        viewonly=True,
    )

    # F083: Episode view tracking relationship
    views = relationship(
        "UserEpisodeView",
        back_populates="episode",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Episode(id={self.episode_id}, podcast_id={self.podcast_id}, number={self.episode_number}, status={self.status})>"


class SegmentType(str, enum.Enum):
    """Episode segment types."""

    INTRO = "intro"
    NEWS = "news"
    MAIN_TRANSITION = "main_transition"
    TOPIC = "topic"
    QUICK_TRANSITION = "quick_transition"
    OUTRO = "outro"


class SegmentStatus(str, enum.Enum):
    """Segment generation status."""

    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class EpisodeSegment(Base):
    """
    Individual segments within an episode.

    Each episode consists of multiple segments (intro, news, topics, outro)
    that are generated, synthesized to audio, and concatenated.
    """

    __tablename__ = "episode_segments"

    # Primary Key
    segment_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )

    # Core Fields
    segment_order = Column(Integer, nullable=False)
    segment_type = Column(String(50), nullable=False)
    script_text = Column(Text, nullable=False)

    # Audio
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Integer, nullable=True)

    # Timestamps
    created_date = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Script generation extension fields
    job_id = Column(String(100), nullable=True)
    participating_casters = Column(ARRAY(Integer), nullable=True)
    status = Column(String(20), nullable=False, server_default="pending")
    llm_attempts = Column(Integer, nullable=False, server_default="0")
    llm_cost = Column(NUMERIC(10, 4), nullable=True)
    llm_config_id = Column(
        Integer, ForeignKey("llm_configurations.llm_config_id", ondelete="SET NULL"), nullable=True
    )
    error_message = Column(Text, nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.topic_id", ondelete="CASCADE"), nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "segment_type IN ('intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro')",
            name="ck_segment_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'generating', 'completed', 'failed')",
            name="ck_segment_status",
        ),
    )

    # Relationships
    episode = relationship("Episode", back_populates="segments")
    tts_jobs = relationship(
        "TTSJob",
        back_populates="segment",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    # F111: Sub-segments for parallel news article TTS processing
    sub_segments = relationship(
        "EpisodeSubSegment",
        back_populates="segment",
        order_by="EpisodeSubSegment.sub_segment_order",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<EpisodeSegment(id={self.segment_id}, episode_id={self.episode_id}, type={self.segment_type}, order={self.segment_order})>"
