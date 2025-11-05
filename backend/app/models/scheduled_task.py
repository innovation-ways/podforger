"""
Scheduled Task Model

Cron-style recurring task configuration for automated task execution.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from app.core.database import Base


class ScheduledTask(Base):
    """
    Cron-style recurring task configuration.

    Scheduled tasks are managed by APScheduler and automatically enqueue
    tasks in the task_queue at specified intervals.

    Schema matches DD-03 specification.
    """
    __tablename__ = "scheduled_tasks"

    # Primary Key
    schedule_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    # Task Configuration
    task_type = Column(
        String(100),
        nullable=False,
        index=True,
        comment="Type of task to enqueue when triggered"
    )
    payload_template = Column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Payload template for enqueued tasks (supports placeholders)"
    )

    # Schedule Configuration
    cron_expression = Column(
        String(100),
        nullable=False,
        comment="Cron expression for schedule (e.g., '0 */6 * * *')"
    )
    is_active = Column(
        Boolean,
        nullable=False,
        server_default="true",
        index=True,
        comment="Whether this schedule is currently active"
    )
    description = Column(
        Text,
        nullable=True,
        comment="Human-readable description of this scheduled task"
    )

    # Execution Tracking
    last_run = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When this schedule last triggered"
    )
    next_run = Column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When this schedule will next trigger"
    )
    run_count = Column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Total number of times this schedule has triggered"
    )
    last_task_id = Column(
        Integer,
        nullable=True,
        comment="Task ID of last enqueued task"
    )

    # Timestamps
    created_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="When this schedule was created"
    )
    updated_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="When this schedule was last updated"
    )

    def __repr__(self) -> str:
        return f"<ScheduledTask(id={self.schedule_id}, type='{self.task_type}', active={self.is_active}, cron='{self.cron_expression}')>"

    def to_dict(self) -> dict:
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
        return self.next_run <= datetime.now(timezone.utc)

    @property
    def status_summary(self) -> str:
        """Get human-readable status summary"""
        if not self.is_active:
            return "inactive"
        if self.is_due:
            return "due"
        if self.next_run:
            return f"scheduled for {self.next_run.isoformat()}"
        return "not scheduled"
