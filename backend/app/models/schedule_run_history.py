"""
Schedule Run History Model (DD-F060)

Tracks execution history for scheduled tasks with 30-day retention.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.episode import Episode
    from app.models.podcast import Podcast
    from app.models.scheduled_task import ScheduledTask


class ScheduleRunHistory(Base):
    """
    Schedule execution history tracking.

    Records each execution of a scheduled task, including:
    - Success/failure status
    - Duration and timing
    - Error messages for failures
    - Quota information for skipped runs

    Retention: 30 days (cleaned up by scheduled job)
    """

    __tablename__ = "schedule_run_history"

    # Primary Key
    run_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True, comment="Unique run identifier"
    )

    # Foreign Keys
    schedule_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("scheduled_tasks.schedule_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to scheduled task",
    )
    podcast_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("podcasts.podcast_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Reference to podcast (may be null if podcast deleted)",
    )
    episode_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("episodes.episode_id", ondelete="SET NULL"),
        nullable=True,
        comment="Reference to created episode (null if skipped/failed)",
    )

    # Run Status
    run_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Run outcome: success, failed, skipped_quota, skipped_paused",
    )

    # Timing
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When the run started",
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When the run completed"
    )
    duration_ms: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="Run duration in milliseconds"
    )

    # Error Information
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Error message if run failed"
    )

    # Quota Information (for skipped_quota status)
    quota_info: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True, comment="Quota details: {required_minutes, available_minutes}"
    )

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="Record creation timestamp",
    )

    # Relationships
    scheduled_task: Mapped["ScheduledTask"] = relationship(
        "ScheduledTask", back_populates="run_history"
    )
    podcast: Mapped["Podcast | None"] = relationship("Podcast", backref="schedule_runs")
    episode: Mapped["Episode | None"] = relationship("Episode", backref="schedule_run")

    # Status constants
    STATUS_RUNNING = "running"
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_SKIPPED_QUOTA = "skipped_quota"
    STATUS_SKIPPED_PAUSED = "skipped_paused"
    STATUS_SKIPPED_DUPLICATE = "skipped_duplicate"  # Episode already generating

    def __repr__(self) -> str:
        return (
            f"<ScheduleRunHistory(run_id={self.run_id}, "
            f"schedule_id={self.schedule_id}, "
            f"status='{self.run_status}')>"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "run_id": self.run_id,
            "schedule_id": self.schedule_id,
            "podcast_id": self.podcast_id,
            "episode_id": self.episode_id,
            "run_status": self.run_status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
            "error_message": self.error_message,
            "quota_info": self.quota_info,
            "created_date": self.created_date.isoformat() if self.created_date else None,
        }

    @property
    def was_successful(self) -> bool:
        """Check if run was successful."""
        return bool(self.run_status == self.STATUS_SUCCESS)

    @property
    def was_skipped(self) -> bool:
        """Check if run was skipped (quota, paused, or duplicate)."""
        return self.run_status in (
            self.STATUS_SKIPPED_QUOTA,
            self.STATUS_SKIPPED_PAUSED,
            self.STATUS_SKIPPED_DUPLICATE,
        )

    def complete(
        self, status: str, error_message: str | None = None, episode_id: int | None = None
    ) -> None:
        """
        Mark run as complete.

        Args:
            status: Final status (success, failed, etc.)
            error_message: Error message if failed
            episode_id: Created episode ID if successful
        """
        self.completed_at = datetime.now(UTC)
        self.run_status = status
        self.error_message = error_message
        self.episode_id = episode_id

        if self.started_at:
            delta = self.completed_at - self.started_at
            self.duration_ms = int(delta.total_seconds() * 1000)
