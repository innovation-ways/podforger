"""
Audit and monitoring models.

Represents audit logs, security incidents, and metrics.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, TIMESTAMP, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class AuditLog(Base):
    """User action audit trail."""

    __tablename__ = "audit_logs"

    # Primary Key
    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # User & Context
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    action_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Details
    action_details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Result
    success: Mapped[int] = mapped_column(Integer, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamp
    created_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.log_id}, action='{self.action_type}', user_id={self.user_id})>"


class SecurityIncident(Base):
    """Security event tracking."""

    __tablename__ = "security_incidents"

    # Primary Key
    incident_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Incident Details
    incident_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)

    # User Context
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # Resolution
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="open")
    resolved_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    resolved_date: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamp
    detected_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<SecurityIncident(id={self.incident_id}, type='{self.incident_type}', severity={self.severity})>"


class Metric(Base):
    """System metrics storage."""

    __tablename__ = "metrics"

    # Primary Key
    metric_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Metric Identification
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric_type: Mapped[str] = mapped_column(String(20), nullable=False)

    # Value
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Context
    labels: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Timestamp
    recorded_date: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"<Metric(id={self.metric_id}, name='{self.metric_name}', value={self.metric_value})>"
        )
