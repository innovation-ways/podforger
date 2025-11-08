"""
Integration tests for Admin Audit & Security API (DD-F009).

Tests authentication, authorization, audit logs, security incidents,
exports, and filtering capabilities.
"""

import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.audit import AuditLog, SecurityIncident


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_audit_logs(session: AsyncSession, admin_user: User, regular_user: User):
    """Create test audit logs."""
    logs = []
    for i in range(10):
        log = AuditLog(
            user_id=admin_user.user_id if i % 2 == 0 else regular_user.user_id,
            action_type=["create", "update", "delete"][i % 3],
            resource_type=["podcast", "episode", "user"][i % 3],
            resource_id=i,
            action_details={"test": True, "index": i},
            ip_address=f"192.168.1.{i}",
            user_agent="Mozilla/5.0 Test",
            success=1,
        )
        session.add(log)
        logs.append(log)

    await session.commit()
    for log in logs:
        await session.refresh(log)
    return logs


@pytest.fixture
async def test_security_incidents(session: AsyncSession, regular_user: User):
    """Create test security incidents."""
    incidents = []
    severities = ["low", "medium", "high", "critical"]
    types = ["failed_login", "unauthorized_access", "suspicious_activity", "rate_limit"]

    for i in range(8):
        incident = SecurityIncident(
            user_id=regular_user.user_id,
            incident_type=types[i % 4],
            severity=severities[i % 4],
            source_ip=f"10.0.0.{i}",
            status="open" if i < 4 else "resolved",
            resolution_notes="Resolved" if i >= 4 else None,
            resolved_by=None,
            resolved_date=datetime.utcnow() if i >= 4 else None,
        )
        session.add(incident)
        incidents.append(incident)

    await session.commit()
    for incident in incidents:
        await session.refresh(incident)
    return incidents


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_audit_logs_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/audit-logs")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_audit_logs_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/admin/audit-logs")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_audit_log_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/audit-logs/1")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_export_audit_logs_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/admin/audit-logs/export", json={"format": "csv"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_security_incidents_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/security-incidents")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_resolve_incident_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.patch("/admin/security-incidents/1/resolve", json={})
    assert response.status_code == 401


# ============================================================================
# List Audit Logs Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_audit_logs_success(client_admin: AsyncClient, test_audit_logs: list):
    """Test listing audit logs returns paginated results."""
    response = await client_admin.get("/admin/audit-logs")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data
    assert "total_pages" in data
    assert len(data["data"]) >= 1


@pytest.mark.asyncio
async def test_list_audit_logs_pagination(client_admin: AsyncClient, test_audit_logs: list):
    """Test audit logs pagination."""
    response = await client_admin.get("/admin/audit-logs?page=1&page_size=5")
    assert response.status_code == 200

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert len(data["data"]) <= 5


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_user(
    client_admin: AsyncClient, test_audit_logs: list, admin_user: User
):
    """Test filtering audit logs by user ID."""
    response = await client_admin.get(f"/admin/audit-logs?user_id={admin_user.user_id}")
    assert response.status_code == 200

    data = response.json()
    # All returned logs should be for the specified user
    for log in data["data"]:
        if log["user"]:
            assert log["user"]["id"] == admin_user.user_id


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_action_type(client_admin: AsyncClient, test_audit_logs: list):
    """Test filtering audit logs by action type."""
    response = await client_admin.get("/admin/audit-logs?action_type=create")
    assert response.status_code == 200

    data = response.json()
    for log in data["data"]:
        assert log["action_type"] == "create"


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_resource_type(client_admin: AsyncClient, test_audit_logs: list):
    """Test filtering audit logs by resource type."""
    response = await client_admin.get("/admin/audit-logs?resource_type=podcast")
    assert response.status_code == 200

    data = response.json()
    for log in data["data"]:
        assert log["resource_type"] == "podcast"


@pytest.mark.asyncio
async def test_list_audit_logs_filter_by_date_range(client_admin: AsyncClient, test_audit_logs: list):
    """Test filtering audit logs by date range."""
    now = datetime.utcnow()
    date_from = (now - timedelta(days=1)).isoformat()
    date_to = now.isoformat()

    response = await client_admin.get(f"/admin/audit-logs?date_from={date_from}&date_to={date_to}")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_audit_logs_search(client_admin: AsyncClient, test_audit_logs: list):
    """Test full-text search in audit logs."""
    response = await client_admin.get("/admin/audit-logs?search=test")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_audit_logs_sorting(client_admin: AsyncClient, test_audit_logs: list):
    """Test sorting audit logs."""
    # Sort by created_date ascending
    response = await client_admin.get("/admin/audit-logs?sort_by=created_date&sort_order=asc")
    assert response.status_code == 200

    # Sort by created_date descending
    response = await client_admin.get("/admin/audit-logs?sort_by=created_date&sort_order=desc")
    assert response.status_code == 200


# ============================================================================
# Show Audit Log Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_audit_log_success(client_admin: AsyncClient, test_audit_logs: list):
    """Test getting single audit log by ID."""
    log = test_audit_logs[0]

    response = await client_admin.get(f"/admin/audit-logs/{log.log_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == log.log_id
    assert data["action_type"] == log.action_type
    assert "user" in data
    assert "details" in data


@pytest.mark.asyncio
async def test_get_audit_log_not_found(client_admin: AsyncClient):
    """Test getting non-existent audit log returns 404."""
    response = await client_admin.get("/admin/audit-logs/999999")
    assert response.status_code == 404


# ============================================================================
# Export Audit Logs Tests
# ============================================================================


@pytest.mark.asyncio
async def test_export_audit_logs_csv(client_admin: AsyncClient, test_audit_logs: list):
    """Test exporting audit logs as CSV."""
    request_data = {"format": "csv"}

    response = await client_admin.post("/admin/audit-logs/export", json=request_data)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert ".csv" in response.headers["content-disposition"]


@pytest.mark.asyncio
async def test_export_audit_logs_json(client_admin: AsyncClient, test_audit_logs: list):
    """Test exporting audit logs as JSON."""
    request_data = {"format": "json"}

    response = await client_admin.post("/admin/audit-logs/export", json=request_data)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert "attachment" in response.headers["content-disposition"]
    assert ".json" in response.headers["content-disposition"]


@pytest.mark.asyncio
async def test_export_audit_logs_with_filters(client_admin: AsyncClient, test_audit_logs: list):
    """Test exporting audit logs with filters applied."""
    request_data = {
        "format": "csv",
        "action_type": "create",
    }

    response = await client_admin.post("/admin/audit-logs/export", json=request_data)
    assert response.status_code == 200


# ============================================================================
# List Security Incidents Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_security_incidents_success(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test listing security incidents returns results."""
    response = await client_admin.get("/admin/security-incidents")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert "total" in data
    assert len(data["data"]) >= 1


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_event_type(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test filtering incidents by event type."""
    response = await client_admin.get("/admin/security-incidents?event_type=failed_login")
    assert response.status_code == 200

    data = response.json()
    for incident in data["data"]:
        assert incident["event_type"] == "failed_login"


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_severity(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test filtering incidents by severity."""
    response = await client_admin.get("/admin/security-incidents?severity=critical")
    assert response.status_code == 200

    data = response.json()
    for incident in data["data"]:
        assert incident["severity"] == "critical"


@pytest.mark.asyncio
async def test_list_security_incidents_filter_by_resolved_status(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test filtering incidents by resolution status."""
    # Get unresolved incidents
    response = await client_admin.get("/admin/security-incidents?resolved=false")
    assert response.status_code == 200

    data = response.json()
    for incident in data["data"]:
        assert incident["resolved"] is False

    # Get resolved incidents
    response = await client_admin.get("/admin/security-incidents?resolved=true")
    assert response.status_code == 200

    data = response.json()
    for incident in data["data"]:
        assert incident["resolved"] is True


@pytest.mark.asyncio
async def test_list_security_incidents_pagination(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test security incidents pagination."""
    response = await client_admin.get("/admin/security-incidents?page=1&page_size=3")
    assert response.status_code == 200

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 3


# ============================================================================
# Resolve Security Incident Tests
# ============================================================================


@pytest.mark.asyncio
async def test_resolve_security_incident_success(
    client_admin: AsyncClient, test_security_incidents: list
):
    """Test resolving a security incident."""
    # Get an unresolved incident
    incident = next(i for i in test_security_incidents if i.status != "resolved")

    request_data = {"notes": "Resolved by admin - legitimate activity"}

    response = await client_admin.patch(
        f"/admin/security-incidents/{incident.incident_id}/resolve", json=request_data
    )
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == incident.incident_id
    assert data["resolved"] is True
    assert "resolved_by" in data
    assert "resolved_at" in data


@pytest.mark.asyncio
async def test_resolve_security_incident_not_found(client_admin: AsyncClient):
    """Test resolving non-existent incident returns 404."""
    request_data = {"notes": "Test"}

    response = await client_admin.patch(
        "/admin/security-incidents/999999/resolve", json=request_data
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_resolve_security_incident_idempotent(
    client_admin: AsyncClient, test_security_incidents: list, session: AsyncSession
):
    """Test resolving already resolved incident is idempotent."""
    # Get a resolved incident
    incident = next(i for i in test_security_incidents if i.status == "resolved")

    request_data = {"notes": "Re-resolving"}

    response = await client_admin.patch(
        f"/admin/security-incidents/{incident.incident_id}/resolve", json=request_data
    )
    assert response.status_code == 200

    data = response.json()
    assert data["resolved"] is True


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_audit_logs_prevent_sql_injection(client_admin: AsyncClient):
    """Test SQL injection attempts are handled safely."""
    malicious_query = "'; DROP TABLE audit_logs; --"

    response = await client_admin.get(f"/admin/audit-logs?search={malicious_query}")
    # Should handle safely without error
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_audit_logs_pagination_validation(client_admin: AsyncClient):
    """Test pagination parameter validation."""
    # Invalid page number
    response = await client_admin.get("/admin/audit-logs?page=0")
    assert response.status_code == 422

    # Excessive page size
    response = await client_admin.get("/admin/audit-logs?page_size=1000")
    assert response.status_code == 422
