"""
Unit tests for Admin Podcasts CRUD API (DD-F005 Phase 2 Step 1).

Test Coverage:
- List podcasts (pagination, sorting)
- Get single podcast
- Create podcast with validation
- Update podcast (fields and relations)
- Delete podcast (soft delete)
- Duplicate podcast with relations
- Bulk operations (delete, update)
- Authorization enforcement
- Audit logging
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.associations import PodcastRssSource
from app.models.audit import AuditLog
from app.models.content_area import PodcastContentArea
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.schemas.admin.podcast_admin import (
    BulkUpdateRequest,
    PodcastAdminCreateRequest,
    PodcastAdminUpdateRequest,
)


# ============================================================================
# CREATE PODCAST TESTS (5 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_create_podcast_success(test_db, admin_user, regular_user):
    """Should create podcast with all relations"""
    from app.api.v1.admin.podcasts import create_podcast

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Tech News Daily",
        description="Daily tech news",
        language_code="en",
        target_duration_minutes=15,
        status="active",
        episode_frequency="daily",
        content_area_ids=[1, 2],
        rss_source_ids=[1],
        eligible_host_casters=[1],
        eligible_guest_casters=[2],
    )

    # Mock scheduling service
    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        result = await create_podcast(request=request, admin=admin_user, session=test_db)

        assert result.title == "Tech News Daily"
        assert result.user_id == regular_user.id
        assert result.status == "active"
        assert result.episode_frequency == "daily"

        # Verify scheduling service called
        mock_instance.create_episode_schedules.assert_called_once()

    # Verify database records
    db_result = await test_db.execute(
        select(Podcast).where(Podcast.title == "Tech News Daily")
    )
    podcast = db_result.scalar_one()
    assert podcast is not None

    # Verify content area relations
    ca_result = await test_db.execute(
        select(PodcastContentArea).where(PodcastContentArea.podcast_id == podcast.podcast_id)
    )
    content_areas = ca_result.scalars().all()
    assert len(content_areas) == 2

    # Verify audit log
    audit_result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "create_podcast",
            AuditLog.resource_id == podcast.podcast_id,
        )
    )
    audit_log = audit_result.scalar_one()
    assert audit_log.user_id == admin_user.id
    assert audit_log.success == 1


@pytest.mark.asyncio
async def test_create_podcast_validates_user_exists(test_db, admin_user):
    """Should reject if user_id doesn't exist"""
    from app.api.v1.admin.podcasts import create_podcast

    request = PodcastAdminCreateRequest(
        user_id=9999,  # Non-existent user
        title="Test Podcast",
        language_code="en",
        content_area_ids=[1],
    )

    with pytest.raises(HTTPException) as exc_info:
        await create_podcast(request=request, admin=admin_user, session=test_db)

    assert exc_info.value.status_code == 404
    assert "User 9999 not found" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_create_podcast_manual_frequency_no_schedule(test_db, admin_user, regular_user):
    """Should not create schedules for manual frequency"""
    from app.api.v1.admin.podcasts import create_podcast

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Manual Podcast",
        language_code="en",
        episode_frequency="manual",
        content_area_ids=[1],
    )

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance

        await create_podcast(request=request, admin=admin_user, session=test_db)

        # Verify scheduling service NOT called for manual frequency
        mock_instance.create_episode_schedules.assert_not_called()


@pytest.mark.asyncio
async def test_create_podcast_creates_audit_log(test_db, admin_user, regular_user):
    """Should create audit log entry"""
    from app.api.v1.admin.podcasts import create_podcast

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Audit Test",
        language_code="en",
        episode_frequency="manual",
        content_area_ids=[1],
    )

    result = await create_podcast(request=request, admin=admin_user, session=test_db)

    # Verify audit log
    audit_result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "create_podcast",
            AuditLog.user_id == admin_user.id,
            AuditLog.resource_id == result.podcast_id,
        )
    )
    audit_log = audit_result.scalar_one()
    assert audit_log.success == 1
    assert audit_log.action_details["title"] == "Audit Test"
    assert audit_log.action_details["user_id"] == regular_user.id


@pytest.mark.asyncio
async def test_create_podcast_with_segment_mix(test_db, admin_user, regular_user):
    """Should create podcast with segment mix configuration"""
    from app.api.v1.admin.podcasts import create_podcast
    from app.schemas.podcast_wizard import SegmentConfig, SegmentMix

    segment_mix = SegmentMix(
        totalDurationMinutes=15,
        segments={
            "intro": SegmentConfig(included=True, estimatedMinutes=1),
            "news": SegmentConfig(included=True, targetMinutes=10),
            "intermission": SegmentConfig(included=False),
            "topics": SegmentConfig(included=False),
            "outro": SegmentConfig(included=True, estimatedMinutes=1),
        },
    )

    request = PodcastAdminCreateRequest(
        user_id=regular_user.id,
        title="Segment Mix Test",
        language_code="en",
        episode_frequency="manual",
        segment_mix=segment_mix,
        content_area_ids=[1],
    )

    result = await create_podcast(request=request, admin=admin_user, session=test_db)

    assert result.segment_mix is not None
    assert result.segment_mix["totalDurationMinutes"] == 15
    assert result.segment_mix["segments"]["intro"]["included"] is True


# ============================================================================
# UPDATE PODCAST TESTS (6 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_update_podcast_basic_fields(test_db, admin_user, sample_podcast):
    """Should update basic podcast fields"""
    from app.api.v1.admin.podcasts import update_podcast

    request = PodcastAdminUpdateRequest(
        title="Updated Title", description="Updated description", target_duration_minutes=30
    )

    result = await update_podcast(
        podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
    )

    assert result.title == "Updated Title"
    assert result.description == "Updated description"
    assert result.target_duration_minutes == 30


@pytest.mark.asyncio
async def test_update_podcast_returns_404_for_nonexistent(test_db, admin_user):
    """Should return 404 if podcast doesn't exist"""
    from app.api.v1.admin.podcasts import update_podcast

    request = PodcastAdminUpdateRequest(title="New Title")

    with pytest.raises(HTTPException) as exc_info:
        await update_podcast(
            podcast_id=9999, request=request, admin=admin_user, session=test_db
        )

    assert exc_info.value.status_code == 404
    assert "Podcast 9999 not found" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_update_podcast_content_areas(test_db, admin_user, sample_podcast):
    """Should update content area relations"""
    from app.api.v1.admin.podcasts import update_podcast

    # Initial state: podcast has 2 content areas
    initial_ca_result = await test_db.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == sample_podcast.podcast_id
        )
    )
    initial_cas = initial_ca_result.scalars().all()
    assert len(initial_cas) == 2

    # Update to different content areas
    request = PodcastAdminUpdateRequest(content_area_ids=[3, 4, 5])

    await update_podcast(
        podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
    )

    # Verify updated content areas
    ca_result = await test_db.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == sample_podcast.podcast_id
        )
    )
    content_areas = ca_result.scalars().all()
    assert len(content_areas) == 3
    assert set(ca.content_area_id for ca in content_areas) == {3, 4, 5}


@pytest.mark.asyncio
async def test_update_podcast_frequency_updates_schedules(test_db, admin_user, sample_podcast):
    """Should update scheduled_tasks when episode_frequency changes"""
    from app.api.v1.admin.podcasts import update_podcast

    request = PodcastAdminUpdateRequest(episode_frequency="weekly")

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        await update_podcast(
            podcast_id=sample_podcast.podcast_id,
            request=request,
            admin=admin_user,
            session=test_db,
        )

        # Verify old schedules deleted and new ones created
        mock_instance.create_episode_schedules.assert_called_once_with(
            podcast_id=sample_podcast.podcast_id,
            episode_frequency="weekly",
            publication_schedule=None,
        )


@pytest.mark.asyncio
async def test_update_podcast_manual_frequency_deletes_schedules(
    test_db, admin_user, sample_podcast
):
    """Should delete schedules when changing to manual frequency"""
    from app.api.v1.admin.podcasts import update_podcast

    # Create a scheduled task for the podcast
    task = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 9 * * *",
        payload_template={"podcast_id": str(sample_podcast.podcast_id)},
        is_active=True,
    )
    test_db.add(task)
    await test_db.commit()

    request = PodcastAdminUpdateRequest(episode_frequency="manual")

    await update_podcast(
        podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
    )

    # Verify task deleted
    task_result = await test_db.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload_template["podcast_id"].astext
            == str(sample_podcast.podcast_id),
        )
    )
    tasks = task_result.scalars().all()
    assert len(tasks) == 0


@pytest.mark.asyncio
async def test_update_podcast_creates_audit_log(test_db, admin_user, sample_podcast):
    """Should create audit log for updates"""
    from app.api.v1.admin.podcasts import update_podcast

    request = PodcastAdminUpdateRequest(title="Audit Update Test")

    await update_podcast(
        podcast_id=sample_podcast.podcast_id, request=request, admin=admin_user, session=test_db
    )

    # Verify audit log
    audit_result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "update_podcast",
            AuditLog.resource_id == sample_podcast.podcast_id,
            AuditLog.user_id == admin_user.id,
        )
    )
    audit_log = audit_result.scalar_one()
    assert audit_log.success == 1
    assert "title" in audit_log.action_details["changes"]


# ============================================================================
# DELETE PODCAST TESTS (3 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_delete_podcast_archives_not_hard_delete(test_db, admin_user, sample_podcast):
    """Should set archived_at instead of deleting"""
    from app.api.v1.admin.podcasts import delete_podcast

    result = await delete_podcast(
        podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
    )

    assert result.success is True
    assert result.archived == 1

    # Verify podcast still exists but archived
    db_result = await test_db.execute(
        select(Podcast).where(Podcast.podcast_id == sample_podcast.podcast_id)
    )
    podcast = db_result.scalar_one()
    assert podcast.archived_at is not None


@pytest.mark.asyncio
async def test_delete_podcast_removes_schedules(test_db, admin_user, sample_podcast):
    """Should delete associated scheduled_tasks"""
    from app.api.v1.admin.podcasts import delete_podcast

    # Create scheduled tasks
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

    await delete_podcast(
        podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
    )

    # Verify tasks deleted
    task_result = await test_db.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload_template["podcast_id"].astext
            == str(sample_podcast.podcast_id),
        )
    )
    tasks = task_result.scalars().all()
    assert len(tasks) == 0


@pytest.mark.asyncio
async def test_delete_podcast_creates_audit_log(test_db, admin_user, sample_podcast):
    """Should log deletion in audit_logs"""
    from app.api.v1.admin.podcasts import delete_podcast

    await delete_podcast(
        podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
    )

    # Verify audit log
    audit_result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "delete_podcast",
            AuditLog.resource_id == sample_podcast.podcast_id,
        )
    )
    audit_log = audit_result.scalar_one()
    assert audit_log.user_id == admin_user.id
    assert audit_log.success == 1
    assert audit_log.action_details["title"] == sample_podcast.title


# ============================================================================
# DUPLICATE PODCAST TESTS (4 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_duplicate_podcast_creates_copy(test_db, admin_user, sample_podcast):
    """Should create podcast copy with new ID"""
    from app.api.v1.admin.podcasts import duplicate_podcast

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        result = await duplicate_podcast(
            podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
        )

        assert result.podcast_id != sample_podcast.podcast_id
        assert result.title == f"{sample_podcast.title} (Copy)"
        assert result.description == sample_podcast.description
        assert result.language_code == sample_podcast.language_code


@pytest.mark.asyncio
async def test_duplicate_podcast_copies_content_areas(test_db, admin_user, sample_podcast):
    """Should copy all content area relations"""
    from app.api.v1.admin.podcasts import duplicate_podcast

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance

        result = await duplicate_podcast(
            podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
        )

        # Verify content areas copied
        ca_result = await test_db.execute(
            select(PodcastContentArea).where(PodcastContentArea.podcast_id == result.podcast_id)
        )
        content_areas = ca_result.scalars().all()
        assert len(content_areas) == 2  # Same as original


@pytest.mark.asyncio
async def test_duplicate_podcast_copies_rss_sources(test_db, admin_user, sample_podcast):
    """Should copy all RSS source relations"""
    from app.api.v1.admin.podcasts import duplicate_podcast

    # Add RSS sources to original
    rss1 = PodcastRssSource(podcast_id=sample_podcast.podcast_id, rss_id=1)
    rss2 = PodcastRssSource(podcast_id=sample_podcast.podcast_id, rss_id=2)
    test_db.add_all([rss1, rss2])
    await test_db.commit()

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance

        result = await duplicate_podcast(
            podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
        )

        # Verify RSS sources copied
        rss_result = await test_db.execute(
            select(PodcastRssSource).where(PodcastRssSource.podcast_id == result.podcast_id)
        )
        rss_sources = rss_result.scalars().all()
        assert len(rss_sources) == 2


@pytest.mark.asyncio
async def test_duplicate_podcast_creates_schedules(test_db, admin_user, sample_podcast):
    """Should create new scheduled_tasks for duplicate"""
    from app.api.v1.admin.podcasts import duplicate_podcast

    with patch("app.api.v1.admin.podcasts.EpisodeSchedulingService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        mock_instance.create_episode_schedules = AsyncMock()

        result = await duplicate_podcast(
            podcast_id=sample_podcast.podcast_id, admin=admin_user, session=test_db
        )

        # Verify scheduling service called for duplicate
        mock_instance.create_episode_schedules.assert_called_once_with(
            podcast_id=result.podcast_id,
            episode_frequency=sample_podcast.episode_frequency,
            publication_schedule=sample_podcast.publication_schedule,
        )


# ============================================================================
# BULK OPERATIONS TESTS (4 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_bulk_delete_archives_multiple_podcasts(
    test_db, admin_user, sample_podcast, sample_podcast_2
):
    """Should archive multiple podcasts at once"""
    from app.api.v1.admin.podcasts import bulk_delete_podcasts

    ids = f"{sample_podcast.podcast_id},{sample_podcast_2.podcast_id}"

    result = await bulk_delete_podcasts(ids=ids, admin=admin_user, session=test_db)

    assert result.success is True
    assert result.archived == 2

    # Verify both podcasts archived
    db_result = await test_db.execute(
        select(Podcast).where(
            Podcast.podcast_id.in_([sample_podcast.podcast_id, sample_podcast_2.podcast_id])
        )
    )
    podcasts = db_result.scalars().all()
    assert all(p.archived_at is not None for p in podcasts)


@pytest.mark.asyncio
async def test_bulk_delete_creates_audit_logs(
    test_db, admin_user, sample_podcast, sample_podcast_2
):
    """Should create audit log for each podcast"""
    from app.api.v1.admin.podcasts import bulk_delete_podcasts

    ids = f"{sample_podcast.podcast_id},{sample_podcast_2.podcast_id}"

    await bulk_delete_podcasts(ids=ids, admin=admin_user, session=test_db)

    # Verify audit logs created for both
    audit_result = await test_db.execute(
        select(AuditLog).where(
            AuditLog.action_type == "bulk_delete_podcast",
            AuditLog.user_id == admin_user.id,
        )
    )
    audit_logs = audit_result.scalars().all()
    assert len(audit_logs) == 2


@pytest.mark.asyncio
async def test_bulk_update_status(test_db, admin_user, sample_podcast, sample_podcast_2):
    """Should update status for multiple podcasts"""
    from app.api.v1.admin.podcasts import bulk_update_podcasts

    request = BulkUpdateRequest(
        ids=[sample_podcast.podcast_id, sample_podcast_2.podcast_id], status="archived"
    )

    result = await bulk_update_podcasts(request=request, admin=admin_user, session=test_db)

    assert result.success is True
    assert result.updated == 2

    # Verify status updated
    db_result = await test_db.execute(
        select(Podcast).where(
            Podcast.podcast_id.in_([sample_podcast.podcast_id, sample_podcast_2.podcast_id])
        )
    )
    podcasts = db_result.scalars().all()
    assert all(p.status == "archived" for p in podcasts)


@pytest.mark.asyncio
async def test_bulk_operations_invalid_ids_format(test_db, admin_user):
    """Should reject invalid ID format"""
    from app.api.v1.admin.podcasts import bulk_delete_podcasts

    with pytest.raises(HTTPException) as exc_info:
        await bulk_delete_podcasts(ids="abc,def", admin=admin_user, session=test_db)

    assert exc_info.value.status_code == 400
    assert "Invalid podcast IDs format" in str(exc_info.value.detail)


# ============================================================================
# LIST AND GET TESTS (3 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_list_podcasts_pagination(
    test_db, admin_user, sample_podcast, sample_podcast_2, sample_podcast_3
):
    """Should paginate results correctly"""
    from app.api.v1.admin.podcasts import list_podcasts

    # Get first page
    result = await list_podcasts(page=1, limit=2, session=test_db)

    assert len(result["items"]) == 2
    assert result["total"] == 3

    # Get second page
    result_page2 = await list_podcasts(page=2, limit=2, session=test_db)

    assert len(result_page2["items"]) == 1
    assert result_page2["total"] == 3


@pytest.mark.asyncio
async def test_list_podcasts_sorting(test_db, sample_podcast, sample_podcast_2):
    """Should sort by specified field and order"""
    from app.api.v1.admin.podcasts import list_podcasts

    # Sort by title ascending
    result_asc = await list_podcasts(
        page=1, limit=10, sort_field="title", sort_order="ASC", session=test_db
    )

    titles_asc = [item.title for item in result_asc["items"]]
    assert titles_asc == sorted(titles_asc)

    # Sort by title descending
    result_desc = await list_podcasts(
        page=1, limit=10, sort_field="title", sort_order="DESC", session=test_db
    )

    titles_desc = [item.title for item in result_desc["items"]]
    assert titles_desc == sorted(titles_desc, reverse=True)


@pytest.mark.asyncio
async def test_get_podcast_returns_404_for_nonexistent(test_db):
    """Should return 404 for non-existent podcast"""
    from app.api.v1.admin.podcasts import get_podcast

    with pytest.raises(HTTPException) as exc_info:
        await get_podcast(podcast_id=9999, session=test_db)

    assert exc_info.value.status_code == 404
    assert "Podcast 9999 not found" in str(exc_info.value.detail)
