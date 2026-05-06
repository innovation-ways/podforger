"""
TTS Worker Model for Worker Monitoring (DD-F007 Phase 2)

Tracks active TTS workers, their health status, and performance metrics.
Enables distributed worker management and stuck worker detection.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.tts_job import TTSJob


class TTSWorker(Base):
    """
    TTS worker registration and monitoring table

    Tracks:
    - Worker registration and heartbeat
    - Current processing status
    - GPU resource utilization
    - Job completion statistics

    Worker Status States:
        - idle: Waiting for jobs
        - processing: Currently processing a job
        - error: Worker encountered an error
        - shutdown: Worker is shutting down
    """

    __tablename__ = "tts_workers"

    # Primary Key
    worker_id: Mapped[str] = mapped_column(String(100), primary_key=True)

    # Current Status
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="idle",
        server_default="idle",
    )

    current_job_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tts_jobs.job_id", ondelete="SET NULL"),
        nullable=True,
    )

    # Heartbeat Monitoring
    last_heartbeat: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default="now()",
    )

    # GPU Resource Metrics
    gpu_memory_used_mb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gpu_memory_total_mb: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Performance Statistics
    jobs_completed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    jobs_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    # Timestamps
    registered_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default="now()",
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        server_default="now()",
    )

    # Relationships
    current_job: Mapped["TTSJob | None"] = relationship(
        "TTSJob",
        foreign_keys=[current_job_id],
        back_populates="assigned_worker",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('idle', 'processing', 'offline', 'error')",
            name="check_worker_status",
        ),
        Index(
            "idx_tts_workers_status_heartbeat",
            "status",
            "last_heartbeat",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<TTSWorker(worker_id='{self.worker_id}', "
            f"status='{self.status}', "
            f"jobs_completed={self.jobs_completed})>"
        )

    @property
    def is_healthy(self) -> bool:
        """
        Check if worker is healthy based on heartbeat

        A worker is considered healthy if:
        - Last heartbeat was within 2 minutes
        - Status is not 'error' or 'shutdown'

        Returns:
            True if worker is healthy, False otherwise
        """
        from datetime import timedelta

        if self.status in ("error", "shutdown"):
            return False

        heartbeat_threshold = datetime.now(UTC) - timedelta(minutes=2)
        return bool(self.last_heartbeat >= heartbeat_threshold)

    @property
    def gpu_utilization_percent(self) -> float | None:
        """
        Calculate GPU memory utilization percentage

        Returns:
            GPU utilization as percentage (0-100), or None if not available
        """
        if (
            self.gpu_memory_total_mb
            and self.gpu_memory_total_mb > 0
            and self.gpu_memory_used_mb is not None
        ):
            return float(self.gpu_memory_used_mb / self.gpu_memory_total_mb) * 100
        return None

    @property
    def total_jobs_processed(self) -> int:
        """Get total number of jobs processed (completed + failed)"""
        return int(self.jobs_completed + self.jobs_failed)

    @property
    def success_rate_percent(self) -> float | None:
        """
        Calculate job success rate percentage

        Returns:
            Success rate as percentage (0-100), or None if no jobs processed
        """
        total = self.total_jobs_processed
        if total == 0:
            return None
        return float(self.jobs_completed / total) * 100
