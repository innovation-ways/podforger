# Design Document: Podcast Creation Wizard - Backend Phase 4

**Document ID**: `DD-F004-Backend-Phase4-Scheduling-Integration`
**Status**: `DRAFT`
**Created**: 2025-11-06
**Prerequisites**: Phase 1-3 (Database, Schemas, API Endpoints)

---

## Overview

This document specifies the integration of podcast episode scheduling with the existing APScheduler-based task scheduling system. It covers:
- Investigation and documentation of existing scheduler infrastructure
- Creation of episode generation scheduled tasks
- Launch timing logic (pre-scheduled execution)
- Frequency-based schedule management (daily, weekly, weekly_custom, monthly, manual)
- Update and deletion handling for podcast schedules

**Related Documents**:
- Phase 1: DD-F004-Backend-Podcast-Creation-Wizard.md (Database)
- Phase 2: DD-F004-Backend-Phase2-Schemas-Services.md (Schemas & Services)
- Phase 3: DD-F004-Backend-Phase3-API-Endpoints.md (API Endpoints)
- Existing: DD-03-Task-Queue-Scheduling-System.md (Scheduler foundation)

---

## 1. Existing Scheduler System Investigation

### 1.1 System Architecture

**Components**:
1. **`scheduled_tasks` Table**: Stores cron-based task schedules
2. **`TaskScheduler` Service**: Manages APScheduler integration
3. **`SchedulerDaemon` Worker**: Background process polling for due tasks
4. **`task_queue` Table**: Target for enqueued tasks
5. **APScheduler**: Underlying cron scheduling engine

**Data Flow**:
```
scheduled_tasks (cron config)
    ↓
TaskScheduler (APScheduler integration)
    ↓
SchedulerDaemon (polling loop)
    ↓
task_queue (enqueued tasks)
    ↓
Queue Workers (task execution)
```

### 1.2 ScheduledTask Model

**Key Fields**:
- `schedule_id` (PK): Unique identifier
- `task_type` (string): Type of task to enqueue (e.g., "episode_generation")
- `payload_template` (JSONB): Payload with placeholders (e.g., `{"podcast_id": {{podcast_id}}}`)
- `cron_expression` (string): Cron schedule (e.g., "0 9 * * *" = daily at 9:00 AM)
- `is_active` (boolean): Whether schedule is enabled
- `next_run` (datetime): Calculated next execution time
- `last_run` (datetime): Last execution timestamp
- `run_count` (integer): Total executions

**Important Behaviors**:
- APScheduler manages cron trigger logic
- `next_run` automatically calculated from cron expression
- Daemon polls every 60 seconds for due tasks
- Tasks enqueued to `task_queue` when `next_run <= now()`

### 1.3 TaskScheduler Service

**Key Methods**:
```python
async def create_scheduled_task(
    task_type: str,
    payload_template: dict,
    cron_expression: str,
    description: str = None,
    is_active: bool = True
) -> int:
    """Create new scheduled task with cron expression"""

async def deactivate_scheduled_task(schedule_id: int) -> None:
    """Deactivate (pause) scheduled task"""

async def activate_scheduled_task(schedule_id: int) -> None:
    """Activate (resume) scheduled task"""

async def update_scheduled_task(
    schedule_id: int,
    cron_expression: str = None,
    payload_template: dict = None
) -> None:
    """Update schedule or payload"""

async def delete_scheduled_task(schedule_id: int) -> None:
    """Delete scheduled task permanently"""
```

**Cron Expression Format**:
Standard cron: `minute hour day month day_of_week`
- `0 9 * * *` = Daily at 9:00 AM UTC
- `0 9 * * 1` = Weekly on Mondays at 9:00 AM UTC
- `0 9 1 * *` = Monthly on the 1st at 9:00 AM UTC

### 1.4 SchedulerDaemon Worker

**Execution Flow**:
1. Poll every 60 seconds
2. Query `scheduled_tasks` WHERE `is_active=true` AND `next_run <= now()`
3. For each due task:
   - Expand payload template with placeholders
   - Enqueue to `task_queue` with `task_type`
   - Update `last_run`, `run_count`, calculate new `next_run`
4. Sleep for 60 seconds, repeat

**Daemon Management**:
```bash
# Start daemon (runs in background)
python -m app.workers.scheduler_daemon

# Graceful shutdown
kill -SIGTERM <pid>
```

---

## 2. Episode Scheduling Requirements

### 2.1 Frequency Types

**Manual**:
- No scheduled tasks created
- User triggers episode generation manually via API
- `publication_schedule` is NULL

**Daily**:
- Cron: `{minute} {hour} * * *`
- Runs every day at specified time
- Example: `publicationSchedule: {"timeOfDay": "09:00"}` → Cron: `0 9 * * *`

**Weekly**:
- Cron: `{minute} {hour} * * {day_of_week}`
- Runs once per week on specified day
- Example: `publicationSchedule: {"dayOfWeek": 1, "timeOfDay": "09:00"}` → Cron: `0 9 * * 1`

**Weekly Custom**:
- Multiple cron tasks for selected days
- Example: `publicationSchedule: {"days": [1, 3, 5], "timeOfDay": "09:00"}` → 3 cron tasks:
  - `0 9 * * 1` (Monday)
  - `0 9 * * 3` (Wednesday)
  - `0 9 * * 5` (Friday)

**Monthly**:
- Cron: `{minute} {hour} 1 * *`
- Runs on the 1st of each month
- Example: `publicationSchedule: {"timeOfDay": "09:00"}` → Cron: `0 9 1 * *`

### 2.2 Pre-Launch Timing Logic

**Requirement**: Episodes must be **ready** by scheduled time, not **started** at scheduled time.

**Solution**: Use global config `episode_launch_minutes_before`

**Example**:
- Podcast scheduled for: `09:00`
- `episode_launch_minutes_before`: `30`
- Actual task execution: `08:30`
- Episode generation takes ~20 minutes
- Episode ready by: `08:50` (10 minutes buffer)

**Implementation**:
```python
async def calculate_launch_time(publication_time: str, db: AsyncSession) -> tuple[int, int]:
    """
    Calculate actual launch time considering pre-launch offset.

    Args:
        publication_time: "HH:MM" format (e.g., "09:00")
        db: Database session for config access

    Returns:
        Tuple of (hour, minute) for cron schedule

    Example:
        >>> await calculate_launch_time("09:00", db)
        (8, 30)  # If episode_launch_minutes_before=30
    """
    hour, minute = map(int, publication_time.split(":"))

    # Get offset from config
    offset_minutes = await get_config_value(db, 'global', 'episode_launch_minutes_before', 30)

    # Calculate launch time
    total_minutes = hour * 60 + minute - offset_minutes
    if total_minutes < 0:
        total_minutes += 24 * 60  # Wrap to previous day

    launch_hour = total_minutes // 60
    launch_minute = total_minutes % 60

    return launch_hour, launch_minute
```

### 2.3 Scheduled Task Payload

**Task Type**: `"episode_generation"`

**Payload Template**:
```json
{
  "podcast_id": 123,
  "scheduled_date": "{{current_date}}",
  "scheduled_time": "09:00",
  "trigger": "scheduled"
}
```

**Placeholder Expansion**:
- `{{current_date}}`: Replaced with YYYY-MM-DD at execution time
- `{{podcast_id}}`: Static value for this podcast
- Other fields: Static configuration

---

## 3. Service Layer Implementation

### 3.1 Episode Scheduling Service

**File**: `backend/app/services/episode_scheduling_service.py`

```python
"""
Episode Scheduling Service (DD-F004 Phase 4)
Manages scheduled episode generation using existing TaskScheduler.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.services.task_scheduler import TaskScheduler
from app.services.config_service import get_config_value
import structlog

logger = structlog.get_logger(__name__)


class EpisodeSchedulingService:
    """Manages podcast episode scheduling"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.task_scheduler = TaskScheduler(db)

    async def create_episode_schedules(
        self,
        podcast_id: int,
        episode_frequency: str,
        publication_schedule: dict
    ) -> List[int]:
        """
        Create scheduled tasks for podcast episode generation.

        Args:
            podcast_id: Podcast ID
            episode_frequency: 'daily', 'weekly', 'weekly_custom', 'monthly', 'manual'
            publication_schedule: Schedule configuration from podcast

        Returns:
            List of created schedule_ids

        Raises:
            ValueError: If frequency is invalid or schedule is missing
        """
        if episode_frequency == 'manual':
            logger.info("episode_scheduling_skipped_manual", podcast_id=podcast_id)
            return []

        if not publication_schedule:
            raise ValueError(f"publication_schedule required for {episode_frequency} frequency")

        time_of_day = publication_schedule.get('timeOfDay')
        if not time_of_day:
            raise ValueError("timeOfDay required in publication_schedule")

        # Calculate actual launch time (pre-schedule offset)
        launch_hour, launch_minute = await self._calculate_launch_time(time_of_day)

        schedule_ids = []

        if episode_frequency == 'daily':
            schedule_id = await self._create_daily_schedule(
                podcast_id, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        elif episode_frequency == 'weekly':
            day_of_week = publication_schedule.get('dayOfWeek')
            if day_of_week is None:
                raise ValueError("dayOfWeek required for weekly frequency")

            schedule_id = await self._create_weekly_schedule(
                podcast_id, day_of_week, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        elif episode_frequency == 'weekly_custom':
            days = publication_schedule.get('days')
            if not days:
                raise ValueError("days array required for weekly_custom frequency")

            for day in days:
                schedule_id = await self._create_weekly_schedule(
                    podcast_id, day, launch_hour, launch_minute, time_of_day
                )
                schedule_ids.append(schedule_id)

        elif episode_frequency == 'monthly':
            day_of_month = publication_schedule.get('dayOfMonth')
            if day_of_month is None:
                raise ValueError("dayOfMonth required for monthly frequency")

            schedule_id = await self._create_monthly_schedule(
                podcast_id, day_of_month, launch_hour, launch_minute, time_of_day
            )
            schedule_ids.append(schedule_id)

        else:
            raise ValueError(f"Invalid episode_frequency: {episode_frequency}")

        logger.info(
            "episode_schedules_created",
            podcast_id=podcast_id,
            frequency=episode_frequency,
            schedule_count=len(schedule_ids),
            schedule_ids=schedule_ids
        )

        return schedule_ids

    async def update_episode_schedules(
        self,
        podcast_id: int,
        episode_frequency: str,
        publication_schedule: Optional[dict]
    ) -> List[int]:
        """
        Update podcast episode schedules (delete old, create new).

        Args:
            podcast_id: Podcast ID
            episode_frequency: New frequency
            publication_schedule: New schedule configuration

        Returns:
            List of new schedule_ids
        """
        # Delete existing schedules
        await self.delete_episode_schedules(podcast_id)

        # Create new schedules
        if episode_frequency != 'manual' and publication_schedule:
            return await self.create_episode_schedules(
                podcast_id, episode_frequency, publication_schedule
            )

        return []

    async def delete_episode_schedules(self, podcast_id: int) -> int:
        """
        Delete all scheduled tasks for a podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules deleted
        """
        # Find all scheduled tasks for this podcast
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id)
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.delete_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_deleted",
            podcast_id=podcast_id,
            count=count
        )

        return count

    async def pause_episode_schedules(self, podcast_id: int) -> int:
        """
        Pause (deactivate) all scheduled tasks for a podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules paused
        """
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id),
                    ScheduledTask.is_active == True
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.deactivate_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_paused",
            podcast_id=podcast_id,
            count=count
        )

        return count

    async def resume_episode_schedules(self, podcast_id: int) -> int:
        """
        Resume (activate) all scheduled tasks for a podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            Number of schedules resumed
        """
        result = await self.db.execute(
            select(ScheduledTask).where(
                and_(
                    ScheduledTask.task_type == 'episode_generation',
                    ScheduledTask.payload_template['podcast_id'].astext == str(podcast_id),
                    ScheduledTask.is_active == False
                )
            )
        )
        scheduled_tasks = result.scalars().all()

        count = 0
        for task in scheduled_tasks:
            await self.task_scheduler.activate_scheduled_task(task.schedule_id)
            count += 1

        logger.info(
            "episode_schedules_resumed",
            podcast_id=podcast_id,
            count=count
        )

        return count

    # ==================== Private Helper Methods ====================

    async def _calculate_launch_time(self, time_of_day: str) -> tuple[int, int]:
        """
        Calculate actual launch time considering pre-launch offset.

        Args:
            time_of_day: "HH:MM" format

        Returns:
            Tuple of (hour, minute) for cron schedule
        """
        hour, minute = map(int, time_of_day.split(":"))

        # Get offset from config (default 30 minutes)
        offset_minutes = await get_config_value(
            self.db, 'global', 'episode_launch_minutes_before', 30
        )

        # Calculate launch time
        total_minutes = hour * 60 + minute - offset_minutes
        if total_minutes < 0:
            total_minutes += 24 * 60  # Wrap to previous day

        launch_hour = total_minutes // 60
        launch_minute = total_minutes % 60

        return launch_hour, launch_minute

    async def _create_daily_schedule(
        self,
        podcast_id: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """Create daily episode generation schedule"""
        cron_expression = f"{minute} {hour} * * *"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled"
        }

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Daily episode generation for podcast {podcast_id}",
            is_active=True
        )

        return schedule_id

    async def _create_weekly_schedule(
        self,
        podcast_id: int,
        day_of_week: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """
        Create weekly episode generation schedule.

        Args:
            day_of_week: ISO 8601 weekday (1=Monday, 7=Sunday)

        Note: Cron uses 0=Sunday, 6=Saturday, so we convert from ISO 8601
        """
        # Convert ISO 8601 (1-7) to cron (0-6)
        cron_day = day_of_week % 7  # 1->1, 2->2, ..., 6->6, 7->0

        cron_expression = f"{minute} {hour} * * {cron_day}"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled",
            "day_of_week": day_of_week
        }

        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_name = day_names[day_of_week - 1]  # ISO 8601: 1=Monday

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Weekly episode generation for podcast {podcast_id} ({day_name})",
            is_active=True
        )

        return schedule_id

    async def _create_monthly_schedule(
        self,
        podcast_id: int,
        day_of_month: int,
        hour: int,
        minute: int,
        scheduled_time: str
    ) -> int:
        """
        Create monthly episode generation schedule.

        Args:
            day_of_month: Day of month (1-31)

        Note: Cron will skip months where day doesn't exist (e.g., day 31 in February)
        """
        cron_expression = f"{minute} {hour} {day_of_month} * *"
        payload = {
            "podcast_id": podcast_id,
            "scheduled_date": "{{current_date}}",
            "scheduled_time": scheduled_time,
            "trigger": "scheduled",
            "day_of_month": day_of_month
        }

        schedule_id = await self.task_scheduler.create_scheduled_task(
            task_type="episode_generation",
            payload_template=payload,
            cron_expression=cron_expression,
            description=f"Monthly episode generation for podcast {podcast_id} (day {day_of_month})",
            is_active=True
        )

        return schedule_id
```

---

## 4. API Integration

### 4.1 Update Podcast Creation Endpoint

**Modify**: `POST /api/v1/podcasts` (Phase 3)

**Add After Podcast Creation**:
```python
# In create_podcast endpoint, after podcast commit:

# Create episode schedules if not manual
if request.episodeFrequency != 'manual':
    scheduling_service = EpisodeSchedulingService(db)
    schedule_ids = await scheduling_service.create_episode_schedules(
        podcast_id=podcast.podcast_id,
        episode_frequency=request.episodeFrequency,
        publication_schedule=request.publicationSchedule.model_dump() if request.publicationSchedule else None
    )

    logger.info(
        "podcast_created_with_schedules",
        podcast_id=podcast.podcast_id,
        schedule_ids=schedule_ids
    )
```

### 4.2 Update Podcast Update Endpoint

**Modify**: `PATCH /api/v1/podcasts/{podcast_id}` (Phase 3)

**Add Schedule Update Logic**:
```python
# If episodeFrequency or publicationSchedule changed:
if request.episodeFrequency or request.publicationSchedule:
    scheduling_service = EpisodeSchedulingService(db)

    # Get current values
    current_frequency = request.episodeFrequency or podcast.episode_frequency
    current_schedule = request.publicationSchedule.model_dump() if request.publicationSchedule else podcast.publication_schedule

    # Update schedules
    schedule_ids = await scheduling_service.update_episode_schedules(
        podcast_id=podcast.podcast_id,
        episode_frequency=current_frequency,
        publication_schedule=current_schedule
    )

    logger.info(
        "podcast_schedules_updated",
        podcast_id=podcast.podcast_id,
        new_schedule_ids=schedule_ids
    )
```

### 4.3 Update Podcast Archive Endpoint

**Modify**: `DELETE /api/v1/podcasts/{podcast_id}` (Phase 3)

**Add Schedule Pausing**:
```python
# When archiving podcast:
scheduling_service = EpisodeSchedulingService(db)
paused_count = await scheduling_service.pause_episode_schedules(podcast.podcast_id)

logger.info(
    "podcast_archived_schedules_paused",
    podcast_id=podcast.podcast_id,
    schedules_paused=paused_count
)
```

### 4.4 New Manual Trigger Endpoint

**NEW**: `POST /api/v1/podcasts/{podcast_id}/generate-episode`

Trigger immediate episode generation (bypasses schedule).

```python
from app.services.task_queue_service import TaskQueueService

@router.post("/{podcast_id}/generate-episode", status_code=status.HTTP_202_ACCEPTED)
async def trigger_episode_generation(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Manually trigger episode generation for podcast.

    Returns:
        202 Accepted with task_id
    """
    # Verify ownership
    podcast = await get_podcast_or_404(db, podcast_id, current_user.id)

    # Enqueue episode generation task
    queue_service = TaskQueueService(db)
    task_id = await queue_service.enqueue_task(
        task_type="episode_generation",
        payload={
            "podcast_id": podcast_id,
            "scheduled_date": datetime.now(timezone.utc).date().isoformat(),
            "scheduled_time": datetime.now(timezone.utc).strftime("%H:%M"),
            "trigger": "manual"
        },
        priority=5  # Normal priority
    )

    logger.info(
        "episode_generation_triggered_manually",
        podcast_id=podcast_id,
        user_id=current_user.id,
        task_id=task_id
    )

    return {
        "taskId": task_id,
        "status": "queued",
        "message": "Episode generation task queued successfully"
    }
```

---

## 5. Testing Strategy

### 5.1 Unit Tests

**File**: `tests/unit/services/test_episode_scheduling_service.py`

```python
async def test_create_daily_schedule_calculates_launch_time():
    """Should create daily schedule with pre-launch offset"""

async def test_create_weekly_custom_creates_multiple_schedules():
    """Should create one schedule per selected day"""

async def test_update_schedules_deletes_old_creates_new():
    """Should delete all old schedules and create new ones"""

async def test_pause_schedules_deactivates_all():
    """Should set is_active=false for all podcast schedules"""

async def test_calculate_launch_time_wraps_to_previous_day():
    """Should wrap to previous day if offset goes negative"""
    # Example: 00:30 scheduled, 30min offset = 00:00 (stays same day)
    # Example: 00:15 scheduled, 30min offset = 23:45 (wraps to previous day)

async def test_delete_schedules_removes_all_tasks():
    """Should permanently delete all scheduled tasks for podcast"""
```

### 5.2 Integration Tests

**File**: `tests/integration/api/test_podcast_scheduling_integration.py`

```python
async def test_create_podcast_with_daily_schedule(test_client, auth_headers, test_db):
    """
    Should create podcast and scheduled task:
    1. Create podcast with daily frequency
    2. Verify scheduled_task created
    3. Verify cron expression correct
    4. Verify next_run calculated
    """

async def test_create_podcast_weekly_custom_multiple_schedules(test_client, auth_headers, test_db):
    """
    Should create multiple scheduled tasks for weekly_custom:
    1. Create podcast with days=[1,3,5]
    2. Verify 3 scheduled_tasks created
    3. Verify each has correct day_of_week in cron
    """

async def test_update_podcast_schedule_recreates_tasks(test_client, auth_headers, test_db):
    """
    Should delete old schedules and create new:
    1. Create podcast with daily schedule
    2. Update to weekly schedule
    3. Verify old daily task deleted
    4. Verify new weekly task created
    """

async def test_archive_podcast_pauses_schedules(test_client, auth_headers, test_db):
    """
    Should deactivate schedules when archiving:
    1. Create podcast with schedule
    2. Archive podcast
    3. Verify scheduled_task.is_active=false
    """

async def test_manual_trigger_enqueues_task(test_client, auth_headers, test_db):
    """
    Should enqueue episode generation task immediately:
    1. Create podcast
    2. POST /podcasts/{id}/generate-episode
    3. Verify task_queue entry created
    """

async def test_launch_time_offset_applied_correctly(test_client, auth_headers, test_db):
    """
    Should apply episode_launch_minutes_before offset:
    1. Set config to 30 minutes
    2. Create podcast scheduled for 09:00
    3. Verify cron expression uses 08:30
    """
```

### 5.3 End-to-End Tests

**File**: `tests/e2e/test_podcast_episode_scheduling_e2e.py`

```python
async def test_scheduled_episode_generation_executes(test_db):
    """
    Full end-to-end scheduled episode generation:
    1. Create podcast with schedule
    2. Fast-forward scheduler to next_run time
    3. Verify SchedulerDaemon enqueues task
    4. Verify task_queue entry created
    5. Verify scheduled_task.next_run updated
    """
```

---

## 6. Database Queries for Schedule Management

### 6.1 Find All Schedules for Podcast

```sql
SELECT *
FROM scheduled_tasks
WHERE task_type = 'episode_generation'
  AND payload_template->>'podcast_id' = '123';
```

### 6.2 Find Due Schedules (Daemon Query)

```sql
SELECT *
FROM scheduled_tasks
WHERE is_active = true
  AND next_run <= NOW()
ORDER BY next_run ASC;
```

### 6.3 Cleanup Orphaned Schedules

```sql
-- Delete schedules for deleted podcasts
DELETE FROM scheduled_tasks st
WHERE st.task_type = 'episode_generation'
  AND NOT EXISTS (
    SELECT 1 FROM podcasts p
    WHERE p.podcast_id = (st.payload_template->>'podcast_id')::int
  );
```

---

## 7. Configuration Management

### 7.1 Required Config Values

Already seeded in Phase 1 migration:

```sql
-- Global config
('global', 'episode_launch_minutes_before', '30', 'integer', 'Minutes to launch episode generation before scheduled time')
```

### 7.2 Admin Configuration Endpoint

**NEW**: `GET /api/v1/admin/config` and `PATCH /api/v1/admin/config`

Allow admins to update `episode_launch_minutes_before` value.

```python
@router.get("/admin/config", dependencies=[Depends(require_admin)])
async def get_global_config(db: AsyncSession = Depends(get_db)):
    """Get all global configuration values"""
    return await get_all_config(db, module='global')

@router.patch("/admin/config/{config_key}", dependencies=[Depends(require_admin)])
async def update_config_value(
    config_key: str,
    value: str,
    db: AsyncSession = Depends(get_db)
):
    """Update global configuration value"""
    config = await set_config_value(db, 'global', config_key, value)
    return {"updated": True, "config": config.to_dict()}
```

---

## 8. Monitoring & Observability

### 8.1 Logging Events

**Episode Scheduling**:
```python
logger.info("episode_schedules_created", podcast_id=123, schedule_count=3, schedule_ids=[1,2,3])
logger.info("episode_schedules_updated", podcast_id=123, new_schedule_ids=[4])
logger.info("episode_schedules_deleted", podcast_id=123, count=3)
logger.info("episode_schedules_paused", podcast_id=123, count=1)
logger.info("episode_schedules_resumed", podcast_id=123, count=1)
```

**Manual Triggers**:
```python
logger.info("episode_generation_triggered_manually", podcast_id=123, user_id=1, task_id=456)
```

### 8.2 Metrics to Track

- `episode_schedules_created_total` (counter)
- `episode_schedules_active` (gauge by podcast_id)
- `manual_episode_triggers_total` (counter)
- `scheduled_episode_executions_total` (counter)
- `schedule_update_duration_seconds` (histogram)

---

## 9. Implementation Checklist

### Phase 4.1: Service Layer
- [ ] Create `backend/app/services/episode_scheduling_service.py`
  - [ ] Implement `create_episode_schedules()` with all frequencies
  - [ ] Implement `update_episode_schedules()` (delete + recreate)
  - [ ] Implement `delete_episode_schedules()`
  - [ ] Implement `pause_episode_schedules()`
  - [ ] Implement `resume_episode_schedules()`
  - [ ] Implement `_calculate_launch_time()` with config lookup
  - [ ] Implement `_create_daily_schedule()`
  - [ ] Implement `_create_weekly_schedule()`
  - [ ] Implement `_create_monthly_schedule()`
  - [ ] Write unit tests (15+ tests)

### Phase 4.2: API Integration
- [ ] Update `POST /api/v1/podcasts` to create schedules
- [ ] Update `PATCH /api/v1/podcasts/{id}` to update schedules
- [ ] Update `DELETE /api/v1/podcasts/{id}` to pause schedules
- [ ] Create `POST /api/v1/podcasts/{id}/generate-episode` endpoint
- [ ] Write integration tests (10+ tests)

### Phase 4.3: Admin Endpoints
- [ ] Create `GET /api/v1/admin/config` endpoint
- [ ] Create `PATCH /api/v1/admin/config/{key}` endpoint
- [ ] Write integration tests (3+ tests)

### Phase 4.4: Testing
- [ ] Write unit tests for EpisodeSchedulingService
- [ ] Write integration tests for schedule lifecycle
- [ ] Write E2E test for full scheduled episode flow
- [ ] Test all frequency types (daily, weekly, weekly_custom, monthly)
- [ ] Test pre-launch timing calculations
- [ ] Test schedule update/delete/pause/resume
- [ ] Verify 80%+ test coverage for Phase 4

### Phase 4.5: Documentation
- [ ] Document episode scheduling flow in CLAUDE.md
- [ ] Add cron expression examples to docs
- [ ] Update API documentation with new endpoints
- [ ] Document troubleshooting for schedule issues
- [ ] Add monitoring/alerting recommendations

---

## 10. Migration Path & Deployment

### 10.1 Deployment Steps

1. **Deploy Phase 1-3** (Database, Schemas, API)
2. **Verify Scheduler Daemon Running**: `ps aux | grep scheduler_daemon`
3. **Deploy Phase 4 Code** (Episode Scheduling Service)
4. **Test Manual Trigger**: Create podcast, trigger manual episode
5. **Test Scheduled**: Create podcast with daily schedule, wait for next_run
6. **Monitor Logs**: Check for `episode_schedules_created` events

### 10.2 Rollback Plan

If scheduling issues occur:
1. Pause all episode schedules: `UPDATE scheduled_tasks SET is_active=false WHERE task_type='episode_generation'`
2. Manual episode generation still works via API
3. Fix issues, resume schedules

### 10.3 Backward Compatibility

- Existing `scheduled_tasks` system unchanged
- New `episode_generation` task type added
- No breaking changes to existing scheduler

---

## 11. Future Enhancements

### 11.1 Advanced Scheduling Features

- **Timezone Support**: User-specific timezones for scheduling
- **Holiday Skip**: Skip episode generation on holidays
- **Retry Logic**: Automatic retry if episode generation fails
- **Batch Scheduling**: Generate multiple episodes in advance

### 11.2 Schedule Management UI

- **Calendar View**: Visual schedule calendar in admin panel
- **Schedule Preview**: Show next 5 execution dates
- **Execution History**: View past episode generation runs

### 11.3 Performance Optimizations

- **Caching**: Cache schedule lookups for active podcasts
- **Bulk Operations**: Batch schedule creation for multiple podcasts
- **Database Indexes**: Optimize queries for large schedule volumes

---

**Status**: Ready for implementation
**Dependencies**: Phase 1-3 complete, Scheduler Daemon running
**Estimated Effort**: 3-4 days implementation + 1-2 days testing
