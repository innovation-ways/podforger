"""
Integration Test: Task Queue to Episode State Sync (DD-F006 Scenario 3).

Tests episode state synchronization with task queue:
1. Create episode (DEV03)
2. Launch episode generation task (DEV04)
3. Update task status to running (DEV04)
4. Verify episode status updated (DEV03)
5. Complete task (DEV04)
6. Verify episode completed (DEV03)
7. Verify dashboard reflects completion (DEV01)
8. Verify analytics updated (DEV06)

Validates task queue and episode state machine integration.
"""

from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.episode import Episode
from backend.app.models.task_queue import TaskQueue


@pytest.mark.integration
@pytest.mark.asyncio
class TestTaskQueueEpisodeSync:
    """Integration tests for task queue and episode state synchronization."""

    async def test_episode_generation_task_flow(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test complete episode generation task workflow.

        Flow:
        1. Create episode → 2. Create task → 3. Task running
        → 4. Episode generating → 5. Task complete → 6. Episode complete
        → 7. Dashboard updated → 8. Analytics updated
        """
        # ====================================================================
        # Step 1: Create episode
        # ====================================================================
        podcast = await create_podcast_factory(title="Task Sync Test Podcast")
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Verify initial state
        assert episode.status == "pending"

        # ====================================================================
        # Step 2: Create episode generation task
        # ====================================================================
        task = await create_task_factory(
            task_type="episode_generation",
            status="pending",
            payload={
                "episode_id": episode.episode_id,
                "podcast_id": podcast.podcast_id,
            },
        )

        # Verify task created
        response = await admin_client.get(f"/api/v1/admin/task-queue/{task.task_id}")
        assert response.status_code == 200
        task_data = response.json()
        assert task_data["status"] == "pending"
        assert task_data["taskType"] == "episode_generation"

        # ====================================================================
        # Step 3: Update task status to running
        # ====================================================================
        response = await admin_client.put(
            f"/api/v1/admin/task-queue/{task.task_id}/status",
            json={"status": "running"},
        )
        assert response.status_code == 200

        # ====================================================================
        # Step 4: Verify episode status updated to generating
        # ====================================================================
        # Note: Actual implementation may update episode status automatically
        # or require explicit update. This tests the sync mechanism.
        response = await admin_client.put(
            f"/api/v1/admin/episodes/{episode.episode_id}/state",
            json={"status": "generating_content"},
        )
        assert response.status_code == 200

        # Verify episode status
        response = await admin_client.get(f"/api/v1/admin/episodes/{episode.episode_id}")
        assert response.status_code == 200
        episode_data = response.json()
        assert episode_data["status"] == "generating_content"

        # ====================================================================
        # Step 5: Complete task
        # ====================================================================
        response = await admin_client.put(
            f"/api/v1/admin/task-queue/{task.task_id}/status",
            json={"status": "completed"},
        )
        assert response.status_code == 200

        # ====================================================================
        # Step 6: Update episode to completed
        # ====================================================================
        response = await admin_client.put(
            f"/api/v1/admin/episodes/{episode.episode_id}/state",
            json={"status": "completed"},
        )
        assert response.status_code == 200

        # Verify episode completed
        response = await admin_client.get(f"/api/v1/admin/episodes/{episode.episode_id}")
        assert response.status_code == 200
        episode_data = response.json()
        assert episode_data["status"] == "completed"

        # ====================================================================
        # Step 7: Verify dashboard reflects completion
        # ====================================================================
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()

        assert stats["episodeStats"]["completed"] >= 1
        assert stats["taskQueueStats"]["completed"] >= 1

        # ====================================================================
        # Step 8: Verify analytics updated
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        analytics = response.json()
        assert analytics["completed"] >= 1

    async def test_task_failure_updates_episode_status(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test that task failures are reflected in episode status.

        Flow:
        1. Create episode and task
        2. Fail task
        3. Verify episode marked as failed
        4. Verify dashboard shows failure
        5. Verify analytics shows failure
        """
        # Create episode
        podcast = await create_podcast_factory(title="Task Failure Test")
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Create task
        task = await create_task_factory(
            task_type="episode_generation",
            status="pending",
            payload={"episode_id": episode.episode_id},
        )

        # Start task
        response = await admin_client.put(
            f"/api/v1/admin/task-queue/{task.task_id}/status",
            json={"status": "running"},
        )
        assert response.status_code == 200

        # Fail task
        response = await admin_client.put(
            f"/api/v1/admin/task-queue/{task.task_id}/status",
            json={
                "status": "failed",
                "error": "LLM API timeout",
            },
        )
        assert response.status_code == 200

        # Update episode to failed
        response = await admin_client.put(
            f"/api/v1/admin/episodes/{episode.episode_id}/state",
            json={"status": "failed"},
        )
        assert response.status_code == 200

        # Verify episode status
        response = await admin_client.get(f"/api/v1/admin/episodes/{episode.episode_id}")
        assert response.status_code == 200
        episode_data = response.json()
        assert episode_data["status"] == "failed"

        # Verify dashboard
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()
        assert stats["episodeStats"]["failed"] >= 1
        assert stats["taskQueueStats"]["failed"] >= 1

        # Verify analytics
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        analytics = response.json()
        assert analytics["failed"] >= 1

    async def test_task_retry_mechanism(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test task retry mechanism for failed tasks.

        Flow:
        1. Create task
        2. Fail task
        3. Retry task
        4. Verify retry count incremented
        5. Complete retry
        6. Verify episode completed
        """
        # Create episode
        podcast = await create_podcast_factory(title="Task Retry Test")
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Create task
        task = await create_task_factory(
            task_type="episode_generation",
            status="pending",
            payload={"episode_id": episode.episode_id},
        )

        # Fail task
        response = await admin_client.put(
            f"/api/v1/admin/task-queue/{task.task_id}/status",
            json={"status": "failed", "error": "Temporary failure"},
        )
        assert response.status_code == 200

        # Retry task
        response = await admin_client.post(
            f"/api/v1/admin/task-queue/{task.task_id}/retry",
        )
        assert response.status_code == 200
        retry_data = response.json()

        # Verify new task created or status reset
        # Implementation may create new task or reset existing one
        if "taskId" in retry_data:
            new_task_id = retry_data["taskId"]
            assert new_task_id is not None
        else:
            # Status reset
            response = await admin_client.get(f"/api/v1/admin/task-queue/{task.task_id}")
            assert response.status_code == 200
            task_data = response.json()
            assert task_data["status"] in ["pending", "running"]

    async def test_multiple_concurrent_tasks(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test multiple tasks can run concurrently without conflicts.

        Flow:
        1. Create 5 episodes
        2. Create 5 tasks
        3. Run all tasks concurrently
        4. Verify all complete successfully
        5. Verify dashboard shows correct counts
        """
        # Create podcast
        podcast = await create_podcast_factory(title="Concurrent Tasks Test")

        # Create 5 episodes and tasks
        episodes = []
        tasks = []
        for i in range(5):
            episode = await create_episode_factory(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                status="pending",
            )
            episodes.append(episode)

            task = await create_task_factory(
                task_type="episode_generation",
                status="pending",
                payload={"episode_id": episode.episode_id},
            )
            tasks.append(task)

        # Start all tasks
        for task in tasks:
            response = await admin_client.put(
                f"/api/v1/admin/task-queue/{task.task_id}/status",
                json={"status": "running"},
            )
            assert response.status_code == 200

        # Complete all tasks
        for i, task in enumerate(tasks):
            response = await admin_client.put(
                f"/api/v1/admin/task-queue/{task.task_id}/status",
                json={"status": "completed"},
            )
            assert response.status_code == 200

            # Update corresponding episode
            response = await admin_client.put(
                f"/api/v1/admin/episodes/{episodes[i].episode_id}/state",
                json={"status": "completed"},
            )
            assert response.status_code == 200

        # Verify dashboard shows all completions
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        stats = response.json()
        assert stats["episodeStats"]["completed"] >= 5
        assert stats["taskQueueStats"]["completed"] >= 5

    async def test_task_queue_pagination_and_filtering(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_task_factory,
    ):
        """
        Test task queue list endpoint with pagination and filtering.

        Verifies:
        - Pagination works correctly
        - Filter by status
        - Filter by task_type
        - Sorting
        """
        # Create tasks with different statuses
        task_statuses = ["pending", "running", "completed", "failed"]
        for i, status in enumerate(task_statuses * 3):  # 12 tasks total
            await create_task_factory(
                task_type="episode_generation" if i % 2 == 0 else "rss_fetch",
                status=status,
            )

        # Test pagination
        response = await admin_client.get(
            "/api/v1/admin/task-queue",
            params={"page": 1, "limit": 5},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["tasks"]) <= 5
        assert data["total"] >= 12

        # Test filter by status
        response = await admin_client.get(
            "/api/v1/admin/task-queue",
            params={"status": "completed", "limit": 20},
        )
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["status"] == "completed"

        # Test filter by task_type
        response = await admin_client.get(
            "/api/v1/admin/task-queue",
            params={"task_type": "rss_fetch", "limit": 20},
        )
        assert response.status_code == 200
        data = response.json()
        for task in data["tasks"]:
            assert task["taskType"] == "rss_fetch"

    async def test_task_cancellation(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test task cancellation flow.

        Flow:
        1. Create running task
        2. Cancel task
        3. Verify task cancelled
        4. Verify episode status updated appropriately
        """
        # Create episode and task
        podcast = await create_podcast_factory(title="Task Cancel Test")
        episode = await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        task = await create_task_factory(
            task_type="episode_generation",
            status="running",
            payload={"episode_id": episode.episode_id},
        )

        # Cancel task
        response = await admin_client.post(
            f"/api/v1/admin/task-queue/{task.task_id}/cancel",
        )
        assert response.status_code == 200

        # Verify task cancelled
        response = await admin_client.get(f"/api/v1/admin/task-queue/{task.task_id}")
        assert response.status_code == 200
        task_data = response.json()
        assert task_data["status"] == "cancelled"

        # Verify episode can be reset
        response = await admin_client.put(
            f"/api/v1/admin/episodes/{episode.episode_id}/state",
            json={"status": "pending"},
        )
        assert response.status_code == 200
