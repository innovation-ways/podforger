# DD-15: Task Scheduling System Enhancement

**Status**: Ready for Implementation
**Created**: 2025-10-30
**Author**: Development Team
**Related Documents**:
- [Database Schema](../db_datamodel.md) - scheduled_tasks table
- [Project Roadmap](../project_roadmap.md) - Phase 1 Task Queue Implementation

---

## Table of Contents

1. [Overview](#overview)
2. [Current State Analysis](#current-state-analysis)
3. [Requirements](#requirements)
4. [Architecture](#architecture)
5. [Implementation Plan](#implementation-plan)
6. [Testing Strategy](#testing-strategy)
7. [Deployment & Operations](#deployment--operations)
8. [Future Enhancements](#future-enhancements)

---

## Overview

### Problem Statement

PodForger needs automated recurring task execution for three critical workflows with **two distinct permission levels**:

**User-Level Scheduling** (Podcast Owners):
1. **Episode Generation**: Users schedule recurring episode generation for their podcasts (daily, weekly, etc.)

**Admin-Level Scheduling** (System Administrators):
2. **RSS Ingestion**: Fetch RSS feeds at regular intervals (every 1-6 hours)
3. **Article Classification**: Classify fetched articles for podcast relevance

**Current Limitations**:
- ✅ Scheduling infrastructure exists (`scheduled_tasks` table, `ScheduledTask` model, `TaskScheduler` service)
- ✅ APScheduler integration for cron-based scheduling
- ❌ Missing `process_due_schedules()` method for poll-based execution
- ❌ No podcast-specific scheduling (episodes)
- ❌ No user-facing APIs for podcast scheduling
- ❌ No admin-only APIs for RSS/classification scheduling
- ❌ No permission separation between user and admin schedules
- ❌ Scheduler daemon not integrated with worker pool

### Goals

**Primary Goals**:
1. ✅ **Complete TaskScheduler Service**: Implement missing `process_due_schedules()` for daemon polling
2. ✅ **User Podcast Scheduling**: Users schedule recurring episode generation for their podcasts
3. ✅ **Admin RSS Scheduling**: Admins configure RSS ingestion schedules
4. ✅ **Admin Classification Scheduling**: Admins configure article classification schedules
5. ✅ **Permission Separation**: User APIs vs Admin APIs with proper authorization
6. ✅ **Daemon Integration**: Run scheduler daemon alongside task workers

**Success Criteria**:
- Scheduler daemon successfully processes due schedules every minute
- Users can schedule episodes for their own podcasts (not others)
- Only admins can manage RSS and classification schedules
- RSS sources fetch articles according to `fetch_interval_minutes`
- Unauthorized access to admin schedules returns 403 Forbidden
- 80%+ test coverage for all scheduling components

### Scope

**Included**:
- `process_due_schedules()` implementation in TaskScheduler
- **User APIs**: Podcast episode scheduling (authenticated users, own podcasts only)
- **Admin APIs**: RSS and classification scheduling (admins only)
- Permission checks and authorization middleware
- Podcast-specific scheduling tables and models
- RSS source scheduling integration
- Episode generation scheduling with timezone support
- Article classification scheduling
- Scheduler daemon Docker service
- Comprehensive test suite with permission tests

**Excluded** (Future Enhancements):
- Advanced scheduling features (skip if previous still running, max parallel executions)
- Schedule conflict detection and resolution
- Schedule templates and presets
- Scheduling analytics and reporting
- User-facing web UI (API only)
- Timezone conversion UI (backend only)

---

## Current State Analysis

### Existing Infrastructure

**✅ Implemented Components**:

1. **Database Schema** (`scheduled_tasks` table):
```sql
CREATE TABLE scheduled_tasks (
    schedule_id SERIAL PRIMARY KEY,
    task_type VARCHAR(100) NOT NULL,
    payload_template JSONB NOT NULL DEFAULT '{}',
    cron_expression VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    description TEXT,
    last_run TIMESTAMP WITH TIME ZONE,
    next_run TIMESTAMP WITH TIME ZONE,
    run_count INTEGER NOT NULL DEFAULT 0,
    last_task_id INTEGER,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);
```

2. **ScheduledTask Model** (`backend/app/models/scheduled_task.py`):
   - SQLAlchemy model with all fields
   - `is_due` property for checking if task should run
   - `to_dict()` for API serialization
   - `status_summary` for human-readable status

3. **TaskScheduler Service** (`backend/app/services/task_scheduler.py`):
   - APScheduler-based scheduling with CronTrigger
   - `create_scheduled_task()` - Create new schedules
   - `activate_scheduled_task()` / `deactivate_scheduled_task()` - Toggle schedules
   - `update_cron_expression()` - Modify schedule timing
   - `delete_scheduled_task()` - Remove schedules
   - `list_scheduled_tasks()` - List all schedules
   - `_execute_scheduled_task()` - Execute when triggered
   - `_expand_payload_template()` - Support {date} and {timestamp} placeholders

4. **SchedulerDaemon** (`backend/app/workers/scheduler_daemon.py`):
   - Background daemon process
   - Polls every 60 seconds
   - Graceful shutdown on SIGTERM/SIGINT
   - References `process_due_schedules()` (not yet implemented)

5. **Task Queue Integration**:
   - TaskScheduler uses TaskQueueService to enqueue tasks
   - Priority 4 for scheduled tasks (high priority)

### Missing Components

**❌ Not Yet Implemented**:

1. **TaskScheduler.process_due_schedules()**: Poll-based execution method for daemon
2. **User Podcast Scheduling APIs**: No user-facing endpoints for episode scheduling
3. **Admin RSS/Classification APIs**: No admin-only endpoints for system scheduling
4. **Permission Middleware**: No distinction between user and admin schedule access
5. **Podcast Ownership Checks**: No validation that user owns podcast being scheduled
6. **RSS Source Scheduling**: RSS sources have `fetch_interval_minutes` but no schedule creation
7. **Docker Service Configuration**: Scheduler daemon not in docker-compose.yml
8. **Schedule Initialization**: No automatic schedule creation on podcast/RSS source creation

---

## Requirements

### Functional Requirements

#### Core Scheduling

**FR-1: Poll-Based Schedule Processing**
- System SHALL check for due scheduled tasks every 60 seconds
- System SHALL execute all due tasks (where `next_run <= now()` AND `is_active = true`)
- System SHALL update `last_run`, `next_run`, and `run_count` after execution
- System SHALL handle concurrent schedule processing safely

#### User-Level Scheduling (Podcast Owners)

**FR-2: User Podcast Episode Scheduling**
- **Authenticated users** SHALL create episode generation schedules for their own podcasts
- Users SHALL NOT create schedules for podcasts they don't own (403 Forbidden)
- Schedule SHALL support cron expressions (e.g., `0 6 * * *` for daily at 6 AM)
- System SHALL automatically create episode and enqueue generation task
- Schedule SHALL use podcast owner's timezone for cron evaluation
- Users SHALL list only their own podcast schedules
- Users SHALL update only their own podcast schedules
- Users SHALL delete only their own podcast schedules

**FR-3: User Schedule Management**
- User SHALL create schedule via POST /api/v1/podcasts/{id}/schedules (own podcasts only)
- User SHALL list schedules via GET /api/v1/podcasts/{id}/schedules (own podcasts only)
- User SHALL get schedule details via GET /api/v1/podcasts/{id}/schedules/{schedule_id}
- User SHALL update schedule via PATCH /api/v1/podcasts/{id}/schedules/{schedule_id}
- User SHALL delete schedule via DELETE /api/v1/podcasts/{id}/schedules/{schedule_id}
- User SHALL activate/deactivate via POST /api/v1/podcasts/{id}/schedules/{schedule_id}/activate
- System SHALL return 403 Forbidden if user doesn't own podcast
- System SHALL return 404 Not Found if podcast doesn't exist

#### Admin-Level Scheduling (System Administrators)

**FR-4: Admin RSS Source Scheduling**
- **Admins only** SHALL create RSS ingestion schedules
- RSS sources SHALL automatically create schedules based on `fetch_interval_minutes`
- Schedule SHALL fetch RSS feed and store articles
- RSS source updates SHALL update corresponding schedule
- Deactivating RSS source SHALL deactivate schedule
- Non-admin users SHALL NOT access RSS scheduling endpoints (403 Forbidden)

**FR-5: Admin Article Classification Scheduling**
- **Admins only** SHALL create classification schedules
- Podcast SHALL have optional classification schedule (separate from episode generation)
- Schedule SHALL classify unclassified articles for podcast
- Schedule SHALL support configurable frequency (hourly, daily, etc.)
- Non-admin users SHALL NOT access classification scheduling endpoints (403 Forbidden)

**FR-6: Admin Schedule Management APIs**
- Admin SHALL create schedules via POST /api/v1/admin/schedules
- Admin SHALL list all schedules via GET /api/v1/admin/schedules
- Admin SHALL get schedule details via GET /api/v1/admin/schedules/{id}
- Admin SHALL update schedule via PATCH /api/v1/admin/schedules/{id}
- Admin SHALL delete schedule via DELETE /api/v1/admin/schedules/{id}
- Admin SHALL activate schedule via POST /api/v1/admin/schedules/{id}/activate
- Admin SHALL deactivate schedule via POST /api/v1/admin/schedules/{id}/deactivate
- Non-admin users SHALL receive 403 Forbidden on admin endpoints

**FR-7: Scheduler Daemon Operations**
- Scheduler daemon SHALL run as Docker service
- Daemon SHALL start automatically with docker-compose up
- Daemon SHALL shut down gracefully on SIGTERM
- Daemon SHALL log schedule executions for observability

### Non-Functional Requirements

**NFR-1: Security**
- User schedules SHALL enforce podcast ownership checks
- Admin schedules SHALL require admin role
- API tokens SHALL be validated on every request
- SQL injection SHALL be prevented via parameterized queries
- Authorization checks SHALL occur before any database operations

**NFR-2: Reliability**
- Scheduled tasks SHALL execute within 60 seconds of due time
- Failed schedule executions SHALL NOT block other schedules
- Daemon SHALL recover automatically from transient errors

**NFR-3: Performance**
- Poll cycle SHALL complete in < 5 seconds for 100 schedules
- Schedule execution SHALL NOT block daemon polling loop
- Database queries SHALL use indexes on `is_active` and `next_run`

**NFR-4: Observability**
- All schedule executions SHALL be logged with structlog
- Schedule failures SHALL include error details
- Authorization failures SHALL be logged with user_id and podcast_id
- Daemon health SHALL be monitorable via logs

**NFR-5: Maintainability**
- Schedule configuration SHALL be database-driven (no code changes)
- Cron expressions SHALL use standard syntax
- Schedule CRUD operations SHALL have 80%+ test coverage
- Permission tests SHALL verify authorization for all endpoints

---

## Architecture

### Permission Model

```
┌─────────────────────────────────────────────────────────────────┐
│  USER-LEVEL SCHEDULING                                           │
│  (Authenticated Users - Own Podcasts Only)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  User API: /api/v1/podcasts/{podcast_id}/schedules              │
│  ├─ POST /schedules          [Create episode schedule]          │
│  ├─ GET /schedules           [List podcast schedules]           │
│  ├─ GET /schedules/{id}      [Get schedule details]             │
│  ├─ PATCH /schedules/{id}    [Update schedule]                  │
│  ├─ DELETE /schedules/{id}   [Delete schedule]                  │
│  ├─ POST /schedules/{id}/activate   [Activate]                  │
│  └─ POST /schedules/{id}/deactivate [Deactivate]                │
│                                                                   │
│  Authorization: require_user + check_podcast_ownership()        │
│  Allowed Task Types: episode_generation ONLY                    │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  ADMIN-LEVEL SCHEDULING                                          │
│  (Administrators Only - System-Wide)                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Admin API: /api/v1/admin/schedules                             │
│  ├─ POST /                   [Create any schedule]              │
│  ├─ GET /                    [List all schedules]               │
│  ├─ GET /{id}                [Get schedule details]             │
│  ├─ PATCH /{id}              [Update schedule]                  │
│  ├─ DELETE /{id}             [Delete schedule]                  │
│  ├─ POST /{id}/activate      [Activate]                         │
│  └─ POST /{id}/deactivate    [Deactivate]                       │
│                                                                   │
│  Authorization: require_admin                                    │
│  Allowed Task Types: ALL (episode_generation, rss_fetch_single, │
│                           rss_fetch_all, classify_articles)      │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│  SCHEDULER DAEMON (Docker Service)                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐         ┌────────────────────┐           │
│  │  Scheduler       │────────▶│  TaskScheduler     │           │
│  │  Daemon          │  Poll   │  Service           │           │
│  │  (60s loop)      │  60s    │                    │           │
│  └────────┬─────────┘         └─────────┬──────────┘           │
│           │                             │                        │
│           │  process_due_schedules()    │                        │
│           ▼                             ▼                        │
│  ┌──────────────────────────────────────────────────┐           │
│  │  PostgreSQL: scheduled_tasks Table               │           │
│  │  - Find due tasks: next_run <= now(), is_active  │           │
│  │  - Execute: enqueue task in task_queue           │           │
│  │  - Update: last_run, next_run, run_count         │           │
│  └──────────────────────┬───────────────────────────┘           │
│                         │                                         │
└─────────────────────────┼─────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│  TASK EXECUTION SYSTEM                                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐         ┌────────────────────┐           │
│  │  Task Queue      │────────▶│  Task Worker Pool  │           │
│  │  (task_queue)    │  Dequeue│  (N workers)       │           │
│  └──────────────────┘         └─────────┬──────────┘           │
│                                          │                        │
│                                          ▼                        │
│                               ┌────────────────────┐             │
│                               │  Task Executors    │             │
│                               │  - episode_gen     │             │
│                               │  - rss_fetch       │             │
│                               │  - classification  │             │
│                               └────────────────────┘             │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

**1. User Creates Episode Schedule** (User-Level):
```
User (owns podcast_id=123)
    ↓
POST /api/v1/podcasts/123/schedules
Authorization: Bearer {user_token}
{
  "cron_expression": "0 6 * * *",
  "description": "Daily morning episode"
}
    ↓
Middleware: require_user (validate JWT)
    ↓
Endpoint: check_podcast_ownership(user_id, podcast_id)
    ├─ If user doesn't own podcast → 403 Forbidden
    └─ If user owns podcast → Continue
    ↓
TaskScheduler.create_scheduled_task()
task_type: "episode_generation" (only allowed type)
payload: {"podcast_id": 123, "date": "{date}"}
    ↓
INSERT INTO scheduled_tasks
    ↓
Response: 201 Created with schedule_id
```

**2. Admin Creates RSS Schedule** (Admin-Level):
```
Admin
    ↓
POST /api/v1/admin/schedules
Authorization: Bearer {admin_token}
{
  "task_type": "rss_fetch_single",
  "payload_template": {"source_id": 456},
  "cron_expression": "0 */6 * * *"
}
    ↓
Middleware: require_admin (validate JWT + check role)
    ├─ If not admin → 403 Forbidden
    └─ If admin → Continue
    ↓
TaskScheduler.create_scheduled_task()
    ↓
INSERT INTO scheduled_tasks
    ↓
Response: 201 Created with schedule_id
```

**3. Schedule Execution Flow** (Same for User and Admin Schedules):
```
Scheduler Daemon (60s poll)
    ↓
TaskScheduler.process_due_schedules()
    ↓
SELECT * FROM scheduled_tasks
WHERE next_run <= now() AND is_active = true
    ↓
For each due schedule:
    ├─ Expand payload template ({date}, {timestamp})
    ├─ TaskQueueService.enqueue()
    ├─ UPDATE scheduled_tasks SET
    │    last_run = now(),
    │    next_run = calculate_next(cron),
    │    run_count = run_count + 1,
    │    last_task_id = task_id
    └─ COMMIT
    ↓
Task Worker picks up enqueued task
    ↓
Task Executor executes (episode_gen, rss_fetch, etc.)
```

**4. User Attempts to Access Admin Schedule** (Authorization Failure):
```
User (not admin)
    ↓
POST /api/v1/admin/schedules
Authorization: Bearer {user_token}
    ↓
Middleware: require_admin
    ├─ Validate JWT: ✅ Valid token
    ├─ Check role: ❌ user.role != 'admin'
    └─ Log: authorization_failed (user_id, endpoint)
    ↓
Response: 403 Forbidden
{
  "detail": "Admin access required"
}
```

**5. User Attempts to Schedule Other User's Podcast** (Authorization Failure):
```
User A (user_id=10, doesn't own podcast_id=123)
    ↓
POST /api/v1/podcasts/123/schedules
Authorization: Bearer {user_a_token}
    ↓
Middleware: require_user ✅
    ↓
Endpoint: check_podcast_ownership(user_id=10, podcast_id=123)
    ├─ Query: SELECT user_id FROM podcasts WHERE podcast_id=123
    ├─ Result: user_id=20 (owned by User B)
    ├─ Check: 10 != 20 ❌
    └─ Log: unauthorized_podcast_access (user_id=10, podcast_id=123)
    ↓
Response: 403 Forbidden
{
  "detail": "You don't have permission to manage this podcast"
}
```

### Database Schema

**Existing Table** (no changes required):
```sql
CREATE TABLE scheduled_tasks (
    schedule_id SERIAL PRIMARY KEY,
    task_type VARCHAR(100) NOT NULL,  -- 'episode_generation', 'rss_fetch_single', 'classify_articles'
    payload_template JSONB NOT NULL DEFAULT '{}',  -- {"podcast_id": 123, "date": "{date}"}
    cron_expression VARCHAR(100) NOT NULL,  -- '0 6 * * *' (daily at 6 AM)
    is_active BOOLEAN NOT NULL DEFAULT true,
    description TEXT,
    last_run TIMESTAMP WITH TIME ZONE,
    next_run TIMESTAMP WITH TIME ZONE,
    run_count INTEGER NOT NULL DEFAULT 0,
    last_task_id INTEGER,
    created_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

CREATE INDEX idx_scheduled_tasks_due ON scheduled_tasks (is_active, next_run);
```

**Task Types and Permission Levels**:

| Task Type | User API | Admin API | Description |
|-----------|----------|-----------|-------------|
| `episode_generation` | ✅ Allowed | ✅ Allowed | Create and process new episode for podcast |
| `rss_fetch_single` | ❌ Forbidden | ✅ Allowed | Fetch articles from single RSS source |
| `rss_fetch_all` | ❌ Forbidden | ✅ Allowed | Fetch articles from all active RSS sources |
| `classify_articles` | ❌ Forbidden | ✅ Allowed | Classify unclassified articles for podcast |

---

## Implementation Plan

### Phase 1: Complete TaskScheduler Service (2 days)

#### Task 1.1: Implement `process_due_schedules()` Method

**File**: `backend/app/services/task_scheduler.py`

**Requirements**:
- Query `scheduled_tasks` for due tasks: `next_run <= now() AND is_active = true`
- Execute each due task sequentially (or with controlled concurrency)
- Update `last_run`, `next_run`, `run_count`, `last_task_id` after execution
- Handle errors gracefully (log but don't fail entire batch)
- Return count of processed schedules

**Implementation**:

```python
async def process_due_schedules(self, current_time: Optional[datetime] = None) -> int:
    """
    Process all due scheduled tasks.

    Called by scheduler daemon to execute tasks that are due to run.

    Args:
        current_time: Current time (for testing, defaults to now())

    Returns:
        Number of schedules processed
    """
    if current_time is None:
        current_time = datetime.now(timezone.utc)

    # Query due schedules
    result = await self.session.execute(
        select(ScheduledTask)
        .where(
            ScheduledTask.is_active == True,
            ScheduledTask.next_run <= current_time
        )
        .order_by(ScheduledTask.next_run)
    )
    due_schedules = result.scalars().all()

    if not due_schedules:
        return 0

    logger.info(
        "processing_due_schedules",
        count=len(due_schedules),
        current_time=current_time.isoformat()
    )

    processed_count = 0

    for scheduled in due_schedules:
        try:
            # Execute scheduled task
            await self._execute_scheduled_task(scheduled.schedule_id)
            processed_count += 1

        except Exception as e:
            logger.error(
                "scheduled_task_execution_failed",
                schedule_id=scheduled.schedule_id,
                task_type=scheduled.task_type,
                error=str(e),
                exc_info=True
            )
            # Continue processing other schedules

    logger.info(
        "due_schedules_processed",
        total=len(due_schedules),
        successful=processed_count,
        failed=len(due_schedules) - processed_count
    )

    return processed_count
```

**Tests** (`backend/tests/unit/services/test_task_scheduler.py`):
- `test_process_due_schedules_with_no_due_tasks`: Returns 0, no tasks executed
- `test_process_due_schedules_with_one_due_task`: Executes task, updates fields
- `test_process_due_schedules_with_multiple_due_tasks`: Processes all due tasks
- `test_process_due_schedules_skips_inactive_tasks`: Only processes active tasks
- `test_process_due_schedules_skips_future_tasks`: Only processes tasks with `next_run <= now`
- `test_process_due_schedules_handles_execution_errors`: Logs error, continues processing
- `test_process_due_schedules_updates_last_run_and_next_run`: Verifies field updates
- `test_process_due_schedules_increments_run_count`: Verifies counter increment

---

### Phase 2: User-Level Podcast Scheduling APIs (3 days)

#### Task 2.1: Podcast Ownership Middleware

**File**: `backend/app/core/auth.py` (extend existing)

**Implementation**:

```python
async def check_podcast_ownership(
    podcast_id: int,
    user_id: int,
    session: AsyncSession
) -> bool:
    """
    Check if user owns the specified podcast.

    Args:
        podcast_id: Podcast ID
        user_id: User ID from JWT token
        session: Database session

    Returns:
        True if user owns podcast, False otherwise
    """
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        return False

    # Assuming podcasts have user_id or owner_id field
    # Adjust based on actual schema
    return podcast.user_id == user_id


async def require_podcast_ownership(
    podcast_id: int,
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
) -> dict:
    """
    Dependency that requires user to own the podcast.

    Args:
        podcast_id: Podcast ID from path parameter
        user: Authenticated user from JWT
        session: Database session

    Returns:
        User dict if authorized

    Raises:
        HTTPException: 403 if user doesn't own podcast
        HTTPException: 404 if podcast doesn't exist
    """
    from fastapi import HTTPException, status

    # Check if podcast exists
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    # Check ownership
    if podcast.user_id != user["user_id"]:
        logger.warning(
            "unauthorized_podcast_access",
            user_id=user["user_id"],
            podcast_id=podcast_id,
            owner_id=podcast.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to manage this podcast"
        )

    return user
```

#### Task 2.2: User Podcast Schedule Endpoints

**File**: `backend/app/api/v1/podcasts.py` (extend existing)

**Endpoints**:

**POST /api/v1/podcasts/{podcast_id}/schedules**: Create episode schedule
```json
{
  "cron_expression": "0 6 * * *",
  "description": "Daily morning episode at 6 AM"
}
```

**GET /api/v1/podcasts/{podcast_id}/schedules**: List podcast schedules

**GET /api/v1/podcasts/{podcast_id}/schedules/{schedule_id}**: Get schedule details

**PATCH /api/v1/podcasts/{podcast_id}/schedules/{schedule_id}**: Update schedule

**DELETE /api/v1/podcasts/{podcast_id}/schedules/{schedule_id}**: Delete schedule

**POST /api/v1/podcasts/{podcast_id}/schedules/{schedule_id}/activate**: Activate

**POST /api/v1/podcasts/{podcast_id}/schedules/{schedule_id}/deactivate**: Deactivate

**Implementation**:

```python
"""
Podcast Schedule Management (User-Level)

Authenticated users can schedule recurring episode generation for their own podcasts.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, validator
from typing import Optional

from app.core.database import get_db
from app.core.auth import require_user, require_podcast_ownership
from app.services.task_scheduler import TaskScheduler

router = APIRouter()


class PodcastScheduleCreateRequest(BaseModel):
    """Request schema for creating podcast episode schedule"""
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 6 * * *')")
    description: Optional[str] = Field(None, description="Human-readable description")

    @validator('cron_expression')
    def validate_cron(cls, v):
        # Basic cron validation (5 fields)
        parts = v.split()
        if len(parts) != 5:
            raise ValueError("Cron expression must have 5 fields")
        return v


class PodcastScheduleUpdateRequest(BaseModel):
    """Request schema for updating podcast episode schedule"""
    cron_expression: Optional[str] = Field(None, description="New cron expression")
    description: Optional[str] = Field(None, description="New description")


@router.post(
    "/{podcast_id}/schedules",
    status_code=status.HTTP_201_CREATED,
    summary="Create episode generation schedule",
    description="""
    Create recurring episode generation schedule for your podcast.

    **Authorization**: Requires authentication. You must own the podcast.

    **Example cron expressions**:
    - `0 6 * * *` - Daily at 6 AM UTC
    - `0 8 * * 1` - Weekly on Mondays at 8 AM UTC
    - `0 18 * * 1-5` - Weekdays at 6 PM UTC

    **Note**: Cron times are in UTC. Convert your local time to UTC.
    """
)
async def create_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    request: PodcastScheduleCreateRequest = ...,
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """
    Create episode generation schedule for podcast.

    User must own the podcast to create schedules.
    """
    # Check podcast ownership
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    if podcast.user_id != user["user_id"]:
        logger.warning(
            "unauthorized_podcast_schedule_create",
            user_id=user["user_id"],
            podcast_id=podcast_id,
            owner_id=podcast.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to manage this podcast"
        )

    # Create schedule
    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type="episode_generation",  # ONLY allowed type for user API
            payload_template={
                "podcast_id": podcast_id,
                "date": "{date}"  # Will be expanded to current date
            },
            cron_expression=request.cron_expression,
            description=request.description or f"Episode generation for {podcast.title}",
            is_active=True
        )

        logger.info(
            "podcast_schedule_created",
            user_id=user["user_id"],
            podcast_id=podcast_id,
            schedule_id=schedule_id,
            cron_expression=request.cron_expression
        )

        return {
            "schedule_id": schedule_id,
            "message": "Episode generation schedule created successfully"
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/{podcast_id}/schedules",
    summary="List podcast schedules",
    description="List all episode generation schedules for your podcast."
)
async def list_podcast_schedules(
    podcast_id: int = Path(..., description="Podcast ID"),
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """
    List all schedules for user's podcast.
    """
    # Check podcast ownership
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    if podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this podcast's schedules"
        )

    # Query schedules with podcast_id in payload
    from app.models.scheduled_task import ScheduledTask

    result = await session.execute(
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload_template.contains({"podcast_id": podcast_id})
        )
    )
    schedules = result.scalars().all()

    return {
        "schedules": [s.to_dict() for s in schedules],
        "total": len(schedules)
    }


@router.get(
    "/{podcast_id}/schedules/{schedule_id}",
    summary="Get schedule details",
    description="Get details of specific episode generation schedule."
)
async def get_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """Get details of specific podcast schedule"""
    # Check podcast ownership
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Podcast not found"
        )

    if podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to view this podcast's schedules"
        )

    # Get schedule
    from app.models.scheduled_task import ScheduledTask

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Verify schedule belongs to this podcast
    if scheduled.payload_template.get("podcast_id") != podcast_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found for this podcast"
        )

    return scheduled.to_dict()


@router.patch(
    "/{podcast_id}/schedules/{schedule_id}",
    summary="Update schedule",
    description="Update episode generation schedule cron expression or description."
)
async def update_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    request: PodcastScheduleUpdateRequest = ...,
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """Update podcast schedule"""
    # Check podcast ownership (same as above)
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast or podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized"
        )

    # Get schedule and verify ownership
    from app.models.scheduled_task import ScheduledTask

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled or scheduled.payload_template.get("podcast_id") != podcast_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Update schedule
    scheduler = TaskScheduler(session)

    try:
        if request.cron_expression:
            await scheduler.update_cron_expression(schedule_id, request.cron_expression)

        if request.description is not None:
            scheduled.description = request.description
            await session.commit()

        logger.info(
            "podcast_schedule_updated",
            user_id=user["user_id"],
            podcast_id=podcast_id,
            schedule_id=schedule_id
        )

        return {"message": "Schedule updated successfully"}

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete(
    "/{podcast_id}/schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete schedule",
    description="Delete episode generation schedule."
)
async def delete_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """Delete podcast schedule"""
    # Check ownership (same pattern as above)
    from app.models import Podcast
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast or podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized"
        )

    # Verify schedule belongs to podcast
    from app.models.scheduled_task import ScheduledTask

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled or scheduled.payload_template.get("podcast_id") != podcast_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Delete schedule
    scheduler = TaskScheduler(session)
    await scheduler.delete_scheduled_task(schedule_id)

    logger.info(
        "podcast_schedule_deleted",
        user_id=user["user_id"],
        podcast_id=podcast_id,
        schedule_id=schedule_id
    )


@router.post(
    "/{podcast_id}/schedules/{schedule_id}/activate",
    summary="Activate schedule",
    description="Activate episode generation schedule (resume scheduling)."
)
async def activate_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """Activate podcast schedule"""
    # Check ownership and verify schedule (same pattern)
    from app.models import Podcast
    from app.models.scheduled_task import ScheduledTask
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast or podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized"
        )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled or scheduled.payload_template.get("podcast_id") != podcast_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Activate
    scheduler = TaskScheduler(session)
    await scheduler.activate_scheduled_task(schedule_id)

    logger.info(
        "podcast_schedule_activated",
        user_id=user["user_id"],
        podcast_id=podcast_id,
        schedule_id=schedule_id
    )

    return {"message": "Schedule activated successfully"}


@router.post(
    "/{podcast_id}/schedules/{schedule_id}/deactivate",
    summary="Deactivate schedule",
    description="Deactivate episode generation schedule (pause scheduling)."
)
async def deactivate_podcast_schedule(
    podcast_id: int = Path(..., description="Podcast ID"),
    schedule_id: int = Path(..., description="Schedule ID"),
    user: dict = Depends(require_user),
    session: AsyncSession = Depends(get_db)
):
    """Deactivate podcast schedule"""
    # Check ownership (same pattern)
    from app.models import Podcast
    from app.models.scheduled_task import ScheduledTask
    from sqlalchemy import select

    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast or podcast.user_id != user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized"
        )

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled or scheduled.payload_template.get("podcast_id") != podcast_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    # Deactivate
    scheduler = TaskScheduler(session)
    await scheduler.deactivate_scheduled_task(schedule_id)

    logger.info(
        "podcast_schedule_deactivated",
        user_id=user["user_id"],
        podcast_id=podcast_id,
        schedule_id=schedule_id
    )

    return {"message": "Schedule deactivated successfully"}
```

**Tests** (`backend/tests/integration/api/test_podcast_schedules_user.py`):
- `test_create_podcast_schedule_success`: User creates schedule for own podcast
- `test_create_podcast_schedule_forbidden`: User tries to schedule other user's podcast (403)
- `test_list_podcast_schedules_own_podcast`: User lists own podcast schedules
- `test_list_podcast_schedules_other_podcast`: User tries to list other podcast (403)
- `test_get_podcast_schedule_success`: User gets own schedule details
- `test_update_podcast_schedule_success`: User updates own schedule
- `test_delete_podcast_schedule_success`: User deletes own schedule
- `test_activate_deactivate_podcast_schedule`: User activates/deactivates own schedule
- `test_unauthenticated_access_denied`: No token returns 401

---

### Phase 3: Admin-Level System Scheduling APIs (3 days)

#### Task 3.1: Admin Schedule Management Endpoints

**File**: `backend/app/api/v1/admin/schedules.py` (new file)

**Endpoints**:

**POST /api/v1/admin/schedules**: Create system-level schedule
**GET /api/v1/admin/schedules**: List all schedules
**GET /api/v1/admin/schedules/{id}**: Get schedule details
**PATCH /api/v1/admin/schedules/{id}**: Update schedule
**DELETE /api/v1/admin/schedules/{id}**: Delete schedule
**POST /api/v1/admin/schedules/{id}/activate**: Activate
**POST /api/v1/admin/schedules/{id}/deactivate**: Deactivate

**Implementation**:

```python
"""
Admin Schedule Management API

Admin-only endpoints for managing system-level scheduled tasks:
- RSS feed ingestion schedules
- Article classification schedules
- System maintenance schedules
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, validator
from typing import Optional

from app.core.database import get_db
from app.core.auth import require_admin
from app.services.task_scheduler import TaskScheduler

router = APIRouter(
    prefix="/admin/schedules",
    tags=["admin", "schedules"],
    dependencies=[Depends(require_admin)]
)


class AdminScheduleCreateRequest(BaseModel):
    """Request schema for creating system-level scheduled task"""
    task_type: str = Field(..., description="Task type: rss_fetch_single, rss_fetch_all, classify_articles")
    payload_template: dict = Field(..., description="Payload template with placeholders")
    cron_expression: str = Field(..., description="Cron expression (e.g., '0 */6 * * *')")
    description: Optional[str] = Field(None, description="Human-readable description")
    is_active: bool = Field(True, description="Whether schedule is active")

    @validator('task_type')
    def validate_task_type(cls, v):
        # Only admin-level task types allowed
        allowed = ['rss_fetch_single', 'rss_fetch_all', 'classify_articles', 'episode_generation']
        if v not in allowed:
            raise ValueError(f"task_type must be one of: {', '.join(allowed)}")
        return v

    @validator('cron_expression')
    def validate_cron(cls, v):
        parts = v.split()
        if len(parts) != 5:
            raise ValueError("Cron expression must have 5 fields")
        return v


class AdminScheduleUpdateRequest(BaseModel):
    """Request schema for updating system-level scheduled task"""
    cron_expression: Optional[str] = Field(None, description="New cron expression")
    description: Optional[str] = Field(None, description="New description")
    payload_template: Optional[dict] = Field(None, description="New payload template")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_admin_schedule(
    request: AdminScheduleCreateRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Create system-level scheduled task.

    **Admin only**. Create schedules for RSS fetching, classification, etc.

    **Allowed task types**:
    - `rss_fetch_single`: Fetch single RSS source
    - `rss_fetch_all`: Fetch all active RSS sources
    - `classify_articles`: Classify articles for podcast
    - `episode_generation`: Generate episode (also available to users)
    """
    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type=request.task_type,
            payload_template=request.payload_template,
            cron_expression=request.cron_expression,
            description=request.description,
            is_active=request.is_active
        )

        logger.info(
            "admin_schedule_created",
            schedule_id=schedule_id,
            task_type=request.task_type,
            cron_expression=request.cron_expression
        )

        return {
            "schedule_id": schedule_id,
            "message": "Admin schedule created successfully"
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("")
async def list_admin_schedules(
    active_only: bool = False,
    task_type: Optional[str] = None,
    session: AsyncSession = Depends(get_db)
):
    """
    List all system-level schedules.

    **Admin only**. View all schedules including RSS, classification, and episodes.

    Query parameters:
    - `active_only`: Filter to only active schedules
    - `task_type`: Filter by task type
    """
    scheduler = TaskScheduler(session)
    schedules = await scheduler.list_scheduled_tasks(active_only=active_only)

    # Filter by task_type if provided
    if task_type:
        schedules = [s for s in schedules if s["task_type"] == task_type]

    return {
        "schedules": schedules,
        "total": len(schedules)
    }


@router.get("/{schedule_id}")
async def get_admin_schedule(
    schedule_id: int,
    session: AsyncSession = Depends(get_db)
):
    """
    Get details of specific schedule.

    **Admin only**.
    """
    from app.models.scheduled_task import ScheduledTask
    from sqlalchemy import select

    result = await session.execute(
        select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )

    return scheduled.to_dict()


@router.patch("/{schedule_id}")
async def update_admin_schedule(
    schedule_id: int,
    request: AdminScheduleUpdateRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Update system-level schedule.

    **Admin only**. Can update cron expression, description, or payload template.
    """
    scheduler = TaskScheduler(session)

    try:
        # Update cron expression if provided
        if request.cron_expression:
            await scheduler.update_cron_expression(schedule_id, request.cron_expression)

        # Update other fields if provided
        if request.description is not None or request.payload_template is not None:
            from app.models.scheduled_task import ScheduledTask
            from sqlalchemy import select

            result = await session.execute(
                select(ScheduledTask).where(ScheduledTask.schedule_id == schedule_id)
            )
            scheduled = result.scalar_one_or_none()

            if not scheduled:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Schedule not found"
                )

            if request.description is not None:
                scheduled.description = request.description
            if request.payload_template is not None:
                scheduled.payload_template = request.payload_template

            await session.commit()

        logger.info(
            "admin_schedule_updated",
            schedule_id=schedule_id
        )

        return {"message": "Admin schedule updated successfully"}

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_admin_schedule(
    schedule_id: int,
    session: AsyncSession = Depends(get_db)
):
    """
    Delete system-level schedule.

    **Admin only**.
    """
    scheduler = TaskScheduler(session)

    try:
        await scheduler.delete_scheduled_task(schedule_id)

        logger.info(
            "admin_schedule_deleted",
            schedule_id=schedule_id
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )


@router.post("/{schedule_id}/activate")
async def activate_admin_schedule(
    schedule_id: int,
    session: AsyncSession = Depends(get_db)
):
    """
    Activate system-level schedule.

    **Admin only**. Resume schedule execution.
    """
    scheduler = TaskScheduler(session)

    try:
        await scheduler.activate_scheduled_task(schedule_id)

        logger.info(
            "admin_schedule_activated",
            schedule_id=schedule_id
        )

        return {"message": "Admin schedule activated successfully"}
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )


@router.post("/{schedule_id}/deactivate")
async def deactivate_admin_schedule(
    schedule_id: int,
    session: AsyncSession = Depends(get_db)
):
    """
    Deactivate system-level schedule.

    **Admin only**. Pause schedule execution.
    """
    scheduler = TaskScheduler(session)

    await scheduler.deactivate_scheduled_task(schedule_id)

    logger.info(
        "admin_schedule_deactivated",
        schedule_id=schedule_id
    )

    return {"message": "Admin schedule deactivated successfully"}
```

**Tests** (`backend/tests/integration/api/test_admin_schedules.py`):
- `test_admin_create_rss_schedule`: Admin creates RSS fetch schedule
- `test_admin_create_classification_schedule`: Admin creates classification schedule
- `test_admin_list_all_schedules`: Admin lists all schedules (user + admin)
- `test_admin_update_schedule`: Admin updates any schedule
- `test_admin_delete_schedule`: Admin deletes any schedule
- `test_non_admin_access_denied`: Regular user gets 403 on admin endpoints
- `test_admin_create_invalid_task_type`: Returns 400 for invalid task type

#### Task 3.2: RSS Source Automatic Scheduling

**File**: `backend/app/services/rss_source_service.py` (extend existing)

**Implementation**:

```python
async def create_rss_source_with_schedule(
    self,
    rss_name: str,
    feed_url: str,
    fetch_interval_minutes: int = 360,
    is_active: bool = True
) -> tuple[int, int]:
    """
    Create RSS source and automatic fetch schedule.

    **Admin only**. Called by admin API when creating RSS source.

    Args:
        rss_name: RSS source name
        feed_url: RSS feed URL
        fetch_interval_minutes: Fetch frequency (default: 6 hours)
        is_active: Whether source is active

    Returns:
        (rss_id, schedule_id): IDs of created source and schedule
    """
    from app.models.rss import RSSSource

    # Create RSS source
    source = RSSSource(
        rss_name=rss_name,
        feed_url=feed_url,
        fetch_interval_minutes=fetch_interval_minutes,
        is_active=is_active
    )
    self.session.add(source)
    await self.session.commit()
    await self.session.refresh(source)

    # Convert interval to cron expression
    # 360 minutes = 6 hours → "0 */6 * * *"
    hours = fetch_interval_minutes // 60
    cron = f"0 */{hours} * * *" if hours > 0 else "*/30 * * * *"

    # Create fetch schedule (admin-level)
    scheduler = TaskScheduler(self.session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="rss_fetch_single",
        payload_template={"source_id": source.rss_id},
        cron_expression=cron,
        description=f"Fetch RSS feed: {rss_name}",
        is_active=is_active
    )

    logger.info(
        "rss_source_with_schedule_created",
        rss_id=source.rss_id,
        schedule_id=schedule_id,
        fetch_interval_minutes=fetch_interval_minutes,
        cron_expression=cron
    )

    return source.rss_id, schedule_id


async def update_rss_source_schedule(
    self,
    rss_id: int,
    fetch_interval_minutes: int
) -> None:
    """
    Update RSS source fetch schedule when interval changes.

    **Admin only**.

    Args:
        rss_id: RSS source ID
        fetch_interval_minutes: New fetch frequency
    """
    from app.models.scheduled_task import ScheduledTask
    from sqlalchemy import select

    # Find schedule for this RSS source
    result = await self.session.execute(
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type == "rss_fetch_single",
            ScheduledTask.payload_template.contains({"source_id": rss_id})
        )
    )
    scheduled = result.scalar_one_or_none()

    if not scheduled:
        logger.warning(
            "rss_source_schedule_not_found",
            rss_id=rss_id
        )
        return

    # Convert interval to cron
    hours = fetch_interval_minutes // 60
    cron = f"0 */{hours} * * *" if hours > 0 else "*/30 * * * *"

    # Update schedule
    scheduler = TaskScheduler(self.session)
    await scheduler.update_cron_expression(scheduled.schedule_id, cron)

    logger.info(
        "rss_source_schedule_updated",
        rss_id=rss_id,
        schedule_id=scheduled.schedule_id,
        fetch_interval_minutes=fetch_interval_minutes,
        cron_expression=cron
    )
```

---

### Phase 4: Docker Service Integration (1 day)

#### Task 4.1: Add Scheduler Daemon to Docker Compose

**File**: `backend/docker-compose.yml`

```yaml
services:
  # ... existing services ...

  scheduler:
    build: .
    container_name: podforger_scheduler
    command: python -m app.workers.scheduler_daemon
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - ENVIRONMENT=${ENVIRONMENT:-production}
      - POLL_INTERVAL=60  # Poll every 60 seconds
    depends_on:
      - postgres
    restart: unless-stopped
    networks:
      - podforger_network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        compress: "true"
```

#### Task 4.2: Health Check Script

**File**: `backend/scripts/check_scheduler_health.sh`

```bash
#!/bin/bash
# Check if scheduler daemon is running and processing schedules

# Check if process is running
if ! pgrep -f "scheduler_daemon" > /dev/null; then
    echo "ERROR: Scheduler daemon not running"
    exit 1
fi

# Check last log entry (should be recent)
LAST_LOG=$(docker logs podforger_scheduler --tail 10 | grep "scheduler_daemon_processed_schedules" | tail -1)

if [ -z "$LAST_LOG" ]; then
    echo "WARNING: No recent schedule processing logs"
    exit 0
fi

echo "OK: Scheduler daemon running"
exit 0
```

---

## Testing Strategy

### Unit Tests

**File**: `backend/tests/unit/services/test_task_scheduler_enhanced.py`

Test `process_due_schedules()` method with various scenarios.

### Integration Tests - User APIs

**File**: `backend/tests/integration/api/test_podcast_schedules_user.py`

Test user-level podcast scheduling with authorization checks:
- Users can schedule own podcasts
- Users cannot schedule other users' podcasts (403)
- Unauthenticated requests fail (401)

### Integration Tests - Admin APIs

**File**: `backend/tests/integration/api/test_admin_schedules.py`

Test admin-level system scheduling with authorization checks:
- Admins can create/update/delete any schedule
- Regular users cannot access admin endpoints (403)
- Admins can create RSS and classification schedules

### E2E Tests

**File**: `backend/tests/e2e/test_scheduled_episode_generation.py`

Test complete flow from schedule creation to episode generation, covering both user and admin paths.

---

## Deployment & Operations

### Docker Compose Configuration

```yaml
# backend/docker-compose.yml

services:
  postgres:
    # ... existing config ...

  web:
    # ... existing config ...

  worker:
    # ... existing config ...

  scheduler:
    build: .
    container_name: podforger_scheduler
    command: python -m app.workers.scheduler_daemon
    environment:
      - DATABASE_URL=postgresql+asyncpg://podforger:${DB_PASSWORD}@postgres:5432/podforger
      - ENVIRONMENT=production
      - POLL_INTERVAL=60
    depends_on:
      - postgres
    restart: unless-stopped
    networks:
      - podforger_network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        compress: "true"
```

### Monitoring & Observability

**Key Metrics to Monitor**:
- Schedule execution count (per minute)
- Schedule execution errors
- Schedule processing latency
- Active schedule count
- Unauthorized access attempts (user scheduling other podcasts)

**Log Events**:
- `scheduler_daemon_loop_started`: Daemon polling loop started
- `processing_due_schedules`: Found N due schedules
- `scheduled_task_executed`: Schedule executed successfully
- `scheduled_task_execution_failed`: Schedule execution error
- `unauthorized_podcast_access`: User tried to schedule other user's podcast
- `podcast_schedule_created`: User created episode schedule
- `admin_schedule_created`: Admin created system schedule

---

## Future Enhancements

### Advanced Scheduling Features

**FE-1: Timezone Support for User Schedules**
- Store user timezone in `podcasts` or `users` table
- Convert cron to UTC for storage
- Display next_run in user's local timezone

**FE-2: Schedule Conflict Detection**
- Warn if user creates overlapping schedules for same podcast
- Detect if RSS fetch and classification would conflict

**FE-3: Schedule Templates**
- Predefined templates: "Daily Morning", "Weekly Monday", "Bi-Weekly"
- User-friendly schedule creation without cron syntax

**FE-4: Schedule Analytics Dashboard**
- View schedule execution history
- Success/failure rates per schedule
- Average execution time

---

## Summary

This design document provides a complete implementation plan for enhancing PodForger's task scheduling system with **dual permission levels**:

**User-Level** (Authenticated Users):
- Schedule recurring episode generation for their own podcasts
- Cannot access other users' podcasts or admin schedules
- User APIs: `/api/v1/podcasts/{id}/schedules`

**Admin-Level** (System Administrators):
- Manage RSS ingestion schedules
- Manage article classification schedules
- View and manage all schedules system-wide
- Admin APIs: `/api/v1/admin/schedules`

**Estimated Timeline**: 9 days (1.8 weeks)

**Key Deliverables**:
- ✅ Poll-based schedule processing for daemon
- ✅ User podcast scheduling APIs with ownership checks
- ✅ Admin system scheduling APIs with role checks
- ✅ Permission separation and authorization
- ✅ RSS source automatic scheduling
- ✅ Scheduler daemon Docker service
- ✅ 80%+ test coverage with permission tests
