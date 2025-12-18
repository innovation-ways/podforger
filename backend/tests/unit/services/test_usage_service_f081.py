"""Unit tests for UsageService F081 consumption priority fix."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.usage_service import UsageService
from app.models.billing import UsageRecord
from app.models.consumption_record import ConsumptionRecord


class TestUsageServiceF081:
    """Tests for F081 consumption priority logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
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
    def usage_service(self, mock_db, mock_tier_service):
        """Create UsageService instance."""
        return UsageService(mock_db, mock_tier_service)

    # =========================================================================
    # Monthly-Only Consumption Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_track_consumption_monthly_only(self, usage_service, mock_db):
        """Consume 60 min with 240 monthly available = all from monthly."""
        # Setup: 240 monthly remaining, 0 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=240)
        usage_service.get_alacarte_balance = AsyncMock(return_value=0)

        # Mock no existing consumption
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        # Track records added
        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        result = await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Usage record and monthly consumption record created
        usage_records = [o for o in added_objects if isinstance(o, UsageRecord)]
        consumption_records = [o for o in added_objects if isinstance(o, ConsumptionRecord)]

        assert len(usage_records) == 1
        assert usage_records[0].minutes == -60
        assert usage_records[0].record_type == "consumption"

        assert len(consumption_records) == 1
        assert consumption_records[0].source_type == "monthly"
        assert consumption_records[0].minutes == 60
        assert consumption_records[0].source_usage_record_id is None

    @pytest.mark.asyncio
    async def test_monthly_used_before_alacarte(self, usage_service, mock_db):
        """Monthly is used first; alacarte untouched when monthly available."""
        # Setup: 240 monthly remaining, 100 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=240)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Alacarte NOT called (all from monthly)
        usage_service._consume_from_alacarte_fifo.assert_not_called()

        # Verify: Only monthly consumption record
        consumption_records = [o for o in added_objects if isinstance(o, ConsumptionRecord)]
        assert len(consumption_records) == 1
        assert consumption_records[0].source_type == "monthly"

    # =========================================================================
    # A-la-carte Only Consumption Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_track_consumption_alacarte_only(self, usage_service, mock_db):
        """Consume 60 min with 0 monthly, 100 alacarte = all from alacarte."""
        # Setup: 0 monthly remaining, 100 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=0)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: _consume_from_alacarte_fifo called with 60 minutes
        usage_service._consume_from_alacarte_fifo.assert_called_once()
        call_args = usage_service._consume_from_alacarte_fifo.call_args
        assert call_args[1]["minutes_needed"] == 60

        # Verify: No monthly consumption record
        consumption_records = [o for o in added_objects if isinstance(o, ConsumptionRecord)]
        assert len(consumption_records) == 0  # Alacarte records created by _consume_from_alacarte_fifo

    @pytest.mark.asyncio
    async def test_alacarte_used_after_monthly_exhausted(self, usage_service, mock_db):
        """A-la-carte used when monthly exhausted."""
        # Setup: 0 monthly remaining, 100 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=0)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify alacarte consumption called
        usage_service._consume_from_alacarte_fifo.assert_called_once()

    # =========================================================================
    # Split Consumption Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_track_consumption_split(self, usage_service, mock_db):
        """Consume 60 min with 30 monthly, 100 alacarte = split."""
        # Setup: 30 monthly remaining, 100 alacarte
        usage_service._get_monthly_remaining = AsyncMock(return_value=30)
        usage_service.get_alacarte_balance = AsyncMock(return_value=100)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        # Verify: Monthly record created for 30 min
        consumption_records = [o for o in added_objects if isinstance(o, ConsumptionRecord)]
        monthly_records = [r for r in consumption_records if r.source_type == "monthly"]
        assert len(monthly_records) == 1
        assert monthly_records[0].minutes == 30

        # Verify: Alacarte called for remaining 30 min
        usage_service._consume_from_alacarte_fifo.assert_called_once()
        assert usage_service._consume_from_alacarte_fifo.call_args[1]["minutes_needed"] == 30

    # =========================================================================
    # Idempotency Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_consumption_idempotency(self, usage_service, mock_db):
        """Calling track_consumption twice for same episode returns existing."""
        existing_record = MagicMock(spec=UsageRecord)
        existing_record.usage_record_id = 999

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_record
        mock_db.execute.return_value = mock_result

        result = await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

        assert result == existing_record
        # Verify no new records added
        mock_db.flush.assert_not_called()
        mock_db.commit.assert_not_called()

    # =========================================================================
    # Insufficient Credits Tests
    # =========================================================================

    @pytest.mark.asyncio
    async def test_track_consumption_insufficient_credits(self, usage_service, mock_db):
        """Raise error when insufficient total credits."""
        usage_service._get_monthly_remaining = AsyncMock(return_value=20)
        usage_service.get_alacarte_balance = AsyncMock(return_value=30)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError) as exc:
            await usage_service.track_consumption(
                user_id=1, episode_id=100, minutes=60  # Need 60, have 50
            )
        assert "Insufficient credits" in str(exc.value)
        assert "60" in str(exc.value)  # Need
        assert "20" in str(exc.value)  # Monthly
        assert "30" in str(exc.value)  # Alacarte

    @pytest.mark.asyncio
    async def test_track_consumption_exact_credits(self, usage_service, mock_db):
        """Use exact credits available (no error)."""
        usage_service._get_monthly_remaining = AsyncMock(return_value=30)
        usage_service.get_alacarte_balance = AsyncMock(return_value=30)
        usage_service._consume_from_alacarte_fifo = AsyncMock(return_value=[])

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        # Should not raise - exactly 60 available (30 + 30)
        await usage_service.track_consumption(
            user_id=1, episode_id=100, minutes=60
        )

    # =========================================================================
    # Balance Calculation Tests (F091: Per-Package Calculation)
    # =========================================================================

    @pytest.mark.asyncio
    async def test_get_alacarte_balance_delegates_to_breakdown(self, usage_service, mock_db):
        """F091: get_alacarte_balance delegates to get_alacarte_breakdown."""
        # Mock get_alacarte_breakdown to return a breakdown
        usage_service.get_alacarte_breakdown = AsyncMock(return_value={
            "total_purchased": 100,
            "total_remaining": 60,
            "packages": []
        })

        balance = await usage_service.get_alacarte_balance(user_id=1)

        assert balance == 60
        usage_service.get_alacarte_breakdown.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_get_alacarte_balance_no_packages(self, usage_service, mock_db):
        """F091: get_alacarte_balance returns 0 when no packages."""
        usage_service.get_alacarte_breakdown = AsyncMock(return_value={
            "total_purchased": 0,
            "total_remaining": 0,
            "packages": []
        })

        balance = await usage_service.get_alacarte_balance(user_id=1)

        assert balance == 0

    @pytest.mark.asyncio
    async def test_get_alacarte_balance_historical_overconsumption(self, usage_service, mock_db):
        """
        F091: Per-package calculation handles historical over-consumption.

        Scenario: User has two packages:
        - Package 10: 5 min purchased, 82 min consumed (over-consumed, excluded)
        - Package 32: 30 min purchased, 0 consumed (30 remaining)

        Old aggregate method: 35 - 82 = -47 → 0 (WRONG)
        New per-package method: 0 + 30 = 30 (CORRECT)
        """
        # Mock get_alacarte_breakdown with correct per-package calculation
        # Package 10 is excluded (depleted), Package 32 has 30 remaining
        usage_service.get_alacarte_breakdown = AsyncMock(return_value={
            "total_purchased": 30,  # Only Package 32 (Package 10 excluded)
            "total_remaining": 30,
            "packages": [
                {
                    "usage_record_id": 32,
                    "original_minutes": 30,
                    "remaining_minutes": 30,
                    "expires_at": None,
                    "days_until_expiry": None,
                    "description": "Package purchase: 30 Minutes",
                    "purchased_at": datetime.utcnow()
                }
            ]
        })

        balance = await usage_service.get_alacarte_balance(user_id=1)

        # Should return 30, not 0
        assert balance == 30


class TestUsageServiceF081Helpers:
    """Tests for F081 helper methods."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.add = MagicMock()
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
    def usage_service(self, mock_db, mock_tier_service):
        """Create UsageService instance."""
        return UsageService(mock_db, mock_tier_service)

    @pytest.mark.asyncio
    async def test_get_billing_period_free_user(self, usage_service, mock_tier_service):
        """Free user gets calendar month billing period."""
        mock_tier_service.get_user_tier.return_value = "free"

        period_start, period_end = await usage_service._get_billing_period(user_id=1)

        now = datetime.utcnow()
        expected_start = datetime(now.year, now.month, 1)
        expected_end = (expected_start + timedelta(days=32)).replace(day=1)

        assert period_start.year == expected_start.year
        assert period_start.month == expected_start.month
        assert period_start.day == 1
        assert period_end > period_start

    @pytest.mark.asyncio
    async def test_get_monthly_remaining(self, usage_service, mock_db):
        """Get remaining monthly minutes."""
        # Mock 60 already used
        usage_service.get_monthly_usage = AsyncMock(return_value=60)

        remaining = await usage_service._get_monthly_remaining(user_id=1)

        # 240 quota - 60 used = 180 remaining
        assert remaining == 180

    @pytest.mark.asyncio
    async def test_get_monthly_remaining_exhausted(self, usage_service, mock_db):
        """Get remaining monthly minutes when exhausted."""
        # Mock 300 used (more than quota)
        usage_service.get_monthly_usage = AsyncMock(return_value=300)

        remaining = await usage_service._get_monthly_remaining(user_id=1)

        # max(0, 240 - 300) = 0
        assert remaining == 0

    @pytest.mark.asyncio
    async def test_get_purchase_remaining_full(self, usage_service, mock_db):
        """Get remaining minutes for unused purchase."""
        # Mock purchase of 100, 0 consumed
        mock_db.execute.return_value.scalar_one_or_none.return_value = 100
        mock_db.execute.return_value.scalar_one.return_value = 0

        # Need to mock both calls
        call_count = [0]
        original_execute = mock_db.execute

        async def mock_execute(stmt):
            call_count[0] += 1
            result = MagicMock()
            if call_count[0] == 1:
                result.scalar_one_or_none.return_value = 100  # Purchase amount
            else:
                result.scalar_one.return_value = 0  # Consumed
            return result

        mock_db.execute = mock_execute

        remaining = await usage_service._get_purchase_remaining(purchase_usage_record_id=50)

        assert remaining == 100

    @pytest.mark.asyncio
    async def test_get_purchase_remaining_partial(self, usage_service, mock_db):
        """Get remaining minutes for partially consumed purchase."""
        call_count = [0]

        async def mock_execute(stmt):
            call_count[0] += 1
            result = MagicMock()
            if call_count[0] == 1:
                result.scalar_one_or_none.return_value = 100  # Purchase amount
            else:
                result.scalar_one.return_value = 40  # Consumed
            return result

        mock_db.execute = mock_execute

        remaining = await usage_service._get_purchase_remaining(purchase_usage_record_id=50)

        assert remaining == 60  # 100 - 40

    @pytest.mark.asyncio
    async def test_get_purchase_remaining_not_found(self, usage_service, mock_db):
        """Get remaining minutes for non-existent purchase."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        remaining = await usage_service._get_purchase_remaining(purchase_usage_record_id=999)

        assert remaining == 0


class TestUsageServiceF081FIFO:
    """Tests for FIFO consumption logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.add = MagicMock()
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
    def usage_service(self, mock_db, mock_tier_service):
        """Create UsageService instance."""
        return UsageService(mock_db, mock_tier_service)

    @pytest.mark.asyncio
    async def test_consume_from_alacarte_fifo_single_purchase(self, usage_service, mock_db):
        """FIFO consumption from single purchase."""
        # Mock single purchase with 100 minutes
        old_purchase = MagicMock(spec=UsageRecord)
        old_purchase.usage_record_id = 50
        old_purchase.minutes = 100

        usage_service._get_available_purchases_fifo = AsyncMock(return_value=[old_purchase])
        usage_service._get_purchase_remaining = AsyncMock(return_value=100)

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        records = await usage_service._consume_from_alacarte_fifo(
            user_id=1,
            usage_record_id=200,
            minutes_needed=60
        )

        assert len(records) == 1
        assert records[0].source_type == "alacarte"
        assert records[0].source_usage_record_id == 50
        assert records[0].minutes == 60

    @pytest.mark.asyncio
    async def test_consume_from_alacarte_fifo_multiple_purchases(self, usage_service, mock_db):
        """FIFO consumption from multiple purchases (oldest first)."""
        # Mock two purchases
        old_purchase = MagicMock(spec=UsageRecord)
        old_purchase.usage_record_id = 50
        new_purchase = MagicMock(spec=UsageRecord)
        new_purchase.usage_record_id = 60

        usage_service._get_available_purchases_fifo = AsyncMock(
            return_value=[old_purchase, new_purchase]
        )

        # Old has 30 remaining, new has 100
        remaining_values = {50: 30, 60: 100}
        usage_service._get_purchase_remaining = AsyncMock(
            side_effect=lambda pid: remaining_values[pid]
        )

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        records = await usage_service._consume_from_alacarte_fifo(
            user_id=1,
            usage_record_id=200,
            minutes_needed=60  # Need 60: 30 from old + 30 from new
        )

        assert len(records) == 2
        # First record from old purchase (FIFO)
        assert records[0].source_usage_record_id == 50
        assert records[0].minutes == 30  # All of old purchase
        # Second record from new purchase
        assert records[1].source_usage_record_id == 60
        assert records[1].minutes == 30  # Remainder

    @pytest.mark.asyncio
    async def test_consume_from_alacarte_fifo_skips_exhausted(self, usage_service, mock_db):
        """FIFO skips exhausted purchases."""
        exhausted_purchase = MagicMock(spec=UsageRecord)
        exhausted_purchase.usage_record_id = 40
        available_purchase = MagicMock(spec=UsageRecord)
        available_purchase.usage_record_id = 50

        usage_service._get_available_purchases_fifo = AsyncMock(
            return_value=[exhausted_purchase, available_purchase]
        )

        # First is exhausted (0 remaining), second has 100
        remaining_values = {40: 0, 50: 100}
        usage_service._get_purchase_remaining = AsyncMock(
            side_effect=lambda pid: remaining_values[pid]
        )

        added_objects = []
        mock_db.add = lambda obj: added_objects.append(obj)

        records = await usage_service._consume_from_alacarte_fifo(
            user_id=1,
            usage_record_id=200,
            minutes_needed=60
        )

        # Should skip exhausted and use available
        assert len(records) == 1
        assert records[0].source_usage_record_id == 50
        assert records[0].minutes == 60
