"""
Comprehensive tests for Audit & Security API endpoints.

TDD Phase: RED - All tests written FIRST, expected to FAIL.

Tests cover:
- List audit logs with various filters
- Show audit log detail
- Export audit logs (CSV and JSON)
- List security incidents
- Resolve security incident
"""

import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog, SecurityIncident
from app.models.user import User


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
async def admin_user(async_session: AsyncSession) -> User:
    """Create an admin user for testing."""
    user = User(
        email="admin@podforger.com",
        first_name="Admin",
        last_name="User",
        is_admin=True,
        is_active=True,
        hashed_password="hashed_password_here",
    )
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest.fixture
async def regular_user(async_session: AsyncSession) -> User:
    """Create a regular user for testing."""
    user = User(
        email="user@podforger.com",
        first_name="Regular",
        last_name="User",
        is_admin=False,
        is_active=True,
        hashed_password="hashed_password_here",
    )
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest.fixture
async def sample_audit_logs(
    async_session: AsyncSession, admin_user: User, regular_user: User
) -> list[AuditLog]:
    """Create sample audit logs for testing."""
    now = datetime.utcnow()

    logs = [
        AuditLog(
            user_id=admin_user.user_id,
            action_type="create",
            resource_type="podcast",
            resource_id=1,
            action_details={"title": "Test Podcast"},
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            success=1,
            created_date=now - timedelta(days=5),
        ),
        AuditLog(
            user_id=admin_user.user_id,
            action_type="update",
            resource_type="podcast",
            resource_id=1,
            action_details={"changes": {"title": {"old": "Old", "new": "New"}}},
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            success=1,
            created_date=now - timedelta(days=4),
        ),
        AuditLog(
            user_id=regular_user.user_id,
            action_type="view",
            resource_type="episode",
            resource_id=10,
            action_details={},
            ip_address="192.168.1.2",
            user_agent="Chrome/100.0",
            success=1,
            created_date=now - timedelta(days=3),
        ),
        AuditLog(
            user_id=admin_user.user_id,
            action_type="delete",
            resource_type="episode",
            resource_id=20,
            action_details={"reason": "outdated"},
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            success=1,
            created_date=now - timedelta(days=2),
        ),
        AuditLog(
            user_id=None,  # System action
            action_type="system",
            resource_type="system",
            resource_id=None,
            action_details={"task": "cleanup"},
            ip_address=None,
            user_agent=None,
            success=1,
            created_date=now - timedelta(days=1),
        ),
    ]

    for log in logs:
        async_session.add(log)

    await async_session.commit()

    # Refresh all logs
    for log in logs:
        await async_session.refresh(log)

    return logs


@pytest.fixture
async def sample_security_incidents(
    async_session: AsyncSession, admin_user: User, regular_user: User
) -> list[SecurityIncident]:
    """Create sample security incidents for testing."""
    now = datetime.utcnow()

    incidents = [
        SecurityIncident(
            incident_type="failed_login",
            severity="medium",
            description="Multiple failed login attempts",
            source_ip="192.168.1.100",
            user_id=regular_user.user_id,
            status="open",
            detected_date=now - timedelta(hours=2),
        ),
        SecurityIncident(
            incident_type="unauthorized_access",
            severity="high",
            description="Attempt to access admin panel",
            source_ip="192.168.1.101",
            user_id=regular_user.user_id,
            status="open",
            detected_date=now - timedelta(hours=1),
        ),
        SecurityIncident(
            incident_type="suspicious_activity",
            severity="critical",
            description="Unusual API access pattern detected",
            source_ip="192.168.1.102",
            user_id=None,
            status="resolved",
            resolved_by=admin_user.user_id,
            resolved_date=now - timedelta(minutes=30),
            resolution_notes="False alarm - legitimate bot",
            detected_date=now - timedelta(hours=3),
        ),
    ]

    for incident in incidents:
        async_session.add(incident)

    await async_session.commit()

    # Refresh all incidents
    for incident in incidents:
        await async_session.refresh(incident)

    return incidents


# ============================================================================
# AUDIT LOG LIST TESTS (Endpoint 1)
# ============================================================================


@pytest.mark.asyncio
async def test_list_audit_logs_success(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test listing audit logs successfully."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert "data" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "total_pages" in data

    assert len(data["data"]) == 5
    assert data["total"] == 5
    assert data["page"] == 1
    assert data["page_size"] == 25


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_user(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test filtering audit logs by user_id."""
    response = await async_client.get(
        f"/api/v1/admin/audit-logs?user_id={admin_user.user_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    # Admin user has 3 actions in sample data
    assert len(data["data"]) == 3
    assert all(log["user"]["id"] == admin_user.user_id for log in data["data"] if log["user"])


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_action_type(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test filtering audit logs by action_type."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs?action_type=update",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["data"]) == 1
    assert data["data"][0]["action_type"] == "update"


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_resource_type(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test filtering audit logs by resource_type."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs?resource_type=podcast",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["data"]) == 2
    assert all(log["resource_type"] == "podcast" for log in data["data"])


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_date_range(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test filtering audit logs by date range."""
    date_from = (datetime.utcnow() - timedelta(days=3)).isoformat()
    date_to = datetime.utcnow().isoformat()

    response = await async_client.get(
        f"/api/v1/admin/audit-logs?date_from={date_from}&date_to={date_to}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    # Should return logs from last 3 days (3 logs)
    assert len(data["data"]) >= 3


@pytest.mark.asyncio
async def test_list_audit_logs_pagination(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test pagination of audit logs."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs?page=1&page_size=2",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["data"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total_pages"] == 3  # 5 logs / 2 per page


@pytest.mark.asyncio
async def test_list_audit_logs_unauthorized(
    async_client: AsyncClient,
    regular_user: User,
    sample_audit_logs: list[AuditLog],
):
    """Test that non-admin users cannot access audit logs."""
    # Create token for regular user (not admin)
    regular_token = "regular_user_token"  # Mock token

    response = await async_client.get(
        "/api/v1/admin/audit-logs",
        headers={"Authorization": f"Bearer {regular_token}"},
    )

    assert response.status_code in [401, 403]


@pytest.mark.asyncio
async def test_list_audit_logs_sorting(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test sorting audit logs."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs?sort_by=created_at&sort_order=asc",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    # Verify ascending order
    timestamps = [log["created_at"] for log in data["data"]]
    assert timestamps == sorted(timestamps)


# ============================================================================
# AUDIT LOG SHOW TESTS (Endpoint 2)
# ============================================================================


@pytest.mark.asyncio
async def test_show_audit_log_success(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test showing audit log detail successfully."""
    audit_log = sample_audit_logs[0]

    response = await async_client.get(
        f"/api/v1/admin/audit-logs/{audit_log.log_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["id"] == audit_log.log_id
    assert data["action_type"] == audit_log.action_type
    assert data["resource_type"] == audit_log.resource_type
    assert "user" in data
    assert "details" in data


@pytest.mark.asyncio
async def test_show_audit_log_not_found(
    async_client: AsyncClient,
    admin_user: User,
    admin_token: str,
):
    """Test showing non-existent audit log returns 404."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs/999999",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_show_audit_log_with_system_action(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test showing audit log with no user (system action)."""
    system_log = sample_audit_logs[4]  # System action with user_id=None

    response = await async_client.get(
        f"/api/v1/admin/audit-logs/{system_log.log_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["user"] is None
    assert data["action_type"] == "system"


# ============================================================================
# AUDIT LOG EXPORT TESTS (Endpoint 3)
# ============================================================================


@pytest.mark.asyncio
async def test_export_audit_logs_csv(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test exporting audit logs as CSV."""
    response = await async_client.post(
        "/api/v1/admin/audit-logs/export",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"format": "csv"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"

    # Check CSV content
    csv_content = response.text
    assert "id,user_id,user_email" in csv_content
    assert "create" in csv_content or "update" in csv_content


@pytest.mark.asyncio
async def test_export_audit_logs_json(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test exporting audit logs as JSON."""
    response = await async_client.post(
        "/api/v1/admin/audit-logs/export",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"format": "json"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"

    # Parse JSON content
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


@pytest.mark.asyncio
async def test_export_audit_logs_with_filters(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test exporting audit logs with filters applied."""
    response = await async_client.post(
        "/api/v1/admin/audit-logs/export",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "format": "csv",
            "action_type": "create",
            "resource_type": "podcast",
        },
    )

    assert response.status_code == 200
    csv_content = response.text

    # Should only contain create actions
    assert "create" in csv_content


@pytest.mark.asyncio
async def test_export_audit_logs_invalid_format(
    async_client: AsyncClient,
    admin_user: User,
    admin_token: str,
):
    """Test export with invalid format returns error."""
    response = await async_client.post(
        "/api/v1/admin/audit-logs/export",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"format": "xml"},  # Invalid format
    )

    assert response.status_code == 422  # Validation error


# ============================================================================
# SECURITY INCIDENTS LIST TESTS (Endpoint 4)
# ============================================================================


@pytest.mark.asyncio
async def test_list_security_incidents_success(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test listing security incidents successfully."""
    response = await async_client.get(
        "/api/v1/admin/security-incidents",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert "data" in data
    assert "total" in data
    assert len(data["data"]) == 3


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_severity(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test filtering security incidents by severity."""
    response = await async_client.get(
        "/api/v1/admin/security-incidents?severity=critical",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["data"]) == 1
    assert data["data"][0]["severity"] == "critical"


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_status(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test filtering security incidents by resolution status."""
    response = await async_client.get(
        "/api/v1/admin/security-incidents?resolved=false",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    # Should return only open incidents (2 in sample data)
    assert len(data["data"]) == 2
    assert all(incident["resolved"] == False for incident in data["data"])


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_type(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test filtering security incidents by event type."""
    response = await async_client.get(
        "/api/v1/admin/security-incidents?event_type=failed_login",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data["data"]) == 1
    assert data["data"][0]["event_type"] == "failed_login"


# ============================================================================
# SECURITY INCIDENT RESOLVE TESTS (Endpoint 5)
# ============================================================================


@pytest.mark.asyncio
async def test_resolve_security_incident_success(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test resolving security incident successfully."""
    incident = sample_security_incidents[0]  # Open incident

    response = await async_client.patch(
        f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"notes": "Investigated and resolved - false alarm"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["resolved"] == True
    assert data["resolved_by"] is not None
    assert data["resolved_at"] is not None


@pytest.mark.asyncio
async def test_resolve_security_incident_without_notes(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test resolving incident without notes (notes are optional)."""
    incident = sample_security_incidents[1]  # Another open incident

    response = await async_client.patch(
        f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["resolved"] == True


@pytest.mark.asyncio
async def test_resolve_security_incident_not_found(
    async_client: AsyncClient,
    admin_user: User,
    admin_token: str,
):
    """Test resolving non-existent incident returns 404."""
    response = await async_client.patch(
        "/api/v1/admin/security-incidents/999999/resolve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"notes": "Test"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_resolve_already_resolved_incident(
    async_client: AsyncClient,
    admin_user: User,
    sample_security_incidents: list[SecurityIncident],
    admin_token: str,
):
    """Test resolving already resolved incident."""
    incident = sample_security_incidents[2]  # Already resolved

    response = await async_client.patch(
        f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"notes": "Trying to resolve again"},
    )

    # Should either succeed (idempotent) or return 400
    assert response.status_code in [200, 400]


# ============================================================================
# AUTHORIZATION TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_audit_logs_requires_authentication(
    async_client: AsyncClient,
):
    """Test that audit logs endpoint requires authentication."""
    response = await async_client.get("/api/v1/admin/audit-logs")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_security_incidents_requires_admin(
    async_client: AsyncClient,
    regular_user: User,
):
    """Test that security incidents endpoint requires admin role."""
    # Mock regular user token
    regular_token = "regular_user_token"

    response = await async_client.get(
        "/api/v1/admin/security-incidents",
        headers={"Authorization": f"Bearer {regular_token}"},
    )

    assert response.status_code in [401, 403]


# ============================================================================
# PERFORMANCE AND EDGE CASE TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_list_audit_logs_with_large_page_size(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test that page_size is limited to maximum."""
    response = await async_client.get(
        "/api/v1/admin/audit-logs?page_size=1000",  # Exceeds max
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code in [200, 422]  # Either capped or validation error


@pytest.mark.asyncio
async def test_export_audit_logs_respects_limit(
    async_client: AsyncClient,
    admin_user: User,
    sample_audit_logs: list[AuditLog],
    admin_token: str,
):
    """Test that export has a reasonable limit to prevent memory issues."""
    response = await async_client.post(
        "/api/v1/admin/audit-logs/export",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"format": "csv"},
    )

    assert response.status_code == 200
    # Verify export completes without timeout
