"""
Task Queue Model

Database-backed task queue for async background jobs.
Tasks are processed by worker processes in priority order.
Failed tasks automatically retry with exponential backoff.
"""

import enum
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class TaskStatus(enum.StrEnum):
    """Task status enumeration"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskQueue(Base):
    """
    Database-backed task queue for async background jobs.

    Tasks are processed by worker processes in priority order.
    Failed tasks automatically retry with exponential backoff.

    Schema matches DD-03 specification exactly.
    """

    __tablename__ = "task_queue"

    # Primary Key
    task_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Task Definition
    task_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True, comment="Type of task executor to run"
    )
    task_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, comment="Task parameters as JSON"
    )

    # Status Tracking
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default=TaskStatus.PENDING.value,
        index=True,
        comment="Current task status",
    )
    priority: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="5", comment="Priority 1=highest, 10=lowest"
    )

    # Retry Logic
    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Number of times task has been retried",
    )
    max_retries: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="3", comment="Maximum number of retry attempts"
    )

    # Progress tracking
    progress_percentage: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Task completion percentage (0-100)",
    )

    # Scheduling
    scheduled_for: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When task should be executed",
    )

    # Execution Tracking
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When task execution started"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When task execution completed"
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Error message if task failed"
    )
    result: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True, comment="Task execution result as JSON"
    )

    # Timestamps
    created_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When task was created",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name="check_task_status",
        ),
        # Composite index for efficient queue polling
        # Query: SELECT * FROM task_queue WHERE status = 'pending' AND scheduled_for <= NOW() ORDER BY priority, scheduled_for
        Index(
            "idx_task_queue_polling",
            "status",
            "priority",
            "scheduled_for",
        ),
    )

    def __repr__(self) -> str:
        return f"<TaskQueue(id={self.task_id}, type='{self.task_type}', status='{self.status}', priority={self.priority})>"

    def to_dict(self) -> dict[str, Any]:
        """Convert task to dictionary representation"""
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "task_payload": self.task_payload,
            "status": self.status,
            "priority": self.priority,
            "progress_percentage": self.progress_percentage,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "scheduled_for": self.scheduled_for.isoformat() if self.scheduled_for else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "result": self.result,
            "created_date": self.created_date.isoformat() if self.created_date else None,
        }

    @property
    def duration_seconds(self) -> float | None:
        """Calculate task execution duration in seconds"""
        if self.started_at and self.completed_at:
            return float((self.completed_at - self.started_at).total_seconds())
        return None

    @property
    def is_retriable(self) -> bool:
        """Check if task can be retried"""
        return bool(self.retry_count < self.max_retries)

    @property
    def is_scheduled_for_future(self) -> bool:
        """Check if task is scheduled for future execution"""
        if self.scheduled_for is None:
            return False
        return bool(self.scheduled_for > datetime.now(UTC))

    # Aliases for test compatibility
    @property
    def payload(self) -> dict[str, Any]:
        """Alias for task_payload"""
        return self.task_payload

    @payload.setter
    def payload(self, value: dict[str, Any]) -> None:
        """Setter for task_payload alias"""
        self.task_payload = value

    @property
    def scheduled_at(self) -> datetime | None:
        """Alias for scheduled_for"""
        return self.scheduled_for

    @scheduled_at.setter
    def scheduled_at(self, value: datetime | None) -> None:
        """Setter for scheduled_for alias"""
        self.scheduled_for = value
