# F106 - Scheduled Episode Visibility and Deferred Notifications

**Feature ID**: F106
**Version**: 1.0
**Last Updated**: 2026-01-06
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: [Pending]
**Workflow**: Workflow A - Full Pipeline (contract/schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (9 phases)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: API schema changes documented BEFORE implementation
- **Expected Outputs**:
  - This design document
  - Alembic migration for field rename
  - Updated `docs/db_datamodel.md`
  - Updated `docs/api-design.md`

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

This feature addresses a critical issue with scheduled episode visibility and notifications. Currently:

1. **Problem 1: Visibility Bug** - Episodes generated via schedule become visible to users immediately after generation completes, even if the scheduled publication time hasn't been reached yet. For example, an episode scheduled for 09:00 that starts generating at 08:45 (RTF offset) becomes visible at ~08:50 when generation completes.

2. **Problem 2: Notification Timing** - Notifications (in-app and email) are sent immediately when episode generation completes, rather than at the scheduled publication time.

3. **Problem 3: Field Naming Confusion** - The existing field `published_at` (F025 - public library publishing) is confusingly named similar to `published_date` (currently unused), making code understanding difficult.

**Solution**:
- Use the existing but unused `published_date` field to store the scheduled visibility time
- Rename `published_at` to `public_published_date` for clarity (breaking change)
- Filter episode queries by `published_date` to control visibility
- Defer notifications using the existing task queue `scheduled_at` capability

### Feature ID
- **ID**: F106
- **Phase**: Phase 5 (Polish)
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - F025: Public/Private Episodes (the field being renamed)
  - F060: Schedule Enhancement (RTF offset calculation)
- **Blocks**: None

### Affected Modules
Check all that apply:
- [x] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [ ] TTS Service
- [x] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase5_overview.md`
- **API Design**: `docs/api-design.md` (episode endpoints affected)
- **Database Schema**: `docs/db_datamodel.md` (episodes table)

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2026_01_06_1000_f106_scheduled_visibility.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
This migration:
1. Renames `published_at` column to `public_published_date` in the episodes table
2. Updates the constraint `check_published_at_requires_public` to `check_public_published_date_requires_public`
3. Updates indexes that reference `published_at` to use `public_published_date`
4. Adds an index on `published_date` for efficient visibility filtering

#### Migration SQL (upgrade)
```sql
-- 1. Rename published_at column to public_published_date
ALTER TABLE episodes RENAME COLUMN published_at TO public_published_date;

-- 2. Rename constraint
ALTER TABLE episodes RENAME CONSTRAINT check_published_at_requires_public
    TO check_public_published_date_requires_public;

-- 3. Drop old indexes
DROP INDEX IF EXISTS idx_episodes_is_public_published_at;
DROP INDEX IF EXISTS idx_episodes_podcast_public;

-- 4. Create new indexes with updated column name
CREATE INDEX idx_episodes_is_public_public_published_date
    ON episodes(is_public, public_published_date DESC)
    WHERE is_public = true;

CREATE INDEX idx_episodes_podcast_public
    ON episodes(podcast_id, is_public, public_published_date DESC)
    WHERE is_public = true;

-- 5. Add index for published_date visibility filtering (F106)
CREATE INDEX idx_episodes_published_date
    ON episodes(published_date)
    WHERE published_date IS NOT NULL;

-- 6. Add composite index for user visibility queries
CREATE INDEX idx_episodes_podcast_published_date
    ON episodes(podcast_id, published_date DESC NULLS FIRST)
    WHERE is_active = true;
```

#### Migration SQL (downgrade)
```sql
-- 1. Drop new indexes
DROP INDEX IF EXISTS idx_episodes_podcast_published_date;
DROP INDEX IF EXISTS idx_episodes_published_date;
DROP INDEX IF EXISTS idx_episodes_is_public_public_published_date;
DROP INDEX IF EXISTS idx_episodes_podcast_public;

-- 2. Create original indexes
CREATE INDEX idx_episodes_is_public_published_at
    ON episodes(is_public, published_at DESC)
    WHERE is_public = true;

CREATE INDEX idx_episodes_podcast_public
    ON episodes(podcast_id, is_public, published_at DESC)
    WHERE is_public = true;

-- 3. Rename constraint back
ALTER TABLE episodes RENAME CONSTRAINT check_public_published_date_requires_public
    TO check_published_at_requires_public;

-- 4. Rename column back
ALTER TABLE episodes RENAME COLUMN public_published_date TO published_at;
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Tables Modified

**Table Name**: `episodes`

**Action**: [x] Modified Existing

**Fields Modified**:
| Field Name | Old Name | Type | Nullable | Default | Description |
|------------|----------|------|----------|---------|-------------|
| public_published_date | published_at | TIMESTAMPTZ | YES | NULL | **[F025]** Timestamp when episode was first published publicly. Set when `is_public` changes to `true`. Renamed from `published_at` for clarity |

**Fields Now Used (Previously Unused)**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| published_date | TIMESTAMPTZ | YES | NULL | **[F106]** Scheduled visibility time. Episodes are only visible to users when `NOW() >= published_date` (or when `published_date IS NULL` for immediate visibility). For scheduled episodes, set to the scheduled launch time. For manual episodes, set to `NOW()` at creation |

**Indexes Added**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_episodes_published_date | published_date | BTREE | **[F106]** Efficient visibility filtering |
| idx_episodes_podcast_published_date | podcast_id, published_date DESC NULLS FIRST | BTREE (Partial: is_active = true) | **[F106]** User episode list queries with visibility |

**Indexes Modified**:
| Old Index Name | New Index Name | Purpose |
|----------------|----------------|---------|
| idx_episodes_is_public_published_at | idx_episodes_is_public_public_published_date | **[F025]** Public episode queries |

**Constraints Modified**:
| Old Constraint Name | New Constraint Name | Definition |
|---------------------|---------------------|------------|
| check_published_at_requires_public | check_public_published_date_requires_public | (is_public = false AND public_published_date IS NULL) OR (is_public = true) |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Modified table section (episodes table)
- [x] Indexes section
- [x] Constraints section

**Documentation Snippet** (update in db_datamodel.md):
```markdown
#### Table: `episodes`

**Fields** (updated):
| Field                  | Type                     | Nullable | Default           | Description                   |
|------------------------|--------------------------|----------|-------------------|-------------------------------|
| ...existing fields...  |                          |          |                   |                               |
| published_date         | TIMESTAMP WITH TIME ZONE | YES      | NULL              | **[F106]** Scheduled visibility time. Episodes visible when `NOW() >= published_date` or when NULL (immediate) |
| public_published_date  | TIMESTAMP WITH TIME ZONE | YES      | NULL              | **[F025]** Timestamp when episode was first published publicly (renamed from `published_at`) |

**Indexes** (updated):
- INDEX: `idx_episodes_published_date` on (published_date) WHERE published_date IS NOT NULL -- **[F106]** Visibility filtering
- INDEX: `idx_episodes_podcast_published_date` on (podcast_id, published_date DESC NULLS FIRST) WHERE is_active = true -- **[F106]** User queries
- INDEX: `idx_episodes_is_public_public_published_date` on (is_public, public_published_date DESC) WHERE is_public = true -- **[F025]** Public queries

**Constraints** (updated):
- CHECK: `check_public_published_date_requires_public` - **[F025]** (is_public = false AND public_published_date IS NULL) OR (is_public = true)
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [ ] Update episode factory fixtures to include `public_published_date` (rename from `published_at`)
- [ ] Add fixtures for `published_date` scenarios (scheduled vs immediate)

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with renamed field
- [ ] Foreign key constraints work in tests

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API endpoints will be modified (response schemas change)

---

### 3.1 Endpoints Modified

**All Episode Endpoints Returning Episode Data**

The following endpoints return episode data with the renamed field:

| Endpoint | Change |
|----------|--------|
| `GET /api/v1/podcasts/{id}/episodes` | Response field `published_at` → `public_published_date` |
| `GET /api/v1/episodes/{id}` | Response field `published_at` → `public_published_date` |
| `POST /api/v1/episodes/{id}/publish` | Response field `published_at` → `public_published_date` |
| `POST /api/v1/episodes/{id}/unpublish` | Response field `published_at` → `public_published_date` |
| `GET /api/v1/public/podcasts/{id}/episodes` | Response field `published_at` → `public_published_date` |
| `GET /api/v1/admin/episodes` | Response field `published_at` → `public_published_date` |

**Updated Response Schema**:
```json
{
  "episode_id": 123,
  "podcast_id": 456,
  "title": "Episode Title",
  "status": "completed",
  "is_public": true,
  "published_date": "2025-01-06T09:00:00Z",
  "public_published_date": "2025-01-06T10:00:00Z",
  "created_date": "2025-01-06T08:45:00Z",
  "completed_date": "2025-01-06T08:50:00Z"
}
```

**Field Semantics**:
- `published_date`: When the episode becomes visible to its owner (scheduled time or creation time)
- `public_published_date`: When the episode was made public (F025), only set when `is_public = true`

---

### 3.2 Episode Visibility Logic

**User Episode Queries** (non-admin):
```python
# Add to episode queries for regular users
query = query.where(
    or_(
        Episode.published_date.is_(None),
        Episode.published_date <= datetime.now(UTC)
    )
)
```

**Admin Episode Queries**:
```python
# Admin sees ALL episodes regardless of published_date
# No visibility filter applied
```

---

### 3.3 Pydantic Schema Changes

**File**: `backend/app/schemas/episode.py`

Update all episode response schemas:
```python
class EpisodeResponse(BaseModel):
    # ... existing fields ...
    published_date: datetime | None = None  # F106: Visibility time
    public_published_date: datetime | None = None  # F025: Public publish time (renamed)
    # Remove: published_at
```

---

### 3.4 Frontend/Backend URL Alignment Verification

**No URL changes** - Only response field name changes.

**Field Name Changes in API Responses**:
| Old Field Name | New Field Name | Affected Types |
|----------------|----------------|----------------|
| `published_at` | `public_published_date` | All episode response types |

---

### 3.5 docs/api-design.md Update

**Sections to Update**:
- [ ] Episode response schema documentation
- [ ] Field descriptions updated

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

The feature uses existing configuration:
- `rtf_schedule_value` in `podforger_config` (already exists, default 1.0)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test Files**:
- `backend/tests/unit/services/test_episode_service_f106.py`
- `backend/tests/unit/tasks/test_episode_tasks_f106.py`
- `backend/tests/unit/tasks/test_notification_tasks_f106.py`

**Test Cases Required**:

#### Episode Service Tests
```python
def test_create_episode_manual_sets_published_date_to_now():
    """Manual episode creation sets published_date to current time"""

def test_create_episode_scheduled_sets_published_date_to_scheduled_time():
    """Scheduled episode creation sets published_date to scheduled launch time"""

def test_get_episodes_filters_by_published_date():
    """User episode query excludes episodes with future published_date"""

def test_get_episodes_includes_null_published_date():
    """Episodes with NULL published_date are always visible"""

def test_admin_episodes_ignores_published_date():
    """Admin queries return all episodes regardless of published_date"""
```

#### Notification Deferral Tests
```python
def test_immediate_episode_sends_notification_immediately():
    """Non-scheduled episodes send notifications when generation completes"""

def test_scheduled_episode_defers_notification():
    """Scheduled episodes queue notification for published_date time"""

def test_deferred_notification_uses_task_queue_scheduled_at():
    """Deferred notification uses task queue scheduled_at parameter"""
```

#### RTF Offset Tests
```python
def test_rtf_offset_calculation_with_rtf_1_0():
    """RTF 1.0 with 15-min episode = 15-min offset"""

def test_rtf_offset_calculation_with_rtf_1_5():
    """RTF 1.5 with 20-min episode = 30-min offset"""

def test_scheduled_time_passed_to_episode_creation():
    """Scheduled time from payload is passed to episode service"""

def test_scheduled_time_converted_to_utc_datetime():
    """Scheduled time string + timezone correctly converted to UTC datetime"""
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_scheduled_episode_visibility.py`

**Test Cases Required**:
```python
async def test_full_schedule_flow_episode_visibility():
    """
    Integration test: Full schedule → generation → visibility flow
    1. Create schedule for 09:00
    2. Trigger scheduled task (simulating RTF offset trigger at 08:45)
    3. Verify episode created with published_date = 09:00
    4. Query episodes at 08:50 → episode NOT visible
    5. Query episodes at 09:01 → episode IS visible
    """

async def test_notification_sent_at_scheduled_time():
    """
    Integration test: Notification timing
    1. Create scheduled episode with published_date in future
    2. Complete episode generation
    3. Verify notification task queued with scheduled_at = published_date
    4. Verify notification not sent immediately
    """

async def test_admin_sees_all_episodes():
    """
    Integration test: Admin visibility
    1. Create episode with future published_date
    2. Query as admin → episode visible
    3. Query as user → episode NOT visible
    """
```

---

### 5.3 Frontend Tests

**Test Files**:
- `frontend/tests/unit/lib/types/episode.test.ts` - Type updates
- `frontend/tests/e2e/specs/scheduled-episode-visibility.spec.ts`

**Test Cases Required**:
```typescript
// Type tests
test('Episode type uses public_published_date not published_at', () => {
  // Verify TypeScript types updated correctly
});

// E2E test
test('Scheduled episode not visible before publish time', async () => {
  // Create schedule for future time
  // Trigger generation
  // Verify episode not in dashboard list
  // Fast-forward time (mock)
  // Verify episode now visible
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (episode queries require auth)
- [x] **Authorization Required**: Admin role for seeing all episodes
- [x] **Input Validation**: Scheduled time validation
- [x] **Output Sanitization**: N/A (datetime fields)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| scheduled_time | Valid HH:MM format, valid time values |
| user_timezone | Valid IANA timezone string |
| published_date | Must be valid datetime, cannot be in distant past |

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use parameterized statements (SQLAlchemy ORM)
- [x] **Authentication**: Episode queries require authenticated user
- [x] **Authorization**: Admin check for bypassing visibility filter
- [ ] No new user inputs requiring sanitization

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Episode list query (p95) | < 100ms | Query EXPLAIN |
| Visibility filter overhead | < 10ms | Query comparison |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Index added on `published_date` for visibility filtering
- [x] Composite index on `(podcast_id, published_date)` for user queries
- [x] Partial index condition `WHERE is_active = true` for efficiency

**Example Optimized Query**:
```sql
-- User episode query with visibility filter
SELECT * FROM episodes
WHERE podcast_id = $1
  AND is_active = true
  AND (published_date IS NULL OR published_date <= NOW())
ORDER BY published_date DESC NULLS FIRST
LIMIT 50;

-- Uses idx_episodes_podcast_published_date index
```

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Modify**:

| File | Changes |
|------|---------|
| `backend/app/models/episode.py` | Rename `published_at` → `public_published_date` |
| `backend/app/schemas/episode.py` | Update all episode schemas with new field name |
| `backend/app/services/episode_service.py` | Add `published_date` parameter to `create_episode()`, add visibility filter to queries |
| `backend/app/tasks/episode_tasks.py` | Pass `scheduled_time` to episode creation, calculate `published_date` |
| `backend/app/tasks/audio_tasks.py` | Defer notification if `published_date` is in future |
| `backend/app/api/v1/episodes.py` | Update response models |
| `backend/app/api/v1/podcasts.py` | Update episode list response models |

**New Task Type**:
| File | Changes |
|------|---------|
| `backend/app/tasks/notification_tasks.py` | New file: `send_episode_notification` task for deferred notifications |

---

### 8.2 Key Implementation Changes

#### Episode Creation with published_date

```python
# episode_service.py - Updated create_episode signature
async def create_episode(
    self,
    podcast_id: int,
    title: str | None = None,
    description: str | None = None,
    published_date: datetime | None = None,  # F106: New parameter
) -> Episode:
    """
    Create a new episode.

    Args:
        podcast_id: Podcast ID
        title: Optional episode title
        description: Optional episode description
        published_date: When episode becomes visible. NULL = immediate visibility.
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
        published_date=published_date or datetime.now(UTC),  # F106: Set visibility time
    )

    self.session.add(episode)
    await self.session.flush()
    return episode
```

#### Scheduled Episode Task

```python
# episode_tasks.py - Updated scheduled_episode_creation_task
@register_task("scheduled_episode_creation")
async def scheduled_episode_creation_task(payload: dict) -> dict[str, Any]:
    podcast_id = payload.get("podcast_id")
    schedule_id = payload.get("schedule_id")
    scheduled_time = payload.get("scheduled_time")  # "09:00"
    user_timezone = payload.get("user_timezone", "UTC")

    # F106: Calculate full published_date datetime
    published_date = None
    if scheduled_time:
        published_date = _calculate_published_date(scheduled_time, user_timezone)

    # Pass published_date to episode creation
    result = await episode_service.trigger_episode_generation(
        podcast_id,
        published_date=published_date,  # F106: New parameter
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
    """
    hour, minute = map(int, scheduled_time.split(":"))
    tz = ZoneInfo(user_timezone)
    today = datetime.now(tz).date()
    local_dt = datetime.combine(today, time(hour, minute), tzinfo=tz)
    return local_dt.astimezone(ZoneInfo("UTC"))
```

#### Visibility Filter

```python
# episode_service.py - Updated get_episodes_for_user
async def get_episodes_for_user(
    self,
    podcast_id: int,
    user_id: int,
    include_future: bool = False,  # F106: Admin override
) -> list[Episode]:
    """Get episodes visible to user."""
    query = select(Episode).where(
        Episode.podcast_id == podcast_id,
        Episode.is_active == True,
    )

    # F106: Apply visibility filter for non-admin users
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

#### Deferred Notification

```python
# audio_tasks.py - Updated notification logic
async def _handle_episode_completion(episode_id: int, session: AsyncSession):
    """Handle episode completion: notify or defer notification."""
    episode = await session.get(Episode, episode_id)

    if not episode:
        return

    now = datetime.now(UTC)

    # F106: Check if notification should be deferred
    if episode.published_date and episode.published_date > now:
        # Defer notification until published_date
        task_queue_service = TaskQueueService(session)
        await task_queue_service.enqueue(
            task_type="send_episode_notification",
            payload={
                "episode_id": episode_id,
                "user_id": episode.podcast.owner_id,  # Assume owner lookup
            },
            scheduled_at=episode.published_date,  # Deferred execution
        )
        logger.info(
            "episode_notification_deferred",
            episode_id=episode_id,
            scheduled_for=episode.published_date.isoformat(),
        )
    else:
        # Send notification immediately
        await notify_episode_completed(episode_id, session)
```

---

### 8.3 Frontend Implementation

**Files to Modify**:

| File | Changes |
|------|---------|
| `frontend/lib/types/episode.ts` | Rename `publishedAt` → `publicPublishedDate`, add `publishedDate` |
| `frontend/src/types/api/episodes.generated.ts` | Update generated types |
| All components using episode data | Update field references |

**TypeScript Type Changes**:
```typescript
// frontend/lib/types/episode.ts
export interface Episode {
  episodeId: number;
  podcastId: number;
  title: string | null;
  status: EpisodeStatus;
  isPublic: boolean;
  publishedDate: string | null;  // F106: Visibility time
  publicPublishedDate: string | null;  // F025: Renamed from publishedAt
  createdDate: string;
  completedDate: string | null;
}
```

---

### 8.4 TDD Implementation Workflow

**Step 1: RED - Write Failing Tests**
```python
# Tests for RTF offset + published_date flow
def test_scheduled_episode_has_correct_published_date():
    """Test that scheduled_time is converted to published_date"""
    payload = {
        "podcast_id": 1,
        "scheduled_time": "09:00",
        "user_timezone": "America/New_York",
    }

    result = await scheduled_episode_creation_task(payload)

    episode = await session.get(Episode, result["episode_id"])
    # published_date should be 09:00 EST converted to UTC (14:00 UTC during EST)
    assert episode.published_date is not None
    assert episode.published_date.hour == 14  # 09:00 EST = 14:00 UTC
```

**Step 2: GREEN - Minimal Implementation**
```python
# Implement _calculate_published_date and pass to episode creation
```

**Step 3: REFACTOR - Add Error Handling**
```python
# Add timezone validation, edge case handling
```

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Migration fails in production
- [ ] Episode visibility broken after deployment
- [ ] Notifications not sending correctly
- [ ] Frontend breaks due to field rename

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Rollback Database Migration**
```bash
cd backend
alembic downgrade -1
alembic current
```

**Step 3: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Run smoke tests
pytest tests/smoke/
```

---

### 9.2 Rollback Testing
- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

### Functional Criteria
- [ ] Scheduled episodes are NOT visible before their scheduled time
- [ ] Scheduled episodes become visible exactly at their scheduled time
- [ ] Manual episodes are visible immediately
- [ ] Admin users can see all episodes regardless of published_date
- [ ] In-app notifications sent at scheduled time (not generation time)
- [ ] Email notifications sent at scheduled time (not generation time)
- [ ] Field renamed from `published_at` to `public_published_date` in all APIs

### Technical Criteria
- [ ] Database migration applies cleanly
- [ ] Database migration rolls back cleanly
- [ ] All episode API responses use new field name
- [ ] Frontend TypeScript types updated
- [ ] No console errors or warnings

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] RTF offset tests verify correct calculation
- [ ] Visibility filter tests verify correct behavior

---

## 11. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] `CLAUDE.md` updated (if new patterns introduced)

### Database
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema

### API Alignment
- [ ] Backend endpoint responses updated
- [ ] Frontend types updated
- [ ] Request/response schemas match

### Code Review
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

### Deployment Ready
- [ ] Feature works locally
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt (Backend)**: `docs/prompts/F106-backend-implementation-prompt.md`
- **Implementation Prompt (Frontend)**: `docs/prompts/F106-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F106-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F106-agent-launch.md`

### Related Features
- **Depends On**: F025 (Public/Private Episodes), F060 (Schedule Enhancement)
- **Blocks**: None
- **Related**: F097 (Episode Notifications)

### Pull Request
- **PR Number**: #TBD
- **Git Branch**: `feature/F106-scheduled-episode-visibility`

---

**Document End**
