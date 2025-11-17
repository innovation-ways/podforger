"""
Pydantic schemas for Audit & Security API endpoints.

Supports:
- Audit log listing, filtering, and export
- Security incident management
- User activity tracking
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

# ============================================================================
# ENUMS
# ============================================================================


class ActionTypeEnum(str, Enum):
    """Valid action types for audit logs"""

    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    VIEW = "view"
    LIST = "list"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    IMPORT = "import"
    APPROVE = "approve"
    REJECT = "reject"
    ARCHIVE = "archive"
    RESTORE = "restore"
    SYSTEM = "system"


class ResourceTypeEnum(str, Enum):
    """Valid resource types"""

    USER = "user"
    PODCAST = "podcast"
    EPISODE = "episode"
    CASTER = "caster"
    RSS_SOURCE = "rss_source"
    CONTENT_AREA = "content_area"
    TASK_QUEUE = "task_queue"
    SCHEDULED_TASK = "scheduled_task"
    SYSTEM = "system"


class SecuritySeverityEnum(str, Enum):
    """Security event severity levels"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityEventTypeEnum(str, Enum):
    """Types of security events"""

    FAILED_LOGIN = "failed_login"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    ACCOUNT_LOCKOUT = "account_lockout"
    PERMISSION_ESCALATION = "permission_escalation"
    DATA_EXFILTRATION = "data_exfiltration"


# ============================================================================
# NESTED SCHEMAS
# ============================================================================


class AuditLogUserInfo(BaseModel):
    """Nested user information in audit log"""

    id: int = Field(..., description="User ID")
    email: str = Field(..., description="User email")
    first_name: str | None = Field(None, description="User first name")
    last_name: str | None = Field(None, description="User last name")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "id": 42,
                "email": "admin@podforger.com",
                "firstName": "Admin",
                "lastName": "User",
            }
        },
    )


# ============================================================================
# AUDIT LOG SCHEMAS
# ============================================================================


class AuditLogResponse(BaseModel):
    """Response schema for single audit log entry"""

    id: int = Field(..., description="Audit log ID")
    user: AuditLogUserInfo | None = Field(None, description="User who performed action")
    action_type: str = Field(..., description="Action type performed")
    resource_type: str = Field(..., description="Type of resource affected")
    resource_id: int | None = Field(None, description="ID of affected resource")
    details: dict[str, Any] = Field(default_factory=dict, description="Action details")
    ip_address: str | None = Field(None, description="IP address of request")
    user_agent: str | None = Field(None, description="User agent string")
    created_at: datetime = Field(..., description="Timestamp of action")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "id": 12345,
                "user": {
                    "id": 42,
                    "email": "admin@podforger.com",
                    "firstName": "Admin",
                    "lastName": "User",
                },
                "actionType": "update",
                "resourceType": "podcast",
                "resourceId": 123,
                "details": {
                    "changes": {
                        "title": {"old": "Old Title", "new": "New Title"},
                        "description": {"old": "Old desc", "new": "New desc"},
                    }
                },
                "ipAddress": "192.168.1.100",
                "userAgent": "Mozilla/5.0...",
                "createdAt": "2025-11-07T10:30:00Z",
            }
        },
    )


class AuditLogListResponse(BaseModel):
    """Response schema for paginated audit log list"""

    data: list[AuditLogResponse] = Field(..., description="Audit log entries")
    total: int = Field(..., description="Total number of entries matching filters")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of entries per page")
    total_pages: int = Field(..., description="Total number of pages")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "data": [
                    {
                        "id": 12345,
                        "user": {"id": 42, "email": "admin@podforger.com"},
                        "actionType": "update",
                        "resourceType": "podcast",
                        "resourceId": 123,
                        "details": {},
                        "createdAt": "2025-11-07T10:30:00Z",
                    }
                ],
                "total": 150,
                "page": 1,
                "pageSize": 25,
                "totalPages": 6,
            }
        },
    )


class AuditLogStatsResponse(BaseModel):
    """Statistics about audit logs"""

    total_actions: int = Field(..., description="Total number of actions")
    actions_by_type: dict[str, int] = Field(..., description="Count of actions by type")
    actions_by_resource: dict[str, int] = Field(..., description="Count by resource type")
    most_active_users: list[dict[str, Any]] = Field(..., description="Users with most actions")
    actions_per_day: list[dict[str, Any]] = Field(..., description="Daily action counts")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "totalActions": 1523,
                "actionsByType": {
                    "create": 234,
                    "update": 456,
                    "delete": 89,
                    "view": 744,
                },
                "actionsByResource": {
                    "podcast": 456,
                    "episode": 678,
                    "user": 123,
                },
                "mostActiveUsers": [
                    {"userId": 42, "email": "admin@podforger.com", "count": 345},
                    {"userId": 43, "email": "editor@podforger.com", "count": 234},
                ],
                "actionsPerDay": [
                    {"date": "2025-11-07", "count": 234},
                    {"date": "2025-11-06", "count": 198},
                ],
            }
        },
    )


class AuditLogExportRequest(BaseModel):
    """Request schema for audit log export"""

    format: str = Field(..., description="Export format: csv or json")
    user_id: int | None = Field(None, description="Filter by user ID")
    action_type: str | None = Field(None, description="Filter by action type")
    resource_type: str | None = Field(None, description="Filter by resource type")
    date_from: datetime | None = Field(None, description="Start date filter")
    date_to: datetime | None = Field(None, description="End date filter")

    @field_validator("format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        if v.lower() not in ["csv", "json"]:
            raise ValueError("Format must be 'csv' or 'json'")
        return v.lower()

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "format": "csv",
                "userId": 42,
                "actionType": "update",
                "resourceType": "podcast",
                "dateFrom": "2025-11-01T00:00:00Z",
                "dateTo": "2025-11-07T23:59:59Z",
            }
        },
    )


# ============================================================================
# SECURITY EVENT SCHEMAS
# ============================================================================


class SecurityEventResponse(BaseModel):
    """Response schema for security event"""

    id: int = Field(..., description="Security event ID")
    event_type: str = Field(..., description="Type of security event")
    severity: str = Field(..., description="Event severity level")
    user: AuditLogUserInfo | None = Field(None, description="User associated with event")
    ip_address: str | None = Field(None, description="IP address")
    user_agent: str | None = Field(None, description="User agent")
    details: dict[str, Any] = Field(default_factory=dict, description="Event details")
    resolved: bool = Field(..., description="Whether event has been resolved")
    resolved_by: AuditLogUserInfo | None = Field(None, description="Admin who resolved")
    resolved_at: datetime | None = Field(None, description="When resolved")
    created_at: datetime = Field(..., description="When event occurred")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "id": 789,
                "eventType": "failed_login",
                "severity": "medium",
                "user": {"id": 42, "email": "admin@podforger.com"},
                "ipAddress": "192.168.1.100",
                "userAgent": "Mozilla/5.0...",
                "details": {"attempts": 5, "reason": "invalid_password"},
                "resolved": False,
                "createdAt": "2025-11-07T10:30:00Z",
            }
        },
    )


class SecurityEventListResponse(BaseModel):
    """Response schema for paginated security events"""

    data: list[SecurityEventResponse] = Field(..., description="Security events")
    total: int = Field(..., description="Total events matching filters")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Entries per page")
    total_pages: int = Field(..., description="Total pages")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "data": [
                    {
                        "id": 789,
                        "eventType": "failed_login",
                        "severity": "medium",
                        "resolved": False,
                        "createdAt": "2025-11-07T10:30:00Z",
                    }
                ],
                "total": 45,
                "page": 1,
                "pageSize": 25,
                "totalPages": 2,
            }
        },
    )


class SecurityEventResolveRequest(BaseModel):
    """Request to resolve a security event"""

    notes: str | None = Field(None, description="Resolution notes")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {"notes": "Legitimate admin forgot password, reset completed"}
        },
    )


# ============================================================================
# USER ACTIVITY SCHEMAS
# ============================================================================


class UserActivityResponse(BaseModel):
    """User activity timeline entry"""

    timestamp: datetime = Field(..., description="When action occurred")
    action_type: str = Field(..., description="Action performed")
    resource_type: str = Field(..., description="Resource affected")
    resource_id: int | None = Field(None, description="Resource ID")
    description: str = Field(..., description="Human-readable description")
    details: dict[str, Any] = Field(default_factory=dict, description="Additional details")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "timestamp": "2025-11-07T10:30:00Z",
                "actionType": "update",
                "resourceType": "podcast",
                "resourceId": 123,
                "description": "Updated podcast 'Tech News Daily'",
                "details": {"changes": ["title", "description"]},
            }
        },
    )


class UserActivityListResponse(BaseModel):
    """Paginated user activity timeline"""

    data: list[UserActivityResponse] = Field(..., description="Activity entries")
    total: int = Field(..., description="Total activities")
    page: int = Field(..., description="Current page")
    page_size: int = Field(..., description="Entries per page")
    total_pages: int = Field(..., description="Total pages")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "data": [
                    {
                        "timestamp": "2025-11-07T10:30:00Z",
                        "actionType": "update",
                        "resourceType": "podcast",
                        "description": "Updated podcast",
                    }
                ],
                "total": 234,
                "page": 1,
                "pageSize": 25,
                "totalPages": 10,
            }
        },
    )
