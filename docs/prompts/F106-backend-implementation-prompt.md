# Implementation Prompt: F106 - Scheduled Episode Visibility (Backend)

**Feature ID**: F106
**Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
**Target Agent**: Backend Implementation Agent
**Created**: 2026-01-06
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

**Use Specialized Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

**Contract-Driven TDD Requirements**:
- Test strategy → Scaffolding → Implementation
- 80%+ code coverage requirement
- Security best practices (OWASP Top 10)
- Performance optimization (N+1 query prevention)

---

## Mission

You are implementing the **backend** portion of F106 - Scheduled Episode Visibility. This feature:

1. Uses the existing but unused `published_date` field to control episode visibility
2. Renames `published_at` → `public_published_date` (breaking change)
3. Adds visibility filtering to episode queries
4. Defers notifications for scheduled episodes

---

## Required Reading

**BEFORE STARTING, read these documents completely**:

1. **Design Document**: `docs/design/DD-F106-Scheduled-Episode-Visibility.md` (complete specification)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. **Database Schema**: `docs/db_datamodel.md` (episodes table)

---

## Implementation Tasks

### Task 1: Database Migration

**Create Migration File**: `backend/alembic/versions/2026_01_06_1000_f106_scheduled_visibility.py`

**Migration Must**:
1. Rename column `published_at` → `public_published_date`
2. Rename constraint `check_published_at_requires_public` → `check_public_published_date_requires_public`
3. Drop old indexes using `published_at`
4. Create new indexes using `public_published_date`
5. Add index on `published_date` for visibility filtering
6. Add composite index `(podcast_id, published_date)` for user queries
7. Include complete `downgrade()` function for rollback

**SQL Reference** (from design doc):
```sql
-- upgrade
ALTER TABLE episodes RENAME COLUMN published_at TO public_published_date;
ALTER TABLE episodes RENAME CONSTRAINT check_published_at_requires_public
    TO check_public_published_date_requires_public;
-- ... see design doc Section 2.1 for full SQL
```

**Testing**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic current

# Test rollback
alembic downgrade -1
alembic upgrade head
```

---

### Task 2: Update Episode Model

**File**: `backend/app/models/episode.py`

**Changes**:
1. Rename `published_at` field to `public_published_date`
2. Add/verify docstring for `published_date` explaining F106 usage

**Expected Model**:
```python
class Episode(Base):
    # ... existing fields ...

    # F106: Visibility time - episodes visible when NOW() >= published_date
    published_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    # F025: Public publish time (renamed from published_at)
    public_published_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
```

---

### Task 3: Update Pydantic Schemas

**File**: `backend/app/schemas/episode.py`

**Changes**:
1. Update all episode response schemas to use `public_published_date` instead of `published_at`
2. Ensure `published_date` is included in responses

**Schemas to Update**:
- `EpisodeResponse`
- `EpisodeDetailResponse`
- `EpisodeListResponse`
- `PublicEpisodeResponse`
- Any other schema returning episode data

**Example**:
```python
class EpisodeResponse(BaseModel):
    episode_id: int
    podcast_id: int
    title: str | None
    status: str
    is_public: bool
    published_date: datetime | None = None  # F106: Visibility time
    public_published_date: datetime | None = None  # F025: Renamed from published_at
    created_date: datetime
    completed_date: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
```

---

### Task 4: Update Episode Service

**File**: `backend/app/services/episode_service.py`

**Changes**:

#### 4.1 Update `create_episode()` signature
```python
async def create_episode(
    self,
    podcast_id: int,
    title: str | None = None,
    description: str | None = None,
    published_date: datetime | None = None,  # F106: NEW PARAMETER
) -> Episode:
    """
    Create a new episode.

    Args:
        podcast_id: Podcast ID
        title: Optional episode title
        description: Optional episode description
        published_date: F106 - When episode becomes visible.
                       NULL = immediate visibility (set to NOW()).
                       For scheduled episodes, set to scheduled launch time.
    """
    next_number = await self._get_next_episode_number(podcast_id)

    episode = Episode(
        podcast_id=podcast_id,
        episode_number=next_number,
        title=title,
        description=description,
        status=EpisodeStatus.PENDING.value,
        created_date=datetime.now(UTC),
        updated_at=datetime.now(UTC),
        published_date=published_date if published_date else datetime.now(UTC),
    )

    self.session.add(episode)
    await self.session.flush()
    return episode
```

#### 4.2 Update `trigger_episode_generation()` signature
```python
async def trigger_episode_generation(
    self,
    podcast_id: int,
    published_date: datetime | None = None,  # F106: NEW PARAMETER
) -> dict:
    """
    Trigger asynchronous episode generation.

    Args:
        podcast_id: Podcast ID to generate episode for
        published_date: F106 - Optional scheduled visibility time
    """
    # ... existing validation logic ...

    # Create episode with published_date
    episode = await self.create_episode(
        podcast_id=podcast_id,
        published_date=published_date,
    )

    # ... rest of logic ...
```

#### 4.3 Add visibility filter to episode queries

Update these methods to filter by `published_date`:
- `get_recent_episodes()`
- `get_all_episodes_filtered()`
- `list_episodes()` (if exists)
- Any other user-facing episode query

**Pattern**:
```python
from sqlalchemy import or_

async def get_episodes_for_user(
    self,
    podcast_id: int,
    include_future: bool = False,  # Admin override
) -> list[Episode]:
    query = select(Episode).where(
        Episode.podcast_id == podcast_id,
        Episode.is_active == True,
    )

    # F106: Apply visibility filter for non-admin
    if not include_future:
        query = query.where(
            or_(
                Episode.published_date.is_(None),
                Episode.published_date <= datetime.now(UTC)
            )
        )

    query = query.order_by(Episode.published_date.desc().nullsfirst())
    result = await self.session.execute(query)
    return list(result.scalars().all())
```

---

### Task 5: Update Episode Tasks

**File**: `backend/app/tasks/episode_tasks.py`

**Changes**:

#### 5.1 Update `scheduled_episode_creation_task`

```python
from datetime import time
from zoneinfo import ZoneInfo

@register_task("scheduled_episode_creation")
async def scheduled_episode_creation_task(payload: dict) -> dict[str, Any]:
    podcast_id = payload.get("podcast_id")
    schedule_id = payload.get("schedule_id")
    scheduled_time = payload.get("scheduled_time")  # "HH:MM" format
    user_timezone = payload.get("user_timezone", "UTC")

    # F106: Calculate published_date from scheduled_time
    published_date = None
    if scheduled_time:
        published_date = _calculate_published_date(scheduled_time, user_timezone)

    # ... existing validation logic ...

    # Pass published_date to episode creation
    result = await episode_service.trigger_episode_generation(
        podcast_id,
        published_date=published_date,  # F106
    )

    return result


def _calculate_published_date(scheduled_time: str, user_timezone: str) -> datetime:
    """
    Calculate full datetime for published_date from scheduled_time and timezone.

    Args:
        scheduled_time: "HH:MM" format (e.g., "09:00")
        user_timezone: IANA timezone (e.g., "America/New_York")

    Returns:
        UTC datetime for the scheduled publication time (today)

    Example:
        >>> _calculate_published_date("09:00", "America/New_York")
        datetime(2026, 1, 6, 14, 0, 0, tzinfo=UTC)  # 09:00 EST = 14:00 UTC
    """
    try:
        hour, minute = map(int, scheduled_time.split(":"))
        tz = ZoneInfo(user_timezone)
        today = datetime.now(tz).date()
        local_dt = datetime.combine(today, time(hour, minute), tzinfo=tz)
        return local_dt.astimezone(ZoneInfo("UTC"))
    except Exception as e:
        logger.warning(
            "published_date_calculation_failed",
            scheduled_time=scheduled_time,
            user_timezone=user_timezone,
            error=str(e),
        )
        return datetime.now(UTC)
```

---

### Task 6: Defer Notifications

**File**: `backend/app/tasks/audio_tasks.py`

**Find the notification logic** (around line 315-350) and update:

```python
async def _handle_episode_completion(episode_id: int, session: AsyncSession):
    """Handle episode completion: notify or defer notification."""
    from app.models import Episode, Podcast
    from app.models.associations import UserPodcast

    episode = await session.get(Episode, episode_id)
    if not episode:
        return

    # Get podcast owner
    result = await session.execute(
        select(UserPodcast.user_id).where(
            UserPodcast.podcast_id == episode.podcast_id,
            UserPodcast.role == "owner"
        )
    )
    user_id = result.scalar_one_or_none()

    if not user_id:
        logger.warning("episode_completion_no_owner", episode_id=episode_id)
        return

    now = datetime.now(UTC)

    # F106: Check if notification should be deferred
    if episode.published_date and episode.published_date > now:
        # Defer notification until published_date
        from app.services.task_queue_service import TaskQueueService

        task_queue_service = TaskQueueService(session)
        await task_queue_service.enqueue(
            task_type="send_episode_notification",
            payload={
                "episode_id": episode_id,
                "user_id": user_id,
                "podcast_id": episode.podcast_id,
            },
            scheduled_at=episode.published_date,  # Deferred execution
        )
        logger.info(
            "episode_notification_deferred",
            episode_id=episode_id,
            user_id=user_id,
            scheduled_for=episode.published_date.isoformat(),
        )
    else:
        # Send notification immediately
        await notify_episode_completed(episode_id, session)
```

---

### Task 7: Create Notification Task

**File**: `backend/app/tasks/notification_tasks.py` (NEW FILE)

```python
"""
Notification Tasks

F106: Deferred notification tasks for scheduled episodes.
"""

from datetime import UTC, datetime
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models import Episode
from app.services.episode_notification_service import EpisodeNotificationService
from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)


@register_task("send_episode_notification")
async def send_episode_notification_task(payload: dict) -> dict[str, Any]:
    """
    Send episode notification (in-app + email).

    F106: This task is queued with scheduled_at for deferred execution.

    Payload:
        episode_id (int): Episode to notify about
        user_id (int): User to notify
        podcast_id (int): Podcast ID for context
    """
    episode_id = payload.get("episode_id")
    user_id = payload.get("user_id")
    podcast_id = payload.get("podcast_id")

    if not all([episode_id, user_id]):
        raise ValueError("episode_id and user_id are required")

    async with async_session_maker() as session:
        episode = await session.get(Episode, episode_id)

        if not episode:
            logger.warning(
                "notification_episode_not_found",
                episode_id=episode_id,
            )
            return {"status": "error", "message": "Episode not found"}

        if episode.status != "completed":
            logger.warning(
                "notification_episode_not_completed",
                episode_id=episode_id,
                status=episode.status,
            )
            return {"status": "skipped", "message": "Episode not completed"}

        # Send notification
        notification_service = EpisodeNotificationService(session)
        await notification_service.notify_episode_completed(
            episode_id=episode_id,
            user_id=user_id,
        )

        logger.info(
            "episode_notification_sent",
            episode_id=episode_id,
            user_id=user_id,
        )

        return {
            "status": "success",
            "episode_id": episode_id,
            "user_id": user_id,
            "sent_at": datetime.now(UTC).isoformat(),
        }
```

**Register the task** in `backend/app/tasks/__init__.py`:
```python
from app.tasks.notification_tasks import send_episode_notification_task  # noqa: F401
```

---

### Task 8: Update API Endpoints

Update any API endpoints that return episode data to use the new field names.

**Files to check**:
- `backend/app/api/v1/episodes.py`
- `backend/app/api/v1/podcasts.py`
- `backend/app/api/v1/public_podcasts.py`
- `backend/app/api/admin/episodes.py`

**Changes needed**:
- Update response models to use updated schemas
- Admin endpoints should pass `include_future=True` to see all episodes

---

### Task 9: Update Documentation

**File**: `docs/db_datamodel.md`

Update the episodes table documentation:
1. Update `published_date` description for F106 usage
2. Rename `published_at` → `public_published_date`
3. Add new indexes
4. Update constraint name

**See Design Doc Section 2.3** for exact documentation snippets.

---

## Test Requirements

### Unit Tests

**Create File**: `backend/tests/unit/services/test_episode_service_f106.py`

```python
"""F106: Episode Visibility Unit Tests"""

import pytest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from app.services.episode_service import EpisodeService


class TestEpisodeVisibility:
    """Tests for F106 episode visibility logic."""

    async def test_create_episode_manual_sets_published_date_to_now(self):
        """Manual episode creation sets published_date to current time."""
        # Arrange
        service = EpisodeService(mock_session)

        # Act
        episode = await service.create_episode(podcast_id=1)

        # Assert
        assert episode.published_date is not None
        assert episode.published_date <= datetime.now(UTC)

    async def test_create_episode_scheduled_sets_published_date(self):
        """Scheduled episode creation sets published_date to scheduled time."""
        # Arrange
        scheduled_time = datetime.now(UTC) + timedelta(hours=1)
        service = EpisodeService(mock_session)

        # Act
        episode = await service.create_episode(
            podcast_id=1,
            published_date=scheduled_time,
        )

        # Assert
        assert episode.published_date == scheduled_time

    async def test_episode_query_filters_future_published_date(self):
        """User episode query excludes episodes with future published_date."""
        # Test that visibility filter works correctly
        pass

    async def test_admin_sees_all_episodes(self):
        """Admin query with include_future=True returns all episodes."""
        pass
```

**Create File**: `backend/tests/unit/tasks/test_episode_tasks_f106.py`

```python
"""F106: Episode Task Unit Tests"""

import pytest
from datetime import UTC, datetime
from app.tasks.episode_tasks import _calculate_published_date


class TestPublishedDateCalculation:
    """Tests for scheduled time to published_date conversion."""

    def test_calculate_published_date_utc(self):
        """UTC timezone returns same hour."""
        result = _calculate_published_date("09:00", "UTC")
        assert result.hour == 9
        assert result.minute == 0

    def test_calculate_published_date_est(self):
        """EST timezone converts correctly to UTC."""
        # 09:00 EST = 14:00 UTC (during standard time)
        result = _calculate_published_date("09:00", "America/New_York")
        # Note: Exact hour depends on DST
        assert result.tzinfo is not None

    def test_calculate_published_date_invalid_format(self):
        """Invalid time format falls back to now()."""
        result = _calculate_published_date("invalid", "UTC")
        assert result is not None  # Should return current time
```

### Integration Tests

**Create File**: `backend/tests/integration/services/test_scheduled_episode_visibility.py`

```python
"""F106: Scheduled Episode Visibility Integration Tests"""

import pytest
from datetime import UTC, datetime, timedelta

from app.models import Episode
from app.services.episode_service import EpisodeService


@pytest.mark.integration
class TestScheduledEpisodeVisibility:
    """Integration tests for F106 scheduled episode visibility."""

    async def test_full_schedule_visibility_flow(self, db_session, test_podcast):
        """
        Integration test: Full schedule → generation → visibility flow.

        1. Create episode with future published_date
        2. Query as user → episode NOT visible
        3. Update published_date to past
        4. Query as user → episode IS visible
        """
        service = EpisodeService(db_session)

        # Create episode with future published_date
        future_time = datetime.now(UTC) + timedelta(hours=1)
        episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            published_date=future_time,
        )
        await db_session.commit()

        # Query as user (should NOT see future episode)
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id,
            include_future=False,
        )
        assert episode.episode_id not in [e.episode_id for e in visible_episodes]

        # Update to past time
        episode.published_date = datetime.now(UTC) - timedelta(minutes=1)
        await db_session.commit()

        # Query again (should now see episode)
        visible_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id,
            include_future=False,
        )
        assert episode.episode_id in [e.episode_id for e in visible_episodes]

    async def test_admin_sees_future_episodes(self, db_session, test_podcast):
        """Admin query with include_future=True returns future episodes."""
        service = EpisodeService(db_session)

        # Create episode with future published_date
        future_time = datetime.now(UTC) + timedelta(hours=1)
        episode = await service.create_episode(
            podcast_id=test_podcast.podcast_id,
            published_date=future_time,
        )
        await db_session.commit()

        # Query as admin (include_future=True)
        all_episodes = await service.get_episodes_for_user(
            podcast_id=test_podcast.podcast_id,
            include_future=True,
        )
        assert episode.episode_id in [e.episode_id for e in all_episodes]
```

---

## Critical Requirements Checklist

### Database Changes
- [ ] Migration file created: `2026_01_06_1000_f106_scheduled_visibility.py`
- [ ] `upgrade()` function complete (rename column, constraints, indexes)
- [ ] `downgrade()` function complete (full rollback capability)
- [ ] Migration tested: `alembic upgrade head` works
- [ ] Rollback tested: `alembic downgrade -1` works
- [ ] `docs/db_datamodel.md` updated with new schema

### Code Changes
- [ ] Episode model updated (`published_at` → `public_published_date`)
- [ ] Episode schemas updated (all response schemas)
- [ ] Episode service updated (`published_date` parameter, visibility filter)
- [ ] Episode tasks updated (calculate `published_date` from `scheduled_time`)
- [ ] Audio tasks updated (defer notification logic)
- [ ] Notification task created (`send_episode_notification`)
- [ ] Task registered in `__init__.py`

### Test Coverage
- [ ] Unit tests for visibility logic
- [ ] Unit tests for `_calculate_published_date()`
- [ ] Integration tests for full visibility flow
- [ ] All tests pass: `pytest -v`
- [ ] Coverage ≥ 85%: `pytest --cov=backend`

### Quality Gates
- [ ] Linting passes: `ruff check backend/`
- [ ] Type checking passes: `mypy backend/`
- [ ] Security scan clean: `bandit -r backend/app/`

---

## Deliverables

When implementation is complete, provide:

1. **Working Code**:
   - Migration file
   - Updated models, schemas, services, tasks
   - New notification task file

2. **Tests**:
   - Unit tests for F106 logic
   - Integration tests for visibility flow

3. **Documentation**:
   - Updated `docs/db_datamodel.md`

4. **Implementation Report**:
   - File: `docs/reports/F106-backend-implementation-report.md`
   - Document what was implemented, decisions made, any deviations

---

## Success Criteria

- All tests passing
- Coverage ≥ 85%
- Migration applies and rolls back cleanly
- Episodes with future `published_date` not visible to users
- Notifications deferred for scheduled episodes
- Field rename reflected in all API responses

---

**Implementation Prompt End**
