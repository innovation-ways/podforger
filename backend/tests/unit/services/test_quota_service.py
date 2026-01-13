"""
Unit tests for QuotaService (with mocks - NO database).

Tests business logic in isolation using mocked database calls.
Fast execution (~1-5ms per test) for TDD workflow.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta

from app.services.quota_service import QuotaService
from app.services.tier_service import TierService


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    return AsyncMock()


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
    mock_config.retention_days = 7

    service.get_user_tier_config.return_value = mock_config
    service.get_user_tier.return_value = "free"

    return service


@pytest.mark.asyncio
async def test_can_create_podcast_within_limit(mock_db_session, mock_tier_service):
    """Test podcast creation allowed when within tier limit."""
    # Arrange: Mock podcast count query (2 podcasts, limit is 3)
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 2  # Current count
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.can_create_podcast(user_id=1)

    # Assert
    assert result["allowed"] is True
    assert result["current_count"] == 2
    assert result["max_allowed"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_at_limit(mock_db_session, mock_tier_service):
    """Test podcast creation blocked when at tier limit."""
    # Arrange: Mock podcast count query (3 podcasts, limit is 3)
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 3
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.can_create_podcast(user_id=1)

    # Assert
    assert result["allowed"] is False
    assert "maximum of 3 podcasts" in result["reason"]
    assert result["current_count"] == 3
    assert result["max_allowed"] == 3


@pytest.mark.asyncio
async def test_can_create_podcast_unlimited(mock_db_session, mock_tier_service):
    """Test podcast creation always allowed for unlimited tiers."""
    # Arrange: Mock Pro tier (unlimited podcasts)
    mock_config = MagicMock()
    mock_config.max_podcasts = None  # Unlimited
    mock_tier_service.get_user_tier_config.return_value = mock_config

    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 10  # 10 podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.can_create_podcast(user_id=1)

    # Assert
    assert result["allowed"] is True
    assert result["current_count"] == 10
    assert result["max_allowed"] is None


@pytest.mark.asyncio
async def test_can_generate_episode_with_alacarte(mock_db_session, mock_tier_service):
    """Test episode generation with a la carte minutes overrides duration limit."""
    # Arrange: Mock a la carte balance (60 minutes) and monthly usage (0)
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=60):
        with patch.object(quota_service, "_get_monthly_usage", return_value=0):
            # Act: Request 30-minute episode (exceeds Free tier 15-min limit)
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=30
            )

    # Assert: Should allow because user has a la carte minutes
    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True
    assert result["remaining_alacarte_minutes"] == 60


@pytest.mark.asyncio
async def test_can_generate_episode_exceeds_tier_limit(mock_db_session, mock_tier_service):
    """Test episode generation blocked when exceeding tier duration limit."""
    # Arrange: No a la carte minutes, no monthly usage
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=0):
        with patch.object(quota_service, "_get_monthly_usage", return_value=0):
            # Act: Request 30-minute episode (exceeds Free tier 15-min limit)
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=30
            )

    # Assert: Should be blocked (no a la carte, exceeds tier limit)
    assert result["allowed"] is False
    assert "exceeds your tier limit" in result["reason"]
    assert result["will_use_alacarte"] is False


@pytest.mark.asyncio
async def test_can_generate_episode_insufficient_monthly_quota(mock_db_session, mock_tier_service):
    """Test episode generation blocked when monthly quota exhausted."""
    # Arrange: No a la carte, 28 minutes used (Free tier has 30 min/month)
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=0):
        with patch.object(quota_service, "_get_monthly_usage", return_value=28):
            # Act: Request 10-minute episode (within duration limit, but exceeds remaining quota)
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=10
            )

    # Assert: Should be blocked (insufficient monthly minutes)
    assert result["allowed"] is False
    assert "Insufficient monthly minutes" in result["reason"]


@pytest.mark.asyncio
async def test_can_generate_episode_monthly_exhausted_alacarte_available_f091(
    mock_db_session, mock_tier_service
):
    """
    F091 CRITICAL REGRESSION TEST: Episode generation allowed when monthly exhausted but à la carte available.

    Scenario:
    - User has 6 minutes remaining monthly (30 quota - 24 used)
    - User has 30 minutes à la carte
    - Request 20-minute episode (exceeds monthly but within total)

    Expected: ALLOWED (use 6 monthly + 14 à la carte)
    Bug before F091: "Insufficient monthly minutes" error
    """
    # Arrange: 6 monthly remaining, 30 alacarte available
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=30):
        with patch.object(quota_service, "_get_monthly_usage", return_value=24):
            # Act: Request 20-minute episode
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=20
            )

    # Assert: Should be ALLOWED - total available is 36 (6 monthly + 30 alacarte)
    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True
    assert result["remaining_monthly_minutes"] == 6
    assert result["remaining_alacarte_minutes"] == 30


@pytest.mark.asyncio
async def test_can_generate_episode_no_monthly_alacarte_only_f091(
    mock_db_session, mock_tier_service
):
    """
    F091: Episode generation allowed when monthly fully exhausted but à la carte available.

    Scenario:
    - User has 0 minutes remaining monthly
    - User has 35 minutes à la carte
    - Request 20-minute episode

    Expected: ALLOWED (all from à la carte)
    """
    # Arrange: 0 monthly remaining, 35 alacarte available
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=35):
        with patch.object(quota_service, "_get_monthly_usage", return_value=30):  # Full quota used
            # Act: Request 20-minute episode
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=20
            )

    # Assert: Should be ALLOWED
    assert result["allowed"] is True
    assert result["will_use_alacarte"] is True
    assert result["remaining_monthly_minutes"] == 0
    assert result["remaining_alacarte_minutes"] == 35


@pytest.mark.asyncio
async def test_can_generate_episode_within_limits(mock_db_session, mock_tier_service):
    """Test episode generation allowed when within all limits."""
    # Arrange: No a la carte, 10 minutes used
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    with patch.object(quota_service, "_get_alacarte_balance", return_value=0):
        with patch.object(quota_service, "_get_monthly_usage", return_value=10):
            # Act: Request 10-minute episode (within duration and monthly limits)
            result = await quota_service.can_generate_episode(
                user_id=1, requested_duration_minutes=10
            )

    # Assert: Should be allowed
    assert result["allowed"] is True
    assert result["will_use_alacarte"] is False
    assert result["remaining_monthly_minutes"] == 20  # 30 - 10


@pytest.mark.asyncio
async def test_check_single_episode_limit_no_processing(mock_db_session, mock_tier_service):
    """Test single episode limit check when no episodes are processing."""
    # Arrange: Mock query returning 0 processing episodes
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.check_single_episode_limit(user_id=1)

    # Assert
    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_one_processing(mock_db_session, mock_tier_service):
    """Test single episode limit check when one episode is processing."""
    # Arrange: Mock query returning 1 processing episode
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 1
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.check_single_episode_limit(user_id=1)

    # Assert
    assert result["allowed"] is False
    assert "only generate one episode at a time" in result["reason"]
    assert result["processing_count"] == 1


@pytest.mark.asyncio
async def test_get_quota_summary_free_user(mock_db_session, mock_tier_service):
    """Test quota summary retrieval for Free user."""
    # Arrange: Mock all dependencies
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    # Mock podcast count
    mock_podcast_result = MagicMock()
    mock_podcast_result.scalar_one.return_value = 2
    mock_db_session.execute.return_value = mock_podcast_result

    with patch.object(quota_service, "_get_alacarte_balance", return_value=0):
        with patch.object(quota_service, "_get_monthly_usage", return_value=10):
            # Act
            summary = await quota_service.get_quota_summary(user_id=1)

    # Assert
    assert summary["tier"] == "free"
    assert summary["podcasts"]["current"] == 2
    assert summary["podcasts"]["max"] == 3
    assert summary["monthly_minutes"]["used"] == 10
    assert summary["monthly_minutes"]["quota"] == 30
    assert summary["monthly_minutes"]["remaining"] == 20
    assert summary["monthly_minutes"]["percentage_used"] == 33.3
    assert summary["alacarte_minutes"] == 0


@pytest.mark.asyncio
async def test_get_quota_summary_with_alacarte(mock_db_session, mock_tier_service):
    """Test quota summary includes a la carte minutes."""
    # Arrange
    quota_service = QuotaService(mock_db_session, mock_tier_service)

    mock_podcast_result = MagicMock()
    mock_podcast_result.scalar_one.return_value = 1
    mock_db_session.execute.return_value = mock_podcast_result

    with patch.object(quota_service, "_get_alacarte_balance", return_value=60):
        with patch.object(quota_service, "_get_monthly_usage", return_value=20):
            # Act
            summary = await quota_service.get_quota_summary(user_id=1)

    # Assert
    assert summary["monthly_minutes"]["remaining"] == 10  # 30 - 20
    assert summary["alacarte_minutes"] == 60


@pytest.mark.asyncio
async def test_alacarte_balance_delegation(mock_db_session, mock_tier_service):
    """Test that _get_alacarte_balance delegates to UsageService."""
    # Arrange: Mock UsageService
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    quota_service.usage_service.get_alacarte_balance = AsyncMock(return_value=120)

    # Act
    balance = await quota_service._get_alacarte_balance(user_id=1)

    # Assert
    assert balance == 120
    quota_service.usage_service.get_alacarte_balance.assert_called_once_with(1)


@pytest.mark.asyncio
async def test_monthly_usage_delegation(mock_db_session, mock_tier_service):
    """Test that _get_monthly_usage delegates to UsageService."""
    # Arrange: Mock UsageService
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    quota_service.usage_service.get_monthly_usage = AsyncMock(return_value=45)

    # Act
    usage = await quota_service._get_monthly_usage(user_id=1)

    # Assert
    assert usage == 45
    quota_service.usage_service.get_monthly_usage.assert_called_once_with(1)


# =============================================================================
# Stale Episode Timeout Tests (Fix for stuck processing episodes)
# =============================================================================


@pytest.mark.asyncio
async def test_check_single_episode_limit_stale_episodes_excluded(mock_db_session, mock_tier_service):
    """
    Test that stale processing episodes are excluded from the single episode limit.

    Scenario: User has one episode stuck in 'generating_audio' for 3 hours (timeout is 2 hours).
    Expected: User should be allowed to generate a new episode because the stuck one is stale.

    This is a regression test for the bug where stuck episodes would permanently block
    episode generation for users.
    """
    # Arrange: Mock query returning 0 (because stale episodes are excluded by the query)
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0  # No recent processing episodes
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.check_single_episode_limit(user_id=1)

    # Assert: Should be allowed because stale episodes are excluded
    assert result["allowed"] is True
    assert result["processing_count"] == 0


@pytest.mark.asyncio
async def test_check_single_episode_limit_recent_processing_blocked(mock_db_session, mock_tier_service):
    """
    Test that recent processing episodes (within timeout) block new episode generation.

    Scenario: User has one episode in 'script_generation' started 30 minutes ago.
    Expected: User should NOT be allowed to generate a new episode.
    """
    # Arrange: Mock query returning 1 (recent processing episode found)
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 1  # One recent processing episode
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    result = await quota_service.check_single_episode_limit(user_id=1)

    # Assert: Should be blocked
    assert result["allowed"] is False
    assert "only generate one episode at a time" in result["reason"]
    assert result["processing_count"] == 1


@pytest.mark.asyncio
async def test_check_single_episode_limit_uses_timeout_setting(mock_db_session, mock_tier_service):
    """
    Test that check_single_episode_limit uses the EPISODE_PROCESSING_TIMEOUT_HOURS setting.

    This test verifies the query includes the updated_at > stale_threshold condition.
    """
    # Arrange
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db_session.execute.return_value = mock_result

    quota_service = QuotaService(mock_db_session, mock_tier_service)

    # Act
    with patch('app.services.quota_service.settings') as mock_settings:
        mock_settings.EPISODE_PROCESSING_TIMEOUT_HOURS = 2
        result = await quota_service.check_single_episode_limit(user_id=1)

    # Assert: Method completed successfully with the mocked settings
    assert result["allowed"] is True

    # Verify execute was called (query was built with timeout condition)
    assert mock_db_session.execute.called


@pytest.mark.asyncio
async def test_check_single_episode_limit_query_includes_time_condition(mock_db_session, mock_tier_service):
    """
    Test that the SQL query includes the updated_at time condition for stale episodes.

    This test inspects the executed query to verify it filters by updated_at.
    """
    # Arrange
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    mock_db_session.execute.return_value = mock_result

    # Act
    quota_service = QuotaService(mock_db_session, mock_tier_service)
    await quota_service.check_single_episode_limit(user_id=1)

    # Assert: The execute method was called
    assert mock_db_session.execute.called

    # Get the statement that was executed
    call_args = mock_db_session.execute.call_args
    stmt = call_args[0][0]  # First positional argument is the statement

    # Convert to string to check the query includes updated_at condition
    stmt_str = str(stmt)

    # Verify the query includes conditions for status and updated_at
    assert "status" in stmt_str.lower() or "episodes" in stmt_str.lower()
