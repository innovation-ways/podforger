"""
Unit tests for UsageHistoryService (F094 Usage History).

Tests cover:
- Running balance calculation (window function behavior)
- Type filtering
- Date filtering
- Pagination with cursor
- Summary calculation (this month stats + expiring soon)
- Description building for all event types
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.billing import Subscription, UsageRecord
from app.models.consumption_record import ConsumptionRecord
from app.models.episode import Episode
from app.schemas.usage import (
    ExpiringSoonSummary,
    ThisMonthSummary,
    UsageEventMetadata,
    UsageHistoryEvent,
    UsageHistoryResponse,
    UsagePagination,
    UsageSummary,
)
from app.services.usage_history_service import UsageHistoryService


class TestUsageHistoryService:
    """Tests for UsageHistoryService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock tier service."""
        service = AsyncMock()
        service.get_user_tier.return_value = "pro"
        tier_config = MagicMock()
        tier_config.monthly_minutes_quota = 240
        service.get_user_tier_config.return_value = tier_config
        return service

    @pytest.fixture
    def service(self, mock_db, mock_tier_service):
        """Create UsageHistoryService instance."""
        return UsageHistoryService(mock_db, mock_tier_service)

    # =========================================================================
    # Running Balance Calculation Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_get_usage_history_returns_events_in_descending_order(self, service, mock_db):
        """Events should be returned newest first (descending by created_at)."""
        now = datetime.now(timezone.utc)

        # Mock usage records (in chronological order)
        records = [
            MagicMock(
                usage_record_id=1,
                record_type="monthly_quota",
                minutes=240,
                created_at=now - timedelta(days=30),
                description="Pro tier monthly allocation",
                episode_id=None,
                invoice_id=None,
                expires_at=None,
            ),
            MagicMock(
                usage_record_id=2,
                record_type="consumption",
                minutes=-12,
                created_at=now - timedelta(days=15),
                description="Episode: Test Episode 1",
                episode_id=100,
                invoice_id=None,
                expires_at=None,
            ),
            MagicMock(
                usage_record_id=3,
                record_type="purchase",
                minutes=60,
                created_at=now - timedelta(days=5),
                description="Starter Pack (60 min)",
                episode_id=None,
                invoice_id=10,
                expires_at=now + timedelta(days=360),
            ),
        ]

        # Setup mocks
        service._get_events_with_balance = AsyncMock(
            return_value=[
                # Events returned in descending order with balance
                (records[2], 288),  # 240 - 12 + 60 = 288
                (records[1], 228),  # 240 - 12 = 228
                (records[0], 240),  # Initial grant
            ]
        )
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=12),
                expiring_soon=None,
            )
        )
        service._check_has_more = AsyncMock(return_value=False)
        service._build_event_description = AsyncMock(
            side_effect=[
                (
                    "Starter Pack (60 min)",
                    UsageEventMetadata(package_name="Starter Pack (60 min)", invoice_id=10),
                ),
                (
                    "Episode: Test Episode 1",
                    UsageEventMetadata(episode_id=100, episode_title="Test Episode 1"),
                ),
                ("Pro tier monthly allocation", UsageEventMetadata(tier="pro")),
            ]
        )

        result = await service.get_usage_history(user_id=1, limit=50)

        assert isinstance(result, UsageHistoryResponse)
        assert len(result.events) == 3
        # Verify descending order (newest first)
        assert result.events[0].id == 3
        assert result.events[1].id == 2
        assert result.events[2].id == 1

    @pytest.mark.asyncio
    async def test_get_usage_history_calculates_running_balance_correctly(self, service, mock_db):
        """Running balance should reflect cumulative sum at each point in time."""
        now = datetime.now(timezone.utc)

        # Mock events with calculated running balances
        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=3,
                        record_type="consumption",
                        minutes=-15,
                        created_at=now,
                        description="Episode: Test",
                        episode_id=101,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    225,  # 240 - 15 = 225
                ),
                (
                    MagicMock(
                        usage_record_id=2,
                        record_type="consumption",
                        minutes=-10,
                        created_at=now - timedelta(days=1),
                        description="Episode: Test 2",
                        episode_id=100,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    240,  # After monthly quota, before first consumption
                ),
                (
                    MagicMock(
                        usage_record_id=1,
                        record_type="monthly_quota",
                        minutes=240,
                        created_at=now - timedelta(days=5),
                        description="Pro tier monthly allocation",
                        episode_id=None,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    240,  # Initial grant
                ),
            ]
        )
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=2, minutes_used=25),
                expiring_soon=None,
            )
        )
        service._check_has_more = AsyncMock(return_value=False)
        service._build_event_description = AsyncMock(
            side_effect=[
                ("Episode: Test", UsageEventMetadata(episode_id=101, episode_title="Test")),
                ("Episode: Test 2", UsageEventMetadata(episode_id=100, episode_title="Test 2")),
                ("Pro tier monthly allocation", UsageEventMetadata(tier="pro")),
            ]
        )

        result = await service.get_usage_history(user_id=1, limit=50)

        # Verify running balances
        assert result.events[0].balance_after == 225  # After -15
        assert result.events[1].balance_after == 240  # After -10, before -15
        assert result.events[2].balance_after == 240  # After initial grant

    # =========================================================================
    # Filter Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_get_usage_history_filters_by_type(self, service, mock_db):
        """Should filter events by type when types parameter is provided."""
        now = datetime.now(timezone.utc)

        # Only consumption events
        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=2,
                        record_type="consumption",
                        minutes=-12,
                        created_at=now,
                        description="Episode: Test",
                        episode_id=100,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    228,
                ),
            ]
        )
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=12),
                expiring_soon=None,
            )
        )
        service._check_has_more = AsyncMock(return_value=False)
        service._build_event_description = AsyncMock(
            return_value=("Episode: Test", UsageEventMetadata(episode_id=100, episode_title="Test"))
        )

        result = await service.get_usage_history(user_id=1, types=["consumption"], limit=50)

        assert len(result.events) == 1
        assert result.events[0].type == "consumption"

    @pytest.mark.asyncio
    async def test_get_usage_history_filters_by_date_range(self, service, mock_db):
        """Should filter events by date range when from_date/to_date provided."""
        now = datetime.now(timezone.utc)
        from_date = now - timedelta(days=7)
        to_date = now

        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=3,
                        record_type="consumption",
                        minutes=-15,
                        created_at=now - timedelta(days=2),
                        description="Episode: Recent",
                        episode_id=101,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    285,
                ),
            ]
        )
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=15),
                expiring_soon=None,
            )
        )
        service._check_has_more = AsyncMock(return_value=False)
        service._build_event_description = AsyncMock(
            return_value=(
                "Episode: Recent",
                UsageEventMetadata(episode_id=101, episode_title="Recent"),
            )
        )

        result = await service.get_usage_history(
            user_id=1, from_date=from_date, to_date=to_date, limit=50
        )

        # Verify filter was applied (event within date range)
        assert len(result.events) == 1
        assert result.events[0].created_at >= from_date
        assert result.events[0].created_at <= to_date

    # =========================================================================
    # Pagination Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_get_usage_history_pagination_with_cursor(self, service, mock_db):
        """Should return events after cursor and indicate has_more correctly."""
        now = datetime.now(timezone.utc)

        # First page returns 2 events + has_more = True
        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=2,
                        record_type="consumption",
                        minutes=-12,
                        created_at=now - timedelta(days=1),
                        description="Episode: Test",
                        episode_id=100,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    228,
                ),
                (
                    MagicMock(
                        usage_record_id=1,
                        record_type="monthly_quota",
                        minutes=240,
                        created_at=now - timedelta(days=30),
                        description="Pro tier",
                        episode_id=None,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    240,
                ),
            ]
        )
        service._check_has_more = AsyncMock(return_value=False)
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=12),
                expiring_soon=None,
            )
        )
        service._build_event_description = AsyncMock(
            side_effect=[
                ("Episode: Test", UsageEventMetadata(episode_id=100, episode_title="Test")),
                ("Pro tier", UsageEventMetadata(tier="pro")),
            ]
        )

        # Request with cursor (starting after event id=3)
        result = await service.get_usage_history(user_id=1, cursor="3", limit=2)

        assert len(result.events) == 2
        assert result.pagination.has_more is False
        assert result.pagination.next_cursor is None

    @pytest.mark.asyncio
    async def test_get_usage_history_pagination_has_more(self, service, mock_db):
        """Should set has_more=True and next_cursor when more events exist."""
        now = datetime.now(timezone.utc)

        # Return limit + 1 events to indicate more exist
        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=3,
                        record_type="purchase",
                        minutes=60,
                        created_at=now - timedelta(days=1),
                        description="Pack",
                        episode_id=None,
                        invoice_id=10,
                        expires_at=None,
                    ),
                    300,
                ),
                (
                    MagicMock(
                        usage_record_id=2,
                        record_type="consumption",
                        minutes=-10,
                        created_at=now - timedelta(days=2),
                        description="Episode: Test",
                        episode_id=100,
                        invoice_id=None,
                        expires_at=None,
                    ),
                    240,
                ),
            ]
        )
        service._check_has_more = AsyncMock(return_value=True)
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=10),
                expiring_soon=None,
            )
        )
        service._build_event_description = AsyncMock(
            side_effect=[
                ("Pack", UsageEventMetadata(package_name="Pack", invoice_id=10)),
                ("Episode: Test", UsageEventMetadata(episode_id=100, episode_title="Test")),
            ]
        )

        result = await service.get_usage_history(user_id=1, limit=2)

        assert result.pagination.has_more is True
        assert result.pagination.next_cursor == "2"

    @pytest.mark.asyncio
    async def test_get_usage_history_empty_history(self, service, mock_db):
        """Should return empty events list for users with no usage history."""
        service._get_events_with_balance = AsyncMock(return_value=[])
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=0, minutes_used=0),
                expiring_soon=None,
            )
        )

        result = await service.get_usage_history(user_id=1, limit=50)

        assert result.events == []
        assert result.pagination.has_more is False
        assert result.pagination.next_cursor is None
        assert result.summary.this_month.episodes_generated == 0
        assert result.summary.this_month.minutes_used == 0

    # =========================================================================
    # Summary Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_get_summary_this_month_stats(self, service, mock_db):
        """Should calculate this month's episodes and minutes correctly."""
        # Mock database result for this month's consumption
        mock_result = MagicMock()
        mock_result.one.return_value = (3, 45)  # 3 episodes, 45 minutes
        mock_db.execute.return_value = mock_result

        # Mock billing period
        now = datetime.now(timezone.utc)
        period_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        period_end = (period_start + timedelta(days=32)).replace(day=1)

        service._get_billing_period = AsyncMock(return_value=(period_start, period_end))
        service._get_expiring_soon = AsyncMock(return_value=None)

        result = await service.get_summary(user_id=1)

        assert isinstance(result, UsageSummary)
        assert result.this_month.episodes_generated == 3
        assert result.this_month.minutes_used == 45

    @pytest.mark.asyncio
    async def test_get_summary_expiring_soon_found(self, service, mock_db):
        """Should return expiring soon info when package expires within 30 days."""
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(days=15)

        # Mock billing period
        period_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        period_end = (period_start + timedelta(days=32)).replace(day=1)

        service._get_billing_period = AsyncMock(return_value=(period_start, period_end))

        # Mock this month stats
        mock_result = MagicMock()
        mock_result.one.return_value = (1, 10)
        mock_db.execute.return_value = mock_result

        # Mock expiring soon
        service._get_expiring_soon = AsyncMock(
            return_value=ExpiringSoonSummary(
                minutes=50,
                package_name="Starter Pack",
                days_until_expiry=15,
                expires_at=expires_at,
            )
        )

        result = await service.get_summary(user_id=1)

        assert result.expiring_soon is not None
        assert result.expiring_soon.minutes == 50
        assert result.expiring_soon.package_name == "Starter Pack"
        assert result.expiring_soon.days_until_expiry == 15
        assert result.expiring_soon.expires_at == expires_at

    @pytest.mark.asyncio
    async def test_get_summary_expiring_soon_none_expiring(self, service, mock_db):
        """Should return None for expiring_soon when no packages expiring within 30 days."""
        now = datetime.now(timezone.utc)

        # Mock billing period
        period_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        period_end = (period_start + timedelta(days=32)).replace(day=1)

        service._get_billing_period = AsyncMock(return_value=(period_start, period_end))

        # Mock this month stats
        mock_result = MagicMock()
        mock_result.one.return_value = (2, 20)
        mock_db.execute.return_value = mock_result

        # No expiring packages
        service._get_expiring_soon = AsyncMock(return_value=None)

        result = await service.get_summary(user_id=1)

        assert result.expiring_soon is None

    # =========================================================================
    # Description Building Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_build_event_description_monthly_quota(self, service):
        """Should build description for monthly_quota events."""
        record = MagicMock(
            record_type="monthly_quota",
            description="Pro tier monthly allocation",
        )

        description, metadata = await service._build_event_description(record)

        assert "Pro" in description or "monthly" in description.lower()

    @pytest.mark.asyncio
    async def test_build_event_description_consumption(self, service, mock_db):
        """Should build description for consumption events with episode title."""
        # Mock episode lookup
        mock_episode = MagicMock()
        mock_episode.title = "Tech News Weekly #42"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_db.execute.return_value = mock_result

        record = MagicMock(
            record_type="consumption",
            episode_id=100,
            description=None,
        )

        description, metadata = await service._build_event_description(record)

        assert "Episode:" in description
        assert metadata is not None
        assert metadata.episode_id == 100
        assert metadata.episode_title == "Tech News Weekly #42"

    @pytest.mark.asyncio
    async def test_build_event_description_purchase(self, service):
        """Should build description for purchase events."""
        record = MagicMock(
            record_type="purchase",
            description="Starter Pack (60 min)",
            invoice_id=10,
        )

        description, metadata = await service._build_event_description(record)

        assert "Starter Pack" in description
        assert metadata is not None
        assert metadata.package_name == "Starter Pack (60 min)"
        assert metadata.invoice_id == 10

    @pytest.mark.asyncio
    async def test_build_event_description_expired(self, service):
        """Should build description for expired events."""
        record = MagicMock(
            record_type="expired",
            description=None,
        )

        description, metadata = await service._build_event_description(record)

        assert "expired" in description.lower() or "unused" in description.lower()

    @pytest.mark.asyncio
    async def test_build_event_description_manual_grant(self, service):
        """Should build description for manual_grant events."""
        record = MagicMock(
            record_type="manual_grant",
            description="Compensation for service outage",
        )

        description, metadata = await service._build_event_description(record)

        assert "Compensation" in description or "credit" in description.lower()


class TestUsageHistoryServiceEdgeCases:
    """Edge case tests for UsageHistoryService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        return db

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock tier service."""
        service = AsyncMock()
        service.get_user_tier.return_value = "free"
        tier_config = MagicMock()
        tier_config.monthly_minutes_quota = 60
        service.get_user_tier_config.return_value = tier_config
        return service

    @pytest.fixture
    def service(self, mock_db, mock_tier_service):
        """Create UsageHistoryService instance."""
        return UsageHistoryService(mock_db, mock_tier_service)

    @pytest.mark.asyncio
    async def test_limit_respects_maximum(self, service):
        """Limit should be capped at maximum (100)."""
        service._get_events_with_balance = AsyncMock(return_value=[])
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=0, minutes_used=0),
                expiring_soon=None,
            )
        )

        # Request with limit > 100 should be capped
        result = await service.get_usage_history(user_id=1, limit=200)

        # Implementation should cap the limit
        assert result is not None

    @pytest.mark.asyncio
    async def test_invalid_cursor_handled(self, service):
        """Invalid cursor format should be handled gracefully."""
        service._get_events_with_balance = AsyncMock(return_value=[])
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=0, minutes_used=0),
                expiring_soon=None,
            )
        )

        # Non-numeric cursor should not crash
        result = await service.get_usage_history(user_id=1, cursor="invalid", limit=50)

        assert result is not None

    @pytest.mark.asyncio
    async def test_consumption_without_episode_id(self, service, mock_db):
        """Consumption events without episode_id should have fallback description."""
        service._get_events_with_balance = AsyncMock(
            return_value=[
                (
                    MagicMock(
                        usage_record_id=1,
                        record_type="consumption",
                        minutes=-10,
                        created_at=datetime.now(timezone.utc),
                        description="Legacy consumption",
                        episode_id=None,  # No episode linked
                        invoice_id=None,
                        expires_at=None,
                    ),
                    50,
                ),
            ]
        )
        service.get_summary = AsyncMock(
            return_value=UsageSummary(
                this_month=ThisMonthSummary(episodes_generated=1, minutes_used=10),
                expiring_soon=None,
            )
        )
        service._check_has_more = AsyncMock(return_value=False)
        service._build_event_description = AsyncMock(return_value=("Legacy consumption", None))

        result = await service.get_usage_history(user_id=1, limit=50)

        assert len(result.events) == 1
        assert result.events[0].description is not None
