"""
Schedule Utility Functions for Timezone and RTF Handling.

F096: Provides unified timezone conversion and RTF offset calculation
for podcast episode scheduling.

This module ensures consistent schedule handling across all creation paths:
- Direct Schedule API (POST /podcasts/{id}/schedules)
- EpisodeSchedulingService

Functions:
- parse_cron_expression(): Parse cron into components
- apply_rtf_offset(): Subtract RTF minutes from time
- convert_local_hour_to_utc(): Convert user timezone to UTC
- build_cron_expression(): Rebuild cron from components
- get_user_timezone(): Fetch user's timezone from preferences
- get_rtf_value(): Fetch RTF value from config
"""

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preference import UserPreference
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
        try:
            day_of_month = int(day_of_month_str)
        except ValueError as e:
            raise ValueError(
                f"Invalid cron expression: '{cron}'. Invalid day_of_month: {e}"
            ) from e

    # Parse day_of_week
    day_of_week: int | str = "*"
    if day_of_week_str != "*":
        try:
            day_of_week = int(day_of_week_str)
        except ValueError as e:
            raise ValueError(
                f"Invalid cron expression: '{cron}'. Invalid day_of_week: {e}"
            ) from e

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
        frequency=frequency,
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
    user_timezone: str,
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
            timezone=user_timezone,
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
    day_of_month: int | str,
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
        select(UserPreference.timezone).where(UserPreference.user_id == user_id)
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
    return await svc_get_config_value(session, "global", "rtf_schedule_value", 1.0)
