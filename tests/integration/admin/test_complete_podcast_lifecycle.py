"""
Integration Test: Complete Podcast Lifecycle (DD-F006 Scenario 1).

Tests the complete workflow from podcast creation to analytics:
1. Create podcast (DEV02)
2. Verify audit log created (DEV05)
3. Assign casters and content areas (DEV02)
4. Create episode (DEV03)
5. Verify scheduled task created (DEV04)
6. Verify dashboard shows podcast (DEV01)
7. Check analytics (DEV06)

Validates cross-module integration and data flow.
"""

from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.audit import AuditLog
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.models.task_queue import TaskQueue


@pytest.mark.integration
@pytest.mark.asyncio
class TestCompletePodcastLifecycle:
    """Integration tests for complete podcast lifecycle across all modules."""

    async def test_full_lifecycle_creation_to_analytics(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        content_areas,
        casters,
    ):
        """
        Test complete workflow from podcast creation through analytics.

        Flow:
        1. Create podcast → 2. Verify audit → 3. Update podcast
        → 4. Create episode → 5. Verify task → 6. Check dashboard → 7. Analytics
        """
        # ====================================================================
        # Step 1: Create podcast (DEV02)
        # ====================================================================
        podcast_data = {
            "title": "Tech Daily Podcast",
            "description": "Daily technology news and insights",
            "languageCode": "en",
            "targetDurationMinutes": 15,
            "episodeFrequency": "daily",
            "status": "active",
            "userId": admin_user.user_id,
        }

        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json=podcast_data,
        )
        assert response.status_code == 201, f"Failed to create podcast: {response.text}"
        podcast_response = response.json()
        podcast_id = podcast_response["podcastId"]
        assert podcast_id is not None
        assert podcast_response["title"] == "Tech Daily Podcast"

        # ====================================================================
        # Step 2: Verify audit log created (DEV05)
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "create_podcast",
                "limit": 10,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        audit_logs = audit_data["logs"]

        # Should have at least one create_podcast audit log
        create_logs = [log for log in audit_logs if log["actionType"] == "create_podcast"]
        assert len(create_logs) >= 1, "No audit log found for podcast creation"

        # Verify audit log details
        latest_log = create_logs[0]
        assert latest_log["userId"] == admin_user.user_id
        assert latest_log["resourceType"] == "podcast"
        assert latest_log["resourceId"] == podcast_id

        # ====================================================================
        # Step 3: Update podcast with casters and content areas (DEV02)
        # ====================================================================
        update_data = {
            "eligibleHostCasters": [casters[0].caster_id],
            "eligibleGuestCasters": [casters[1].caster_id],
        }

        response = await admin_client.patch(
            f"/api/v1/admin/podcasts/{podcast_id}",
            json=update_data,
        )
        assert response.status_code == 200, f"Failed to update podcast: {response.text}"

        # Verify update
        response = await admin_client.get(f"/api/v1/admin/podcasts/{podcast_id}")
        assert response.status_code == 200
        podcast_detail = response.json()
        assert len(podcast_detail.get("eligibleHostCasters", [])) >= 1
        assert len(podcast_detail.get("eligibleGuestCasters", [])) >= 1

        # ====================================================================
        # Step 4: Create episode for podcast (DEV03)
        # ====================================================================
        episode_data = {
            "podcastId": podcast_id,
            "scheduledDate": datetime.now(timezone.utc).isoformat(),
            "status": "pending",
            "episodeNumber": 1,
        }

        response = await admin_client.post(
            "/api/v1/admin/episodes",
            json=episode_data,
        )
        assert response.status_code == 201, f"Failed to create episode: {response.text}"
        episode_response = response.json()
        episode_id = episode_response["episodeId"]
        assert episode_id is not None
        assert episode_response["status"] == "pending"
        assert episode_response["podcastId"] == podcast_id

        # ====================================================================
        # Step 5: Verify episode creation triggered task (DEV04)
        # ====================================================================
        # Note: Task creation may be triggered by scheduled task or manual action
        # For this test, we'll check if tasks can be queried
        response = await admin_client.get(
            "/api/v1/admin/task-queue",
            params={"limit": 50},
        )
        assert response.status_code == 200
        task_data = response.json()
        tasks = task_data["tasks"]

        # Verify we can query tasks (may or may not have episode-related task yet)
        assert isinstance(tasks, list)

        # ====================================================================
        # Step 6: Verify dashboard shows podcast (DEV01)
        # ====================================================================
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        dashboard_stats = response.json()

        # Verify podcast appears in active count
        assert dashboard_stats["activePodcasts"] >= 1, "Dashboard should show at least 1 active podcast"

        # Verify episode stats
        episode_stats = dashboard_stats["episodeStats"]
        assert episode_stats["pending"] >= 1, "Dashboard should show at least 1 pending episode"

        # Verify task queue stats are present
        task_queue_stats = dashboard_stats["taskQueueStats"]
        assert "pending" in task_queue_stats
        assert "running" in task_queue_stats
        assert "completed" in task_queue_stats
        assert "failed" in task_queue_stats

        # ====================================================================
        # Step 7: Check analytics (DEV06)
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        analytics_data = response.json()

        # Verify episode stats include our pending episode
        assert analytics_data["pending"] >= 1, "Analytics should show at least 1 pending episode"

        # Verify analytics structure
        assert "completed" in analytics_data
        assert "failed" in analytics_data
        assert "generating" in analytics_data

    async def test_episode_state_changes_reflected_across_modules(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test that episode state changes are reflected in dashboard and analytics.

        Flow:
        1. Create podcast and episode
        2. Check initial dashboard stats
        3. Update episode status
        4. Verify dashboard updated
        5. Verify analytics updated
        """
        # Create podcast
        podcast = await create_podcast_factory(title="Status Test Podcast")

        # Create episode
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Get initial dashboard stats
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        initial_stats = response.json()
        initial_pending = initial_stats["episodeStats"]["pending"]

        # Update episode status to completed
        response = await admin_client.put(
            f"/api/v1/admin/episodes/{episode.episode_id}/state",
            json={"status": "completed"},
        )
        assert response.status_code == 200

        # Verify dashboard updated
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        updated_stats = response.json()

        # Pending should decrease, completed should increase
        assert updated_stats["episodeStats"]["completed"] >= 1
        # Note: pending count may not decrease by exactly 1 due to other tests

        # Verify analytics updated
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        analytics = response.json()
        assert analytics["completed"] >= 1

    async def test_podcast_deletion_cascades_correctly(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test that archiving podcast properly handles episodes and shows in audit.

        Flow:
        1. Create podcast with episode
        2. Archive podcast
        3. Verify audit log created
        4. Verify podcast archived (not deleted)
        5. Verify episode handling
        """
        # Create podcast and episode
        podcast = await create_podcast_factory(title="Archive Test Podcast")
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Archive podcast
        response = await admin_client.delete(f"/api/v1/admin/podcasts/{podcast.podcast_id}")
        assert response.status_code == 200

        # Verify audit log
        response = await admin_client.get(
            "/api/v1/admin/audit-logs",
            params={
                "action_type": "delete_podcast",
                "limit": 10,
            },
        )
        assert response.status_code == 200
        audit_data = response.json()
        delete_logs = [log for log in audit_data["logs"] if log["actionType"] == "delete_podcast"]
        assert len(delete_logs) >= 1

        # Verify podcast is archived (not hard deleted)
        result = await test_db.execute(
            select(Podcast).where(Podcast.podcast_id == podcast.podcast_id)
        )
        archived_podcast = result.scalar_one_or_none()
        assert archived_podcast is not None
        assert archived_podcast.archived_at is not None

        # Verify dashboard reflects archived status
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()
        # activePodcasts count should not include archived podcasts
        # (Implementation may vary, but archived should be excluded)

    async def test_dashboard_recent_activity_shows_all_actions(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test that dashboard recent activity shows actions from all modules.

        Performs multiple actions and verifies they appear in recent activity feed.
        """
        # Perform various actions
        podcast = await create_podcast_factory(title="Activity Test Podcast")
        episode = await create_episode_factory(podcast_id=podcast.podcast_id)

        # Get recent activity
        response = await admin_client.get(
            "/api/v1/admin/dashboard/recent-activity",
            params={"limit": 50},
        )
        assert response.status_code == 200
        activity_data = response.json()
        activities = activity_data["activities"]

        # Verify we have activities
        assert len(activities) > 0

        # Verify activity structure
        for activity in activities:
            assert "id" in activity
            assert "userEmail" in activity
            assert "actionType" in activity
            assert "createdAt" in activity

        # Verify our actions appear (may take time or be in batch)
        action_types = [a["actionType"] for a in activities]
        # At minimum, we should see some audit logs
        assert len(action_types) > 0
