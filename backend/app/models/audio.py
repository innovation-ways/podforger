"""
Audio generation models.

Represents audio generation jobs, audio files, and publishing.
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    TIMESTAMP,
    ForeignKey,
    BigInteger,
    JSON,
    CheckConstraint,
)
from sqlalchemy.sql import func

from app.core.database import Base


class AudioGenerationJob(Base):
    """TTS audio generation job tracking."""

    __tablename__ = "audio_generation_jobs"

    # Primary Key
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id = Column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Job Configuration
    tts_provider = Column(String(50), nullable=False)
    voice_id = Column(String(200), nullable=False)
    status = Column(String(20), nullable=False)

    # Progress
    retry_count = Column(Integer, nullable=False, server_default="0")
    error_message = Column(Text, nullable=True)

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=True)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_audio_job_status",
        ),
    )

    def __repr__(self) -> str:
        return f"<AudioGenerationJob(id={self.job_id}, segment_id={self.segment_id}, status={self.status})>"


class AudioFile(Base):
    """Generated audio file metadata."""

    __tablename__ = "audio_files"

    # Primary Key
    audio_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id = Column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="SET NULL"),
        nullable=True,
    )
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # File Information
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    duration_seconds = Column(Integer, nullable=False)

    # Audio Metadata
    format = Column(String(20), nullable=False)
    bitrate = Column(Integer, nullable=True)
    sample_rate = Column(Integer, nullable=True)
    channels = Column(Integer, nullable=True)

    # Processing
    processing_metadata = Column(JSON, nullable=True)

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint("file_type IN ('segment', 'episode', 'processed')", name="ck_audio_file_type"),
    )

    def __repr__(self) -> str:
        return f"<AudioFile(id={self.audio_id}, path='{self.file_path}', type={self.file_type})>"


class EpisodePublishingJob(Base):
    """Episode publishing job tracking."""

    __tablename__ = "episode_publishing_jobs"

    # Primary Key
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id = Column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )

    # Job Configuration
    publish_target = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)

    # Results
    published_url = Column(Text, nullable=True)
    publishing_metadata = Column(JSON, nullable=True)

    # Error Handling
    retry_count = Column(Integer, nullable=False, server_default="0")
    error_message = Column(Text, nullable=True)

    # Timing
    started_at = Column(TIMESTAMP(timezone=True), nullable=True)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'uploading', 'completed', 'failed')",
            name="ck_publishing_job_status",
        ),
    )

    def __repr__(self) -> str:
        return f"<EpisodePublishingJob(id={self.job_id}, episode_id={self.episode_id}, status={self.status})>"
