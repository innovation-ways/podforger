# Implementation Prompt: F096 - Schedule Timezone Conversion & RTF Unification (Backend)

**Feature ID**: F096
**Design Document**: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
**Target Agent**: AI Backend Developer Agent
**Created**: 2025-12-21
**Workflow**: Workflow B - Phase 2 (Implementation)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Backend Implementation Agent**: `docs/prompts/agents/04_BACKEND_IMPLEMENTATION_AGENT.md`

**Key Requirements**:
- Contract-Driven TDD (Test strategy -> Scaffolding -> Implementation)
- Type safety enforcement (Pydantic models, type hints)
- Complete implementations only (no TODOs, no stubs)
- 95%+ code coverage for new code

---

## Mission

You are an **AI Backend Developer Agent** implementing F096 - Schedule Timezone Conversion & RTF Unification.

**Scope**:
- New utility module for timezone/RTF functions
- Modification to schedule creation endpoint
- Comprehensive unit and integration tests

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
2. PodForger Guidelines: `CLAUDE.md`
3. AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. Database Schema: `docs/db_datamodel.md`

---

## Problem Being Solved

### Issue 1: Timezone Conversion Bug
When a user selects 9:00 AM in their local timezone (e.g., EST = UTC-5), the system currently stores the cron expression as `0 9 * * *` and executes at 9:00 UTC, causing the user to receive their episode at 4:00 AM local time instead of 9:00 AM.

### Issue 2: RTF Application Inconsistency
The direct Schedule API (`POST /podcasts/{id}/schedules`) does not apply the RTF (Real-Time Factor) offset, while `EpisodeSchedulingService` does.

### Solution
1. Read user timezone from `user_preferences.timezone`
2. Apply RTF offset to calculate generation start time
3. Convert local time to UTC before storing cron expression
4. Store `user_timezone` on the schedule for display purposes

---

## Implementation Tasks

### Task 1: Create Schedule Utilities Module (TDD)

**File**: `backend/app/services/schedule_utils.py` (NEW)

**Write Tests FIRST** in `backend/tests/unit/services/test_schedule_utils.py`:

```python
"""Unit tests for F096 schedule utility functions."""

import pytest
from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.schedule_utils import (
    ParsedCronExpression,
    parse_cron_expression,
    apply_rtf_offset,
    convert_local_hour_to_utc,
    build_cron_expression,
    get_user_timezone,
    get_rtf_value,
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

    def test_parse_weekly_cron_monday(self):
        """Weekly cron should have frequency='weekly' and day_of_week."""
        result = parse_cron_expression("0 10 * * 1")
        assert result.minute == 0
        assert result.hour == 10
        assert result.day_of_month == "*"
        assert result.day_of_week == 1
        assert result.frequency == "weekly"

    def test_parse_weekly_cron_sunday(self):
        """Sunday (day 0) should be parsed correctly."""
        result = parse_cron_expression("30 8 * * 0")
        assert result.day_of_week == 0
        assert result.frequency == "weekly"

    def test_parse_monthly_cron(self):
        """Monthly cron should have frequency='monthly' and day_of_month."""
        result = parse_cron_expression("30 14 15 * *")
        assert result.minute == 30
        assert result.hour == 14
        assert result.day_of_month == 15
        assert result.day_of_week == "*"
        assert result.frequency == "monthly"

    def test_parse_invalid_cron_too_few_parts(self):
        """Invalid cron with too few parts should raise ValueError."""
        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("0 9 *")

    def test_parse_invalid_cron_too_many_parts(self):
        """Invalid cron with too many parts should raise ValueError."""
        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("0 9 * * * *")


class TestApplyRtfOffset:
    """Tests for apply_rtf_offset()."""

    def test_simple_offset_15_minutes(self):
        """15-minute offset should subtract from hour."""
        hour, minute = apply_rtf_offset(9, 0, 15)
        assert hour == 8
        assert minute == 45

    def test_offset_from_half_hour(self):
        """Offset from 9:30 by 45 min should give 8:45."""
        hour, minute = apply_rtf_offset(9, 30, 45)
        assert hour == 8
        assert minute == 45

    def test_offset_wraps_midnight(self):
        """Offset crossing midnight should wrap to previous day."""
        hour, minute = apply_rtf_offset(0, 30, 60)
        assert hour == 23
        assert minute == 30

    def test_large_offset_two_hours(self):
        """2-hour offset should work correctly."""
        hour, minute = apply_rtf_offset(10, 0, 120)
        assert hour == 8
        assert minute == 0

    def test_zero_offset(self):
        """Zero offset should return unchanged."""
        hour, minute = apply_rtf_offset(9, 0, 0)
        assert hour == 9
        assert minute == 0

    def test_offset_exact_hour(self):
        """Offset of exactly 60 minutes should subtract 1 hour."""
        hour, minute = apply_rtf_offset(9, 0, 60)
        assert hour == 8
        assert minute == 0


class TestConvertLocalHourToUtc:
    """Tests for convert_local_hour_to_utc()."""

    def test_utc_unchanged(self):
        """UTC timezone should return same hour."""
        hour, minute = convert_local_hour_to_utc(9, 0, "UTC")
        assert hour == 9
        assert minute == 0

    def test_new_york_timezone(self):
        """New York (UTC-5/UTC-4) should convert correctly."""
        hour, minute = convert_local_hour_to_utc(9, 0, "America/New_York")
        # Either 14 (EST winter) or 13 (EDT summer)
        assert hour in [13, 14]
        assert minute == 0

    def test_los_angeles_timezone(self):
        """Los Angeles (UTC-8/UTC-7) should convert correctly."""
        hour, minute = convert_local_hour_to_utc(9, 0, "America/Los_Angeles")
        # Either 17 (PST winter) or 16 (PDT summer)
        assert hour in [16, 17]
        assert minute == 0

    def test_tokyo_timezone(self):
        """Tokyo (UTC+9, no DST) should subtract 9 hours."""
        hour, minute = convert_local_hour_to_utc(18, 0, "Asia/Tokyo")
        assert hour == 9
        assert minute == 0

    def test_tokyo_early_morning_wraps(self):
        """Tokyo 3 AM should wrap to previous day UTC."""
        hour, minute = convert_local_hour_to_utc(3, 0, "Asia/Tokyo")
        assert hour == 18  # Previous day 18:00 UTC
        assert minute == 0

    def test_london_timezone(self):
        """London (UTC+0/UTC+1) should be close to unchanged."""
        hour, minute = convert_local_hour_to_utc(9, 0, "Europe/London")
        # Either 9 (GMT winter) or 8 (BST summer)
        assert hour in [8, 9]
        assert minute == 0

    def test_invalid_timezone_returns_unchanged(self):
        """Invalid timezone should return unchanged (assume UTC)."""
        hour, minute = convert_local_hour_to_utc(9, 0, "Invalid/Timezone")
        assert hour == 9
        assert minute == 0

    def test_preserves_minutes(self):
        """Minutes should be preserved in conversion."""
        hour, minute = convert_local_hour_to_utc(9, 30, "America/New_York")
        assert minute == 30


class TestBuildCronExpression:
    """Tests for build_cron_expression()."""

    def test_build_daily_cron(self):
        """Daily cron should have * for day fields."""
        result = build_cron_expression(0, 14, "*", "*")
        assert result == "0 14 * * *"

    def test_build_weekly_cron(self):
        """Weekly cron should include day_of_week."""
        result = build_cron_expression(30, 10, 1, "*")
        assert result == "30 10 * * 1"

    def test_build_monthly_cron(self):
        """Monthly cron should include day_of_month."""
        result = build_cron_expression(0, 9, "*", 15)
        assert result == "0 9 15 * *"

    def test_build_with_integer_day_of_week(self):
        """Integer day_of_week should be converted to string."""
        result = build_cron_expression(45, 8, 3, "*")
        assert result == "45 8 * * 3"


class TestEndToEndConversion:
    """Integration-style tests for full conversion flow."""

    def test_full_flow_est_daily(self):
        """Full flow: 9 AM EST daily with 15 min RTF."""
        # Parse
        parsed = parse_cron_expression("0 9 * * *")
        assert parsed.frequency == "daily"

        # Apply RTF
        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 15)
        assert adj_hour == 8
        assert adj_minute == 45

        # Convert (result depends on DST)
        utc_hour, utc_minute = convert_local_hour_to_utc(
            adj_hour, adj_minute, "America/New_York"
        )
        assert utc_minute == 45
        assert utc_hour in [12, 13]  # Depends on DST

        # Build
        utc_cron = build_cron_expression(utc_minute, utc_hour, "*", "*")
        assert utc_cron.startswith("45 1")
        assert utc_cron.endswith(" * * *")

    def test_full_flow_weekly_monday(self):
        """Full flow: Monday 10 AM PST with 20 min RTF."""
        parsed = parse_cron_expression("0 10 * * 1")
        assert parsed.frequency == "weekly"
        assert parsed.day_of_week == 1

        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 20)
        assert adj_hour == 9
        assert adj_minute == 40

        utc_hour, utc_minute = convert_local_hour_to_utc(
            adj_hour, adj_minute, "America/Los_Angeles"
        )

        utc_cron = build_cron_expression(utc_minute, utc_hour, parsed.day_of_week, "*")
        assert "40" in utc_cron
        assert "* * 1" in utc_cron  # Monday preserved

    def test_full_flow_utc_no_conversion(self):
        """UTC user should only have RTF offset applied."""
        parsed = parse_cron_expression("0 9 * * *")

        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 15)
        assert adj_hour == 8
        assert adj_minute == 45

        utc_hour, utc_minute = convert_local_hour_to_utc(adj_hour, adj_minute, "UTC")
        assert utc_hour == 8  # No change
        assert utc_minute == 45

        utc_cron = build_cron_expression(utc_minute, utc_hour, "*", "*")
        assert utc_cron == "45 8 * * *"
```

**Then Implement** `backend/app/services/schedule_utils.py`:

```python
"""
Schedule Utility Functions for Timezone and RTF Handling.

F096: Provides unified timezone conversion and RTF offset calculation
for podcast episode scheduling.

This module ensures consistent schedule handling across all creation paths:
- Direct Schedule API (POST /podcasts/{id}/schedules)
- EpisodeSchedulingService
"""

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preferences import UserPreferences
from app.services.config_service import get_config_value as svc_get_config_value

logger = structlog.get_logger(__name__)


@dataclass
class ParsedCronExpression:
    """
    Parsed cron expression components.

    Attributes:
        minute: Minute field (0-59)
        hour: Hour field (0-23)
        day_of_month: Day of month (1-31) or "*"
        month: Month field (always "*" for our use case)
        day_of_week: Day of week (0-6, 0=Sunday) or "*"
        frequency: Derived frequency ("daily", "weekly", "monthly")
    """
    minute: int
    hour: int
    day_of_month: int | str
    month: str
    day_of_week: int | str
    frequency: str


def parse_cron_expression(cron: str) -> ParsedCronExpression:
    """
    Parse a cron expression into components.

    Supports standard 5-field cron format:
    - minute hour day_of_month month day_of_week

    Args:
        cron: Cron expression string (e.g., "0 9 * * *")

    Returns:
        ParsedCronExpression with extracted values

    Raises:
        ValueError: If cron expression is invalid

    Examples:
        >>> parse_cron_expression("0 9 * * *")
        ParsedCronExpression(minute=0, hour=9, ..., frequency="daily")

        >>> parse_cron_expression("0 10 * * 1")
        ParsedCronExpression(..., day_of_week=1, frequency="weekly")
    """
    parts = cron.strip().split()

    if len(parts) != 5:
        raise ValueError(
            f"Invalid cron expression: '{cron}'. "
            f"Expected 5 parts, got {len(parts)}"
        )

    minute_str, hour_str, day_of_month_str, month_str, day_of_week_str = parts

    try:
        minute = int(minute_str)
        hour = int(hour_str)
    except ValueError as e:
        raise ValueError(f"Invalid cron expression: '{cron}'. {e}") from e

    # Parse day_of_month
    day_of_month: int | str = "*"
    if day_of_month_str != "*":
        day_of_month = int(day_of_month_str)

    # Parse day_of_week
    day_of_week: int | str = "*"
    if day_of_week_str != "*":
        day_of_week = int(day_of_week_str)

    # Determine frequency
    if day_of_month != "*":
        frequency = "monthly"
    elif day_of_week != "*":
        frequency = "weekly"
    else:
        frequency = "daily"

    return ParsedCronExpression(
        minute=minute,
        hour=hour,
        day_of_month=day_of_month,
        month=month_str,
        day_of_week=day_of_week,
        frequency=frequency
    )


def apply_rtf_offset(hour: int, minute: int, offset_minutes: int) -> tuple[int, int]:
    """
    Apply RTF offset to time, handling day wraparound.

    RTF (Real-Time Factor) determines how early episode generation
    should start before the desired publication time.

    Formula: generation_time = publication_time - (duration * rtf)

    Args:
        hour: Original hour (0-23)
        minute: Original minute (0-59)
        offset_minutes: Minutes to subtract for pre-launch

    Returns:
        Tuple of (adjusted_hour, adjusted_minute)

    Examples:
        >>> apply_rtf_offset(9, 0, 15)
        (8, 45)  # 9:00 - 15 min = 8:45

        >>> apply_rtf_offset(0, 30, 60)
        (23, 30)  # Wraps to previous day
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

    Uses current date to determine timezone offset (static conversion).
    Does NOT dynamically adjust for DST changes - the conversion is
    done once at schedule creation time.

    Args:
        local_hour: Hour in user's timezone (0-23)
        local_minute: Minute in user's timezone (0-59)
        user_timezone: IANA timezone (e.g., "America/New_York")

    Returns:
        Tuple of (utc_hour, utc_minute)

    Note:
        For DST-observing timezones, the UTC hour may shift by 1 hour
        when DST starts/ends. This is accepted behavior per design.

    Examples:
        >>> convert_local_hour_to_utc(9, 0, "America/New_York")
        (14, 0)  # During EST (UTC-5)

        >>> convert_local_hour_to_utc(9, 0, "UTC")
        (9, 0)  # No conversion
    """
    try:
        tz = ZoneInfo(user_timezone)
    except Exception:
        logger.warning(
            "invalid_timezone_using_utc",
            timezone=user_timezone
        )
        return local_hour, local_minute

    # Use current date to calculate offset
    today = datetime.now(tz).date()

    # Create datetime in user's timezone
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
        day_of_week: Day of week (0-6) or "*"
        day_of_month: Day of month (1-31) or "*"

    Returns:
        Cron expression string

    Examples:
        >>> build_cron_expression(45, 14, "*", "*")
        "45 14 * * *"

        >>> build_cron_expression(30, 10, 1, "*")
        "30 10 * * 1"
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

    if not timezone:
        logger.debug("user_timezone_not_set_using_utc", user_id=user_id)
        return "UTC"

    return timezone


async def get_rtf_value(session: AsyncSession) -> float:
    """
    Get RTF schedule value from config.

    Reads from podforger_config table:
    - module: "global"
    - key: "rtf_schedule_value"

    Args:
        session: Database session

    Returns:
        RTF value (default 1.0)
    """
    return await svc_get_config_value(
        session, 'global', 'rtf_schedule_value', 1.0
    )
```

---

### Task 2: Modify Schedule Creation Endpoint

**File**: `backend/app/api/v1/podcast_schedules.py`

**Modify the `create_podcast_schedule()` function** to apply timezone conversion and RTF offset.

**Key Changes**:

1. Import the new utilities at the top of the file:
```python
from app.services.schedule_utils import (
    parse_cron_expression,
    apply_rtf_offset,
    convert_local_hour_to_utc,
    build_cron_expression,
    get_user_timezone,
    get_rtf_value,
)
```

2. Modify `verify_podcast_ownership()` to return the podcast (it already does)

3. In `create_podcast_schedule()`, after verifying ownership:

```python
# F096: Get user timezone from preferences
user_timezone = await get_user_timezone(session, current_user.user_id)

# F096: Parse cron to extract hour/minute and schedule type
try:
    parsed = parse_cron_expression(request.cron_expression)
except ValueError as e:
    logger.error("f096_invalid_cron", cron=request.cron_expression, error=str(e))
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=str(e)
    ) from None

# F096: Get podcast duration for RTF calculation
target_duration = podcast.get_calculated_duration_minutes()

# F096: Apply RTF offset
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
    podcast_id=podcast_id,
    original_cron=request.cron_expression,
    utc_cron=utc_cron,
    user_timezone=user_timezone,
    rtf_offset_minutes=offset_minutes
)
```

4. Replace the original cron expression with `utc_cron` in the `create_scheduled_task()` call:

```python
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
```

---

### Task 3: Ensure Podcast Has Duration Method

**File**: `backend/app/models/podcast.py`

Verify that `Podcast.get_calculated_duration_minutes()` exists. If not, implement it:

```python
def get_calculated_duration_minutes(self) -> int:
    """
    Get the calculated episode duration in minutes.

    Uses segment_mix to calculate total duration, or defaults to 15 minutes.

    Returns:
        Duration in minutes (minimum 10, default 15)
    """
    if self.segment_mix:
        # segment_mix contains duration info
        # Implementation depends on segment_mix structure
        total_seconds = sum(
            segment.get('duration_seconds', 0)
            for segment in self.segment_mix.get('segments', [])
        )
        if total_seconds > 0:
            return max(10, total_seconds // 60)

    # Default to 15 minutes
    return 15
```

---

### Task 4: Create Integration Tests

**File**: `backend/tests/integration/api/test_schedule_timezone_f096.py` (NEW)

```python
"""Integration tests for F096 schedule timezone conversion."""

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preferences import UserPreferences
from app.models.podforger_config import PodforgerConfig


@pytest.fixture
async def setup_user_timezone(session: AsyncSession, test_user):
    """Helper to set user timezone preference."""
    async def _set_timezone(timezone: str):
        await session.execute(
            update(UserPreferences)
            .where(UserPreferences.user_id == test_user.user_id)
            .values(timezone=timezone)
        )
        await session.commit()
    return _set_timezone


@pytest.fixture
async def setup_rtf_value(session: AsyncSession):
    """Helper to set RTF config value."""
    async def _set_rtf(value: float):
        await session.execute(
            update(PodforgerConfig)
            .where(
                PodforgerConfig.module == "global",
                PodforgerConfig.config_key == "rtf_schedule_value"
            )
            .values(config_value=str(value))
        )
        await session.commit()
    return _set_rtf


@pytest.mark.asyncio
class TestScheduleTimezoneF096:
    """Integration tests for F096 schedule creation with timezone."""

    async def test_creates_schedule_with_utc_conversion_est(
        self,
        client: AsyncClient,
        session: AsyncSession,
        auth_headers: dict,
        test_podcast: dict,
        setup_user_timezone,
        setup_rtf_value,
    ):
        """
        EST user creating 9 AM schedule should get UTC-converted cron.

        Given: User timezone = America/New_York, RTF = 1.0, podcast = 15 min
        When: Create schedule with cron "0 9 * * *"
        Then: Stored cron should be ~"45 13 * * *" or "45 12 * * *" (DST)
        """
        await setup_user_timezone("America/New_York")
        await setup_rtf_value(1.0)

        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "description": "F096 Test - EST Daily",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Verify timezone stored
        assert data["userTimezone"] == "America/New_York"

        # Verify cron transformed (should NOT be original)
        assert data["cronExpression"] != "0 9 * * *"

        # Verify RTF applied (minute should be 45, not 0)
        assert data["cronExpression"].startswith("45 ")

        # Verify UTC conversion (hour should be 12 or 13, not 8)
        parts = data["cronExpression"].split()
        utc_hour = int(parts[1])
        assert utc_hour in [12, 13], f"Expected hour 12 or 13, got {utc_hour}"

    async def test_creates_schedule_utc_user_only_rtf(
        self,
        client: AsyncClient,
        session: AsyncSession,
        auth_headers: dict,
        test_podcast: dict,
        setup_user_timezone,
        setup_rtf_value,
    ):
        """
        UTC user should only have RTF offset applied, no timezone conversion.

        Given: User timezone = UTC, RTF = 1.0, podcast = 15 min
        When: Create schedule with cron "0 9 * * *"
        Then: Stored cron should be "45 8 * * *"
        """
        await setup_user_timezone("UTC")
        await setup_rtf_value(1.0)

        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "description": "F096 Test - UTC Daily",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        assert data["userTimezone"] == "UTC"
        assert data["cronExpression"] == "45 8 * * *"

    async def test_weekly_schedule_preserves_day(
        self,
        client: AsyncClient,
        session: AsyncSession,
        auth_headers: dict,
        test_podcast: dict,
        setup_user_timezone,
        setup_rtf_value,
    ):
        """
        Weekly schedule should preserve day of week after conversion.

        Given: User timezone = America/New_York
        When: Create schedule with cron "0 10 * * 1" (Monday 10 AM)
        Then: Stored cron should still have "1" for day of week
        """
        await setup_user_timezone("America/New_York")
        await setup_rtf_value(1.0)

        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 10 * * 1",
                "description": "F096 Test - Weekly Monday",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Day of week should be preserved
        assert data["cronExpression"].endswith("* * 1")

    async def test_no_timezone_defaults_to_utc(
        self,
        client: AsyncClient,
        session: AsyncSession,
        auth_headers: dict,
        test_podcast: dict,
        setup_rtf_value,
    ):
        """
        User without timezone preference should default to UTC.
        """
        # Clear timezone
        await session.execute(
            update(UserPreferences)
            .values(timezone=None)
        )
        await session.commit()
        await setup_rtf_value(1.0)

        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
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

    async def test_rtf_value_from_config(
        self,
        client: AsyncClient,
        session: AsyncSession,
        auth_headers: dict,
        test_podcast: dict,
        setup_user_timezone,
        setup_rtf_value,
    ):
        """
        RTF value should be read from podforger_config.

        Given: RTF = 2.0, podcast = 15 min
        Then: Offset should be 30 minutes (15 * 2.0)
        """
        await setup_user_timezone("UTC")
        await setup_rtf_value(2.0)

        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "0 9 * * *",
                "isActive": True
            }
        )

        assert response.status_code == 201
        data = response.json()

        # 9:00 - 30 min = 8:30
        assert data["cronExpression"] == "30 8 * * *"

    async def test_invalid_cron_returns_400(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_podcast: dict,
    ):
        """Invalid cron expression should return 400 error."""
        response = await client.post(
            f"/api/v1/podcasts/{test_podcast['podcast_id']}/schedules",
            headers=auth_headers,
            json={
                "cronExpression": "invalid cron",
                "isActive": True
            }
        )

        assert response.status_code == 400
        assert "Invalid cron" in response.json()["detail"]
```

---

## Verification Steps

After implementation, verify:

1. **Unit Tests Pass**:
   ```bash
   cd backend
   pytest tests/unit/services/test_schedule_utils.py -v
   pytest tests/unit/api/test_podcast_schedules_f096.py -v
   ```

2. **Integration Tests Pass**:
   ```bash
   pytest tests/integration/api/test_schedule_timezone_f096.py -v
   ```

3. **Coverage**:
   ```bash
   pytest --cov=app/services/schedule_utils --cov=app/api/v1/podcast_schedules --cov-report=term-missing
   ```
   Target: 95%+ for new code

4. **Manual Verification**:
   - Set user timezone to "America/New_York" in user_preferences
   - Create a schedule for 9:00 AM daily
   - Verify the stored cron is NOT "0 9 * * *"
   - Verify user_timezone is stored on the schedule

---

## Output Deliverables

When complete, create implementation report:
`docs/reports/F096-backend-implementation-report.md`

Include:
1. Files created/modified
2. Test coverage percentage
3. Any deviations from design
4. Known limitations
5. Verification steps completed

---

## TDD Reminder

**RED-GREEN-REFACTOR Cycle**:

1. **RED**: Write failing tests first (see Task 1 tests)
2. **GREEN**: Implement minimum code to pass tests
3. **REFACTOR**: Clean up while keeping tests green

**Do NOT**:
- Skip writing tests
- Write implementation before tests
- Leave any test failing
- Leave coverage below 95%

---

## References

- Design Document: `docs/design/DD-F096-Schedule-Timezone-RTF-Unification.md`
- Existing Schedule API: `backend/app/api/v1/podcast_schedules.py`
- Episode Scheduling Service: `backend/app/services/episode_scheduling_service.py`
- Task Scheduler: `backend/app/services/task_scheduler.py`

---

**Document End**
