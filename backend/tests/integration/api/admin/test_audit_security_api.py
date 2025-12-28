"""
Integration tests for Admin Audit & Security API endpoints.

**CRITICAL SECURITY TESTING**

Tests cover:
- GET /api/v1/admin/audit-logs - List audit logs
- GET /api/v1/admin/audit-logs/{id} - Show audit log
- POST /api/v1/admin/audit-logs/export - Export audit logs
- GET /api/v1/admin/security-incidents - List security incidents
- PATCH /api/v1/admin/security-incidents/{id}/resolve - Resolve incident

Tests follow TDD principles with comprehensive security testing.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.models.audit import AuditLog, SecurityIncident
from app.models.user import User


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_list_audit_logs_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/audit-logs")
        assert response.status_code == 401

    async def test_show_audit_log_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/audit-logs/1")
        assert response.status_code == 401

    async def test_export_audit_logs_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.post("/api/v1/admin/audit-logs/export", json={"format": "csv"})
        assert response.status_code == 401

    async def test_list_security_incidents_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/security-incidents")
        assert response.status_code == 401

    async def test_resolve_incident_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.patch(
            "/api/v1/admin/security-incidents/1/resolve", json={"notes": "test"}
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_list_audit_logs_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/audit-logs")
        assert response.status_code == 403

    async def test_show_audit_log_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/audit-logs/1")
        assert response.status_code == 403

    async def test_export_audit_logs_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/audit-logs/export", json={"format": "csv"})
        assert response.status_code == 403

    async def test_list_security_incidents_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/security-incidents")
        assert response.status_code == 403

    async def test_resolve_incident_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.patch(
            "/api/v1/admin/security-incidents/1/resolve", json={"notes": "test"}
        )
        assert response.status_code == 403


@pytest.mark.asyncio
class TestSecurityValidation:
    """Security validation tests - SQL injection, XSS."""

    async def test_sql_injection_in_search_parameter(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts safely in search parameter."""
        malicious_inputs = [
            "'; DROP TABLE users; --",
            "' OR '1'='1",
            "1' UNION SELECT * FROM users--",
        ]

        for malicious in malicious_inputs:
            response = await client_admin.get(
                "/api/v1/admin/audit-logs", params={"search": malicious}
            )
            # Should handle safely (200) or reject (400/422)
            assert response.status_code in [200, 400, 422]

    async def test_sql_injection_in_action_type_filter(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts in action_type filter."""
        malicious = "'; DROP TABLE audit_logs; --"
        response = await client_admin.get(
            "/api/v1/admin/audit-logs", params={"action_type": malicious}
        )
        assert response.status_code in [200, 400, 422]

    async def test_xss_prevention_in_resolution_notes(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should sanitize XSS attempts in resolution notes."""
        # Create security incident
        incident = SecurityIncident(
            incident_type="failed_login",
            severity="medium",
            description="Multiple failed login attempts detected",
            status="unresolved",
            detected_date=datetime.utcnow(),
        )
        session.add(incident)
        await session.commit()
        await session.refresh(incident)

        xss_payloads = [
            "<script>alert('xss')</script>",
            "<img src=x onerror=alert('xss')>",
            "javascript:alert('xss')",
        ]

        for xss in xss_payloads:
            response = await client_admin.patch(
                f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
                json={"notes": xss},
            )
            # Should either reject or sanitize
            if response.status_code == 200:
                data = response.json()
                details = data.get("details", {})
                notes = details.get("resolution_notes", "")
                # Check that dangerous tags are sanitized
                assert "<script>" not in notes.lower()
                assert "onerror=" not in notes.lower()
                assert "javascript:" not in notes.lower()


@pytest.mark.asyncio
class TestAuditLogsListEndpoint:
    """Tests for audit logs list endpoint."""

    async def test_list_audit_logs_success(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should list audit logs with pagination."""
        # Create test audit logs
        for i in range(5):
            log = AuditLog(
                user_id=admin_user.user_id,
                action_type="update",
                resource_type="podcast",
                resource_id=i + 1,
                action_details={"field": "title"},
                ip_address="127.0.0.1",
                success=1,
            )
            session.add(log)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/audit-logs")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data
        assert "page" in data
        assert data["total"] >= 5

    async def test_list_audit_logs_pagination(self, client_admin: AsyncClient):
        """Should paginate audit logs correctly."""
        response = await client_admin.get(
            "/api/v1/admin/audit-logs", params={"page": 1, "page_size": 10}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["pageSize"] == 10

    async def test_list_audit_logs_filter_by_action_type(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should filter audit logs by action type."""
        # Create logs with different action types
        for action_type in ["create", "update", "delete"]:
            log = AuditLog(
                user_id=admin_user.user_id,
                action_type=action_type,
                resource_type="podcast",
                resource_id=1,
                success=1,
            )
            session.add(log)
        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/audit-logs", params={"action_type": "update"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(log["actionType"] == "update" for log in data["data"])


@pytest.mark.asyncio
class TestAuditLogShowEndpoint:
    """Tests for audit log show endpoint."""

    async def test_show_audit_log_success(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should show single audit log details."""
        # Create test audit log
        log = AuditLog(
            user_id=admin_user.user_id,
            action_type="update",
            resource_type="podcast",
            resource_id=123,
            action_details={"field": "title", "old_value": "Old", "new_value": "New"},
            ip_address="127.0.0.1",
            success=1,
        )
        session.add(log)
        await session.commit()
        await session.refresh(log)

        response = await client_admin.get(f"/api/v1/admin/audit-logs/{log.log_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == log.log_id
        assert data["actionType"] == "update"
        assert data["resourceType"] == "podcast"
        assert data["resourceId"] == 123

    async def test_show_audit_log_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent audit log."""
        response = await client_admin.get("/api/v1/admin/audit-logs/999999")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestAuditLogsExportEndpoint:
    """Tests for audit logs export endpoint."""

    async def test_export_audit_logs_csv(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should export audit logs as CSV."""
        # Create test data
        log = AuditLog(
            user_id=admin_user.user_id,
            action_type="create",
            resource_type="episode",
            resource_id=1,
            success=1,
        )
        session.add(log)
        await session.commit()

        response = await client_admin.post(
            "/api/v1/admin/audit-logs/export", json={"format": "csv"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "Content-Disposition" in response.headers

    async def test_export_audit_logs_json(self, client_admin: AsyncClient):
        """Should export audit logs as JSON."""
        response = await client_admin.post(
            "/api/v1/admin/audit-logs/export", json={"format": "json"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"


@pytest.mark.asyncio
class TestSecurityIncidentsListEndpoint:
    """Tests for security incidents list endpoint."""

    async def test_list_security_incidents_success(
        self, client_admin: AsyncClient, session: AsyncSession
    ):
        """Should list security incidents."""
        # Create test incidents
        for i, severity in enumerate(["low", "medium", "high"]):
            incident = SecurityIncident(
                incident_type="failed_login",
                severity=severity,
                description=f"Failed login attempt - {severity} severity",
                status="unresolved",
                detected_date=datetime.utcnow(),
            )
            session.add(incident)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/security-incidents")

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "total" in data
        assert data["total"] >= 3

    async def test_list_security_incidents_filter_by_severity(
        self, client_admin: AsyncClient, session: AsyncSession
    ):
        """Should filter incidents by severity."""
        # Create incidents
        for severity in ["low", "high", "critical"]:
            incident = SecurityIncident(
                incident_type="unauthorized_access",
                severity=severity,
                description=f"Unauthorized access attempt - {severity}",
                status="unresolved",
                detected_date=datetime.utcnow(),
            )
            session.add(incident)
        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/security-incidents", params={"severity": "critical"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(inc["severity"] == "critical" for inc in data["data"])


@pytest.mark.asyncio
class TestSecurityIncidentResolveEndpoint:
    """Tests for security incident resolve endpoint."""

    async def test_resolve_incident_success(
        self, client_admin: AsyncClient, session: AsyncSession, admin_user
    ):
        """Should resolve security incident."""
        # Create incident
        incident = SecurityIncident(
            incident_type="failed_login",
            severity="medium",
            description="Multiple failed login attempts",
            status="unresolved",
            detected_date=datetime.utcnow(),
        )
        session.add(incident)
        await session.commit()
        await session.refresh(incident)

        response = await client_admin.patch(
            f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
            json={"notes": "Legitimate user, password reset completed"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["resolved"] is True
        assert data["resolvedBy"] is not None

    async def test_resolve_incident_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent incident."""
        response = await client_admin.patch(
            "/api/v1/admin/security-incidents/999999/resolve", json={"notes": "test"}
        )
        assert response.status_code == 404

    async def test_resolve_incident_idempotent(
        self, client_admin: AsyncClient, session: AsyncSession
    ):
        """Should allow resolving already-resolved incident (idempotent)."""
        # Create and resolve incident
        incident = SecurityIncident(
            incident_type="failed_login",
            severity="low",
            description="Previously resolved failed login attempt",
            status="resolved",
            detected_date=datetime.utcnow(),
            resolved_date=datetime.utcnow(),
        )
        session.add(incident)
        await session.commit()
        await session.refresh(incident)

        response = await client_admin.patch(
            f"/api/v1/admin/security-incidents/{incident.incident_id}/resolve",
            json={"notes": "Re-resolving"},
        )

        assert response.status_code == 200
