"""
Unit tests for subscription_tasks.py - F082 Monthly Quota Grants.

Tests the task implementations for annual subscription quota management.

Target: 80%+ coverage
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tasks.subscription_tasks import (
    _already_granted_this_month,
    _calculate_months_elapsed,
    _process_monthly_grants,
    grant_monthly_quota_task,
)


class TestCalculateMonthsElapsed:
    """Tests for _calculate_months_elapsed helper function."""

    def test_first_month_returns_1(self):
        """Test first month of subscription returns 1."""
        start_date = datetime(2025, 1, 15, tzinfo=UTC)
        today = datetime(2025, 1, 15, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today)

        assert result == 1

    def test_second_month_returns_2(self):
        """Test second month of subscription returns 2."""
        start_date = datetime(2025, 1, 15, tzinfo=UTC)
        today = datetime(2025, 2, 15, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today)

        assert result == 2

    def test_sixth_month_returns_6(self):
        """Test sixth month of subscription returns 6."""
        start_date = datetime(2025, 1, 15, tzinfo=UTC)
        today = datetime(2025, 6, 15, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today)

        assert result == 6

    def test_twelfth_month_returns_12(self):
        """Test twelfth month of subscription returns 12."""
        start_date = datetime(2025, 1, 15, tzinfo=UTC)
        today = datetime(2025, 12, 15, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today)

        assert result == 12

    def test_thirteenth_month_capped_at_12(self):
        """Test month number is capped at 12 (no overflow)."""
        start_date = datetime(2024, 1, 15, tzinfo=UTC)
        today = datetime(2025, 3, 15, tzinfo=UTC).date()  # 14 months later

        result = _calculate_months_elapsed(start_date, today)

        assert result == 12  # Capped at 12

    def test_handles_date_object_start(self):
        """Test handles date object (not datetime) for start_date."""
        start_date = datetime(2025, 1, 15, tzinfo=UTC).date()
        today = datetime(2025, 3, 15, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today)

        assert result == 3


class TestAlreadyGrantedThisMonth:
    """Tests for _already_granted_this_month idempotency check."""

    @pytest.mark.asyncio
    async def test_returns_false_when_no_grant_exists(self):
        """Test returns False when no grant exists for this month."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.first.return_value = None
        mock_session.execute.return_value = mock_result

        today = datetime(2025, 3, 15, tzinfo=UTC).date()

        result = await _already_granted_this_month(mock_session, user_id=1, today=today)

        assert result is False

    @pytest.mark.asyncio
    async def test_returns_true_when_grant_exists(self):
        """Test returns True when grant already exists for this month."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.first.return_value = MagicMock()  # Non-None = exists
        mock_session.execute.return_value = mock_result

        today = datetime(2025, 3, 15, tzinfo=UTC).date()

        result = await _already_granted_this_month(mock_session, user_id=1, today=today)

        assert result is True


class TestGrantMonthlyQuotaTask:
    """Tests for grant_monthly_quota_task main entry point."""

    @pytest.mark.asyncio
    async def test_task_runs_successfully(self):
        """Test task completes without error."""
        mock_session = AsyncMock()

        with patch("app.tasks.subscription_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.subscription_tasks._process_monthly_grants") as mock_process:
                mock_process.return_value = {
                    "processed": 0,
                    "granted": 0,
                    "skipped": 0
                }

                await grant_monthly_quota_task({})

        mock_process.assert_called_once_with(mock_session)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_task_accepts_empty_payload(self):
        """Test task accepts empty payload dict."""
        mock_session = AsyncMock()

        with patch("app.tasks.subscription_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.subscription_tasks._process_monthly_grants") as mock_process:
                mock_process.return_value = {
                    "processed": 0,
                    "granted": 0,
                    "skipped": 0
                }

                # Should not raise
                await grant_monthly_quota_task({})


class TestProcessMonthlyGrants:
    """Tests for _process_monthly_grants processing logic."""

    @pytest.mark.asyncio
    async def test_grants_quota_to_annual_subscriber_on_anniversary(self):
        """Test quota is granted to annual subscriber on anniversary day."""
        # Create mock subscription and plan
        mock_plan = MagicMock()
        mock_plan.billing_interval = "year"
        mock_plan.monthly_minutes = 240

        mock_sub = MagicMock()
        mock_sub.user_id = 1
        mock_sub.status = "active"
        mock_sub.current_period_start = datetime(2025, 3, 15, tzinfo=UTC)

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = [(mock_sub, mock_plan)]
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.subscription_tasks._already_granted_this_month") as mock_check:
            mock_check.return_value = False
            with patch("app.tasks.subscription_tasks.datetime") as mock_dt:
                mock_dt.now.return_value = datetime(2025, 3, 15, 0, 10, 0, tzinfo=UTC)
                mock_dt.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

                result = await _process_monthly_grants(mock_session)

        assert result["granted"] == 1
        assert mock_session.add.called

    @pytest.mark.asyncio
    async def test_skips_monthly_subscribers(self):
        """Test monthly subscribers are not included in query."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = []  # No annual subs found
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.subscription_tasks.datetime") as mock_dt:
            mock_dt.now.return_value = datetime(2025, 3, 15, tzinfo=UTC)

            result = await _process_monthly_grants(mock_session)

        assert result["processed"] == 0
        assert result["granted"] == 0

    @pytest.mark.asyncio
    async def test_skips_if_already_granted_this_month(self):
        """Test idempotency - skips if already granted this month."""
        mock_plan = MagicMock()
        mock_plan.billing_interval = "year"
        mock_plan.monthly_minutes = 240

        mock_sub = MagicMock()
        mock_sub.user_id = 1
        mock_sub.status = "active"
        mock_sub.current_period_start = datetime(2025, 3, 15, tzinfo=UTC)

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = [(mock_sub, mock_plan)]
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.subscription_tasks._already_granted_this_month") as mock_check:
            mock_check.return_value = True  # Already granted
            with patch("app.tasks.subscription_tasks.datetime") as mock_dt:
                mock_dt.now.return_value = datetime(2025, 3, 15, tzinfo=UTC)

                result = await _process_monthly_grants(mock_session)

        assert result["skipped"] == 1
        assert result["granted"] == 0
        assert not mock_session.add.called

    @pytest.mark.asyncio
    async def test_processes_multiple_annual_subscriptions(self):
        """Test processes multiple annual subscriptions."""
        mock_plan = MagicMock()
        mock_plan.billing_interval = "year"
        mock_plan.monthly_minutes = 240

        subscriptions = []
        for i in range(5):
            mock_sub = MagicMock()
            mock_sub.user_id = i + 1
            mock_sub.status = "active"
            mock_sub.current_period_start = datetime(2025, 3, 15, tzinfo=UTC)
            subscriptions.append((mock_sub, mock_plan))

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = subscriptions
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.subscription_tasks._already_granted_this_month") as mock_check:
            mock_check.return_value = False
            with patch("app.tasks.subscription_tasks.datetime") as mock_dt:
                mock_dt.now.return_value = datetime(2025, 3, 15, tzinfo=UTC)
                mock_dt.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

                result = await _process_monthly_grants(mock_session)

        assert result["processed"] == 5
        assert result["granted"] == 5

    @pytest.mark.asyncio
    async def test_usage_record_description_format(self):
        """Test usage record description includes month number."""
        mock_plan = MagicMock()
        mock_plan.billing_interval = "year"
        mock_plan.monthly_minutes = 240

        mock_sub = MagicMock()
        mock_sub.user_id = 1
        mock_sub.status = "active"
        mock_sub.current_period_start = datetime(2025, 1, 15, tzinfo=UTC)  # Started Jan 15

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = [(mock_sub, mock_plan)]
        mock_session.execute.return_value = mock_result

        with patch("app.tasks.subscription_tasks._already_granted_this_month") as mock_check:
            mock_check.return_value = False
            with patch("app.tasks.subscription_tasks.datetime") as mock_dt:
                # March 15 = month 3 of subscription
                mock_dt.now.return_value = datetime(2025, 3, 15, tzinfo=UTC)
                mock_dt.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)

                await _process_monthly_grants(mock_session)

        # Check the UsageRecord was created with correct description
        add_call = mock_session.add.call_args
        usage_record = add_call[0][0]
        assert "month 3/12" in usage_record.description


class TestMonthEndEdgeCases:
    """Tests for month-end edge cases (Feb 28/29, 30th/31st)."""

    def test_month_30th_edge_case(self):
        """Test user subscribed on 30th handles shorter months."""
        # User subscribed Jan 30, February 28 should be considered anniversary
        start_date = datetime(2025, 1, 30, tzinfo=UTC)
        # In a real scenario, the SQL query would handle this
        # Here we just verify the month calculation works
        today_feb = datetime(2025, 2, 28, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today_feb)

        # February is month 2
        assert result == 2

    def test_month_31st_edge_case(self):
        """Test user subscribed on 31st handles months without 31st."""
        start_date = datetime(2025, 1, 31, tzinfo=UTC)
        # In a real scenario, Feb doesn't have 31st
        # The SQL would need to handle this
        today_march = datetime(2025, 3, 31, tzinfo=UTC).date()

        result = _calculate_months_elapsed(start_date, today_march)

        # March is month 3
        assert result == 3
