"""
TTS Job Model for Async Audio Generation

DD-16: Implements async job pattern for TTS audio generation.
Jobs are created by worker with status='pending', processed by TTS service,
and polled by worker until status='completed' or 'failed'.

F111: Added sub_segment_id for parallel TTS processing of news sub-segments.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.episode import EpisodeSegment
    from app.models.episode_sub_segment import EpisodeSubSegment
    from app.models.tts_worker import TTSWorker


class TTSJob(Base):
    """
    TTS job tracking for async audio generation.

    Status State Machine:
        pending → processing → completed
                            ↘ failed (retry_count < max_retries) → pending (retry)
                            ↘ failed (retry_count >= max_retries) → failed (terminal)
    """

    __tablename__ = "tts_jobs"

    # Primary Key
    job_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key to Segment
    segment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("episode_segments.segment_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # F111: Foreign Key to Sub-Segment (for parallel news article TTS)
    sub_segment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("episode_sub_segments.sub_segment_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="F111: Optional reference to sub-segment for news article TTS jobs",
    )

    # Job Status (state machine)
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        index=True,
    )

    # TTS Input Parameters (for retry capability)
    script_text: Mapped[str] = mapped_column(Text, nullable=False)
    voice_files: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False
    )  # ["voice1.wav", "voice2.wav"]
    num_speakers: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    language_code: Mapped[str] = mapped_column(String(10), nullable=False, default="en")

    # F085: TTS Provider for multi-provider routing
    tts_provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="vibevoice",
        server_default="vibevoice",
        comment="F085: TTS provider to process this job (denormalized from podcast)",
    )

    # Output (set when status='completed')
    audio_file_path: Mapped[str | None] = mapped_column(Text, nullable=True)  # S3 URI or local path
    audio_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    audio_file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # DD-F007 Phase 2: Quality & Operations Features
    progress_percent: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="DD-F007 Phase 2: Progress tracking (0-100)",
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
        server_default="5",
        comment="DD-F007 Phase 2: Job priority (1=highest, 10=lowest)",
    )
    validation_attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="DD-F007 Phase 2: Audio validation retry count",
    )
    worker_id: Mapped[str | None] = mapped_column(
        String(100),
        ForeignKey("tts_workers.worker_id", ondelete="SET NULL"),
        nullable=True,
        comment="DD-F007 Phase 2: Assigned worker ID",
    )

    # Error Handling (set when status='failed')
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_details: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )  # Full error context
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    # Timestamps
    submitted_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(UTC), index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    processing_time_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    # Relationships
    segment: Mapped["EpisodeSegment"] = relationship("EpisodeSegment", back_populates="tts_jobs")
    # F111: Relationship to sub-segment for parallel TTS processing
    sub_segment: Mapped["EpisodeSubSegment | None"] = relationship(
        "EpisodeSubSegment",
        back_populates="tts_jobs",
    )
    assigned_worker: Mapped["TTSWorker | None"] = relationship(
        "TTSWorker",
        primaryjoin="TTSWorker.current_job_id == TTSJob.job_id",
        foreign_keys="TTSWorker.current_job_id",
        back_populates="current_job",
        uselist=False,
        viewonly=True,
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="tts_jobs_status_check",
        ),
        CheckConstraint(
            "num_speakers >= 1 AND num_speakers <= 4",
            name="tts_jobs_num_speakers_check",
        ),
        CheckConstraint(
            "retry_count >= 0",
            name="tts_jobs_retry_count_check",
        ),
        CheckConstraint(
            "max_retries >= 0",
            name="tts_jobs_max_retries_check",
        ),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="check_progress_percent",
        ),
        CheckConstraint(
            "priority >= 1 AND priority <= 10",
            name="check_priority",
        ),
        Index("idx_tts_jobs_status", "status"),
        Index("idx_tts_jobs_segment_id", "segment_id"),
        Index("idx_tts_jobs_submitted_at", "submitted_at"),
        Index(
            "idx_tts_jobs_priority_queue",
            "status",
            "priority",
            "submitted_at",
            postgresql_where=text("status = 'pending'"),
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<TTSJob(job_id={self.job_id}, segment_id={self.segment_id}, "
            f"status='{self.status}', retry_count={self.retry_count})>"
        )

    @property
    def is_terminal(self) -> bool:
        """Check if job is in terminal state (completed or failed beyond retries)."""
        return bool(
            self.status == "completed"
            or (self.status == "failed" and self.retry_count >= self.max_retries)
        )

    @property
    def can_retry(self) -> bool:
        """Check if failed job can be retried."""
        return bool(self.status == "failed" and self.retry_count < self.max_retries)

    def mark_as_processing(self) -> None:
        """Transition job to processing status."""
        self.status = "processing"
        self.started_at = datetime.now(UTC)

    def mark_as_completed(
        self,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
    ) -> None:
        """Mark job as completed with audio metadata."""
        self.status = "completed"
        self.completed_at = datetime.now(UTC)
        self.audio_file_path = audio_file_path
        self.audio_duration_seconds = audio_duration_seconds
        self.audio_file_size_bytes = audio_file_size_bytes

        # Calculate processing time
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.processing_time_seconds = delta.total_seconds()

    def mark_as_failed(
        self,
        error_message: str,
        error_details: dict[str, Any] | None = None,
    ) -> bool:
        """
        Mark job as failed and determine if retry is allowed.

        Args:
            error_message: Human-readable error description
            error_details: Additional error context (optional)

        Returns:
            True if job can be retried, False if max retries exceeded
        """
        self.status = "failed"
        self.error_message = error_message
        self.error_details = error_details or {}
        self.completed_at = datetime.now(UTC)

        # Calculate processing time if started
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.processing_time_seconds = delta.total_seconds()

        # Determine if retry is allowed
        if self.can_retry:
            self.retry_count += 1
            return True
        return False

    def reset_for_retry(self) -> None:
        """Reset job state for retry attempt."""
        self.status = "pending"
        self.started_at = None
        self.completed_at = None
        self.processing_time_seconds = None
        self.audio_file_path = None
        self.audio_duration_seconds = None
        self.audio_file_size_bytes = None
        # Keep error_message and error_details for debugging
