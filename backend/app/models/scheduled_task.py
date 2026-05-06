"""
Scheduled Task Model

Cron-style recurring task configuration for automated task execution.
"""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.schedule_run_history import ScheduleRunHistory


class ScheduledTask(Base):
    """
    Cron-style recurring task configuration.

    Scheduled tasks are managed by APScheduler and automatically enqueue
    tasks in the task_queue at specified intervals.

    Schema matches DD-03 specification.
    """

    __tablename__ = "scheduled_tasks"

    # Primary Key
    schedule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Task Configuration
    task_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="Type of task to enqueue when triggered"
    )
    payload_template: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Payload template for enqueued tasks (supports placeholders)",
    )

    # Schedule Configuration
    cron_expression: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Cron expression for schedule (e.g., '0 */6 * * *')"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        index=True,
        comment="Whether this schedule is currently active",
    )
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Human-readable description of this scheduled task"
    )

    # Execution Tracking
    last_run: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When this schedule last triggered"
    )
    next_run: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When this schedule will next trigger",
    )
    run_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Total number of times this schedule has triggered",
    )
    last_task_id: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="Task ID of last enqueued task"
    )

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When this schedule was created",
    )
    updated_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="When this schedule was last updated",
    )

    # DD-F060: Failure Tracking & Timezone
    pause_reason: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="Reason for pause: manual, failure, quota_exhausted"
    )
    last_error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Last error message if paused due to failure"
    )
    consecutive_failures: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Count of consecutive failed executions",
    )
    user_timezone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="User's timezone for display purposes (e.g., America/New_York)",
    )

    # Relationships
    run_history: Mapped[list["ScheduleRunHistory"]] = relationship(
        "ScheduleRunHistory",
        back_populates="scheduled_task",
        cascade="all, delete-orphan",
        order_by="desc(ScheduleRunHistory.created_date)",
    )

    # Pause reason constants
    PAUSE_MANUAL = "manual"
    PAUSE_FAILURE = "failure"
    PAUSE_QUOTA = "quota_exhausted"

    def __repr__(self) -> str:
        return f"<ScheduledTask(id={self.schedule_id}, type='{self.task_type}', active={self.is_active}, cron='{self.cron_expression}')>"

    def to_dict(self) -> dict[str, Any]:
        """Convert scheduled task to dictionary representation"""
        return {
            "schedule_id": self.schedule_id,
            "task_type": self.task_type,
            "payload_template": self.payload_template,
            "cron_expression": self.cron_expression,
            "is_active": self.is_active,
            "description": self.description,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": self.next_run.isoformat() if self.next_run else None,
            "run_count": self.run_count,
            "last_task_id": self.last_task_id,
            "pause_reason": self.pause_reason,
            "last_error_message": self.last_error_message,
            "consecutive_failures": self.consecutive_failures,
            "user_timezone": self.user_timezone,
            "created_date": self.created_date.isoformat() if self.created_date else None,
            "updated_date": self.updated_date.isoformat() if self.updated_date else None,
        }

    @property
    def is_due(self) -> bool:
        """Check if scheduled task is due to run"""
        if not self.is_active:
            return False
        if self.next_run is None:
            return False
        return bool(self.next_run <= datetime.now(UTC))

    @property
    def status_summary(self) -> str:
        """Get human-readable status summary"""
        if not self.is_active:
            if self.pause_reason:
                return f"paused ({self.pause_reason})"
            return "inactive"
        if self.is_due:
            return "due"
        if self.next_run:
            return f"scheduled for {self.next_run.isoformat()}"
        return "not scheduled"

    @property
    def is_paused(self) -> bool:
        """Check if schedule is paused (inactive with a pause reason)."""
        return not self.is_active and self.pause_reason is not None

    def pause(self, reason: str, error_message: str | None = None) -> None:
        """
        Pause the schedule with a reason.

        Args:
            reason: One of PAUSE_MANUAL, PAUSE_FAILURE, PAUSE_QUOTA
            error_message: Optional error message for failure pauses
        """
        self.is_active = False
        self.pause_reason = reason
        if error_message:
            self.last_error_message = error_message

    def resume(self) -> None:
        """Resume a paused schedule, clearing pause state."""
        self.is_active = True
        self.pause_reason = None
        self.last_error_message = None
        self.consecutive_failures = 0

    def record_failure(self, error_message: str) -> bool:
        """
        Record a failure and increment counter.

        Returns:
            True if schedule should be auto-paused (consecutive_failures >= 3)
        """
        self.consecutive_failures += 1
        self.last_error_message = error_message
        return bool(self.consecutive_failures >= 3)

    def record_success(self) -> None:
        """Record a successful run, resetting failure counter."""
        self.consecutive_failures = 0
        self.last_error_message = None
