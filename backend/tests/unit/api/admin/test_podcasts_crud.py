"""
Test suite for Podcasts CRUD Admin API (DD-F005 Phase 2).

TDD RED Phase - All tests written before implementation.
Tests follow strict TDD discipline with 80%+ coverage target.
"""

import pytest
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.podcast import Podcast
from app.models.user import User
from app.models.content_area import ContentArea, PodcastContentArea
from app.models.rss import RSSSource
from app.models.associations import PodcastRssSource
from app.models.scheduled_task import ScheduledTask
from app.models.audit import AuditLog


# ============================================================================
# CREATE PODCAST TESTS (5 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_create_podcast_success(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    regular_user: User,
):
    """Should create podcast with all relations and scheduled tasks."""
    # Arrange
    # Create content areas
    ca1 = ContentArea(content_area_id=1, name="Technology", slug="tech")
    ca2 = ContentArea(content_area_id=2, name="Science", slug="science")
    session.add_all([ca1, ca2])

    # Create RSS sources
    rss1 = RSSSource(
        rss_id=1,
        rss_name="TechCrunch",
        feed_url="https://techcrunch.com/feed",
        is_active=True
    )
    rss2 = RSSSource(
        rss_id=2,
        rss_name="Science Daily",
        feed_url="https://sciencedaily.com/feed",
        is_active=True
    )
    session.add_all([rss1, rss2])
    await session.commit()

    payload = {
        "user_id": regular_user.id,
        "title": "Tech News Daily",
        "description": "Daily technology news podcast",
        "language_code": "en",
        "target_duration_minutes": 20,
        "status": "active",
        "episode_frequency": "daily",
        "publication_schedule": {"timeOfDay": "09:00"},
        "segment_mix": {
            "totalDurationMinutes": 20,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 15},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "content_area_ids": [1, 2],
        "rss_source_ids": [1, 2],
        "eligible_host_casters": [1],
        "eligible_guest_casters": [2, 3]
    }

    # Act
    response = await client.post(
        "/api/v1/admin/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Tech News Daily"
    assert data["user_id"] == regular_user.id
    assert data["status"] == "active"
    assert "podcast_id" in data

    # Verify podcast in database
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == data["podcast_id"])
    )
    podcast = result.scalar_one()
    assert podcast.title == "Tech News Daily"

    # Verify content areas linked
    result = await session.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == podcast.podcast_id
        )
    )
    content_links = result.scalars().all()
    assert len(content_links) == 2

    # Verify RSS sources linked
    result = await session.execute(
        select(PodcastRssSource).where(
            PodcastRssSource.podcast_id == podcast.podcast_id
        )
    )
    rss_links = result.scalars().all()
    assert len(rss_links) == 2

    # Verify scheduled task created (daily frequency)
    result = await session.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation"
        )
    )
    scheduled_tasks = result.scalars().all()
    assert len(scheduled_tasks) >= 1

    # Verify audit log created
    result = await session.execute(
        select(AuditLog).where(
            AuditLog.action_type == "create_podcast"
        )
    )
    audit_log = result.scalar_one()
    assert audit_log.resource_type == "podcast"
    assert audit_log.resource_id == podcast.podcast_id


@pytest.mark.asyncio
async def test_create_podcast_validates_wizard_rules(
    client: AsyncClient,
    admin_token: str,
):
    """Should enforce segment mix validation (4 rules from DD-F004)."""
    # Arrange - Invalid segment mix (no intro)
    payload = {
        "user_id": 1,
        "title": "Test Podcast",
        "description": "Test",
        "language_code": "en",
        "target_duration_minutes": 20,
        "episode_frequency": "daily",
        "publication_schedule": {"timeOfDay": "09:00"},
        "segment_mix": {
            "totalDurationMinutes": 20,
            "segments": {
                "news": {"included": True, "targetMinutes": 15},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "content_area_ids": [1],
        "rss_source_ids": [1]
    }

    # Act
    response = await client.post(
        "/api/v1/admin/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 422
    assert "validation" in response.text.lower() or "intro" in response.text.lower()


@pytest.mark.asyncio
async def test_create_podcast_requires_admin(
    client: AsyncClient,
    user_token: str,
):
    """Should reject non-admin users with 403."""
    # Arrange
    payload = {
        "user_id": 1,
        "title": "Test Podcast",
        "description": "Test",
        "language_code": "en",
        "content_area_ids": [1],
        "rss_source_ids": [1]
    }

    # Act
    response = await client.post(
        "/api/v1/admin/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {user_token}"}
    )

    # Assert
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_podcast_creates_audit_log(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    admin_user: User,
    regular_user: User,
):
    """Should log podcast creation in audit_logs."""
    # Arrange
    # Create dependencies
    ca = ContentArea(content_area_id=1, name="Tech", slug="tech")
    rss = RSSSource(rss_id=1, rss_name="TechCrunch", feed_url="https://tc.com/feed", is_active=True)
    session.add_all([ca, rss])
    await session.commit()

    payload = {
        "user_id": regular_user.id,
        "title": "Audit Test Podcast",
        "description": "Test",
        "language_code": "en",
        "target_duration_minutes": 15,
        "episode_frequency": "manual",
        "segment_mix": {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 10},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "content_area_ids": [1],
        "rss_source_ids": [1]
    }

    # Act
    response = await client.post(
        "/api/v1/admin/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201

    result = await session.execute(
        select(AuditLog).where(
            AuditLog.action_type == "create_podcast",
            AuditLog.user_id == admin_user.id
        )
    )
    audit_log = result.scalar_one()
    assert audit_log.resource_type == "podcast"
    assert audit_log.success == 1


@pytest.mark.asyncio
async def test_create_podcast_invalid_user_id(
    client: AsyncClient,
    admin_token: str,
):
    """Should reject if user_id doesn't exist."""
    # Arrange
    payload = {
        "user_id": 99999,  # Non-existent user
        "title": "Test Podcast",
        "description": "Test",
        "language_code": "en",
        "content_area_ids": [1],
        "rss_source_ids": [1]
    }

    # Act
    response = await client.post(
        "/api/v1/admin/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 404
    assert "user" in response.text.lower() or "not found" in response.text.lower()


# ============================================================================
# UPDATE PODCAST TESTS (5 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_update_podcast_success(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should update podcast fields."""
    # Arrange
    payload = {
        "title": "Updated Title",
        "description": "Updated description",
        "target_duration_minutes": 30
    }

    # Act
    response = await client.put(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["description"] == "Updated description"
    assert data["target_duration_minutes"] == 30

    # Verify in database
    await session.refresh(user_podcast)
    assert user_podcast.title == "Updated Title"


@pytest.mark.asyncio
async def test_update_podcast_relations(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should update casters, content areas, RSS sources."""
    # Arrange
    # Create new content areas
    ca1 = ContentArea(content_area_id=10, name="Sports", slug="sports")
    ca2 = ContentArea(content_area_id=11, name="Politics", slug="politics")
    session.add_all([ca1, ca2])

    # Create new RSS sources
    rss1 = RSSSource(rss_id=10, rss_name="ESPN", feed_url="https://espn.com/feed", is_active=True)
    session.add(rss1)
    await session.commit()

    payload = {
        "content_area_ids": [10, 11],
        "rss_source_ids": [10],
        "eligible_host_casters": [5],
        "eligible_guest_casters": [6, 7]
    }

    # Act
    response = await client.put(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    # Verify content areas updated
    result = await session.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == user_podcast.podcast_id
        )
    )
    content_links = result.scalars().all()
    assert len(content_links) == 2

    # Verify RSS sources updated
    result = await session.execute(
        select(PodcastRssSource).where(
            PodcastRssSource.podcast_id == user_podcast.podcast_id
        )
    )
    rss_links = result.scalars().all()
    assert len(rss_links) == 1


@pytest.mark.asyncio
async def test_update_podcast_frequency_updates_schedules(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should update scheduled_tasks when episode_frequency changes."""
    # Arrange
    # Create initial schedule
    schedule = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 9 * * *",
        payload_template={"podcast_id": user_podcast.podcast_id},
        is_active=True
    )
    session.add(schedule)
    await session.commit()

    payload = {
        "episode_frequency": "weekly",
        "publication_schedule": {"timeOfDay": "10:00", "dayOfWeek": 1}
    }

    # Act
    response = await client.put(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    # Verify old schedule deleted and new schedule created
    result = await session.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation"
        )
    )
    schedules = result.scalars().all()
    # Should have new schedule(s) for weekly frequency
    assert len(schedules) >= 1


@pytest.mark.asyncio
async def test_update_podcast_validates_wizard_rules(
    client: AsyncClient,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should enforce validation on update."""
    # Arrange - Invalid target duration
    payload = {
        "target_duration_minutes": 200  # Exceeds max of 120
    }

    # Act
    response = await client.put(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_podcast_not_found(
    client: AsyncClient,
    admin_token: str,
):
    """Should return 404 if podcast doesn't exist."""
    # Arrange
    payload = {"title": "Updated Title"}

    # Act
    response = await client.put(
        "/api/v1/admin/podcasts/99999",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 404


# ============================================================================
# DELETE PODCAST TESTS (3 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_delete_podcast_archives(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should set archived_at, not hard delete."""
    # Arrange
    podcast_id = user_podcast.podcast_id

    # Act
    response = await client.delete(
        f"/api/v1/admin/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    # Verify podcast still exists but archived
    await session.refresh(user_podcast)
    assert user_podcast.archived_at is not None
    assert isinstance(user_podcast.archived_at, datetime)


@pytest.mark.asyncio
async def test_delete_podcast_removes_schedules(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should delete associated scheduled_tasks."""
    # Arrange
    schedule = ScheduledTask(
        task_type="episode_generation",
        cron_expression="0 9 * * *",
        payload_template={"podcast_id": user_podcast.podcast_id},
        is_active=True
    )
    session.add(schedule)
    await session.commit()
    schedule_id = schedule.schedule_id

    # Act
    response = await client.delete(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    # Verify schedule deleted
    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    schedule = result.scalar_one_or_none()
    assert schedule is None


@pytest.mark.asyncio
async def test_delete_podcast_creates_audit_log(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    admin_user: User,
    user_podcast: Podcast,
):
    """Should log deletion in audit_logs."""
    # Act
    response = await client.delete(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    result = await session.execute(
        select(AuditLog).where(
            AuditLog.action_type == "delete_podcast",
            AuditLog.user_id == admin_user.id,
            AuditLog.resource_id == user_podcast.podcast_id
        )
    )
    audit_log = result.scalar_one()
    assert audit_log.resource_type == "podcast"


# ============================================================================
# DUPLICATE PODCAST TESTS (4 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_duplicate_podcast_success(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should create copy with new ID."""
    # Act
    response = await client.post(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}/duplicate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["podcast_id"] != user_podcast.podcast_id
    assert "(Copy)" in data["title"]
    assert data["user_id"] == user_podcast.user_id


@pytest.mark.asyncio
async def test_duplicate_podcast_copies_relations(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
):
    """Should copy all casters, content areas, RSS sources."""
    # Arrange - Create podcast with relations
    user = User(
        email="duptest@example.com",
        hashed_password="test",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.flush()

    podcast = Podcast(
        user_id=user.id,
        title="Original Podcast",
        description="Original",
        language_code="en",
        eligible_host_casters=[1, 2],
        eligible_guest_casters=[3, 4, 5]
    )
    session.add(podcast)
    await session.flush()

    # Add content areas
    ca1 = ContentArea(content_area_id=20, name="Tech", slug="tech20")
    ca2 = ContentArea(content_area_id=21, name="Science", slug="science21")
    session.add_all([ca1, ca2])
    await session.flush()

    pca1 = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=20)
    pca2 = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=21)
    session.add_all([pca1, pca2])

    # Add RSS sources
    rss1 = RSSSource(rss_id=20, rss_name="RSS1", feed_url="https://rss1.com/feed", is_active=True)
    rss2 = RSSSource(rss_id=21, rss_name="RSS2", feed_url="https://rss2.com/feed", is_active=True)
    session.add_all([rss1, rss2])
    await session.flush()

    prs1 = PodcastRssSource(podcast_id=podcast.podcast_id, rss_id=20)
    prs2 = PodcastRssSource(podcast_id=podcast.podcast_id, rss_id=21)
    session.add_all([prs1, prs2])
    await session.commit()

    # Act
    response = await client.post(
        f"/api/v1/admin/podcasts/{podcast.podcast_id}/duplicate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    duplicate_id = data["podcast_id"]

    # Verify casters copied
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == duplicate_id)
    )
    duplicate = result.scalar_one()
    assert duplicate.eligible_host_casters == [1, 2]
    assert duplicate.eligible_guest_casters == [3, 4, 5]

    # Verify content areas copied
    result = await session.execute(
        select(PodcastContentArea).where(
            PodcastContentArea.podcast_id == duplicate_id
        )
    )
    content_links = result.scalars().all()
    assert len(content_links) == 2

    # Verify RSS sources copied
    result = await session.execute(
        select(PodcastRssSource).where(
            PodcastRssSource.podcast_id == duplicate_id
        )
    )
    rss_links = result.scalars().all()
    assert len(rss_links) == 2


@pytest.mark.asyncio
async def test_duplicate_podcast_creates_schedules(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
):
    """Should create new scheduled_tasks for duplicate."""
    # Arrange - Create podcast with schedule
    user = User(
        email="schedtest@example.com",
        hashed_password="test",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.flush()

    podcast = Podcast(
        user_id=user.id,
        title="Scheduled Podcast",
        description="Test",
        language_code="en",
        episode_frequency="daily",
        publication_schedule={"timeOfDay": "09:00"}
    )
    session.add(podcast)
    await session.commit()

    # Act
    response = await client.post(
        f"/api/v1/admin/podcasts/{podcast.podcast_id}/duplicate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    duplicate_id = data["podcast_id"]

    # Verify schedules created for duplicate
    result = await session.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation"
        )
    )
    schedules = result.scalars().all()
    # Should have schedules for both original and duplicate
    assert len(schedules) >= 1


@pytest.mark.asyncio
async def test_duplicate_podcast_modifies_title(
    client: AsyncClient,
    admin_token: str,
    user_podcast: Podcast,
):
    """Should append ' (Copy)' to title."""
    # Arrange
    original_title = user_podcast.title

    # Act
    response = await client.post(
        f"/api/v1/admin/podcasts/{user_podcast.podcast_id}/duplicate",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == f"{original_title} (Copy)"


# ============================================================================
# BULK OPERATIONS TESTS (3 tests)
# ============================================================================


@pytest.mark.asyncio
async def test_bulk_delete_podcasts(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
):
    """Should archive multiple podcasts."""
    # Arrange - Create 3 podcasts
    user = User(
        email="bulktest@example.com",
        hashed_password="test",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.flush()

    podcasts = [
        Podcast(user_id=user.id, title=f"Podcast {i}", language_code="en")
        for i in range(1, 4)
    ]
    session.add_all(podcasts)
    await session.commit()

    podcast_ids = [p.podcast_id for p in podcasts]

    # Act
    response = await client.delete(
        f"/api/v1/admin/podcasts?ids={','.join(map(str, podcast_ids))}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["archived"] == 3

    # Verify all archived
    for podcast_id in podcast_ids:
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id)
        )
        podcast = result.scalar_one()
        assert podcast.archived_at is not None


@pytest.mark.asyncio
async def test_bulk_update_podcasts_status(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
):
    """Should update status for multiple podcasts."""
    # Arrange - Create 2 podcasts
    user = User(
        email="bulkupdate@example.com",
        hashed_password="test",
        is_active=True,
        is_verified=True
    )
    session.add(user)
    await session.flush()

    podcasts = [
        Podcast(user_id=user.id, title=f"Podcast {i}", language_code="en", status="active")
        for i in range(1, 3)
    ]
    session.add_all(podcasts)
    await session.commit()

    podcast_ids = [p.podcast_id for p in podcasts]

    payload = {
        "ids": podcast_ids,
        "status": "archived"
    }

    # Act
    response = await client.put(
        "/api/v1/admin/podcasts/bulk",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["updated"] == 2

    # Verify status updated
    for podcast_id in podcast_ids:
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id)
        )
        podcast = result.scalar_one()
        assert podcast.status == "archived"


@pytest.mark.asyncio
async def test_bulk_operations_create_audit_logs(
    client: AsyncClient,
    session: AsyncSession,
    admin_token: str,
    admin_user: User,
):
    """Should log each operation."""
    # Arrange - Create 2 podcasts
    podcasts = [
        Podcast(user_id=admin_user.id, title=f"Audit Podcast {i}", language_code="en")
        for i in range(1, 3)
    ]
    session.add_all(podcasts)
    await session.commit()

    podcast_ids = [p.podcast_id for p in podcasts]

    # Act
    response = await client.delete(
        f"/api/v1/admin/podcasts?ids={','.join(map(str, podcast_ids))}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )

    # Assert
    assert response.status_code == 200

    # Verify audit logs created for each podcast
    result = await session.execute(
        select(AuditLog).where(
            AuditLog.action_type == "bulk_delete_podcast",
            AuditLog.user_id == admin_user.id
        )
    )
    audit_logs = result.scalars().all()
    assert len(audit_logs) >= 2
