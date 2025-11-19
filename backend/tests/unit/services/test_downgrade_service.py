"""
Unit tests for DowngradeService (with mocks - NO database).

Tests downgrade side effects: marking podcasts readonly, unpublishing, and notifications.
Fast execution (~1-5ms per test) for TDD workflow.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timedelta

from app.services.downgrade_service import DowngradeService
from app.services.tier_service import TierService
from app.models.podcast import Podcast
from app.models.billing import TierConfiguration


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest.fixture
def mock_tier_service():
    """Mock TierService."""
    service = AsyncMock(spec=TierService)

    # Default: Free tier config with max 3 podcasts
    mock_config = MagicMock(spec=TierConfiguration)
    mock_config.tier_name = "free"
    mock_config.max_podcasts = 3
    mock_config.monthly_minutes_quota = 30

    service.get_tier_config.return_value = mock_config
    return service


@pytest.fixture
def mock_notification_service():
    """Mock NotificationService."""
    service = AsyncMock()
    service.send_downgrade_notification = AsyncMock()
    return service


def create_mock_podcast(podcast_id: int, title: str, created_date: datetime, is_public: bool = False):
    """Helper to create mock podcast."""
    podcast = MagicMock(spec=Podcast)
    podcast.podcast_id = podcast_id
    podcast.title = title
    podcast.created_date = created_date
    podcast.is_public = is_public
    podcast.read_only = False
    return podcast


@pytest.mark.asyncio
async def test_execute_downgrade_marks_excess_readonly(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade marks oldest 2 podcasts as read-only."""
    # Arrange: 5 podcasts, Free tier limit is 3
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(1, "Podcast 0", now - timedelta(days=5)),  # Oldest
        create_mock_podcast(2, "Podcast 1", now - timedelta(days=4)),
        create_mock_podcast(3, "Podcast 2", now - timedelta(days=3)),
        create_mock_podcast(4, "Podcast 3", now - timedelta(days=2)),
        create_mock_podcast(5, "Podcast 4", now - timedelta(days=1)),  # Newest
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    result = await downgrade_service.execute_downgrade(
        user_id=1,
        from_tier="pro",
        to_tier="free"
    )

    # Assert
    assert result["marked_readonly"] == 2  # 5 - 3 = 2 excess
    assert len(result["affected_podcasts"]) == 2
    assert result["affected_podcasts"] == [1, 2]  # Oldest two

    # Verify oldest 2 are marked read-only
    assert podcasts[0].read_only is True
    assert podcasts[1].read_only is True
    assert podcasts[2].read_only is False  # Within limit

    mock_db_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_execute_downgrade_unpublishes_public_podcasts(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade unpublishes excess public podcasts."""
    # Arrange: 5 podcasts, first 2 are public
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(1, "Public Podcast 0", now - timedelta(days=5), is_public=True),
        create_mock_podcast(2, "Public Podcast 1", now - timedelta(days=4), is_public=True),
        create_mock_podcast(3, "Private Podcast 2", now - timedelta(days=3), is_public=False),
        create_mock_podcast(4, "Private Podcast 3", now - timedelta(days=2), is_public=False),
        create_mock_podcast(5, "Private Podcast 4", now - timedelta(days=1), is_public=False),
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    result = await downgrade_service.execute_downgrade(
        user_id=1,
        from_tier="pro",
        to_tier="free"
    )

    # Assert
    assert result["unpublished"] == 2  # Both excess podcasts were public
    assert podcasts[0].is_public is False
    assert podcasts[1].is_public is False


@pytest.mark.asyncio
async def test_execute_downgrade_no_action_within_limit(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade does nothing when user has <= 3 podcasts."""
    # Arrange: 2 podcasts (within Free tier limit)
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(1, "Podcast 1", now - timedelta(days=2)),
        create_mock_podcast(2, "Podcast 2", now - timedelta(days=1)),
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    result = await downgrade_service.execute_downgrade(
        user_id=1,
        from_tier="pro",
        to_tier="free"
    )

    # Assert
    assert result["marked_readonly"] == 0
    assert result["unpublished"] == 0
    assert len(result["affected_podcasts"]) == 0

    # No changes should be committed
    mock_db_session.commit.assert_not_called()


@pytest.mark.asyncio
async def test_execute_downgrade_unlimited_tier_no_action(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade to unlimited tier does nothing."""
    # Arrange: Target tier has unlimited podcasts
    unlimited_config = MagicMock(spec=TierConfiguration)
    unlimited_config.max_podcasts = None  # Unlimited
    mock_tier_service.get_tier_config.return_value = unlimited_config

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    result = await downgrade_service.execute_downgrade(
        user_id=1,
        from_tier="creator",
        to_tier="pro"
    )

    # Assert
    assert result["marked_readonly"] == 0
    assert result["unpublished"] == 0
    assert len(result["affected_podcasts"]) == 0


@pytest.mark.asyncio
async def test_execute_downgrade_sends_notification(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade sends notification to user."""
    # Arrange: 5 podcasts
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(i+1, f"Podcast {i}", now - timedelta(days=5-i), is_public=(i < 2))
        for i in range(5)
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    await downgrade_service.execute_downgrade(
        user_id=123,
        from_tier="pro",
        to_tier="free"
    )

    # Assert: Notification was sent
    mock_notification_service.send_downgrade_notification.assert_called_once_with(
        user_id=123,
        from_tier="pro",
        to_tier="free",
        affected_podcast_count=2,
        unpublished_count=2
    )


@pytest.mark.asyncio
async def test_execute_downgrade_tier_config_not_found(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade raises error if tier config not found."""
    # Arrange: Tier config not found
    mock_tier_service.get_tier_config.return_value = None

    # Act & Assert
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    with pytest.raises(ValueError, match="Tier configuration not found"):
        await downgrade_service.execute_downgrade(
            user_id=1,
            from_tier="pro",
            to_tier="invalid"
        )


@pytest.mark.asyncio
async def test_get_affected_podcasts_preview(mock_db_session, mock_tier_service, mock_notification_service):
    """Test downgrade preview shows which podcasts will be affected."""
    # Arrange: 5 podcasts, first 2 are public
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(i+1, f"Podcast {i}", now - timedelta(days=5-i), is_public=(i < 2))
        for i in range(5)
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    preview = await downgrade_service.get_affected_podcasts_preview(
        user_id=1,
        target_tier="free"
    )

    # Assert
    assert len(preview) == 2  # 2 oldest will be affected
    assert preview[0]["id"] == 1
    assert preview[0]["will_be_readonly"] is True
    assert preview[0]["will_be_unpublished"] is True  # First is public
    assert preview[1]["id"] == 2
    assert preview[1]["will_be_readonly"] is True
    assert preview[1]["will_be_unpublished"] is True  # Second is public


@pytest.mark.asyncio
async def test_get_affected_podcasts_preview_within_limit(mock_db_session, mock_tier_service, mock_notification_service):
    """Test preview shows empty list when within limit."""
    # Arrange: 2 podcasts (within limit)
    now = datetime.utcnow()
    podcasts = [
        create_mock_podcast(1, "Podcast 1", now - timedelta(days=2)),
        create_mock_podcast(2, "Podcast 2", now - timedelta(days=1)),
    ]

    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = podcasts
    mock_db_session.execute.return_value = mock_result

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    preview = await downgrade_service.get_affected_podcasts_preview(
        user_id=1,
        target_tier="free"
    )

    # Assert
    assert len(preview) == 0


@pytest.mark.asyncio
async def test_get_affected_podcasts_preview_unlimited_tier(mock_db_session, mock_tier_service, mock_notification_service):
    """Test preview shows empty list for unlimited tier."""
    # Arrange: Target tier has unlimited podcasts
    unlimited_config = MagicMock(spec=TierConfiguration)
    unlimited_config.max_podcasts = None
    mock_tier_service.get_tier_config.return_value = unlimited_config

    # Act
    downgrade_service = DowngradeService(mock_db_session, mock_tier_service, mock_notification_service)
    preview = await downgrade_service.get_affected_podcasts_preview(
        user_id=1,
        target_tier="pro"
    )

    # Assert
    assert len(preview) == 0
