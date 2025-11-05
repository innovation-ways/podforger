"""
Audit and monitoring models.

Represents audit logs, security incidents, and metrics.
"""

from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, JSON, Float
from sqlalchemy.sql import func

from app.core.database import Base


class AuditLog(Base):
    """User action audit trail."""

    __tablename__ = "audit_logs"

    # Primary Key
    log_id = Column(Integer, primary_key=True, autoincrement=True)

    # User & Context
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    action_type = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(Integer, nullable=True)

    # Details
    action_details = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)

    # Result
    success = Column(Integer, nullable=False)
    error_message = Column(Text, nullable=True)

    # Timestamp
    created_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.log_id}, action='{self.action_type}', user_id={self.user_id})>"


class SecurityIncident(Base):
    """Security event tracking."""

    __tablename__ = "security_incidents"

    # Primary Key
    incident_id = Column(Integer, primary_key=True, autoincrement=True)

    # Incident Details
    incident_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)
    description = Column(Text, nullable=False)
    source_ip = Column(String(45), nullable=True)

    # User Context
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    # Resolution
    status = Column(String(20), nullable=False, server_default="open")
    resolved_by = Column(
        Integer, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    resolved_date = Column(TIMESTAMP(timezone=True), nullable=True)
    resolution_notes = Column(Text, nullable=True)

    # Timestamp
    detected_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<SecurityIncident(id={self.incident_id}, type='{self.incident_type}', severity={self.severity})>"


class Metric(Base):
    """System metrics storage."""

    __tablename__ = "metrics"

    # Primary Key
    metric_id = Column(Integer, primary_key=True, autoincrement=True)

    # Metric Identification
    metric_name = Column(String(200), nullable=False)
    metric_type = Column(String(20), nullable=False)

    # Value
    metric_value = Column(Float, nullable=False)
    unit = Column(String(50), nullable=True)

    # Context
    labels = Column(JSON, nullable=True)
    source = Column(String(100), nullable=True)

    # Timestamp
    recorded_date = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<Metric(id={self.metric_id}, name='{self.metric_name}', value={self.metric_value})>"
