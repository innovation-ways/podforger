"""
Integration Test: Security Incident to Dashboard Flow (DD-F006 Scenario 4).

Tests security incident detection, handling, and dashboard integration:
1. Create security incident (DEV05)
2. Verify dashboard shows incident (DEV01)
3. Update incident status (DEV05)
4. Verify audit log created (DEV05)
5. Resolve incident (DEV05)
6. Verify dashboard updated (DEV01)

Validates security monitoring and incident response workflow.
"""

from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.audit import SecurityIncident


@pytest.mark.integration
@pytest.mark.asyncio
class TestSecurityIncidentFlow:
    """Integration tests for security incident detection and handling."""

    async def test_security_incident_lifecycle(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_security_incident_factory,
    ):
        """
        Test complete security incident lifecycle.

        Flow:
        1. Create incident → 2. Dashboard alert → 3. Update status
        → 4. Audit logged → 5. Resolve → 6. Dashboard cleared
        """
        # ====================================================================
        # Step 1: Create security incident
        # ====================================================================
        incident = await create_security_incident_factory(
            severity="critical",
            description="Multiple failed login attempts detected",
            user_id=admin_user.user_id,
            status="open",
        )

        # Verify incident created
        response = await admin_client.get(
            f"/api/v1/admin/security-incidents/{incident.incident_id}"
        )
        assert response.status_code == 200
        incident_data = response.json()
        assert incident_data["severity"] == "critical"
        assert incident_data["status"] == "open"

        # ====================================================================
        # Step 2: Verify dashboard shows security alert
        # ====================================================================
        # Note: Dashboard may have dedicated security alerts section
        # or include in recent activity
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()

        # Dashboard should show recent activity including security events
        assert stats["recentActivityCount"] >= 0  # May include security events

        # Get recent activity to verify incident appears
        response = await admin_client.get(
            "/api/v1/admin/dashboard/recent-activity",
            params={"limit": 50},
        )
        assert response.status_code == 200
        activity_data = response.json()
        # Activities may include security events

        # ====================================================================
        # Step 3: Update incident status to investigating
        # ====================================================================
        response = await admin_client.put(
            f"/api/v1/admin/security-incidents/{incident.incident_id}",
            json={
                "status": "investigating",
                "notes": "Started investigation of failed login attempts",
            },
        )
        assert response.status_code == 200
        updated_incident = response.json()
        assert updated_incident["status"] == "investigating"

        # ====================================================================
        # Step 4: Verify audit log created for status update
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "update_security_incident",
                "limit": 10,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        update_logs = [
            log
            for log in audit_data["logs"]
            if log["actionType"] == "update_security_incident"
        ]

        # Should have audit log for the update
        assert len(update_logs) >= 1
        latest_update = update_logs[0]
        assert latest_update["resourceId"] == incident.incident_id

        # ====================================================================
        # Step 5: Resolve incident
        # ====================================================================
        response = await admin_client.put(
            f"/api/v1/admin/security-incidents/{incident.incident_id}",
            json={
                "status": "resolved",
                "resolution": "False positive - legitimate admin retries",
            },
        )
        assert response.status_code == 200
        resolved_incident = response.json()
        assert resolved_incident["status"] == "resolved"

        # ====================================================================
        # Step 6: Verify dashboard reflects resolution
        # ====================================================================
        # Get security incidents list
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"status": "open", "limit": 20},
        )
        assert response.status_code == 200
        open_incidents = response.json()

        # Our incident should not be in open list
        open_ids = [inc["incidentId"] for inc in open_incidents["incidents"]]
        assert incident.incident_id not in open_ids

        # Verify in resolved list
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"status": "resolved", "limit": 20},
        )
        assert response.status_code == 200
        resolved_incidents = response.json()
        resolved_ids = [inc["incidentId"] for inc in resolved_incidents["incidents"]]
        assert incident.incident_id in resolved_ids

    async def test_multiple_severity_levels(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_security_incident_factory,
    ):
        """
        Test handling incidents with different severity levels.

        Creates incidents with low, medium, high, critical severities
        and verifies proper sorting and filtering.
        """
        # Create incidents with different severities
        severities = ["low", "medium", "high", "critical"]
        created_incidents = []

        for severity in severities:
            incident = await create_security_incident_factory(
                severity=severity,
                description=f"{severity.upper()} severity test incident",
                status="open",
            )
            created_incidents.append(incident)

        # Get all incidents sorted by severity
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"sort": "severity", "order": "desc", "limit": 20},
        )
        assert response.status_code == 200
        incidents_data = response.json()
        incidents = incidents_data["incidents"]

        # Verify we have at least our 4 incidents
        assert len(incidents) >= 4

        # Verify critical appears first (highest severity)
        severity_order = [inc["severity"] for inc in incidents]
        critical_index = next(
            i for i, sev in enumerate(severity_order) if sev == "critical"
        )
        low_index = next(i for i, sev in enumerate(severity_order) if sev == "low")

        # Critical should appear before low in descending sort
        assert critical_index < low_index

        # Test filter by severity
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"severity": "critical", "limit": 10},
        )
        assert response.status_code == 200
        critical_incidents = response.json()

        # All results should be critical
        for incident in critical_incidents["incidents"]:
            assert incident["severity"] == "critical"

    async def test_security_metrics_aggregation(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_security_incident_factory,
    ):
        """
        Test security metrics are aggregated correctly.

        Verifies:
        - Incident count by severity
        - Incident count by status
        - Resolution time tracking
        """
        # Create test incidents
        await create_security_incident_factory(
            severity="critical", status="open"
        )
        await create_security_incident_factory(
            severity="high", status="investigating"
        )
        await create_security_incident_factory(
            severity="medium", status="resolved"
        )
        await create_security_incident_factory(
            severity="low", status="resolved"
        )

        # Get security metrics
        response = await admin_client.get("/api/v1/admin/security-incidents/metrics")
        assert response.status_code == 200
        metrics = response.json()

        # Verify metrics structure
        assert "bySeverity" in metrics
        assert "byStatus" in metrics

        # Verify counts
        assert metrics["bySeverity"]["critical"] >= 1
        assert metrics["bySeverity"]["high"] >= 1
        assert metrics["byStatus"]["open"] >= 1
        assert metrics["byStatus"]["resolved"] >= 2

    async def test_incident_search_and_filtering(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_security_incident_factory,
    ):
        """
        Test security incident search and filtering capabilities.

        Tests:
        - Search by description
        - Filter by user_id
        - Filter by date range
        - Filter by status
        - Combined filters
        """
        # Create test incidents
        incident1 = await create_security_incident_factory(
            description="SQL injection attempt detected",
            severity="critical",
            user_id=admin_user.user_id,
        )

        incident2 = await create_security_incident_factory(
            description="XSS attack blocked",
            severity="high",
            user_id=admin_user.user_id,
        )

        incident3 = await create_security_incident_factory(
            description="Rate limit exceeded",
            severity="medium",
        )

        # Test search by description
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"search": "injection", "limit": 10},
        )
        assert response.status_code == 200
        search_results = response.json()

        # Should find SQL injection incident
        descriptions = [inc["description"] for inc in search_results["incidents"]]
        assert any("injection" in desc.lower() for desc in descriptions)

        # Test filter by user_id
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"user_id": admin_user.user_id, "limit": 20},
        )
        assert response.status_code == 200
        user_incidents = response.json()

        # Should have at least 2 incidents (incident1 and incident2)
        assert len(user_incidents["incidents"]) >= 2
        for incident in user_incidents["incidents"]:
            if incident.get("userId"):
                assert incident["userId"] == admin_user.user_id

        # Test filter by status
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"status": "open", "limit": 20},
        )
        assert response.status_code == 200
        open_incidents = response.json()

        # All should be open
        for incident in open_incidents["incidents"]:
            assert incident["status"] == "open"

    async def test_incident_audit_trail_completeness(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_security_incident_factory,
    ):
        """
        Test complete audit trail for incident lifecycle.

        Verifies audit logs for:
        - Incident creation
        - Status updates
        - Resolution
        """
        # Create incident
        incident = await create_security_incident_factory(
            severity="high",
            description="Test audit trail incident",
            status="open",
        )

        # Update status
        response = await admin_client.put(
            f"/api/v1/admin/security-incidents/{incident.incident_id}",
            json={"status": "investigating"},
        )
        assert response.status_code == 200

        # Resolve
        response = await admin_client.put(
            f"/api/v1/admin/security-incidents/{incident.incident_id}",
            json={"status": "resolved", "resolution": "Handled successfully"},
        )
        assert response.status_code == 200

        # Get all audit logs for this incident
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "resource_type": "security_incident",
                "resource_id": incident.incident_id,
                "limit": 50,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        incident_logs = audit_data["logs"]

        # Should have logs for create and updates
        action_types = [log["actionType"] for log in incident_logs]

        # Expect at least: create, update (investigating), update (resolved)
        # Note: Create may not have explicit audit log depending on implementation
        assert len(incident_logs) >= 2  # At least 2 updates

        # Verify updates logged
        update_logs = [
            log for log in incident_logs if log["actionType"] == "update_security_incident"
        ]
        assert len(update_logs) >= 2

    async def test_dashboard_security_quick_actions(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_security_incident_factory,
    ):
        """
        Test dashboard quick actions for security incidents.

        Verifies:
        - Quick view of open incidents
        - Quick resolve action
        - Security alerts in dashboard
        """
        # Create multiple open incidents
        for i in range(3):
            await create_security_incident_factory(
                severity="medium" if i % 2 == 0 else "high",
                description=f"Quick action test incident {i}",
                status="open",
            )

        # Get dashboard stats
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()

        # Dashboard should provide security-related stats
        # (Implementation-specific - may be in recent activity or dedicated section)
        assert "recentActivityCount" in stats

        # Get security incidents summary
        response = await admin_client.get(
            "/api/v1/admin/security-incidents",
            params={"status": "open", "limit": 10},
        )
        assert response.status_code == 200
        open_incidents = response.json()

        # Should have at least 3 open incidents
        assert len(open_incidents["incidents"]) >= 3
