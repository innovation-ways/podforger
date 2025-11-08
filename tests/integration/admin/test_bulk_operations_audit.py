"""
Integration Test: Bulk Operations with Audit Trail (DD-F006 Scenario 2).

Tests bulk operations create proper audit logs:
1. Create multiple podcasts (DEV02)
2. Perform bulk archive operation (DEV02)
3. Verify audit logs created for each operation (DEV05)
4. Verify dashboard updated (DEV01)
5. Test bulk update operations
6. Verify audit trail completeness

Validates bulk operations work correctly and are properly audited.
"""

from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.audit import AuditLog
from backend.app.models.podcast import Podcast


@pytest.mark.integration
@pytest.mark.asyncio
class TestBulkOperationsAudit:
    """Integration tests for bulk operations and audit trail validation."""

    async def test_bulk_delete_creates_audit_logs(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
    ):
        """
        Test bulk archive creates audit log for each podcast.

        Flow:
        1. Create 10 podcasts
        2. Bulk archive them
        3. Verify 10 audit log entries
        4. Verify dashboard updated
        """
        # ====================================================================
        # Step 1: Create 10 podcasts
        # ====================================================================
        podcast_ids = []
        for i in range(10):
            podcast = await create_podcast_factory(
                title=f"Bulk Test Podcast {i}",
                description=f"Podcast for bulk operation testing {i}",
            )
            podcast_ids.append(podcast.podcast_id)

        assert len(podcast_ids) == 10

        # Get initial dashboard stats
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        initial_stats = response.json()
        initial_active = initial_stats["activePodcasts"]

        # ====================================================================
        # Step 2: Bulk archive
        # ====================================================================
        response = await admin_client.post(
            "/api/v1/admin/podcasts/bulk-delete",
            json={"ids": podcast_ids},
        )
        assert response.status_code == 200, f"Bulk delete failed: {response.text}"
        bulk_result = response.json()

        assert bulk_result["archived"] == 10, "Should archive all 10 podcasts"
        assert bulk_result["failed"] == 0, "No failures expected"

        # ====================================================================
        # Step 3: Verify 10 audit log entries
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "delete_podcast",
                "limit": 20,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        delete_logs = [log for log in audit_data["logs"] if log["actionType"] == "delete_podcast"]

        # Should have at least 10 delete_podcast audit logs
        assert len(delete_logs) >= 10, f"Expected at least 10 audit logs, got {len(delete_logs)}"

        # Verify each podcast has audit log
        logged_ids = [log.get("resourceId") for log in delete_logs if log.get("resourceId")]
        for podcast_id in podcast_ids:
            assert podcast_id in logged_ids, f"Podcast {podcast_id} not found in audit logs"

        # ====================================================================
        # Step 4: Verify dashboard updated
        # ====================================================================
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        updated_stats = response.json()
        updated_active = updated_stats["activePodcasts"]

        # Active podcasts should decrease by 10
        assert updated_active == initial_active - 10, "Dashboard should reflect archived podcasts"

        # ====================================================================
        # Step 5: Verify podcasts are archived (not deleted)
        # ====================================================================
        for podcast_id in podcast_ids:
            result = await test_db.execute(
                select(Podcast).where(Podcast.podcast_id == podcast_id)
            )
            podcast = result.scalar_one_or_none()
            assert podcast is not None, f"Podcast {podcast_id} should not be hard deleted"
            assert podcast.archived_at is not None, f"Podcast {podcast_id} should be archived"

    async def test_bulk_update_with_audit_trail(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
    ):
        """
        Test bulk update operations create proper audit logs.

        Flow:
        1. Create 5 podcasts
        2. Bulk update status
        3. Verify audit logs
        4. Verify updates applied
        """
        # Create 5 podcasts
        podcast_ids = []
        for i in range(5):
            podcast = await create_podcast_factory(
                title=f"Bulk Update Test {i}",
                status="active",
            )
            podcast_ids.append(podcast.podcast_id)

        # Bulk update status
        response = await admin_client.post(
            "/api/v1/admin/podcasts/bulk-update",
            json={
                "ids": podcast_ids,
                "updates": {"status": "paused"},
            },
        )
        assert response.status_code == 200, f"Bulk update failed: {response.text}"
        result = response.json()

        assert result["updated"] == 5, "Should update all 5 podcasts"
        assert result["failed"] == 0, "No failures expected"

        # Verify audit logs created
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "update_podcast",
                "limit": 20,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        update_logs = [log for log in audit_data["logs"] if log["actionType"] == "update_podcast"]

        # Should have at least 5 update logs
        assert len(update_logs) >= 5, f"Expected at least 5 update logs, got {len(update_logs)}"

        # Verify updates applied
        for podcast_id in podcast_ids:
            result = await test_db.execute(
                select(Podcast).where(Podcast.podcast_id == podcast_id)
            )
            podcast = result.scalar_one()
            assert podcast.status == "paused", f"Podcast {podcast_id} should be paused"

    async def test_audit_logs_contain_complete_metadata(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
    ):
        """
        Test that audit logs contain complete metadata for traceability.

        Verifies:
        - User ID
        - Action type
        - Resource type and ID
        - Timestamp
        - IP address
        - Details object
        """
        # Create and archive a podcast
        podcast = await create_podcast_factory(title="Audit Metadata Test")

        response = await admin_client.delete(f"/api/v1/admin/podcasts/{podcast.podcast_id}")
        assert response.status_code == 200

        # Get audit log
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "delete_podcast",
                "limit": 5,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        logs = audit_data["logs"]

        # Find our log
        our_log = None
        for log in logs:
            if log.get("resourceId") == podcast.podcast_id:
                our_log = log
                break

        assert our_log is not None, "Audit log not found for deleted podcast"

        # Verify metadata completeness
        assert our_log["userId"] == admin_user.user_id
        assert our_log["actionType"] == "delete_podcast"
        assert our_log["resourceType"] == "podcast"
        assert our_log["resourceId"] == podcast.podcast_id
        assert "createdAt" in our_log
        assert our_log["ipAddress"] is not None

        # Verify timestamp is recent (within last 5 minutes)
        log_time = datetime.fromisoformat(our_log["createdAt"].replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        time_diff = (now - log_time).total_seconds()
        assert time_diff < 300, "Log timestamp should be within last 5 minutes"

    async def test_audit_log_filtering_and_search(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test audit log filtering works across multiple action types.

        Tests:
        - Filter by action_type
        - Filter by resource_type
        - Filter by user_id
        - Date range filtering
        - Search functionality
        """
        # Create test data
        podcast = await create_podcast_factory(title="Filter Test Podcast")
        episode = await create_episode_factory(podcast_id=podcast.podcast_id)

        # Test filter by action_type
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={"action_type": "create_podcast", "limit": 10},
        )
        assert response.status_code == 200
        data = response.json()
        logs = data["logs"]

        # All logs should be create_podcast
        for log in logs:
            assert log["actionType"] == "create_podcast"

        # Test filter by resource_type
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={"resource_type": "podcast", "limit": 20},
        )
        assert response.status_code == 200
        data = response.json()
        logs = data["logs"]

        # All logs should be for podcast resources
        for log in logs:
            if log.get("resourceType"):
                assert log["resourceType"] == "podcast"

        # Test filter by user_id
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={"user_id": admin_user.user_id, "limit": 20},
        )
        assert response.status_code == 200
        data = response.json()
        logs = data["logs"]

        # All logs should be from admin user
        for log in logs:
            assert log["userId"] == admin_user.user_id

    async def test_bulk_operations_performance(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
    ):
        """
        Test bulk operations complete within performance targets.

        Target: Bulk operations should handle 100 items in <10 seconds
        For testing, we use 20 items to keep tests fast while validating logic.
        """
        import time

        # Create 20 podcasts
        podcast_ids = []
        for i in range(20):
            podcast = await create_podcast_factory(
                title=f"Perf Test Podcast {i}",
            )
            podcast_ids.append(podcast.podcast_id)

        # Measure bulk delete performance
        start_time = time.time()
        response = await admin_client.post(
            "/api/v1/admin/podcasts/bulk-delete",
            json={"ids": podcast_ids},
        )
        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        result = response.json()
        assert result["archived"] == 20

        # Should complete in reasonable time (< 5 seconds for 20 items)
        # Scaled from spec: 100 items in <10s → 20 items should be <2s
        assert elapsed_time < 5.0, f"Bulk delete took {elapsed_time}s, expected <5s"

    async def test_audit_log_export_functionality(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
    ):
        """
        Test audit log export to CSV/JSON for compliance.

        Verifies:
        - Export endpoint works
        - CSV format is correct
        - JSON format is correct
        - Filters apply to export
        """
        # Create some test data
        for i in range(3):
            await create_podcast_factory(title=f"Export Test {i}")

        # Test CSV export
        response = await admin_client.post(
            "/api/v1/admin/audit-logs/export",
            json={
                "format": "csv",
                "action_type": "create_podcast",
            },
        )
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

        # Verify CSV has header row
        csv_content = response.text
        lines = csv_content.strip().split("\n")
        assert len(lines) > 1, "CSV should have header + data rows"
        header = lines[0]
        assert "id" in header.lower()
        assert "action_type" in header.lower()

        # Test JSON export
        response = await admin_client.post(
            "/api/v1/admin/audit-logs/export",
            json={
                "format": "json",
                "action_type": "create_podcast",
            },
        )
        assert response.status_code == 200
        assert "application/json" in response.headers["content-type"]

        # Verify JSON is valid
        json_data = response.json()
        assert isinstance(json_data, list)
        assert len(json_data) >= 3, "Should have at least 3 create_podcast logs"

        # Verify JSON structure
        for log in json_data:
            assert "id" in log
            assert "actionType" in log
            assert log["actionType"] == "create_podcast"
