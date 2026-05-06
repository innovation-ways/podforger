"""
Audio generation models.

Represents audio generation jobs, audio files, and publishing.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    TIMESTAMP,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class AudioGenerationJob(Base):
    """TTS audio generation job tracking."""

    __tablename__ = "audio_generation_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Job Configuration
    tts_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    voice_id: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Progress
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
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
    audio_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    segment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="SET NULL"),
        nullable=True,
    )
    episode_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="SET NULL"), nullable=True
    )

    # File Information
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)

    # Audio Metadata
    format: Mapped[str] = mapped_column(String(20), nullable=False)
    bitrate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sample_rate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    channels: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Processing
    processing_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "file_type IN ('segment', 'episode', 'processed')", name="ck_audio_file_type"
        ),
    )

    def __repr__(self) -> str:
        return f"<AudioFile(id={self.audio_id}, path='{self.file_path}', type={self.file_type})>"


class EpisodePublishingJob(Base):
    """Episode publishing job tracking."""

    __tablename__ = "episode_publishing_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Keys
    episode_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False
    )

    # Job Configuration
    publish_target: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Results
    published_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    publishing_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Error Handling
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    created_date: Mapped[datetime] = mapped_column(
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
