"""
Unit tests for F096 schedule utility functions.

Tests for schedule timezone conversion and RTF offset calculation.
Following TDD: These tests are written BEFORE the implementation.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo


class TestParseCronExpression:
    """Tests for parse_cron_expression()."""

    def test_parse_daily_cron(self):
        """Daily cron should have frequency='daily' and wildcards."""
        from app.services.schedule_utils import parse_cron_expression

        result = parse_cron_expression("0 9 * * *")
        assert result.minute == 0
        assert result.hour == 9
        assert result.day_of_month == "*"
        assert result.day_of_week == "*"
        assert result.frequency == "daily"

    def test_parse_weekly_cron_monday(self):
        """Weekly cron should have frequency='weekly' and day_of_week."""
        from app.services.schedule_utils import parse_cron_expression

        result = parse_cron_expression("0 10 * * 1")
        assert result.minute == 0
        assert result.hour == 10
        assert result.day_of_month == "*"
        assert result.day_of_week == 1
        assert result.frequency == "weekly"

    def test_parse_weekly_cron_sunday(self):
        """Sunday (day 0) should be parsed correctly."""
        from app.services.schedule_utils import parse_cron_expression

        result = parse_cron_expression("30 8 * * 0")
        assert result.minute == 30
        assert result.hour == 8
        assert result.day_of_week == 0
        assert result.frequency == "weekly"

    def test_parse_monthly_cron(self):
        """Monthly cron should have frequency='monthly' and day_of_month."""
        from app.services.schedule_utils import parse_cron_expression

        result = parse_cron_expression("30 14 15 * *")
        assert result.minute == 30
        assert result.hour == 14
        assert result.day_of_month == 15
        assert result.day_of_week == "*"
        assert result.frequency == "monthly"

    def test_parse_invalid_cron_too_few_parts(self):
        """Invalid cron with too few parts should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("0 9 *")

    def test_parse_invalid_cron_too_many_parts(self):
        """Invalid cron with too many parts should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("0 9 * * * *")

    def test_parse_cron_with_minutes(self):
        """Cron with non-zero minutes should parse correctly."""
        from app.services.schedule_utils import parse_cron_expression

        result = parse_cron_expression("45 8 * * *")
        assert result.minute == 45
        assert result.hour == 8

    def test_parse_invalid_hour_string(self):
        """Invalid hour (non-numeric) should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("0 abc * * *")

    def test_parse_invalid_minute_string(self):
        """Invalid minute (non-numeric) should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid cron expression"):
            parse_cron_expression("xyz 9 * * *")

    def test_parse_invalid_day_of_month_string(self):
        """Invalid day_of_month (non-numeric, non-*) should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid day_of_month"):
            parse_cron_expression("0 9 abc * *")

    def test_parse_invalid_day_of_week_string(self):
        """Invalid day_of_week (non-numeric, non-*) should raise ValueError."""
        from app.services.schedule_utils import parse_cron_expression

        with pytest.raises(ValueError, match="Invalid day_of_week"):
            parse_cron_expression("0 9 * * xyz")


class TestApplyRtfOffset:
    """Tests for apply_rtf_offset()."""

    def test_simple_offset_15_minutes(self):
        """15-minute offset should subtract from hour."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(9, 0, 15)
        assert hour == 8
        assert minute == 45

    def test_offset_from_half_hour(self):
        """Offset from 9:30 by 45 min should give 8:45."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(9, 30, 45)
        assert hour == 8
        assert minute == 45

    def test_offset_wraps_midnight(self):
        """Offset crossing midnight should wrap to previous day."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(0, 30, 60)
        assert hour == 23
        assert minute == 30

    def test_large_offset_two_hours(self):
        """2-hour offset should work correctly."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(10, 0, 120)
        assert hour == 8
        assert minute == 0

    def test_zero_offset(self):
        """Zero offset should return unchanged."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(9, 0, 0)
        assert hour == 9
        assert minute == 0

    def test_offset_exact_hour(self):
        """Offset of exactly 60 minutes should subtract 1 hour."""
        from app.services.schedule_utils import apply_rtf_offset

        hour, minute = apply_rtf_offset(9, 0, 60)
        assert hour == 8
        assert minute == 0

    def test_offset_multi_day_wrap(self):
        """Large offset wrapping multiple hours past midnight."""
        from app.services.schedule_utils import apply_rtf_offset

        # 1:00 - 180 min (3 hours) = 22:00 previous day
        hour, minute = apply_rtf_offset(1, 0, 180)
        assert hour == 22
        assert minute == 0


class TestConvertLocalHourToUtc:
    """Tests for convert_local_hour_to_utc()."""

    def test_utc_unchanged(self):
        """UTC timezone should return same hour."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 0, "UTC")
        assert hour == 9
        assert minute == 0

    def test_new_york_timezone(self):
        """New York (UTC-5/UTC-4) should convert correctly."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 0, "America/New_York")
        # Either 14 (EST winter) or 13 (EDT summer)
        assert hour in [13, 14]
        assert minute == 0

    def test_los_angeles_timezone(self):
        """Los Angeles (UTC-8/UTC-7) should convert correctly."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 0, "America/Los_Angeles")
        # Either 17 (PST winter) or 16 (PDT summer)
        assert hour in [16, 17]
        assert minute == 0

    def test_tokyo_timezone(self):
        """Tokyo (UTC+9, no DST) should subtract 9 hours."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(18, 0, "Asia/Tokyo")
        assert hour == 9
        assert minute == 0

    def test_tokyo_early_morning_wraps(self):
        """Tokyo 3 AM should wrap to previous day UTC."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(3, 0, "Asia/Tokyo")
        assert hour == 18  # Previous day 18:00 UTC
        assert minute == 0

    def test_london_timezone(self):
        """London (UTC+0/UTC+1) should be close to unchanged."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 0, "Europe/London")
        # Either 9 (GMT winter) or 8 (BST summer)
        assert hour in [8, 9]
        assert minute == 0

    def test_invalid_timezone_returns_unchanged(self):
        """Invalid timezone should return unchanged (assume UTC)."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 0, "Invalid/Timezone")
        assert hour == 9
        assert minute == 0

    def test_preserves_minutes(self):
        """Minutes should be preserved in conversion."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        hour, minute = convert_local_hour_to_utc(9, 30, "America/New_York")
        assert minute == 30

    def test_sydney_timezone(self):
        """Sydney (UTC+10/UTC+11) should subtract 10-11 hours."""
        from app.services.schedule_utils import convert_local_hour_to_utc

        # 20:00 Sydney = 09:00 or 10:00 UTC
        hour, minute = convert_local_hour_to_utc(20, 0, "Australia/Sydney")
        assert hour in [9, 10]
        assert minute == 0


class TestBuildCronExpression:
    """Tests for build_cron_expression()."""

    def test_build_daily_cron(self):
        """Daily cron should have * for day fields."""
        from app.services.schedule_utils import build_cron_expression

        result = build_cron_expression(0, 14, "*", "*")
        assert result == "0 14 * * *"

    def test_build_weekly_cron(self):
        """Weekly cron should include day_of_week."""
        from app.services.schedule_utils import build_cron_expression

        result = build_cron_expression(30, 10, 1, "*")
        assert result == "30 10 * * 1"

    def test_build_monthly_cron(self):
        """Monthly cron should include day_of_month."""
        from app.services.schedule_utils import build_cron_expression

        result = build_cron_expression(0, 9, "*", 15)
        assert result == "0 9 15 * *"

    def test_build_with_integer_day_of_week(self):
        """Integer day_of_week should be converted to string."""
        from app.services.schedule_utils import build_cron_expression

        result = build_cron_expression(45, 8, 3, "*")
        assert result == "45 8 * * 3"

    def test_build_preserves_single_digit_minute(self):
        """Single digit minute should be preserved."""
        from app.services.schedule_utils import build_cron_expression

        result = build_cron_expression(5, 14, "*", "*")
        assert result == "5 14 * * *"


class TestGetUserTimezone:
    """Tests for get_user_timezone() async function."""

    @pytest.mark.asyncio
    async def test_returns_user_timezone_when_set(self):
        """Should return user's timezone from preferences."""
        from app.services.schedule_utils import get_user_timezone

        # Mock session
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = "America/New_York"
        mock_session.execute.return_value = mock_result

        result = await get_user_timezone(mock_session, "user-123")
        assert result == "America/New_York"

    @pytest.mark.asyncio
    async def test_returns_utc_when_not_set(self):
        """Should return UTC when user has no timezone preference."""
        from app.services.schedule_utils import get_user_timezone

        # Mock session
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await get_user_timezone(mock_session, "user-123")
        assert result == "UTC"


class TestGetRtfValue:
    """Tests for get_rtf_value() async function."""

    @pytest.mark.asyncio
    async def test_returns_rtf_from_config(self):
        """Should return RTF value from config."""
        from app.services.schedule_utils import get_rtf_value

        mock_session = AsyncMock()

        with patch(
            "app.services.schedule_utils.svc_get_config_value",
            new_callable=AsyncMock
        ) as mock_config:
            mock_config.return_value = 1.5
            result = await get_rtf_value(mock_session)
            assert result == 1.5
            mock_config.assert_called_once_with(
                mock_session, "global", "rtf_schedule_value", 1.0
            )

    @pytest.mark.asyncio
    async def test_returns_default_when_not_configured(self):
        """Should return 1.0 as default when not configured."""
        from app.services.schedule_utils import get_rtf_value

        mock_session = AsyncMock()

        with patch(
            "app.services.schedule_utils.svc_get_config_value",
            new_callable=AsyncMock
        ) as mock_config:
            mock_config.return_value = 1.0
            result = await get_rtf_value(mock_session)
            assert result == 1.0


class TestEndToEndConversion:
    """Integration-style tests for full conversion flow."""

    def test_full_flow_est_daily(self):
        """Full flow: 9 AM EST daily with 15 min RTF."""
        from app.services.schedule_utils import (
            parse_cron_expression,
            apply_rtf_offset,
            convert_local_hour_to_utc,
            build_cron_expression,
        )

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
        from app.services.schedule_utils import (
            parse_cron_expression,
            apply_rtf_offset,
            convert_local_hour_to_utc,
            build_cron_expression,
        )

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
        from app.services.schedule_utils import (
            parse_cron_expression,
            apply_rtf_offset,
            convert_local_hour_to_utc,
            build_cron_expression,
        )

        parsed = parse_cron_expression("0 9 * * *")

        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 15)
        assert adj_hour == 8
        assert adj_minute == 45

        utc_hour, utc_minute = convert_local_hour_to_utc(adj_hour, adj_minute, "UTC")
        assert utc_hour == 8  # No change
        assert utc_minute == 45

        utc_cron = build_cron_expression(utc_minute, utc_hour, "*", "*")
        assert utc_cron == "45 8 * * *"

    def test_full_flow_monthly_15th(self):
        """Full flow: Monthly 15th at 2 PM Tokyo with 30 min RTF."""
        from app.services.schedule_utils import (
            parse_cron_expression,
            apply_rtf_offset,
            convert_local_hour_to_utc,
            build_cron_expression,
        )

        parsed = parse_cron_expression("0 14 15 * *")
        assert parsed.frequency == "monthly"
        assert parsed.day_of_month == 15

        # 2 PM - 30 min = 1:30 PM
        adj_hour, adj_minute = apply_rtf_offset(parsed.hour, parsed.minute, 30)
        assert adj_hour == 13
        assert adj_minute == 30

        # Tokyo (UTC+9): 1:30 PM JST = 4:30 AM UTC
        utc_hour, utc_minute = convert_local_hour_to_utc(
            adj_hour, adj_minute, "Asia/Tokyo"
        )
        assert utc_hour == 4
        assert utc_minute == 30

        utc_cron = build_cron_expression(
            utc_minute, utc_hour, parsed.day_of_week, parsed.day_of_month
        )
        assert utc_cron == "30 4 15 * *"
