"""
Unit tests for TierService (with mocks - NO database).

Tests tier determination, feature access checking, and tier configuration retrieval.
Fast execution (~1-5ms per test) for TDD workflow.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta

from app.services.tier_service import TierService
from app.models.billing import Subscription, TierConfiguration


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    return AsyncMock()


@pytest.fixture
def mock_free_tier_config():
    """Mock Free tier configuration."""
    config = MagicMock(spec=TierConfiguration)
    config.tier_name = "free"
    config.display_name = "Free Tier"
    config.monthly_minutes_quota = 30
    config.max_podcasts = 3
    config.max_episode_duration_minutes = 15
    config.retention_days = 7
    config.can_publish_publicly = False
    config.has_analytics = False
    config.has_youtube_integration = False
    config.has_rss_feeds = True
    config.is_active = True
    config.sort_order = 1
    config.description = "Free tier"
    return config


@pytest.fixture
def mock_pro_tier_config():
    """Mock Pro tier configuration."""
    config = MagicMock(spec=TierConfiguration)
    config.tier_name = "pro"
    config.display_name = "Pro Tier"
    config.monthly_minutes_quota = 240
    config.max_podcasts = None  # Unlimited
    config.max_episode_duration_minutes = 60
    config.retention_days = 30
    config.can_publish_publicly = True
    config.has_analytics = True
    config.has_youtube_integration = True
    config.has_rss_feeds = True
    config.is_active = True
    config.sort_order = 2
    config.description = "Pro tier"
    return config


@pytest.mark.asyncio
async def test_get_user_tier_active_subscription(mock_db_session):
    """Test tier determination with active Pro subscription."""
    # Arrange: Mock active Pro subscription
    mock_subscription = MagicMock(spec=Subscription)
    mock_subscription.tier = "pro"
    mock_subscription.status = "active"
    mock_subscription.current_period_end = datetime.utcnow() + timedelta(days=30)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_subscription
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    tier = await tier_service.get_user_tier(user_id=1)

    # Assert
    assert tier == "pro"
    mock_db_session.execute.assert_called_once()


@pytest.mark.asyncio
async def test_get_user_tier_no_subscription(mock_db_session):
    """Test tier determination with no subscription defaults to free."""
    # Arrange: Mock no subscription found
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    tier = await tier_service.get_user_tier(user_id=1)

    # Assert
    assert tier == "free"


@pytest.mark.asyncio
async def test_get_user_tier_expired_subscription(mock_db_session):
    """Test tier determination with expired subscription defaults to free."""
    # Arrange: Mock expired subscription (query returns None due to WHERE clause)
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    tier = await tier_service.get_user_tier(user_id=1)

    # Assert
    assert tier == "free"


@pytest.mark.asyncio
async def test_get_tier_config_free(mock_db_session, mock_free_tier_config):
    """Test fetching Free tier configuration."""
    # Arrange
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_free_tier_config
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    config = await tier_service.get_tier_config("free")

    # Assert
    assert config.tier_name == "free"
    assert config.monthly_minutes_quota == 30
    assert config.max_podcasts == 3


@pytest.mark.asyncio
async def test_get_tier_config_not_found(mock_db_session):
    """Test fetching non-existent tier returns None."""
    # Arrange
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    config = await tier_service.get_tier_config("invalid")

    # Assert
    assert config is None


@pytest.mark.asyncio
async def test_get_user_tier_config_success(mock_db_session, mock_free_tier_config):
    """Test getting user's tier configuration."""
    # Arrange: Mock user tier query and config query
    tier_service = TierService(mock_db_session)

    # Mock get_user_tier to return "free"
    mock_tier_result = MagicMock()
    mock_tier_result.scalar_one_or_none.return_value = None  # No subscription = free

    # Mock get_tier_config to return free config
    mock_config_result = MagicMock()
    mock_config_result.scalar_one_or_none.return_value = mock_free_tier_config

    mock_db_session.execute.side_effect = [mock_tier_result, mock_config_result]

    # Act
    config = await tier_service.get_user_tier_config(user_id=1)

    # Assert
    assert config.tier_name == "free"
    assert config.monthly_minutes_quota == 30


@pytest.mark.asyncio
async def test_get_user_tier_config_not_found_raises_error(mock_db_session):
    """Test getting tier config raises error if not found."""
    # Arrange
    tier_service = TierService(mock_db_session)

    mock_tier_result = MagicMock()
    mock_tier_result.scalar_one_or_none.return_value = None  # free tier

    mock_config_result = MagicMock()
    mock_config_result.scalar_one_or_none.return_value = None  # Config not found!

    mock_db_session.execute.side_effect = [mock_tier_result, mock_config_result]

    # Act & Assert
    with pytest.raises(ValueError, match="Tier configuration not found"):
        await tier_service.get_user_tier_config(user_id=1)


@pytest.mark.asyncio
async def test_check_feature_access_pro_user(mock_db_session, mock_pro_tier_config):
    """Test feature access check for Pro user."""
    # Arrange: Mock Pro subscription and config
    tier_service = TierService(mock_db_session)

    mock_subscription = MagicMock(spec=Subscription)
    mock_subscription.tier = "pro"

    mock_tier_result = MagicMock()
    mock_tier_result.scalar_one_or_none.return_value = mock_subscription

    mock_config_result = MagicMock()
    mock_config_result.scalar_one_or_none.return_value = mock_pro_tier_config

    mock_db_session.execute.side_effect = [mock_tier_result, mock_config_result]

    # Act
    has_access = await tier_service.check_feature_access(
        user_id=1,
        feature="can_publish_publicly"
    )

    # Assert
    assert has_access is True


@pytest.mark.asyncio
async def test_check_feature_access_free_user(mock_db_session, mock_free_tier_config):
    """Test feature access check for Free user."""
    # Arrange: Mock Free tier (no subscription)
    tier_service = TierService(mock_db_session)

    mock_tier_result = MagicMock()
    mock_tier_result.scalar_one_or_none.return_value = None  # No subscription

    mock_config_result = MagicMock()
    mock_config_result.scalar_one_or_none.return_value = mock_free_tier_config

    mock_db_session.execute.side_effect = [mock_tier_result, mock_config_result]

    # Act
    has_access = await tier_service.check_feature_access(
        user_id=1,
        feature="can_publish_publicly"
    )

    # Assert
    assert has_access is False


@pytest.mark.asyncio
async def test_check_feature_access_unknown_feature(mock_db_session, mock_free_tier_config):
    """Test feature access check for unknown feature returns False."""
    # Arrange
    tier_service = TierService(mock_db_session)

    mock_tier_result = MagicMock()
    mock_tier_result.scalar_one_or_none.return_value = None

    mock_config_result = MagicMock()
    mock_config_result.scalar_one_or_none.return_value = mock_free_tier_config

    mock_db_session.execute.side_effect = [mock_tier_result, mock_config_result]

    # Act
    has_access = await tier_service.check_feature_access(
        user_id=1,
        feature="unknown_feature"
    )

    # Assert
    assert has_access is False


@pytest.mark.asyncio
async def test_get_all_tiers(mock_db_session, mock_free_tier_config, mock_pro_tier_config):
    """Test fetching all active tiers."""
    # Arrange: Mock both tiers
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [
        mock_free_tier_config,
        mock_pro_tier_config
    ]
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    tiers = await tier_service.get_all_tiers()

    # Assert
    assert len(tiers) == 2
    assert tiers[0].tier_name == "free"
    assert tiers[1].tier_name == "pro"


@pytest.mark.asyncio
async def test_get_tier_comparison(mock_db_session, mock_free_tier_config, mock_pro_tier_config):
    """Test tier comparison data retrieval."""
    # Arrange
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [
        mock_free_tier_config,
        mock_pro_tier_config
    ]
    mock_db_session.execute.return_value = mock_result

    # Act
    tier_service = TierService(mock_db_session)
    comparison = await tier_service.get_tier_comparison()

    # Assert
    assert "tiers" in comparison
    assert len(comparison["tiers"]) == 2

    # Check Free tier data
    free_tier = comparison["tiers"][0]
    assert free_tier["tier_name"] == "free"
    assert free_tier["monthly_minutes_quota"] == 30
    assert free_tier["max_podcasts"] == 3
    assert free_tier["features"]["can_publish_publicly"] is False

    # Check Pro tier data
    pro_tier = comparison["tiers"][1]
    assert pro_tier["tier_name"] == "pro"
    assert pro_tier["monthly_minutes_quota"] == 240
    assert pro_tier["max_podcasts"] is None  # Unlimited
    assert pro_tier["features"]["can_publish_publicly"] is True
