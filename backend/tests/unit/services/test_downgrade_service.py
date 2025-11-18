"""
Unit tests for DowngradeService.

Tests downgrade side effects: marking podcasts readonly, unpublishing, and notifications.
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from app.services.downgrade_service import DowngradeService
from app.services.tier_service import TierService
from app.models.podcast import Podcast


@pytest.mark.asyncio
async def test_execute_downgrade_marks_excess_readonly(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade marks oldest 2 podcasts as read-only."""
    # Create 5 podcasts (Free tier limit is 3)
    podcasts = []
    for i in range(5):
        podcast = Podcast(
            podcast_id=i+1,
            user_id=test_user.id,
            title=f"Podcast {i}",
            created_date=datetime.utcnow() - timedelta(days=5-i)  # Oldest first
        )
        podcasts.append(podcast)

    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["marked_readonly"] == 2  # 5 - 3 = 2 excess
    assert len(result["affected_podcasts"]) == 2

    # Verify oldest 2 are read-only
    await db_session.refresh(podcasts[0])
    await db_session.refresh(podcasts[1])
    await db_session.refresh(podcasts[2])

    assert podcasts[0].read_only is True  # Oldest
    assert podcasts[1].read_only is True
    assert podcasts[2].read_only is False  # Within limit


@pytest.mark.asyncio
async def test_execute_downgrade_unpublishes_public_podcasts(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade unpublishes excess public podcasts."""
    # Create 5 podcasts, 2 are public
    podcasts = []
    for i in range(5):
        podcast = Podcast(
            podcast_id=i+1,
            user_id=test_user.id,
            title=f"Podcast {i}",
            is_public=(i < 2),  # First 2 are public
            created_date=datetime.utcnow() - timedelta(days=5-i)
        )
        podcasts.append(podcast)

    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["unpublished"] == 2  # Both excess podcasts were public

    # Verify unpublished
    await db_session.refresh(podcasts[0])
    await db_session.refresh(podcasts[1])

    assert podcasts[0].is_public is False
    assert podcasts[1].is_public is False


@pytest.mark.asyncio
async def test_execute_downgrade_no_action_within_limit(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade does nothing when user has <= 3 podcasts."""
    # Create 2 podcasts (within Free tier limit)
    podcast1 = Podcast(podcast_id=1, user_id=test_user.id, title="Podcast 1")
    podcast2 = Podcast(podcast_id=2, user_id=test_user.id, title="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["marked_readonly"] == 0
    assert result["unpublished"] == 0
    assert len(result["affected_podcasts"]) == 0


@pytest.mark.asyncio
async def test_get_affected_podcasts_preview(db_session, test_user, free_tier_config, mock_notification_service):
    """Test downgrade preview shows which podcasts will be affected."""
    # Create 5 podcasts
    podcasts = [
        Podcast(
            podcast_id=i+1,
            user_id=test_user.id,
            title=f"Podcast {i}",
            is_public=(i < 2),
            created_date=datetime.utcnow() - timedelta(days=5-i)
        )
        for i in range(5)
    ]
    db_session.add_all(podcasts)
    await db_session.commit()

    tier_service = TierService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, mock_notification_service)

    preview = await downgrade_service.get_affected_podcasts_preview(
        user_id=test_user.id,
        target_tier="free"
    )

    assert len(preview) == 2  # 2 oldest will be affected
    assert preview[0]["will_be_readonly"] is True
    assert preview[0]["will_be_unpublished"] is True  # First is public
    assert preview[1]["will_be_readonly"] is True
    assert preview[1]["will_be_unpublished"] is True  # Second is public
