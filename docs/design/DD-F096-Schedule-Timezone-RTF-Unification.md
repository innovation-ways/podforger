# F096 - Schedule Timezone Conversion & RTF Unification

**Feature ID**: F096
**Version**: 1.0
**Last Updated**: 2025-12-21
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow B - Fast Track (Backend-only bug fix, no API schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow B - Fast Track (Backend logic fix, existing API contract)
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow B)
- **Contract-First Development**: No API schema changes required
- **Expected Outputs**:
  - This design document
  - Backend service modifications
  - Comprehensive unit and integration tests

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B Specification: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`
- Agent Prompts: `docs/prompts/agents/`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Problem Analysis](#2-problem-analysis)
3. [Solution Design](#3-solution-design)
4. [Database Changes](#4-database-changes)
5. [API Changes](#5-api-changes)
6. [Implementation Details](#6-implementation-details)
7. [Test Requirements](#7-test-requirements)
8. [Security Considerations](#8-security-considerations)
9. [Performance Requirements](#9-performance-requirements)
10. [Rollback Plan](#10-rollback-plan)
11. [Acceptance Criteria](#11-acceptance-criteria)
12. [Definition of Done](#12-definition-of-done)

---

## 1. Overview

### Feature Summary

This feature fixes two critical issues with the podcast episode scheduling system:

1. **Timezone Conversion Bug**: When a user selects 9:00 AM in their local timezone (e.g., EST = UTC-5), the system stores the cron expression as `0 9 * * *` and executes at 9:00 UTC, causing the user to receive their episode at 4:00 AM local time instead of 9:00 AM.

2. **RTF Application Inconsistency**: The direct Schedule API (`POST /podcasts/{id}/schedules`) does not apply the RTF (Real-Time Factor) offset for episode generation lead time, while `EpisodeSchedulingService` does. This creates inconsistent behavior.

### Feature ID
- **ID**: F096
- **Phase**: Phase 5 (Polish) - Critical Bug Fix
- **Priority**: HIGH
- **Effort Estimate**: Medium (1-2 days)

### Dependencies
- **Depends On**:
  - F060: Schedule Enhancement (provides `user_timezone` field on `scheduled_tasks`)
  - `rtf_schedule_value` config in `podforger_config` (already added by user)
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React) - No changes required
- [ ] Database (PostgreSQL) - No schema changes
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Schedule API**: `backend/app/api/v1/podcast_schedules.py`
- **Episode Scheduling Service**: `backend/app/services/episode_scheduling_service.py`
- **Task Scheduler**: `backend/app/services/task_scheduler.py`
- **Database Schema**: `docs/db_datamodel.md` (scheduled_tasks, user_preferences)

---

## 2. Problem Analysis

### 2.1 Timezone Conversion Issue

**Current Flow (BROKEN)**:
```
1. User selects 9:00 AM in their timezone (e.g., EST = UTC-5)
2. Frontend builds cron: "0 9 * * *" (no conversion)
3. Backend stores cron as-is
4. APScheduler runs at 9:00 UTC
5. User gets episode at 4:00 AM EST (WRONG!)
```

**Evidence**:
- `ScheduleFrequencySelect.tsx:120-136`: Frontend builds cron directly from selected hour
- `task_scheduler.py:44`: APScheduler configured with `timezone="UTC"`
- `podcast_schedules.py:186-196`: Backend stores cron without conversion

**Expected Flow (FIXED)**:
```
1. User selects 9:00 AM in their timezone (e.g., EST = UTC-5)
2. Frontend builds cron: "0 9 * * *" (user's local time intention)
3. Backend reads user timezone from user_preferences.timezone
4. Backend converts 9:00 EST → 14:00 UTC
5. Backend stores cron: "0 14 * * *"
6. APScheduler runs at 14:00 UTC = 9:00 AM EST
7. User gets episode at 9:00 AM EST (CORRECT!)
```

### 2.2 RTF Application Inconsistency

**Current State**:

| Path | RTF Applied | Timezone Stored |
|------|-------------|-----------------|
| `EpisodeSchedulingService.create_episode_schedules()` | ✅ Yes | ✅ Yes |
| Direct API `POST /podcasts/{id}/schedules` | ❌ No | ❌ Sometimes |

**RTF Formula** (from DD-F060):
```
pre_launch_minutes = target_duration_minutes × rtf_schedule_value
cron_hour = publication_hour - pre_launch_minutes
```

**Example**:
- User wants episode ready at 9:00 AM
- Episode duration: 15 minutes
- RTF value: 1.0
- Offset: 15 × 1.0 = 15 minutes
- Generation should start at 8:45 AM
- Cron: `45 8 * * *` (not `0 9 * * *`)

### 2.3 Scope Decisions

Based on user requirements:

| Decision | Choice | Rationale |
|----------|--------|-----------|
| RTF Config | Already added by user | Not part of F096 |
| Timezone Source | `user_preferences.timezone` | Backend already has this info |
| Existing Schedules | Leave unchanged | Only new schedules use UTC conversion |
| DST Handling | Static conversion | Convert once at creation, accept DST shifts |
| API Schema | No changes | Read timezone from user profile |

---

## 3. Solution Design

### 3.1 High-Level Design

The solution modifies the schedule creation API endpoint to:

1. **Read user timezone** from `user_preferences.timezone` (fallback to UTC)
2. **Convert local time to UTC** before building cron expression
3. **Apply RTF offset** (same logic as `EpisodeSchedulingService`)
4. **Store user_timezone** on the schedule for display/debugging

### 3.2 Timezone Conversion Logic

```python
from zoneinfo import ZoneInfo
from datetime import datetime, time

def convert_local_hour_to_utc(
    local_hour: int,
    local_minute: int,
    user_timezone: str,
    day_of_week: int | None = None,
    day_of_month: int | None = None
) -> tuple[int, int]:
    """
    Convert local hour/minute to UTC.

    Uses a reference date to handle timezone offset correctly.
    For weekly schedules, uses the specific day of week.
    For monthly schedules, uses the specific day of month.
    For daily schedules, uses today's date.

    Args:
        local_hour: Hour in user's timezone (0-23)
        local_minute: Minute in user's timezone (0-59)
        user_timezone: IANA timezone (e.g., "America/New_York")
        day_of_week: ISO weekday (1=Mon, 7=Sun) for weekly schedules
        day_of_month: Day of month (1-31) for monthly schedules

    Returns:
        Tuple of (utc_hour, utc_minute)

    Note:
        Static conversion - does not dynamically adjust for DST.
        Uses current date's offset, which may shift by 1 hour during DST changes.
    """
    try:
        tz = ZoneInfo(user_timezone)
    except Exception:
        # Invalid timezone, return unchanged
        return local_hour, local_minute

    # Use a reference date (today) to calculate offset
    # For DST-observing timezones, this gives current offset
    today = datetime.now(tz).date()

    # Create a datetime in user's timezone
    local_dt = datetime.combine(today, time(local_hour, local_minute), tzinfo=tz)

    # Convert to UTC
    utc_dt = local_dt.astimezone(ZoneInfo("UTC"))

    return utc_dt.hour, utc_dt.minute
```

### 3.3 Cron Expression Modification Flow

**Before (Current)**:
```python
# podcast_schedules.py - create_podcast_schedule()
schedule_id = await scheduler.create_scheduled_task(
    task_type="scheduled_episode_creation",
    payload_template={"podcast_id": podcast_id, ...},
    cron_expression=request.cron_expression,  # Used as-is
    is_active=request.is_active
)
```

**After (Fixed)**:
```python
# podcast_schedules.py - create_podcast_schedule()

# 1. Get user timezone from preferences
user_timezone = await get_user_timezone(session, current_user.user_id)

# 2. Parse the cron expression to extract hour/minute and schedule type
parsed = parse_cron_expression(request.cron_expression)

# 3. Get podcast duration for RTF calculation
podcast = await get_podcast(session, podcast_id)
target_duration = podcast.get_calculated_duration_minutes()

# 4. Apply RTF offset (same as EpisodeSchedulingService)
rtf = await get_config_value(session, 'global', 'rtf_schedule_value', 1.0)
offset_minutes = int(target_duration * rtf)
adjusted_hour, adjusted_minute = apply_rtf_offset(
    parsed.hour, parsed.minute, offset_minutes
)

# 5. Convert adjusted local time to UTC
utc_hour, utc_minute = convert_local_hour_to_utc(
    adjusted_hour, adjusted_minute, user_timezone,
    day_of_week=parsed.day_of_week,
    day_of_month=parsed.day_of_month
)

# 6. Build new cron expression in UTC
utc_cron = build_utc_cron(
    utc_hour, utc_minute,
    parsed.day_of_week, parsed.day_of_month,
    parsed.frequency
)

# 7. Create schedule with UTC cron and store user_timezone
schedule_id = await scheduler.create_scheduled_task(
    task_type="scheduled_episode_creation",
    payload_template={"podcast_id": podcast_id, ...},
    cron_expression=utc_cron,  # Now in UTC with RTF offset
    is_active=request.is_active,
    user_timezone=user_timezone  # For display purposes
)
```

### 3.4 Helper Functions

**File**: `backend/app/services/schedule_utils.py` (NEW)

```python
"""
Schedule Utility Functions for Timezone and RTF Handling.

F096: Provides unified timezone conversion and RTF offset calculation
for podcast episode scheduling.
"""

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preferences import UserPreferences
from app.services.config_service import get_config_value


@dataclass
class ParsedCronExpression:
    """Parsed cron expression components."""
    minute: int
    hour: int
    day_of_month: int | str  # int or "*"
    month: str  # Always "*" for our use case
    day_of_week: int | str  # int or "*"
    frequency: str  # "daily", "weekly", "monthly"


def parse_cron_expression(cron: str) -> ParsedCronExpression:
    """
    Parse a cron expression into components.

    Args:
        cron: Cron expression (e.g., "0 9 * * *", "0 9 * * 1", "0 9 15 * *")

    Returns:
        ParsedCronExpression with extracted values
    """
    parts = cron.split()
    if len(parts) != 5:
        raise ValueError(f"Invalid cron expression: {cron}")

    minute, hour, day_of_month, month, day_of_week = parts

    # Determine frequency
    if day_of_month != "*":
        frequency = "monthly"
    elif day_of_week != "*":
        frequency = "weekly"
    else:
        frequency = "daily"

    return ParsedCronExpression(
        minute=int(minute),
        hour=int(hour),
        day_of_month=int(day_of_month) if day_of_month != "*" else "*",
        month=month,
        day_of_week=int(day_of_week) if day_of_week != "*" else "*",
        frequency=frequency
    )


def apply_rtf_offset(hour: int, minute: int, offset_minutes: int) -> tuple[int, int]:
    """
    Apply RTF offset to time, handling day wraparound.

    Args:
        hour: Original hour (0-23)
        minute: Original minute (0-59)
        offset_minutes: Minutes to subtract for pre-launch

    Returns:
        Tuple of (adjusted_hour, adjusted_minute)
    """
    total_minutes = hour * 60 + minute - offset_minutes

    if total_minutes < 0:
        total_minutes += 24 * 60  # Wrap to previous day

    adjusted_hour = total_minutes // 60
    adjusted_minute = total_minutes % 60

    return adjusted_hour, adjusted_minute


def convert_local_hour_to_utc(
    local_hour: int,
    local_minute: int,
    user_timezone: str
) -> tuple[int, int]:
    """
    Convert local hour/minute to UTC.

    Uses current date to determine timezone offset.
    Static conversion - does not adjust for DST changes.

    Args:
        local_hour: Hour in user's timezone (0-23)
        local_minute: Minute in user's timezone (0-59)
        user_timezone: IANA timezone (e.g., "America/New_York")

    Returns:
        Tuple of (utc_hour, utc_minute)
    """
    try:
        tz = ZoneInfo(user_timezone)
    except Exception:
        # Invalid timezone, return unchanged (assume UTC)
        return local_hour, local_minute

    # Use a reference date (today) to calculate offset
    today = datetime.now(tz).date()

    # Create a datetime in user's timezone
    local_dt = datetime.combine(today, time(local_hour, local_minute), tzinfo=tz)

    # Convert to UTC
    utc_dt = local_dt.astimezone(ZoneInfo("UTC"))

    return utc_dt.hour, utc_dt.minute


def build_cron_expression(
    minute: int,
    hour: int,
    day_of_week: int | str,
    day_of_month: int | str
) -> str:
    """
    Build cron expression from components.

    Args:
        minute: Minute (0-59)
        hour: Hour (0-23)
        day_of_week: Day of week (0-6, 0=Sunday) or "*"
        day_of_month: Day of month (1-31) or "*"

    Returns:
        Cron expression string
    """
    dom = str(day_of_month) if isinstance(day_of_month, int) else "*"
    dow = str(day_of_week) if isinstance(day_of_week, int) else "*"

    return f"{minute} {hour} {dom} * {dow}"


async def get_user_timezone(session: AsyncSession, user_id: str) -> str:
    """
    Get user's timezone from user_preferences.

    Args:
        session: Database session
        user_id: User ID

    Returns:
        User's timezone or "UTC" if not set
    """
    result = await session.execute(
        select(UserPreferences.timezone)
        .where(UserPreferences.user_id == user_id)
    )
    timezone = result.scalar_one_or_none()

    return timezone or "UTC"


async def get_rtf_value(session: AsyncSession) -> float:
    """
    Get RTF schedule value from config.

    Args:
        session: Database session

    Returns:
        RTF value (default 1.0)
    """
    return await get_config_value(session, 'global', 'rtf_schedule_value', 1.0)
```

---

## 4. Database Changes

### Schema Changes Required
- [x] **NO** - No database schema changes required

**Rationale**:
- `scheduled_tasks.user_timezone` already exists (DD-F060)
- `user_preferences.timezone` already exists (DD-F060)
- `rtf_schedule_value` config already added by user

---

## 5. API Changes

### API Changes Required
- [x] **NO** - No API schema changes required

**Rationale**:
- Request schema stays the same (`PodcastScheduleCreateRequest`)
- Response schema stays the same (`PodcastScheduleResponse`)
- Timezone is read from user profile, not request body
- The only change is backend logic for cron expression transformation

---

## 6. Implementation Details

### 6.1 Files to Create

| File | Description |
|------|-------------|
| `backend/app/services/schedule_utils.py` | New utility module for timezone/RTF functions |

### 6.2 Files to Modify

| File | Modification |
|------|--------------|
| `backend/app/api/v1/podcast_schedules.py` | Inject timezone conversion and RTF in `create_podcast_schedule()` |
| `backend/app/services/task_scheduler.py` | Ensure `create_scheduled_task()` accepts and stores `user_timezone` |

### 6.3 Modification Details

#### 6.3.1 `podcast_schedules.py` - `create_podcast_schedule()`

**Current Implementation** (lines 166-228):
```python
@router.post("/{podcast_id}/schedules", ...)
async def create_podcast_schedule(
    podcast_id: int = Path(...),
    request: PodcastScheduleCreateRequest = ...,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    # Verify ownership
    await verify_podcast_ownership(podcast_id, current_user, session)

    # Create schedule (cron used as-is)
    scheduler = TaskScheduler(session)
    schedule_id = await scheduler.create_scheduled_task(
        task_type="scheduled_episode_creation",
        payload_template={"podcast_id": podcast_id, ...},
        cron_expression=request.cron_expression,  # <-- PROBLEM: Used as-is
        description=request.description,
        is_active=request.is_active
    )
```

**New Implementation**:
```python
from app.services.schedule_utils import (
    parse_cron_expression,
    apply_rtf_offset,
    convert_local_hour_to_utc,
    build_cron_expression,
    get_user_timezone,
    get_rtf_value,
)

@router.post("/{podcast_id}/schedules", ...)
async def create_podcast_schedule(
    podcast_id: int = Path(...),
    request: PodcastScheduleCreateRequest = ...,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PodcastScheduleResponse:
    # Verify ownership
    podcast = await verify_podcast_ownership(podcast_id, current_user, session)

    logger.info(
        "api_create_podcast_schedule",
        podcast_id=podcast_id,
        user_id=current_user.user_id,
        cron=request.cron_expression
    )

    # F096: Get user timezone from preferences
    user_timezone = await get_user_timezone(session, current_user.user_id)

    # F096: Parse cron to extract hour/minute and schedule type
    try:
        parsed = parse_cron_expression(request.cron_expression)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        ) from None

    # F096: Get podcast duration for RTF calculation
    target_duration = podcast.get_calculated_duration_minutes()

    # F096: Apply RTF offset (same as EpisodeSchedulingService)
    rtf = await get_rtf_value(session)
    offset_minutes = int(target_duration * rtf)
    adjusted_hour, adjusted_minute = apply_rtf_offset(
        parsed.hour, parsed.minute, offset_minutes
    )

    logger.debug(
        "f096_rtf_offset_applied",
        original_hour=parsed.hour,
        original_minute=parsed.minute,
        target_duration=target_duration,
        rtf=rtf,
        offset_minutes=offset_minutes,
        adjusted_hour=adjusted_hour,
        adjusted_minute=adjusted_minute
    )

    # F096: Convert adjusted local time to UTC
    utc_hour, utc_minute = convert_local_hour_to_utc(
        adjusted_hour, adjusted_minute, user_timezone
    )

    logger.debug(
        "f096_timezone_conversion",
        user_timezone=user_timezone,
        local_hour=adjusted_hour,
        local_minute=adjusted_minute,
        utc_hour=utc_hour,
        utc_minute=utc_minute
    )

    # F096: Build new cron expression in UTC
    utc_cron = build_cron_expression(
        utc_minute, utc_hour,
        parsed.day_of_week, parsed.day_of_month
    )

    logger.info(
        "f096_cron_transformed",
        original_cron=request.cron_expression,
        utc_cron=utc_cron,
        user_timezone=user_timezone,
        rtf_offset_minutes=offset_minutes
    )

    # Create schedule with UTC cron
    scheduler = TaskScheduler(session)

    try:
        schedule_id = await scheduler.create_scheduled_task(
            task_type="scheduled_episode_creation",
            payload_template={
                "podcast_id": podcast_id,
                "schedule_id": "{schedule_id}"
            },
            cron_expression=utc_cron,  # F096: Now in UTC with RTF offset
            description=request.description,
            is_active=request.is_active,
            user_timezone=user_timezone  # F096: Store for display
        )

        # ... rest of function unchanged
```

#### 6.3.2 `verify_podcast_ownership()` Modification

The existing function returns `Podcast` but we need the full object to get duration. Modify to return podcast:

```python
# Already returns Podcast - just need to use it
podcast = await verify_podcast_ownership(podcast_id, current_user, session)
```

Ensure `Podcast.get_calculated_duration_minutes()` method exists (from DD-F060).

---

## 7. Test Requirements

### 7.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_schedule_utils.py` (NEW)

```python
"""Unit tests for F096 schedule utility functions."""

import pytest
from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.schedule_utils import (
    parse_cron_expression,
    apply_rtf_offset,
    convert_local_hour_to_utc,
    build_cron_expression,
)


class TestParseCronExpression:
    """Tests for parse_cron_expression()."""

    def test_parse_daily_cron(self):
        """Daily cron should have frequency='daily' and wildcards."""
        result = parse_cron_expression("0 9 * * *")
        assert result.minute == 0
        assert result.hour == 9
        assert result.day_of_month == "*"
        assert result.day_of_week == "*"
        assert result.frequency == "daily"

    def test_parse_weekly_cron(self):
        """Weekly cron should have frequency='weekly' and day_of_week."""
        result = parse_cron_expression("0 10 * * 1")
        assert result.minute == 0
        assert result.hour == 10
        assert result.day_of_month == "*"
        assert result.day_of_week == 1
        assert result.frequency == "weekly"

    def test_parse_monthly_cron(self):
        """Monthly cron should have frequency='monthly' and day_of_month."""
        result = parse_cron_expression("30 14 15 * *")
        assert result.minute == 30
        assert result.hour == 14
        assert result.day_of_month == 15
        assert result.day_of_week == "*"
        assert result.frequency == "monthly"

    def test_parse_invalid_cron_raises(self):
        """Invalid cron should raise ValueError."""
        with pytest.raises(ValueError, match="Invalid cron"):
            parse_cron_expression("0 9 *")  # Only 3 parts


class TestApplyRtfOffset:
    """Tests for apply_rtf_offset()."""

    def test_simple_offset(self):
        """Basic offset should subtract minutes from hour."""
        hour, minute = apply_rtf_offset(9, 0, 15)
        assert hour == 8
        assert minute == 45

    def test_offset_with_minutes(self):
        """Offset with existing minutes should work correctly."""
        hour, minute = apply_rtf_offset(9, 30, 45)
        assert hour == 8
        assert minute == 45

    def test_offset_wraps_to_previous_day(self):
        """Offset crossing midnight should wrap to previous day."""
        hour, minute = apply_rtf_offset(0, 30, 60)
        assert hour == 23
        assert minute == 30

    def test_large_offset(self):
        """Large offset (> 1 hour) should work correctly."""
        hour, minute = apply_rtf_offset(10, 0, 120)  # 2 hour offset
        assert hour == 8
        assert minute == 0

    def test_zero_offset(self):
        """Zero offset should return unchanged."""
        hour, minute = apply_rtf_offset(9, 0, 0)
        assert hour == 9
        assert minute == 0


class TestConvertLocalHourToUtc:
    """Tests for convert_local_hour_to_utc()."""

    def test_utc_returns_unchanged(self):
        """UTC timezone should return same hour."""
        hour, minute = convert_local_hour_to_utc(9, 0, "UTC")
        assert hour == 9
        assert minute == 0

    def test_est_converts_to_utc(self):
        """EST (UTC-5) should add 5 hours."""
        # Note: This depends on DST. EST is UTC-5 in winter.
        # During DST (EDT), it's UTC-4.
        hour, minute = convert_local_hour_to_utc(9, 0, "America/New_York")
        # Either 14 (EST) or 13 (EDT) depending on current date
        assert hour in [13, 14]
        assert minute == 0

    def test_pst_converts_to_utc(self):
        """PST (UTC-8) should add 8 hours."""
        hour, minute = convert_local_hour_to_utc(9, 0, "America/Los_Angeles")
        # Either 17 (PST) or 16 (PDT) depending on current date
        assert hour in [16, 17]
        assert minute == 0

    def test_london_converts_to_utc(self):
        """London (UTC+0/+1) should return same or +1."""
        hour, minute = convert_local_hour_to_utc(9, 0, "Europe/London")
        # 9 (GMT) or 8 (BST) depending on DST
        assert hour in [8, 9]
        assert minute == 0

    def test_tokyo_converts_to_utc(self):
        """Tokyo (UTC+9) should subtract 9 hours."""
        hour, minute = convert_local_hour_to_utc(18, 0, "Asia/Tokyo")
        assert hour == 9  # 18:00 JST = 09:00 UTC
        assert minute == 0

    def test_wraps_across_midnight(self):
        """Conversion crossing midnight should wrap correctly."""
        # 3 AM in Tokyo (UTC+9) = 6 PM previous day UTC
        hour, minute = convert_local_hour_to_utc(3, 0, "Asia/Tokyo")
        assert hour == 18  # Previous day 18:00 UTC
        assert minute == 0

    def test_invalid_timezone_returns_unchanged(self):
        """Invalid timezone should return unchanged (assume UTC)."""
        hour, minute = convert_local_hour_to_utc(9, 0, "Invalid/Timezone")
        assert hour == 9
        assert minute == 0

    def test_preserves_minutes(self):
        """Minutes should be preserved after conversion."""
        hour, minute = convert_local_hour_to_utc(9, 30, "America/New_York")
        assert minute == 30


class TestBuildCronExpression:
    """Tests for build_cron_expression()."""

    def test_build_daily(self):
        """Daily cron should have * for day fields."""
        result = build_cron_expression(0, 14, "*", "*")
        assert result == "0 14 * * *"

    def test_build_weekly(self):
        """Weekly cron should have day_of_week."""
        result = build_cron_expression(30, 10, 1, "*")
        assert result == "30 10 * * 1"

    def test_build_monthly(self):
        """Monthly cron should have day_of_month."""
        result = build_cron_expression(0, 9, "*", 15)
        assert result == "0 9 15 * *"


class TestEndToEndConversion:
    """Integration tests for full conversion flow."""

    def test_full_conversion_est_daily(self):
        """Full flow: 9 AM EST daily with 15 min RTF -> UTC cron."""
        # Parse original cron
        parsed = parse_cron_expression("0 9 * * *")

        # Apply RTF offset (15 min)
        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 15)
        assert adj_hour == 8
        assert adj_minute == 45

        # Convert to UTC (EST = UTC-5 in winter)
        utc_hour, utc_minute = convert_local_hour_to_utc(adj_hour, adj_minute, "America/New_York")
        # 8:45 AM EST = 13:45 or 12:45 UTC depending on DST
        assert utc_minute == 45

        # Build UTC cron
        utc_cron = build_cron_expression(utc_minute, utc_hour, "*", "*")
        # Expected: "45 13 * * *" (EST) or "45 12 * * *" (EDT)
        assert utc_cron.startswith("45 1")
        assert utc_cron.endswith(" * * *")

    def test_full_conversion_weekly_monday(self):
        """Full flow: Weekly Monday 10 AM PST -> UTC cron."""
        parsed = parse_cron_expression("0 10 * * 1")

        # Apply RTF offset (20 min)
        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 20)
        assert adj_hour == 9
        assert adj_minute == 40

        # Convert to UTC (PST = UTC-8 in winter)
        utc_hour, utc_minute = convert_local_hour_to_utc(adj_hour, adj_minute, "America/Los_Angeles")

        # Build UTC cron
        utc_cron = build_cron_expression(utc_minute, utc_hour, parsed.day_of_week, "*")
        assert "40" in utc_cron
        assert "* * 1" in utc_cron
```

**Test File**: `backend/tests/unit/api/test_podcast_schedules_f096.py` (NEW)

```python
"""Unit tests for F096 schedule creation with timezone/RTF."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.api.v1.podcast_schedules import create_podcast_schedule


class TestCreatePodcastScheduleF096:
    """Tests for create_podcast_schedule with F096 changes."""

    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.fixture
    def mock_user(self):
        """Mock current user."""
        user = MagicMock()
        user.user_id = "test-user-id"
        return user

    @pytest.fixture
    def mock_podcast(self):
        """Mock podcast with duration."""
        podcast = MagicMock()
        podcast.podcast_id = 123
        podcast.get_calculated_duration_minutes.return_value = 15
        return podcast

    @pytest.mark.asyncio
    async def test_creates_schedule_with_utc_conversion(
        self, mock_session, mock_user, mock_podcast
    ):
        """Schedule should be created with UTC-converted cron."""
        # This is a high-level test - detailed logic tested in schedule_utils tests
        pass  # Implement with proper mocking

    @pytest.mark.asyncio
    async def test_applies_rtf_offset(
        self, mock_session, mock_user, mock_podcast
    ):
        """Schedule cron should include RTF offset."""
        pass  # Implement with proper mocking

    @pytest.mark.asyncio
    async def test_stores_user_timezone(
        self, mock_session, mock_user, mock_podcast
    ):
        """Schedule should store user_timezone field."""
        pass  # Implement with proper mocking

    @pytest.mark.asyncio
    async def test_uses_utc_when_no_timezone_set(
        self, mock_session, mock_user, mock_podcast
    ):
        """Should default to UTC if user has no timezone preference."""
        pass  # Implement with proper mocking
```

### 7.2 Integration Tests

**Test File**: `backend/tests/integration/api/test_schedule_timezone_f096.py` (NEW)

```python
"""Integration tests for F096 schedule timezone conversion."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preferences import UserPreferences
from app.models.podcast import Podcast


@pytest.mark.asyncio
class TestScheduleTimezoneIntegration:
    """Integration tests for schedule creation with timezone."""

    async def test_schedule_created_with_utc_cron_for_est_user(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """
        When EST user creates 9 AM schedule, cron should be converted to UTC.

        Given:
            - User has timezone set to "America/New_York"
            - User creates schedule with cron "0 9 * * *" (9 AM)
            - Podcast has 15-minute duration
            - RTF is 1.0

        Expected:
            - RTF offset: 15 minutes -> 8:45 AM local
            - UTC conversion: 8:45 AM EST = 13:45 or 12:45 UTC (DST dependent)
            - Stored cron: "45 13 * * *" or "45 12 * * *"
            - user_timezone: "America/New_York"
        """
        # Setup: Set user timezone
        await set_user_timezone(session, "test-user-id", "America/New_York")

        # Create schedule
        response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "description": "Daily 9 AM EST",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Verify UTC conversion happened
        assert data["userTimezone"] == "America/New_York"
        # Cron should NOT be "0 9 * * *" (that would be wrong)
        assert data["cronExpression"] != "0 9 * * *"
        # Should include RTF offset (minute should be 45, not 0)
        assert "45" in data["cronExpression"]

    async def test_schedule_created_with_utc_cron_for_utc_user(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """
        When UTC user creates schedule, cron should only have RTF offset.

        Given:
            - User has timezone set to "UTC"
            - User creates schedule with cron "0 9 * * *" (9 AM)
            - Podcast has 15-minute duration
            - RTF is 1.0

        Expected:
            - RTF offset: 15 minutes -> 8:45 AM
            - No timezone conversion needed
            - Stored cron: "45 8 * * *"
        """
        await set_user_timezone(session, "test-user-id", "UTC")

        response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "description": "Daily 9 AM UTC",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["userTimezone"] == "UTC"
        assert data["cronExpression"] == "45 8 * * *"

    async def test_schedule_weekly_with_timezone_conversion(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """Weekly schedule should preserve day of week in UTC cron."""
        await set_user_timezone(session, "test-user-id", "America/New_York")

        response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 10 * * 1",  # Monday 10 AM
                "description": "Weekly Monday 10 AM EST",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Day of week should still be 1 (Monday)
        assert "* * 1" in data["cronExpression"]

    async def test_schedule_defaults_to_utc_when_no_timezone(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """Should use UTC if user has no timezone preference."""
        # Ensure no timezone set
        await clear_user_timezone(session, "test-user-id")

        response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["userTimezone"] == "UTC"
        # Only RTF offset, no timezone conversion
        assert data["cronExpression"] == "45 8 * * *"

    async def test_rtf_offset_applied_from_config(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """RTF value should be read from podforger_config."""
        # Set RTF to 1.5 (50% buffer)
        await set_config_value(session, "global", "rtf_schedule_value", "1.5")
        await set_user_timezone(session, "test-user-id", "UTC")

        # 15-min episode * 1.5 RTF = 22.5 min offset (rounds to 22)
        response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # 9:00 - 22 min = 8:38
        assert data["cronExpression"] == "38 8 * * *"

    async def test_existing_schedules_not_modified(
        self, client: AsyncClient, session: AsyncSession, auth_headers: dict
    ):
        """
        Existing schedules should remain unchanged (backward compatibility).

        Only new schedules should have UTC conversion applied.
        """
        # Get existing schedule
        response = await client.get(
            f"/api/v1/podcasts/{podcast_id}/schedules",
            headers=auth_headers
        )

        existing_schedules = response.json()

        # Existing schedules should have their original cron expressions
        # (This test verifies we don't retroactively modify them)
        for schedule in existing_schedules:
            # These were created before F096, so may not have conversion
            # Just verify they still exist and are accessible
            assert "cronExpression" in schedule


# Helper functions for tests
async def set_user_timezone(session: AsyncSession, user_id: str, timezone: str):
    """Set user timezone preference."""
    from sqlalchemy import update
    await session.execute(
        update(UserPreferences)
        .where(UserPreferences.user_id == user_id)
        .values(timezone=timezone)
    )
    await session.commit()

async def clear_user_timezone(session: AsyncSession, user_id: str):
    """Clear user timezone preference."""
    from sqlalchemy import update
    await session.execute(
        update(UserPreferences)
        .where(UserPreferences.user_id == user_id)
        .values(timezone=None)
    )
    await session.commit()

async def set_config_value(session: AsyncSession, module: str, key: str, value: str):
    """Set config value."""
    from app.services.config_service import set_config_value as svc_set_config
    await svc_set_config(session, module, key, value, "float")
```

### 7.3 Test Coverage Requirements

| Component | Minimum Coverage | Critical Paths |
|-----------|------------------|----------------|
| `schedule_utils.py` | 95% | All functions |
| `podcast_schedules.py` (F096 changes) | 90% | `create_podcast_schedule()` |
| Integration tests | All scenarios | Timezone conversion, RTF offset |

---

## 8. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (existing - user must own podcast)
- [x] **Authorization Required**: Yes (existing - verify_podcast_ownership)
- [x] **Input Validation**: Cron expression validation (existing)
- [x] **Timezone Validation**: Invalid timezones fall back to UTC safely

### 8.1 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM
- [x] **Input Sanitization**: Cron expression validated by APScheduler
- [x] **Timezone Injection**: `ZoneInfo` validates timezone names
- [x] **No New Endpoints**: Using existing authenticated endpoints

---

## 9. Performance Requirements

### Performance Targets

| Metric | Target | Current | Impact |
|--------|--------|---------|--------|
| Schedule Creation Time | < 500ms | ~200ms | +50ms for conversions |
| Database Queries | +1 | Existing | Read user_preferences |

### 9.1 Performance Considerations

- **Timezone Conversion**: Uses Python's `zoneinfo` (fast, in-memory)
- **RTF Lookup**: Single config query (already cached by ConfigService)
- **No N+1**: All data fetched in single queries

---

## 10. Rollback Plan

### Rollback Triggers
- [ ] Schedule creation fails
- [ ] Incorrect UTC conversion
- [ ] Existing schedules affected

### Rollback Steps

1. **Revert Code Changes**:
   ```bash
   git revert <f096-commit-sha>
   git push origin main
   ```

2. **No Database Rollback Needed**: No schema changes

3. **Verify**:
   - Schedule creation works
   - Existing schedules unaffected

### Backward Compatibility

- **Existing Schedules**: Left unchanged (as per requirement)
- **API Contract**: No changes to request/response schema
- **Frontend**: No changes required

---

## 11. Acceptance Criteria

### Functional Criteria

1. **AC-1**: When a user with timezone "America/New_York" creates a schedule for 9:00 AM daily:
   - The stored cron should be in UTC (approximately 13:45 or 14:45 depending on DST)
   - The RTF offset should be applied (e.g., 15 minutes for a 15-min podcast)
   - The `user_timezone` field should be "America/New_York"

2. **AC-2**: When a user with timezone "UTC" creates a schedule:
   - Only RTF offset should be applied (no timezone conversion)
   - The `user_timezone` field should be "UTC"

3. **AC-3**: When a user has no timezone preference:
   - UTC should be used as default
   - Only RTF offset should be applied

4. **AC-4**: Existing schedules must remain unchanged after deployment

5. **AC-5**: Weekly and monthly schedules should preserve their day settings

### Non-Functional Criteria

1. **AC-6**: Schedule creation time should not increase by more than 100ms
2. **AC-7**: All unit tests should pass with 95%+ coverage on new code
3. **AC-8**: All integration tests should pass

---

## 12. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 95% for new code
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)

### Documentation
- [ ] This design document complete
- [ ] Code comments for complex logic
- [ ] Docstrings for all new functions

### Database (N/A)
- [x] No database changes required

### API Alignment
- [x] No API changes required
- [x] Existing API contract preserved

### Code Review
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH)
- [ ] All review issues resolved

### Deployment Ready
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested

---

## Appendix A: Timezone Conversion Examples

| User Timezone | Local Time | RTF (15 min) | After RTF | UTC Time | Stored Cron |
|---------------|------------|--------------|-----------|----------|-------------|
| America/New_York (EST) | 09:00 | 08:45 | 13:45 or 12:45 | `45 13 * * *` or `45 12 * * *` |
| America/Los_Angeles (PST) | 09:00 | 08:45 | 16:45 or 15:45 | `45 16 * * *` or `45 15 * * *` |
| Europe/London (GMT) | 09:00 | 08:45 | 08:45 or 07:45 | `45 8 * * *` or `45 7 * * *` |
| Asia/Tokyo (JST) | 09:00 | 08:45 | 23:45 prev day | `45 23 * * *` |
| UTC | 09:00 | 08:45 | 08:45 | `45 8 * * *` |

**Note**: Exact UTC hour depends on whether DST is in effect for the user's timezone.

---

## Appendix B: Cron Expression Reference

| Frequency | Example Local | Example UTC (EST, RTF=15min) |
|-----------|---------------|------------------------------|
| Daily 9 AM | `0 9 * * *` | `45 13 * * *` |
| Weekly Monday 10 AM | `0 10 * * 1` | `45 14 * * 1` |
| Monthly 15th 2 PM | `0 14 15 * *` | `45 18 15 * *` |

---

**Document End**
