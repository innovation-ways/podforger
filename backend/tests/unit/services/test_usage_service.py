"""
Unit tests for UsageService (with mocks - NO database).

Tests business logic in isolation using mocked database calls.
Fast execution (~1-5ms per test) for TDD workflow.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.usage_service import UsageService
from app.services.tier_service import TierService
from app.models.billing import UsageRecord, Subscription


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.flush = AsyncMock()
    return session


@pytest.fixture
def mock_tier_service():
    """Mock TierService with default tier configuration."""
    service = AsyncMock(spec=TierService)

    # Default: Free tier config
    mock_config = MagicMock()
    mock_config.tier_name = "free"
    mock_config.monthly_minutes_quota = 30
    mock_config.max_podcasts = 3
    mock_config.max_episode_duration_minutes = 15

    service.get_user_tier.return_value = "free"
    service.get_user_tier_config.return_value = mock_config
    service.get_tier_config.return_value = mock_config

    return service


@pytest.mark.asyncio
async def test_get_monthly_usage_free_user_no_consumption(mock_db_session, mock_tier_service):
    """Free user with no consumption should have 0 monthly usage."""
    # Arrange: Mock query returning 0 consumption
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db_session.execute.return_value = mock_result

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    monthly_used = await usage_service.get_monthly_usage(user_id=1)

    # Assert
    assert monthly_used == 0


@pytest.mark.asyncio
async def test_get_monthly_usage_with_consumption(mock_db_session, mock_tier_service):
    """Calculate monthly usage from consumption records."""
    # Arrange: Mock queries - consumption_records returns 30, legacy returns 0
    mock_consumption_result = MagicMock()
    mock_consumption_result.scalar_one.return_value = 30

    mock_legacy_result = MagicMock()
    mock_legacy_result.scalar_one.return_value = 0

    # Free user: 2 queries (consumption + legacy)
    mock_db_session.execute.side_effect = [mock_consumption_result, mock_legacy_result]

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    monthly_used = await usage_service.get_monthly_usage(user_id=1)

    # Assert
    assert monthly_used == 30


@pytest.mark.asyncio
async def test_get_monthly_usage_pro_user_billing_period(mock_db_session, mock_tier_service):
    """Pro user should use subscription billing period."""
    # Arrange: Mock Pro tier
    mock_tier_service.get_user_tier.return_value = "pro"

    # Mock subscription query
    mock_subscription = MagicMock(spec=Subscription)
    mock_subscription.current_period_start = datetime(2025, 11, 15)
    mock_subscription.current_period_end = datetime(2025, 12, 15)

    mock_sub_result = MagicMock()
    mock_sub_result.scalar_one_or_none.return_value = mock_subscription

    # Mock consumption_records query (100 minutes)
    mock_consumption_result = MagicMock()
    mock_consumption_result.scalar_one.return_value = 100

    # Mock legacy query (20 minutes)
    mock_legacy_result = MagicMock()
    mock_legacy_result.scalar_one.return_value = 20

    # Pro user: subscription query, then consumption query, then legacy query
    mock_db_session.execute.side_effect = [mock_sub_result, mock_consumption_result, mock_legacy_result]

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    monthly_used = await usage_service.get_monthly_usage(user_id=1)

    # Assert
    assert monthly_used == 120  # 100 + 20
    assert mock_db_session.execute.call_count == 3


@pytest.mark.asyncio
async def test_get_alacarte_balance_no_purchases(mock_db_session, mock_tier_service):
    """User with no a la carte purchases should have 0 balance."""
    # Arrange: Mock query returning 0 balance
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db_session.execute.return_value = mock_result

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    balance = await usage_service.get_alacarte_balance(user_id=1)

    # Assert
    assert balance == 0


@pytest.mark.asyncio
async def test_get_alacarte_balance_with_purchase(mock_db_session, mock_tier_service):
    """User with active a la carte purchase should have positive balance."""
    # Arrange: Mock purchase record
    mock_purchase = MagicMock()
    mock_purchase.usage_record_id = 100
    mock_purchase.minutes = 60
    mock_purchase.expires_at = None
    mock_purchase.description = "Test purchase"
    mock_purchase.created_at = datetime(2025, 1, 1)

    # Query 1: _get_available_purchases_fifo -> scalars().all() returns [purchase]
    mock_purchases_result = MagicMock()
    mock_purchases_result.scalars.return_value.all.return_value = [mock_purchase]

    # Query 2: _get_purchase_remaining -> get purchase amount -> scalar_one_or_none
    mock_purchase_amount_result = MagicMock()
    mock_purchase_amount_result.scalar_one_or_none.return_value = 60

    # Query 3: _get_purchase_remaining -> get consumed -> scalar_one
    mock_consumed_result = MagicMock()
    mock_consumed_result.scalar_one.return_value = 0

    mock_db_session.execute.side_effect = [
        mock_purchases_result,
        mock_purchase_amount_result,
        mock_consumed_result,
    ]

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    balance = await usage_service.get_alacarte_balance(user_id=1)

    # Assert
    assert balance == 60


@pytest.mark.asyncio
async def test_get_alacarte_balance_includes_manual_grants(mock_db_session, mock_tier_service):
    """Balance should include both purchases and manual grants."""
    # Arrange: Mock two records - 60 purchase + 30 manual_grant
    mock_purchase = MagicMock()
    mock_purchase.usage_record_id = 100
    mock_purchase.minutes = 60
    mock_purchase.expires_at = None
    mock_purchase.description = "Purchase"
    mock_purchase.created_at = datetime(2025, 1, 1)

    mock_grant = MagicMock()
    mock_grant.usage_record_id = 101
    mock_grant.minutes = 30
    mock_grant.expires_at = None
    mock_grant.description = "Manual grant"
    mock_grant.created_at = datetime(2025, 1, 2)

    # Query 1: _get_available_purchases_fifo -> returns both records
    mock_purchases_result = MagicMock()
    mock_purchases_result.scalars.return_value.all.return_value = [mock_purchase, mock_grant]

    # Query 2: _get_purchase_remaining for purchase -> amount
    mock_purchase_amount_result = MagicMock()
    mock_purchase_amount_result.scalar_one_or_none.return_value = 60

    # Query 3: _get_purchase_remaining for purchase -> consumed
    mock_purchase_consumed_result = MagicMock()
    mock_purchase_consumed_result.scalar_one.return_value = 0

    # Query 4: _get_purchase_remaining for grant -> amount
    mock_grant_amount_result = MagicMock()
    mock_grant_amount_result.scalar_one_or_none.return_value = 30

    # Query 5: _get_purchase_remaining for grant -> consumed
    mock_grant_consumed_result = MagicMock()
    mock_grant_consumed_result.scalar_one.return_value = 0

    mock_db_session.execute.side_effect = [
        mock_purchases_result,
        mock_purchase_amount_result,
        mock_purchase_consumed_result,
        mock_grant_amount_result,
        mock_grant_consumed_result,
    ]

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    balance = await usage_service.get_alacarte_balance(user_id=1)

    # Assert
    assert balance == 90


@pytest.mark.asyncio
async def test_get_alacarte_balance_excludes_expired(mock_db_session, mock_tier_service):
    """Expired a la carte minutes should NOT be included."""
    # Arrange: Only non-expired purchase (60 min) - expired ones filtered by query
    mock_purchase = MagicMock()
    mock_purchase.usage_record_id = 100
    mock_purchase.minutes = 60
    mock_purchase.expires_at = None  # Non-expiring
    mock_purchase.description = "Active purchase"
    mock_purchase.created_at = datetime(2025, 1, 1)

    # Query 1: _get_available_purchases_fifo -> returns only non-expired (60 min)
    mock_purchases_result = MagicMock()
    mock_purchases_result.scalars.return_value.all.return_value = [mock_purchase]

    # Query 2: _get_purchase_remaining -> get purchase amount
    mock_purchase_amount_result = MagicMock()
    mock_purchase_amount_result.scalar_one_or_none.return_value = 60

    # Query 3: _get_purchase_remaining -> get consumed
    mock_consumed_result = MagicMock()
    mock_consumed_result.scalar_one.return_value = 0

    mock_db_session.execute.side_effect = [
        mock_purchases_result,
        mock_purchase_amount_result,
        mock_consumed_result,
    ]

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    balance = await usage_service.get_alacarte_balance(user_id=1)

    # Assert
    assert balance == 60


@pytest.mark.asyncio
async def test_get_quota_balance_free_user(mock_db_session, mock_tier_service):
    """Get complete quota balance for Free user."""
    # Arrange: Create service and mock internal methods
    usage_service = UsageService(mock_db_session, mock_tier_service)

    # Mock the internal methods directly to avoid complex db mocking
    usage_service.get_monthly_usage = AsyncMock(return_value=10)
    usage_service.get_alacarte_balance = AsyncMock(return_value=0)
    usage_service._get_billing_period = AsyncMock(
        return_value=(datetime(2025, 11, 1), datetime(2025, 12, 1))
    )

    # Act
    balance = await usage_service.get_quota_balance(user_id=1)

    # Assert
    assert balance["monthly_quota"] == 30
    assert balance["monthly_used"] == 10
    assert balance["monthly_remaining"] == 20
    assert balance["alacarte_balance"] == 0
    assert balance["total_available"] == 20


@pytest.mark.asyncio
async def test_get_quota_balance_with_alacarte(mock_db_session, mock_tier_service):
    """Quota balance should include a la carte minutes."""
    # Arrange
    usage_service = UsageService(mock_db_session, mock_tier_service)

    # Mock the internal methods
    usage_service.get_monthly_usage = AsyncMock(return_value=20)
    usage_service.get_alacarte_balance = AsyncMock(return_value=60)
    usage_service._get_billing_period = AsyncMock(
        return_value=(datetime(2025, 11, 1), datetime(2025, 12, 1))
    )

    # Act
    balance = await usage_service.get_quota_balance(user_id=1)

    # Assert
    assert balance["monthly_remaining"] == 10  # 30 - 20
    assert balance["alacarte_balance"] == 60
    assert balance["total_available"] == 70  # 10 + 60


@pytest.mark.asyncio
async def test_get_quota_balance_pro_user_billing_period(mock_db_session, mock_tier_service):
    """Pro user quota should use subscription billing period."""
    # Arrange: Mock Pro tier with specific billing period
    mock_tier_service.get_user_tier.return_value = "pro"

    mock_pro_config = MagicMock()
    mock_pro_config.monthly_minutes_quota = 240
    mock_tier_service.get_user_tier_config.return_value = mock_pro_config

    period_start = datetime(2025, 11, 15)
    period_end = datetime(2025, 12, 15)

    usage_service = UsageService(mock_db_session, mock_tier_service)

    # Mock the internal methods
    usage_service.get_monthly_usage = AsyncMock(return_value=120)
    usage_service.get_alacarte_balance = AsyncMock(return_value=0)
    usage_service._get_billing_period = AsyncMock(return_value=(period_start, period_end))

    # Act
    balance = await usage_service.get_quota_balance(user_id=1)

    # Assert
    assert balance["billing_period_start"] == period_start
    assert balance["billing_period_end"] == period_end
    assert balance["monthly_quota"] == 240


@pytest.mark.asyncio
async def test_track_consumption_creates_record(mock_db_session, mock_tier_service):
    """Consumption tracking should create usage record."""
    # Arrange: Mock no existing record
    mock_existing_result = MagicMock()
    mock_existing_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_existing_result

    usage_service = UsageService(mock_db_session, mock_tier_service)

    # Mock internal methods to avoid complex db mocking
    usage_service._get_monthly_remaining = AsyncMock(return_value=30)
    usage_service.get_alacarte_balance = AsyncMock(return_value=0)

    # Act
    usage_record = await usage_service.track_consumption(
        user_id=1, episode_id=123, minutes=10, description="Test episode"
    )

    # Assert
    assert usage_record is not None
    assert mock_db_session.add.call_count >= 1  # Usage record + consumption record
    mock_db_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_track_consumption_idempotent(mock_db_session, mock_tier_service):
    """Consumption tracking should be idempotent (no double-charging)."""
    # Arrange: Mock existing consumption record
    existing_record = MagicMock(spec=UsageRecord)
    existing_record.usage_record_id = 999
    existing_record.user_id = 1
    existing_record.episode_id = 123
    existing_record.record_type = "consumption"
    existing_record.minutes = -10

    mock_existing_result = MagicMock()
    mock_existing_result.scalar_one_or_none.return_value = existing_record
    mock_db_session.execute.return_value = mock_existing_result

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    usage_record = await usage_service.track_consumption(
        user_id=1, episode_id=123, minutes=10
    )

    # Assert: Should return existing record, not create new
    assert usage_record.usage_record_id == 999
    mock_db_session.add.assert_not_called()
    mock_db_session.commit.assert_not_called()


@pytest.mark.asyncio
async def test_grant_monthly_quota(mock_db_session, mock_tier_service):
    """Grant monthly quota should create positive usage record."""
    # Arrange: Mock tier config
    mock_pro_config = MagicMock()
    mock_pro_config.monthly_minutes_quota = 240
    mock_tier_service.get_tier_config.return_value = mock_pro_config

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    usage_record = await usage_service.grant_monthly_quota(
        user_id=1, tier_name="pro", description="Pro tier grant"
    )

    # Assert
    assert usage_record is not None
    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_grant_monthly_quota_invalid_tier(mock_db_session, mock_tier_service):
    """Grant should fail for invalid tier."""
    # Arrange: Mock tier service returning None
    mock_tier_service.get_tier_config.return_value = None

    # Act & Assert
    usage_service = UsageService(mock_db_session, mock_tier_service)
    with pytest.raises(ValueError, match="Tier configuration not found"):
        await usage_service.grant_monthly_quota(user_id=1, tier_name="invalid")


@pytest.mark.asyncio
async def test_grant_manual_minutes(mock_db_session, mock_tier_service):
    """Admin manual grant should create usage record."""
    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    usage_record = await usage_service.grant_manual_minutes(
        user_id=1,
        minutes=100,
        reason="Compensation for downtime",
        expires_at=None
    )

    # Assert
    assert usage_record is not None
    mock_db_session.add.assert_called_once()
    mock_db_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_grant_manual_minutes_with_expiration(mock_db_session, mock_tier_service):
    """Manual grant with expiration should be supported."""
    # Arrange
    expires_at = datetime.utcnow() + timedelta(days=365)

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    usage_record = await usage_service.grant_manual_minutes(
        user_id=1,
        minutes=60,
        reason="A la carte purchase",
        expires_at=expires_at
    )

    # Assert
    assert usage_record is not None
    mock_db_session.add.assert_called_once()


@pytest.mark.asyncio
async def test_get_expiring_minutes_none_expiring(mock_db_session, mock_tier_service):
    """Test when no minutes are expiring soon."""
    # Arrange: Mock query returning empty list
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_db_session.execute.return_value = mock_result

    # Act
    usage_service = UsageService(mock_db_session, mock_tier_service)
    result = await usage_service.get_expiring_minutes(user_id=1, days=30)

    # Assert
    assert result["expiring_soon"] == []
    assert result["total_expiring_minutes"] == 0


@pytest.mark.asyncio
async def test_get_expiring_minutes_with_expiring_records(mock_db_session, mock_tier_service):
    """Test when minutes are expiring soon."""
    # Arrange: Mock expiring records with fixed times
    now = datetime(2025, 11, 19, 12, 0, 0)
    expires_in_5_days = datetime(2025, 11, 24, 12, 0, 0)

    mock_record = MagicMock(spec=UsageRecord)
    mock_record.usage_record_id = 123
    mock_record.minutes = 60
    mock_record.expires_at = expires_in_5_days
    mock_record.description = "Purchased 60 minutes"

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_record]
    mock_db_session.execute.return_value = mock_result

    # Act - patch datetime.utcnow to return fixed time
    with patch('app.services.usage_service.datetime') as mock_datetime:
        mock_datetime.utcnow.return_value = now
        # timedelta needs to work too
        mock_datetime.side_effect = lambda *args, **kwargs: datetime(*args, **kwargs)
        usage_service = UsageService(mock_db_session, mock_tier_service)

        # Mock _get_purchase_remaining to return full balance (no consumption)
        usage_service._get_purchase_remaining = AsyncMock(return_value=60)

        result = await usage_service.get_expiring_minutes(user_id=1, days=30)

    # Assert
    assert len(result["expiring_soon"]) == 1
    assert result["expiring_soon"][0]["usage_record_id"] == 123
    assert result["expiring_soon"][0]["minutes"] == 60
    assert result["expiring_soon"][0]["days_until_expiry"] == 5
    assert result["total_expiring_minutes"] == 60
