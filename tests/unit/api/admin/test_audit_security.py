"""
Unit tests for Admin Audit & Security API (DD-F005 Phase 4 DEV05).

Test Coverage:
- Helper functions (format_user_info, format_audit_log, format_security_event)
- List audit logs (pagination, filtering, sorting)
- Show audit log detail
- Export audit logs (CSV/JSON with filters)
- List security incidents (filtering, severity sorting, metrics)
- Resolve security incidents (status update, metrics)
- Authorization enforcement (require_admin)
- Prometheus metrics tracking

Requirements:
- 45+ tests minimum
- 80%+ code coverage
- All endpoints tested with success/error scenarios
- All filters tested (user_id, action_type, resource_type, date_range, search)
- Authorization tested on all endpoints
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.audit import AuditLog, SecurityIncident
from app.models.user import User
from app.schemas.admin.audit_security import (
    AuditLogExportRequest,
    SecurityEventResolveRequest,
)


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
async def sample_audit_logs(test_db, admin_user, regular_user):
    """Create sample audit logs for testing"""
    now = datetime.now(timezone.utc)

    logs = [
        AuditLog(
            user_id=admin_user.user_id,
            action_type="create",
            resource_type="podcast",
            resource_id=1,
            action_details={"title": "Tech Podcast"},
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0",
            created_date=now - timedelta(hours=1),
            success=1,
        ),
        AuditLog(
            user_id=regular_user.user_id,
            action_type="update",
            resource_type="episode",
            resource_id=2,
            action_details={"status": "published"},
            ip_address="192.168.1.101",
            user_agent="Chrome/120.0",
            created_date=now - timedelta(hours=2),
            success=1,
        ),
        AuditLog(
            user_id=admin_user.user_id,
            action_type="delete",
            resource_type="user",
            resource_id=3,
            action_details={"reason": "requested"},
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0",
            created_date=now - timedelta(hours=3),
            success=1,
        ),
        AuditLog(
            user_id=None,  # System action
            action_type="system",
            resource_type="system",
            resource_id=None,
            action_details={"task": "cleanup"},
            ip_address=None,
            user_agent=None,
            created_date=now - timedelta(hours=4),
            success=1,
        ),
    ]

    test_db.add_all(logs)
    await test_db.commit()

    # Refresh to get IDs
    for log in logs:
        await test_db.refresh(log)

    return logs


@pytest.fixture
async def sample_security_incidents(test_db, admin_user, regular_user):
    """Create sample security incidents for testing"""
    now = datetime.now(timezone.utc)

    incidents = [
        SecurityIncident(
            incident_type="failed_login",
            severity="high",
            status="open",
            user_id=regular_user.user_id,
            source_ip="192.168.1.200",
            detected_date=now - timedelta(hours=1),
        ),
        SecurityIncident(
            incident_type="unauthorized_access",
            severity="critical",
            status="open",
            user_id=regular_user.user_id,
            source_ip="192.168.1.201",
            detected_date=now - timedelta(hours=2),
        ),
        SecurityIncident(
            incident_type="suspicious_activity",
            severity="medium",
            status="resolved",
            user_id=regular_user.user_id,
            source_ip="192.168.1.202",
            detected_date=now - timedelta(days=1),
            resolved_by=admin_user.user_id,
            resolved_date=now - timedelta(hours=12),
            resolution_notes="False positive",
        ),
        SecurityIncident(
            incident_type="account_lockout",
            severity="low",
            status="open",
            user_id=None,
            source_ip="192.168.1.203",
            detected_date=now - timedelta(hours=3),
        ),
    ]

    test_db.add_all(incidents)
    await test_db.commit()

    for incident in incidents:
        await test_db.refresh(incident)

    return incidents


# ============================================================================
# HELPER FUNCTION TESTS (3 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_format_user_info_with_user(admin_user):
    """Should format user info correctly"""
    from app.api.v1.admin.audit_security import format_user_info

    result = format_user_info(admin_user)

    assert result is not None
    assert result.id == admin_user.user_id
    assert result.email == admin_user.email
    assert result.first_name == admin_user.first_name
    assert result.last_name == admin_user.last_name


@pytest.mark.asyncio
async def test_format_user_info_with_none():
    """Should return None for system actions"""
    from app.api.v1.admin.audit_security import format_user_info

    result = format_user_info(None)
    assert result is None


@pytest.mark.asyncio
async def test_format_audit_log(test_db, sample_audit_logs):
    """Should format audit log with user info"""
    from app.api.v1.admin.audit_security import format_audit_log

    log = sample_audit_logs[0]

    # Attach user to log
    user_result = await test_db.execute(select(User).where(User.user_id == log.user_id))
    log.user = user_result.scalar_one_or_none()

    result = format_audit_log(log)

    assert result.id == log.log_id
    assert result.action_type == "create"
    assert result.resource_type == "podcast"
    assert result.resource_id == 1
    assert result.user is not None
    assert result.user.email == "admin@test.com"


# ============================================================================
# LIST AUDIT LOGS ENDPOINT TESTS (12 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_list_audit_logs_success(test_db, admin_user, sample_audit_logs):
    """Should list audit logs with pagination"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 4
    assert len(result.data) == 4
    assert result.page == 1
    assert result.page_size == 25
    assert result.total_pages == 1


@pytest.mark.asyncio
async def test_list_audit_logs_with_user_id_filter(
    test_db, admin_user, regular_user, sample_audit_logs
):
    """Should filter audit logs by user_id"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=admin_user.user_id,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 2  # Only admin_user's logs
    assert all(log.user.id == admin_user.user_id for log in result.data if log.user)


@pytest.mark.asyncio
async def test_list_audit_logs_with_action_type_filter(
    test_db, admin_user, sample_audit_logs
):
    """Should filter audit logs by action_type"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type="update",
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert result.data[0].action_type == "update"


@pytest.mark.asyncio
async def test_list_audit_logs_with_resource_type_filter(
    test_db, admin_user, sample_audit_logs
):
    """Should filter audit logs by resource_type"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type="podcast",
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert result.data[0].resource_type == "podcast"


@pytest.mark.asyncio
async def test_list_audit_logs_with_resource_id_filter(
    test_db, admin_user, sample_audit_logs
):
    """Should filter audit logs by resource_id"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=2,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert result.data[0].resource_id == 2


@pytest.mark.asyncio
async def test_list_audit_logs_with_date_range_filter(
    test_db, admin_user, sample_audit_logs
):
    """Should filter audit logs by date range"""
    from app.api.v1.admin.audit_security import list_audit_logs

    now = datetime.now(timezone.utc)
    date_from = now - timedelta(hours=2, minutes=30)
    date_to = now

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=date_from,
        date_to=date_to,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 2  # Logs within last 2.5 hours


@pytest.mark.asyncio
async def test_list_audit_logs_with_search_filter(
    test_db, admin_user, sample_audit_logs
):
    """Should search audit logs in details field"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search="Tech",
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert "Tech" in str(result.data[0].details)


@pytest.mark.asyncio
async def test_list_audit_logs_pagination(test_db, admin_user, sample_audit_logs):
    """Should paginate audit logs correctly"""
    from app.api.v1.admin.audit_security import list_audit_logs

    # Page 1
    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=2,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 4
    assert len(result.data) == 2
    assert result.total_pages == 2

    # Page 2
    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=2,
        page_size=2,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    assert len(result.data) == 2
    assert result.page == 2


@pytest.mark.asyncio
async def test_list_audit_logs_sorting_asc(test_db, admin_user, sample_audit_logs):
    """Should sort audit logs in ascending order"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="asc",
        admin=admin_user,
        session=test_db,
    )

    # Should be oldest first
    assert result.data[0].action_type == "system"  # Oldest log


@pytest.mark.asyncio
async def test_list_audit_logs_sorting_desc(test_db, admin_user, sample_audit_logs):
    """Should sort audit logs in descending order"""
    from app.api.v1.admin.audit_security import list_audit_logs

    result = await list_audit_logs(
        user_id=None,
        action_type=None,
        resource_type=None,
        resource_id=None,
        date_from=None,
        date_to=None,
        search=None,
        page=1,
        page_size=25,
        sort_by="created_date",
        sort_order="desc",
        admin=admin_user,
        session=test_db,
    )

    # Should be newest first
    assert result.data[0].action_type == "create"  # Newest log


@pytest.mark.asyncio
async def test_list_audit_logs_unauthorized(test_db, regular_user, sample_audit_logs):
    """Should require admin access"""
    from app.api.v1.admin.audit_security import list_audit_logs

    # Mock require_admin to raise exception
    with pytest.raises(HTTPException):
        # Simulate non-admin trying to access
        regular_user.is_superuser = False
        await list_audit_logs(
            user_id=None,
            action_type=None,
            resource_type=None,
            resource_id=None,
            date_from=None,
            date_to=None,
            search=None,
            page=1,
            page_size=25,
            sort_by="created_date",
            sort_order="desc",
            admin=regular_user,  # Not admin
            session=test_db,
        )


# ============================================================================
# SHOW AUDIT LOG ENDPOINT TESTS (4 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_show_audit_log_success(test_db, admin_user, sample_audit_logs):
    """Should show single audit log"""
    from app.api.v1.admin.audit_security import show_audit_log

    log = sample_audit_logs[0]

    result = await show_audit_log(log_id=log.log_id, admin=admin_user, session=test_db)

    assert result.id == log.log_id
    assert result.action_type == "create"
    assert result.resource_type == "podcast"


@pytest.mark.asyncio
async def test_show_audit_log_not_found(test_db, admin_user):
    """Should raise 404 for non-existent log"""
    from app.api.v1.admin.audit_security import show_audit_log

    with pytest.raises(HTTPException) as exc_info:
        await show_audit_log(log_id=99999, admin=admin_user, session=test_db)

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_show_audit_log_unauthorized(test_db, regular_user, sample_audit_logs):
    """Should require admin access"""
    from app.api.v1.admin.audit_security import show_audit_log

    log = sample_audit_logs[0]
    regular_user.is_superuser = False

    with pytest.raises(HTTPException):
        await show_audit_log(log_id=log.log_id, admin=regular_user, session=test_db)


@pytest.mark.asyncio
async def test_show_audit_log_tracks_metrics(test_db, admin_user, sample_audit_logs):
    """Should track Prometheus metrics"""
    from app.api.v1.admin.audit_security import show_audit_log

    log = sample_audit_logs[0]

    with patch(
        "app.api.v1.admin.audit_security.audit_log_api_duration_seconds"
    ) as mock_duration, patch(
        "app.api.v1.admin.audit_security.audit_log_operations_total"
    ) as mock_operations:

        await show_audit_log(log_id=log.log_id, admin=admin_user, session=test_db)

        # Verify metrics called
        mock_duration.labels.assert_called_once_with(endpoint="get")
        mock_operations.labels.assert_called_once_with(
            operation="get", status="success"
        )


# ============================================================================
# EXPORT AUDIT LOGS ENDPOINT TESTS (10 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_export_audit_logs_csv_success(test_db, admin_user, sample_audit_logs):
    """Should export audit logs in CSV format"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="csv")

    result = await export_audit_logs(request=request, admin=admin_user, session=test_db)

    assert result.media_type == "text/csv"
    assert "audit_logs_" in result.headers["Content-Disposition"]
    assert ".csv" in result.headers["Content-Disposition"]


@pytest.mark.asyncio
async def test_export_audit_logs_json_success(test_db, admin_user, sample_audit_logs):
    """Should export audit logs in JSON format"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="json")

    result = await export_audit_logs(request=request, admin=admin_user, session=test_db)

    assert result.media_type == "application/json"
    assert "audit_logs_" in result.headers["Content-Disposition"]
    assert ".json" in result.headers["Content-Disposition"]


@pytest.mark.asyncio
async def test_export_audit_logs_with_filters(test_db, admin_user, sample_audit_logs):
    """Should export audit logs with filters applied"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="csv", action_type="update")

    result = await export_audit_logs(request=request, admin=admin_user, session=test_db)

    assert result.media_type == "text/csv"


@pytest.mark.asyncio
async def test_export_audit_logs_10k_limit(test_db, admin_user):
    """Should limit export to 10,000 records"""
    from app.api.v1.admin.audit_security import export_audit_logs

    # Create many logs (simulated by checking query limit)
    request = AuditLogExportRequest(format="csv")

    with patch("app.api.v1.admin.audit_security.select") as mock_select:
        mock_query = MagicMock()
        mock_select.return_value = mock_query
        mock_query.outerjoin.return_value = mock_query
        mock_query.where.return_value = mock_query
        mock_query.order_by.return_value = mock_query
        mock_query.limit.return_value = mock_query

        try:
            await export_audit_logs(request=request, admin=admin_user, session=test_db)
        except Exception:
            pass  # Expected due to mock

        # Verify limit(10000) was called
        mock_query.limit.assert_called_with(10000)


@pytest.mark.asyncio
async def test_export_audit_logs_csv_format_validation(
    test_db, admin_user, sample_audit_logs
):
    """Should validate CSV export format"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="csv")

    result = await export_audit_logs(request=request, admin=admin_user, session=test_db)

    # Read content
    content = b""
    async for chunk in result.body_iterator:
        content += chunk if isinstance(chunk, bytes) else chunk.encode()

    content_str = content.decode()

    # Should have CSV headers
    assert "id" in content_str
    assert "user_email" in content_str
    assert "action_type" in content_str


@pytest.mark.asyncio
async def test_export_audit_logs_json_format_validation(
    test_db, admin_user, sample_audit_logs
):
    """Should validate JSON export format"""
    from app.api.v1.admin.audit_security import export_audit_logs
    import json

    request = AuditLogExportRequest(format="json")

    result = await export_audit_logs(request=request, admin=admin_user, session=test_db)

    # Read content
    content = b""
    async for chunk in result.body_iterator:
        content += chunk if isinstance(chunk, bytes) else chunk.encode()

    # Should be valid JSON
    data = json.loads(content.decode())
    assert isinstance(data, list)
    assert len(data) == 4


@pytest.mark.asyncio
async def test_export_audit_logs_invalid_format():
    """Should reject invalid export format"""
    with pytest.raises(ValueError) as exc_info:
        AuditLogExportRequest(format="xml")

    assert "csv" in str(exc_info.value).lower() or "json" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_export_audit_logs_unauthorized(test_db, regular_user, sample_audit_logs):
    """Should require admin access"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="csv")
    regular_user.is_superuser = False

    with pytest.raises(HTTPException):
        await export_audit_logs(request=request, admin=regular_user, session=test_db)


@pytest.mark.asyncio
async def test_export_audit_logs_tracks_metrics_csv(
    test_db, admin_user, sample_audit_logs
):
    """Should track Prometheus metrics for CSV export"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="csv")

    with patch(
        "app.api.v1.admin.audit_security.audit_log_export_total"
    ) as mock_export, patch(
        "app.api.v1.admin.audit_security.audit_log_export_records_total"
    ) as mock_records:

        await export_audit_logs(request=request, admin=admin_user, session=test_db)

        # Verify metrics called
        mock_export.labels.assert_called_with(format="csv", status="success")
        mock_records.labels.assert_called_with(format="csv")


@pytest.mark.asyncio
async def test_export_audit_logs_tracks_metrics_json(
    test_db, admin_user, sample_audit_logs
):
    """Should track Prometheus metrics for JSON export"""
    from app.api.v1.admin.audit_security import export_audit_logs

    request = AuditLogExportRequest(format="json")

    with patch(
        "app.api.v1.admin.audit_security.audit_log_export_total"
    ) as mock_export, patch(
        "app.api.v1.admin.audit_security.audit_log_export_records_total"
    ) as mock_records:

        await export_audit_logs(request=request, admin=admin_user, session=test_db)

        # Verify metrics called
        mock_export.labels.assert_called_with(format="json", status="success")
        mock_records.labels.assert_called_with(format="json")


# ============================================================================
# LIST SECURITY INCIDENTS ENDPOINT TESTS (10 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_list_security_incidents_success(
    test_db, admin_user, sample_security_incidents
):
    """Should list security incidents"""
    from app.api.v1.admin.audit_security import list_security_incidents

    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=None,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 4
    assert len(result.data) == 4


@pytest.mark.asyncio
async def test_list_security_incidents_event_type_filter(
    test_db, admin_user, sample_security_incidents
):
    """Should filter security incidents by event_type"""
    from app.api.v1.admin.audit_security import list_security_incidents

    result = await list_security_incidents(
        event_type="failed_login",
        severity=None,
        resolved=None,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert result.data[0].event_type == "failed_login"


@pytest.mark.asyncio
async def test_list_security_incidents_severity_filter(
    test_db, admin_user, sample_security_incidents
):
    """Should filter security incidents by severity"""
    from app.api.v1.admin.audit_security import list_security_incidents

    result = await list_security_incidents(
        event_type=None,
        severity="critical",
        resolved=None,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1
    assert result.data[0].severity == "critical"


@pytest.mark.asyncio
async def test_list_security_incidents_resolved_filter(
    test_db, admin_user, sample_security_incidents
):
    """Should filter security incidents by resolution status"""
    from app.api.v1.admin.audit_security import list_security_incidents

    # Filter unresolved
    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=False,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 3  # 3 unresolved
    assert all(not incident.resolved for incident in result.data)

    # Filter resolved
    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=True,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 1  # 1 resolved
    assert all(incident.resolved for incident in result.data)


@pytest.mark.asyncio
async def test_list_security_incidents_date_range_filter(
    test_db, admin_user, sample_security_incidents
):
    """Should filter security incidents by date range"""
    from app.api.v1.admin.audit_security import list_security_incidents

    now = datetime.now(timezone.utc)
    date_from = now - timedelta(hours=2, minutes=30)
    date_to = now

    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=None,
        date_from=date_from,
        date_to=date_to,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 2  # Incidents within last 2.5 hours


@pytest.mark.asyncio
async def test_list_security_incidents_severity_ordering(
    test_db, admin_user, sample_security_incidents
):
    """Should order security incidents by severity (critical first)"""
    from app.api.v1.admin.audit_security import list_security_incidents

    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=None,
        date_from=None,
        date_to=None,
        page=1,
        page_size=25,
        admin=admin_user,
        session=test_db,
    )

    # First should be critical severity
    assert result.data[0].severity == "critical"


@pytest.mark.asyncio
async def test_list_security_incidents_pagination(
    test_db, admin_user, sample_security_incidents
):
    """Should paginate security incidents"""
    from app.api.v1.admin.audit_security import list_security_incidents

    result = await list_security_incidents(
        event_type=None,
        severity=None,
        resolved=None,
        date_from=None,
        date_to=None,
        page=1,
        page_size=2,
        admin=admin_user,
        session=test_db,
    )

    assert result.total == 4
    assert len(result.data) == 2
    assert result.total_pages == 2


@pytest.mark.asyncio
async def test_list_security_incidents_updates_metrics(
    test_db, admin_user, sample_security_incidents
):
    """Should update Prometheus metrics for unresolved events"""
    from app.api.v1.admin.audit_security import list_security_incidents

    with patch(
        "app.api.v1.admin.audit_security.security_events_by_severity"
    ) as mock_severity, patch(
        "app.api.v1.admin.audit_security.security_events_unresolved_total"
    ) as mock_unresolved:

        await list_security_incidents(
            event_type=None,
            severity=None,
            resolved=None,
            date_from=None,
            date_to=None,
            page=1,
            page_size=25,
            admin=admin_user,
            session=test_db,
        )

        # Verify metrics updated
        assert mock_severity.labels.called
        assert mock_unresolved.set.called


@pytest.mark.asyncio
async def test_list_security_incidents_unauthorized(
    test_db, regular_user, sample_security_incidents
):
    """Should require admin access"""
    from app.api.v1.admin.audit_security import list_security_incidents

    regular_user.is_superuser = False

    with pytest.raises(HTTPException):
        await list_security_incidents(
            event_type=None,
            severity=None,
            resolved=None,
            date_from=None,
            date_to=None,
            page=1,
            page_size=25,
            admin=regular_user,
            session=test_db,
        )


@pytest.mark.asyncio
async def test_list_security_incidents_tracks_metrics(
    test_db, admin_user, sample_security_incidents
):
    """Should track Prometheus metrics"""
    from app.api.v1.admin.audit_security import list_security_incidents

    with patch(
        "app.api.v1.admin.audit_security.security_event_api_duration_seconds"
    ) as mock_duration, patch(
        "app.api.v1.admin.audit_security.security_event_operations_total"
    ) as mock_operations:

        await list_security_incidents(
            event_type=None,
            severity=None,
            resolved=None,
            date_from=None,
            date_to=None,
            page=1,
            page_size=25,
            admin=admin_user,
            session=test_db,
        )

        # Verify metrics called
        mock_duration.labels.assert_called_with(endpoint="list")
        mock_operations.labels.assert_called_with(operation="list", status="success")


# ============================================================================
# RESOLVE SECURITY INCIDENT ENDPOINT TESTS (11 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_resolve_security_incident_success(
    test_db, admin_user, sample_security_incidents
):
    """Should resolve security incident"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Investigated and resolved")

    result = await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    assert result.resolved is True
    assert result.resolved_by is not None
    assert result.resolved_by.id == admin_user.user_id
    assert result.resolved_at is not None

    # Verify database
    db_result = await test_db.execute(
        select(SecurityIncident).where(
            SecurityIncident.incident_id == incident.incident_id
        )
    )
    db_incident = db_result.scalar_one()
    assert db_incident.status == "resolved"
    assert db_incident.resolved_by == admin_user.user_id


@pytest.mark.asyncio
async def test_resolve_security_incident_with_notes(
    test_db, admin_user, sample_security_incidents
):
    """Should store resolution notes"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(
        notes="False alarm - verified legitimate admin"
    )

    await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    # Verify notes stored
    db_result = await test_db.execute(
        select(SecurityIncident).where(
            SecurityIncident.incident_id == incident.incident_id
        )
    )
    db_incident = db_result.scalar_one()
    assert db_incident.resolution_notes == "False alarm - verified legitimate admin"


@pytest.mark.asyncio
async def test_resolve_security_incident_idempotent(
    test_db, admin_user, sample_security_incidents
):
    """Should allow re-resolving already resolved incident"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[2]  # Already resolved
    request = SecurityEventResolveRequest(notes="Re-verified")

    # Should not raise exception
    result = await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    assert result.resolved is True


@pytest.mark.asyncio
async def test_resolve_security_incident_not_found(test_db, admin_user):
    """Should raise 404 for non-existent incident"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    request = SecurityEventResolveRequest(notes="Test")

    with pytest.raises(HTTPException) as exc_info:
        await resolve_security_incident(
            incident_id=99999, request=request, admin=admin_user, session=test_db
        )

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_resolve_security_incident_tracks_resolution_duration(
    test_db, admin_user, sample_security_incidents
):
    """Should track resolution duration metric"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")

    with patch(
        "app.api.v1.admin.audit_security.security_event_resolution_duration_seconds"
    ) as mock_duration:

        await resolve_security_incident(
            incident_id=incident.incident_id,
            request=request,
            admin=admin_user,
            session=test_db,
        )

        # Verify resolution duration metric called
        assert mock_duration.observe.called


@pytest.mark.asyncio
async def test_resolve_security_incident_tracks_metrics(
    test_db, admin_user, sample_security_incidents
):
    """Should track Prometheus metrics"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")

    with patch(
        "app.api.v1.admin.audit_security.security_event_api_duration_seconds"
    ) as mock_duration, patch(
        "app.api.v1.admin.audit_security.security_event_operations_total"
    ) as mock_operations:

        await resolve_security_incident(
            incident_id=incident.incident_id,
            request=request,
            admin=admin_user,
            session=test_db,
        )

        # Verify metrics called
        mock_duration.labels.assert_called_with(endpoint="resolve")
        mock_operations.labels.assert_called_with(operation="resolve", status="success")


@pytest.mark.asyncio
async def test_resolve_security_incident_updates_status(
    test_db, admin_user, sample_security_incidents
):
    """Should update incident status to resolved"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")

    await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    # Verify status in database
    db_result = await test_db.execute(
        select(SecurityIncident).where(
            SecurityIncident.incident_id == incident.incident_id
        )
    )
    db_incident = db_result.scalar_one()
    assert db_incident.status == "resolved"


@pytest.mark.asyncio
async def test_resolve_security_incident_records_admin(
    test_db, admin_user, sample_security_incidents
):
    """Should record which admin resolved incident"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")

    result = await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    assert result.resolved_by is not None
    assert result.resolved_by.id == admin_user.user_id
    assert result.resolved_by.email == admin_user.email


@pytest.mark.asyncio
async def test_resolve_security_incident_records_timestamp(
    test_db, admin_user, sample_security_incidents
):
    """Should record resolution timestamp"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")

    before = datetime.now(timezone.utc)
    result = await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )
    after = datetime.now(timezone.utc)

    assert result.resolved_at is not None
    assert before <= result.resolved_at.replace(tzinfo=timezone.utc) <= after


@pytest.mark.asyncio
async def test_resolve_security_incident_unauthorized(
    test_db, regular_user, sample_security_incidents
):
    """Should require admin access"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    request = SecurityEventResolveRequest(notes="Resolved")
    regular_user.is_superuser = False

    with pytest.raises(HTTPException):
        await resolve_security_incident(
            incident_id=incident.incident_id,
            request=request,
            admin=regular_user,
            session=test_db,
        )


@pytest.mark.asyncio
async def test_resolve_security_incident_with_long_notes(
    test_db, admin_user, sample_security_incidents
):
    """Should handle long resolution notes"""
    from app.api.v1.admin.audit_security import resolve_security_incident

    incident = sample_security_incidents[0]
    long_notes = "This is a very detailed resolution note. " * 50  # ~2000 chars
    request = SecurityEventResolveRequest(notes=long_notes)

    await resolve_security_incident(
        incident_id=incident.incident_id,
        request=request,
        admin=admin_user,
        session=test_db,
    )

    # Verify notes stored
    db_result = await test_db.execute(
        select(SecurityIncident).where(
            SecurityIncident.incident_id == incident.incident_id
        )
    )
    db_incident = db_result.scalar_one()
    assert len(db_incident.resolution_notes) > 1000
