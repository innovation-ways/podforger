"""FastAPI dependency injection modules."""

from app.dependencies.audit import AuditLogger, get_audit_logger

__all__ = ["AuditLogger", "get_audit_logger"]
