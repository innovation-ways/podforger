"""
Task system models.

Represents task queue and scheduled tasks.
"""

from sqlalchemy import JSON, TIMESTAMP, CheckConstraint, Column, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class TaskQueue(Base):
    """PostgreSQL-based async task queue."""

    __tablename__ = "task_queue"

    # Primary Key
    task_id = Column(Integer, primary_key=True, autoincrement=True)

    # Task Configuration
    task_type = Column(String(100), nullable=False)
    task_payload = Column(JSON, nullable=False)
    status = Column(String(20), nullable=False, server_default="pending")
    priority = Column(Integer, nullable=False, server_default="0")

    # Progress & Results
    progress_percentage = Column(Integer, nullable=False, server_default="0")
    result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, server_default="0")
    max_retries = Column(Integer, nullable=False, server_default="3")

    # Timing
    scheduled_for = Column(TIMESTAMP(timezone=True), nullable=True)
    started_at = Column(TIMESTAMP(timezone=True), nullable=True)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_task_status",
        ),
    )

    def __repr__(self) -> str:
        return f"<TaskQueue(id={self.task_id}, type='{self.task_type}', status={self.status})>"


class ScheduledTask(Base):
    """Cron-style recurring task configuration."""

    __tablename__ = "scheduled_tasks"

    # Primary Key
    scheduled_task_id = Column(Integer, primary_key=True, autoincrement=True)

    # Task Configuration
    task_name = Column(String(200), nullable=False, unique=True)
    task_type = Column(String(100), nullable=False)
    task_config = Column(JSON, nullable=True)

    # Schedule Configuration
    schedule_expression = Column(String(100), nullable=False)
    is_active = Column(Integer, nullable=False, server_default="1")

    # Tracking
    last_run_date = Column(TIMESTAMP(timezone=True), nullable=True)
    next_run_date = Column(TIMESTAMP(timezone=True), nullable=True)
    run_count = Column(Integer, nullable=False, server_default="0")

    # Timestamps
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<ScheduledTask(id={self.scheduled_task_id}, name='{self.task_name}')>"
