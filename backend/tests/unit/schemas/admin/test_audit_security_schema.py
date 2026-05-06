"""Unit tests for Admin Audit & Security schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.admin.audit_security import (
    ActionTypeEnum,
    ResourceTypeEnum,
    SecuritySeverityEnum,
    SecurityEventTypeEnum,
    AuditLogUserInfo,
    AuditLogResponse,
    AuditLogListResponse,
    AuditLogStatsResponse,
    AuditLogExportRequest,
    SecurityEventResponse,
    SecurityEventListResponse,
    SecurityEventResolveRequest,
    UserActivityResponse,
    UserActivityListResponse,
)


class TestActionTypeEnum:
    """Tests for ActionTypeEnum."""

    def test_all_action_types(self):
        """Test all action types are defined."""
        assert ActionTypeEnum.CREATE.value == "create"
        assert ActionTypeEnum.UPDATE.value == "update"
        assert ActionTypeEnum.DELETE.value == "delete"
        assert ActionTypeEnum.VIEW.value == "view"
        assert ActionTypeEnum.LOGIN.value == "login"
        assert ActionTypeEnum.LOGOUT.value == "logout"
        assert ActionTypeEnum.EXPORT.value == "export"


class TestResourceTypeEnum:
    """Tests for ResourceTypeEnum."""

    def test_all_resource_types(self):
        """Test all resource types are defined."""
        assert ResourceTypeEnum.USER.value == "user"
        assert ResourceTypeEnum.PODCAST.value == "podcast"
        assert ResourceTypeEnum.EPISODE.value == "episode"
        assert ResourceTypeEnum.CASTER.value == "caster"
        assert ResourceTypeEnum.SYSTEM.value == "system"


class TestSecuritySeverityEnum:
    """Tests for SecuritySeverityEnum."""

    def test_severity_levels(self):
        """Test all severity levels are defined."""
        assert SecuritySeverityEnum.LOW.value == "low"
        assert SecuritySeverityEnum.MEDIUM.value == "medium"
        assert SecuritySeverityEnum.HIGH.value == "high"
        assert SecuritySeverityEnum.CRITICAL.value == "critical"


class TestSecurityEventTypeEnum:
    """Tests for SecurityEventTypeEnum."""

    def test_event_types(self):
        """Test all event types are defined."""
        assert SecurityEventTypeEnum.FAILED_LOGIN.value == "failed_login"
        assert SecurityEventTypeEnum.UNAUTHORIZED_ACCESS.value == "unauthorized_access"
        assert SecurityEventTypeEnum.ACCOUNT_LOCKOUT.value == "account_lockout"


class TestAuditLogUserInfo:
    """Tests for AuditLogUserInfo schema."""

    def test_valid_user_info(self):
        """Test valid user info."""
        info = AuditLogUserInfo(
            id=42,
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
        )
        assert info.id == 42
        assert info.email == "admin@example.com"
        assert info.first_name == "Admin"

    def test_nullable_names(self):
        """Test nullable name fields."""
        info = AuditLogUserInfo(
            id=1,
            email="user@example.com",
            first_name=None,
            last_name=None,
        )
        assert info.first_name is None
        assert info.last_name is None


class TestAuditLogResponse:
    """Tests for AuditLogResponse schema."""

    def test_valid_response(self):
        """Test valid audit log response."""
        now = datetime.now()
        user = AuditLogUserInfo(id=1, email="admin@example.com")
        response = AuditLogResponse(
            id=12345,
            user=user,
            action_type="update",
            resource_type="podcast",
            resource_id=123,
            details={"changes": {"title": "New Title"}},
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0",
            created_at=now,
        )
        assert response.id == 12345
        assert response.action_type == "update"
        assert response.resource_id == 123

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        response = AuditLogResponse(
            id=1,
            user=None,
            action_type="view",
            resource_type="system",
            resource_id=None,
            details={},
            ip_address=None,
            user_agent=None,
            created_at=now,
        )
        assert response.user is None
        assert response.resource_id is None

    def test_default_details(self):
        """Test default details is empty dict."""
        now = datetime.now()
        response = AuditLogResponse(
            id=1,
            action_type="view",
            resource_type="system",
            created_at=now,
        )
        assert response.details == {}


class TestAuditLogListResponse:
    """Tests for AuditLogListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        entries = [
            AuditLogResponse(
                id=1,
                action_type="view",
                resource_type="podcast",
                created_at=now,
            )
        ]
        response = AuditLogListResponse(
            data=entries,
            total=150,
            page=1,
            page_size=25,
            total_pages=6,
        )
        assert len(response.data) == 1
        assert response.total == 150
        assert response.total_pages == 6


class TestAuditLogStatsResponse:
    """Tests for AuditLogStatsResponse schema."""

    def test_valid_stats(self):
        """Test valid stats response."""
        response = AuditLogStatsResponse(
            total_actions=1523,
            actions_by_type={"create": 234, "update": 456},
            actions_by_resource={"podcast": 456, "episode": 678},
            most_active_users=[{"user_id": 42, "count": 345}],
            actions_per_day=[{"date": "2025-11-07", "count": 234}],
        )
        assert response.total_actions == 1523
        assert response.actions_by_type["create"] == 234


class TestAuditLogExportRequest:
    """Tests for AuditLogExportRequest schema."""

    def test_valid_csv_export(self):
        """Test valid CSV export request."""
        request = AuditLogExportRequest(format="csv")
        assert request.format == "csv"

    def test_valid_json_export(self):
        """Test valid JSON export request."""
        request = AuditLogExportRequest(format="json")
        assert request.format == "json"

    def test_format_case_insensitive(self):
        """Test format is case insensitive."""
        request = AuditLogExportRequest(format="CSV")
        assert request.format == "csv"

    def test_invalid_format_rejected(self):
        """Test invalid format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            AuditLogExportRequest(format="pdf")
        errors = exc_info.value.errors()
        assert len(errors) > 0

    def test_optional_filters(self):
        """Test optional filter fields."""
        now = datetime.now()
        request = AuditLogExportRequest(
            format="csv",
            user_id=42,
            action_type="update",
            resource_type="podcast",
            date_from=now,
            date_to=now,
        )
        assert request.user_id == 42
        assert request.action_type == "update"


class TestSecurityEventResponse:
    """Tests for SecurityEventResponse schema."""

    def test_valid_response(self):
        """Test valid security event response."""
        now = datetime.now()
        user = AuditLogUserInfo(id=42, email="admin@example.com")
        response = SecurityEventResponse(
            id=789,
            event_type="failed_login",
            severity="medium",
            user=user,
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0",
            details={"attempts": 5},
            resolved=False,
            resolved_by=None,
            resolved_at=None,
            created_at=now,
        )
        assert response.id == 789
        assert response.severity == "medium"
        assert response.resolved is False

    def test_resolved_event(self):
        """Test resolved event response."""
        now = datetime.now()
        resolver = AuditLogUserInfo(id=1, email="resolver@example.com")
        response = SecurityEventResponse(
            id=1,
            event_type="failed_login",
            severity="low",
            resolved=True,
            resolved_by=resolver,
            resolved_at=now,
            created_at=now,
        )
        assert response.resolved is True
        assert response.resolved_by is not None


class TestSecurityEventListResponse:
    """Tests for SecurityEventListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        events = [
            SecurityEventResponse(
                id=1,
                event_type="failed_login",
                severity="low",
                resolved=False,
                created_at=now,
            )
        ]
        response = SecurityEventListResponse(
            data=events,
            total=45,
            page=1,
            page_size=25,
            total_pages=2,
        )
        assert len(response.data) == 1
        assert response.total == 45


class TestSecurityEventResolveRequest:
    """Tests for SecurityEventResolveRequest schema."""

    def test_with_notes(self):
        """Test resolve request with notes."""
        request = SecurityEventResolveRequest(notes="False positive, password reset completed")
        assert request.notes == "False positive, password reset completed"

    def test_without_notes(self):
        """Test resolve request without notes."""
        request = SecurityEventResolveRequest()
        assert request.notes is None


class TestUserActivityResponse:
    """Tests for UserActivityResponse schema."""

    def test_valid_response(self):
        """Test valid user activity response."""
        now = datetime.now()
        response = UserActivityResponse(
            timestamp=now,
            action_type="update",
            resource_type="podcast",
            resource_id=123,
            description="Updated podcast 'Tech News'",
            details={"changes": ["title"]},
        )
        assert response.action_type == "update"
        assert response.resource_id == 123

    def test_nullable_resource_id(self):
        """Test nullable resource_id."""
        now = datetime.now()
        response = UserActivityResponse(
            timestamp=now,
            action_type="login",
            resource_type="system",
            resource_id=None,
            description="User logged in",
        )
        assert response.resource_id is None


class TestUserActivityListResponse:
    """Tests for UserActivityListResponse schema."""

    def test_valid_list_response(self):
        """Test valid list response."""
        now = datetime.now()
        activities = [
            UserActivityResponse(
                timestamp=now,
                action_type="view",
                resource_type="podcast",
                description="Viewed podcast",
            )
        ]
        response = UserActivityListResponse(
            data=activities,
            total=234,
            page=1,
            page_size=25,
            total_pages=10,
        )
        assert len(response.data) == 1
        assert response.total == 234
