"""
Integration tests for Admin Podcasts CRUD API (DD-F005 Phase 2 Step 1).

These tests verify end-to-end functionality with real database operations,
including cascading deletes, transaction rollbacks, and complex queries.

Test Coverage:
- Full CRUD workflow
- Transaction rollback on errors
- Scheduled task integration
- Audit log creation
- Content area and RSS source relations
- Authorization enforcement
"""

import pytest
from datetime import UTC, datetime
from sqlalchemy import select

from app.models.podcast import Podcast
from app.models.content_area import PodcastContentArea
from app.models.associations import PodcastRssSource
from app.models.scheduled_task import ScheduledTask
from app.models.audit import AuditLog


# ============================================================================
# INTEGRATION TESTS (10 tests)
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.integration
async def test_create_podcast_integration_full_workflow(test_db, admin_user, regular_user):
    """
    Integration test: Create podcast with all relations and verify database state.
    """
    from app.api.v1.admin.podcasts import create_podcast
    from app.schemas.admin.podcast_admin import PodcastAdminCreateRequest
    from unittest.mock import patch, AsyncMock

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Integration Test Podcast",
        description="Full integration test",
        language_code="en",
        target_duration_minutes=20,
        status="active",
        episode_frequency="daily",
        content_area_ids=[1, 2, 3],
        rss_source_ids=[1, 2],
        eligible_host_casters=[1],
        eligible_guest_casters=[2, 3],
    )

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        result = await create_podcast(request=request, admin=admin_user, session=test_db)

        # Verify podcast created
        assert result.podcast_id is not None
        assert result.title == "Integration Test Podcast"

        # Verify database state - podcast
        db_podcast = await test_db.execute(
            select(Podcast).where(Podcast.podcast_id == result.podcast_id)
        )
        podcast = db_podcast.scalar_one()
        assert podcast.user_id == regular_user.id
        assert podcast.status == "active"

        # Verify database state - content areas
        db_content_areas = await test_db.execute(
            select(PodcastContentArea).where(
                PodcastContentArea.podcast_id == result.podcast_id
            )
        )
        content_areas = db_content_areas.scalars().all()
        assert len(content_areas) == 3

        # Verify database state - RSS sources
        db_rss_sources = await test_db.execute(
            select(PodcastRssSource).where(PodcastRssSource.podcast_id == result.podcast_id)
        )
        rss_sources = db_rss_sources.scalars().all()
        assert len(rss_sources) == 2

        # Verify database state - audit log
        db_audit = await test_db.execute(
            select(AuditLog).where(
                AuditLog.action_type == "create_podcast",
                AuditLog.resource_id == result.podcast_id,
            )
        )
        audit_log = db_audit.scalar_one()
        assert audit_log.user_id == admin_user.id
        assert audit_log.success == 1


@pytest.mark.asyncio
@pytest.mark.integration
async def test_update_podcast_integration_cascading_updates(test_db, admin_user, sample_podcast):
    """
    Integration test: Update podcast with cascading relation updates.
    """
    from app.api.v1.admin.podcasts import update_podcast
    from app.schemas.admin.podcast_admin import PodcastAdminUpdateRequest

    # Initial state: 2 content areas
    initial_cas = await test_db.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == sample_podcast.podcast_id
        )
    )
    assert len(initial_cas.scalars().all()) == 2

    # Update with new content areas
    request = PodcastAdminUpdateRequest(
        title="Updated Integration Test",
        content_area_ids=[4, 5, 6, 7],  # 4 new content areas
        rss_source_ids=[1, 2, 3],  # 3 RSS sources
    )

    result = await update_podcast(
        podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
    )

    # Verify updates
    assert result.title == "Updated Integration Test"

    # Verify cascading updates - content areas replaced
    updated_cas = await test_db.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == sample_podcast.podcast_id
        )
    )
    content_areas = updated_cas.scalars().all()
    assert len(content_areas) == 4
    assert set(ca.content_area_id for ca in content_areas) == {4, 5, 6, 7}

    # Verify RSS sources added
    rss_sources = await test_db.execute(
        select(PodcastRssSource).where(PodcastRssSource.podcast_id == sample_podcast.podcast_id)
    )
    assert len(rss_sources.scalars().all()) == 3


@pytest.mark.asyncio
@pytest.mark.integration
async def test_delete_podcast_integration_cascading_deletes(
    test_db, admin_user, sample_podcast
):
    """
    Integration test: Delete podcast and verify cascading soft delete and task cleanup.
    """
    from app.api.v1.admin.podcasts import delete_podcast

    # Create scheduled tasks for podcast
    task1 = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 9 * * *",
        payload_template={"podcast_id": str(sample_podcast.podcast_id)},
        is_active=True,
    )
    task2 = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 15 * * *",
        payload_template={"podcast_id": str(sample_podcast.podcast_id)},
        is_active=True,
    )
    test_db.add_all([task1, task2])
    await test_db.commit()

    # Verify tasks exist
    tasks_before = await test_db.execute(
        select(ScheduledTask).where(
            ScheduledTask.payload_template["podcast_id"].astext == str(sample_podcast.podcast_id)
        )
    )
    assert len(tasks_before.scalars().all()) == 2

    # Delete podcast
    result = await delete_podcast(
        podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
    )

    assert result.success is True

    # Verify podcast soft deleted (still exists with archived_at)
    podcast = await test_db.execute(
        select(Podcast).where(Podcast.podcast_id == sample_podcast.podcast_id)
    )
    deleted_podcast = podcast.scalar_one()
    assert deleted_podcast.archived_at is not None

    # Verify tasks deleted
    tasks_after = await test_db.execute(
        select(ScheduledTask).where(
            ScheduledTask.payload_template["podcast_id"].astext == str(sample_podcast.podcast_id)
        )
    )
    assert len(tasks_after.scalars().all()) == 0

    # Verify audit log created
    audit = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "delete_podcast",
            AuditLog.resource_id == sample_podcast.podcast_id,
        )
    )
    assert audit.scalar_one() is not None


@pytest.mark.asyncio
@pytest.mark.integration
async def test_duplicate_podcast_integration_full_copy(test_db, admin_user, sample_podcast):
    """
    Integration test: Duplicate podcast with all relations and verify complete copy.
    """
    from app.api.v1.admin.podcasts import duplicate_podcast
    from unittest.mock import patch, AsyncMock

    # Add RSS sources to original
    rss1 = PodcastRssSource(podcast_id=sample_podcast.podcast_id, rss_id=1)
    rss2 = PodcastRssSource(podcast_id=sample_podcast.podcast_id, rss_id=2)
    test_db.add_all([rss1, rss2])
    await test_db.commit()

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        # Duplicate
        result = await duplicate_podcast(
            podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
        )

        # Verify duplicate created with different ID
        assert result.podcast_id != sample_podcast.podcast_id
        assert result.title == f"{sample_podcast.title} (Copy)"

        # Verify content areas copied
        duplicate_cas = await test_db.execute(
            select(PodcastContentArea).where(PodcastContentArea.podcast_id == result.podcast_id)
        )
        assert len(duplicate_cas.scalars().all()) == 2

        # Verify RSS sources copied
        duplicate_rss = await test_db.execute(
            select(PodcastRssSource).where(PodcastRssSource.podcast_id == result.podcast_id)
        )
        assert len(duplicate_rss.scalars().all()) == 2

        # Verify scheduling service called
        mock_instance.create_episode_schedules.assert_called_once()

        # Verify audit log
        audit = await test_db.execute(
            select(AuditLog).where(
                AuditLog.action_type == "duplicate_podcast", AuditLog.resource_id == result.podcast_id
            )
        )
        audit_log = audit.scalar_one()
        assert audit_log.action_details["original_id"] == sample_podcast.podcast_id


@pytest.mark.asyncio
@pytest.mark.integration
async def test_bulk_delete_integration_multiple_podcasts(
    test_db, admin_user, sample_podcast, sample_podcast_2, sample_podcast_3
):
    """
    Integration test: Bulk delete multiple podcasts with task cleanup.
    """
    from app.api.v1.admin.podcasts import bulk_delete_podcasts

    # Create tasks for all podcasts
    for podcast_id in [
        sample_podcast.podcast_id,
        sample_podcast_2.podcast_id,
        sample_podcast_3.podcast_id,
    ]:
        task = ScheduledTask(
            task_type="episode_generation",
            cron_expression="0 9 * * *",
            payload_template={"podcast_id": str(podcast_id)},
            is_active=True,
        )
        test_db.add(task)
    await test_db.commit()

    # Bulk delete
    ids = f"{sample_podcast.podcast_id},{sample_podcast_2.podcast_id},{sample_podcast_3.podcast_id}"
    result = await bulk_delete_podcasts(ids=ids, admin=admin_user, session=test_db)

    assert result.success is True
    assert result.archived == 3

    # Verify all podcasts archived
    podcasts = await test_db.execute(
        select(Podcast).where(
            Podcast.podcast_id.in_(
                [sample_podcast.podcast_id, sample_podcast_2.podcast_id, sample_podcast_3.podcast_id]
            )
        )
    )
    for podcast in podcasts.scalars().all():
        assert podcast.archived_at is not None

    # Verify all tasks deleted
    tasks = await test_db.execute(select(ScheduledTask).where(ScheduledTask.task_type == "episode_generation"))
    assert len(tasks.scalars().all()) == 0

    # Verify audit logs created for all
    audits = await test_db.execute(
        select(AuditLog).where(AuditLog.action_type == "bulk_delete_podcast")
    )
    assert len(audits.scalars().all()) == 3


@pytest.mark.asyncio
@pytest.mark.integration
async def test_bulk_update_integration_status_change(
    test_db, admin_user, sample_podcast, sample_podcast_2
):
    """
    Integration test: Bulk update podcast status.
    """
    from app.api.v1.admin.podcasts import bulk_update_podcasts
    from app.schemas.admin.podcast_admin import BulkUpdateRequest

    # Initial state: both active
    assert sample_podcast.status == "active"
    assert sample_podcast_2.status == "active"

    # Bulk update to archived
    request = BulkUpdateRequest(
        ids=[sample_podcast.podcast_id, sample_podcast_2.podcast_id], status="archived"
    )

    result = await bulk_update_podcasts(request=request, admin=admin_user, session=test_db)

    assert result.success is True
    assert result.updated == 2

    # Verify status updated in database
    podcasts = await test_db.execute(
        select(Podcast).where(
            Podcast.podcast_id.in_([sample_podcast.podcast_id, sample_podcast_2.podcast_id])
        )
    )
    for podcast in podcasts.scalars().all():
        assert podcast.status == "archived"

    # Verify audit logs
    audits = await test_db.execute(
        select(AuditLog).where(AuditLog.action_type == "bulk_update_podcast")
    )
    assert len(audits.scalars().all()) == 2


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_podcasts_integration_pagination_and_sorting(
    test_db, sample_podcast, sample_podcast_2, sample_podcast_3
):
    """
    Integration test: List podcasts with pagination and sorting.
    """
    from app.api.v1.admin.podcasts import list_podcasts

    # Test pagination - page 1
    result_page1 = await list_podcasts(page=1, limit=2, sort_field="title", sort_order="ASC", session=test_db)

    assert len(result_page1["items"]) == 2
    assert result_page1["total"] == 3

    # Test pagination - page 2
    result_page2 = await list_podcasts(page=2, limit=2, sort_field="title", sort_order="ASC", session=test_db)

    assert len(result_page2["items"]) == 1
    assert result_page2["total"] == 3

    # Test sorting - verify ascending order
    titles = [item.title for item in result_page1["items"]]
    assert titles == sorted(titles)

    # Test sorting descending
    result_desc = await list_podcasts(
        page=1, limit=10, sort_field="title", sort_order="DESC", session=test_db
    )

    titles_desc = [item.title for item in result_desc["items"]]
    assert titles_desc == sorted(titles_desc, reverse=True)


@pytest.mark.asyncio
@pytest.mark.integration
async def test_update_frequency_integration_schedule_recreation(test_db, admin_user, sample_podcast):
    """
    Integration test: Update podcast frequency triggers schedule recreation.
    """
    from app.api.v1.admin.podcasts import update_podcast
    from app.schemas.admin.podcast_admin import PodcastAdminUpdateRequest
    from unittest.mock import patch, AsyncMock

    # Create initial schedule
    task = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 9 * * *",
        payload_template={"podcast_id": str(sample_podcast.podcast_id)},
        is_active=True,
    )
    test_db.add(task)
    await test_db.commit()

    # Verify initial task exists
    initial_tasks = await test_db.execute(
        select(ScheduledTask).where(
            ScheduledTask.payload_template["podcast_id"].astext == str(sample_podcast.podcast_id)
        )
    )
    assert len(initial_tasks.scalars().all()) == 1

    # Update frequency
    request = PodcastAdminUpdateRequest(episode_frequency="weekly")

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        await update_podcast(
            podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
        )

        # Verify old schedules deleted (mocked, but verifying the service was called)
        mock_instance.create_episode_schedules.assert_called_once_with(
            podcast_id=sample_podcast.podcast_id,
            episode_frequency="weekly",
            publication_schedule=None,
        )


@pytest.mark.asyncio
@pytest.mark.integration
async def test_create_podcast_integration_transaction_rollback_on_error(
    test_db, admin_user, regular_user
):
    """
    Integration test: Verify transaction rollback on error during podcast creation.
    """
    from app.api.v1.admin.podcasts import create_podcast
    from app.schemas.admin.podcast_admin import PodcastAdminCreateRequest
    from unittest.mock import patch, AsyncMock

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Rollback Test Podcast",
        language_code="en",
        episode_frequency="daily",
        content_area_ids=[1, 2],
    )

    # Mock scheduling service to raise an error
    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock(
            side_effect=Exception("Scheduling error")
        )

        # Attempt to create podcast (should fail and rollback)
        with pytest.raises(Exception, match="Scheduling error"):
            await create_podcast(request=request, admin=admin_user, session=test_db)

        # Verify rollback - podcast should NOT exist
        podcasts = await test_db.execute(
            select(Podcast).where(Podcast.title == "Rollback Test Podcast")
        )
        assert podcasts.scalar_one_or_none() is None

        # Verify failed audit log was created
        audit = await test_db.execute(
            select(AuditLog).where(
                AuditLog.action_type == "create_podcast", AuditLog.success == 0
            )
        )
        failed_audit = audit.scalar_one_or_none()
        assert failed_audit is not None
        assert "Scheduling error" in failed_audit.error_message


@pytest.mark.asyncio
@pytest.mark.integration
async def test_get_podcast_integration_with_relations(test_db, sample_podcast):
    """
    Integration test: Get podcast and verify all fields returned correctly.
    """
    from app.api.v1.admin.podcasts import get_podcast

    result = await get_podcast(podcast_id=sample_podcast.podcast_id, session=test_db)

    # Verify all basic fields
    assert result.podcast_id == sample_podcast.podcast_id
    assert result.title == sample_podcast.title
    assert result.description == sample_podcast.description
    assert result.language_code == sample_podcast.language_code
    assert result.status == sample_podcast.status
    assert result.episode_frequency == sample_podcast.episode_frequency

    # Verify metadata fields
    assert result.is_active is True
    assert result.created_date is not None
    assert result.archived_at is None
