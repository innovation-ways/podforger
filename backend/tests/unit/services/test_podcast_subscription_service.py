"""
Unit tests for PodcastSubscriptionService (F083).

Tests podcast subscription operations including subscribe, unsubscribe, and feed retrieval.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.podcast_subscription_service import PodcastSubscriptionService


class TestPodcastSubscriptionService:
    """Tests for PodcastSubscriptionService."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        mock = AsyncMock()
        mock.add = MagicMock()
        mock.commit = AsyncMock()
        mock.refresh = AsyncMock()
        mock.rollback = AsyncMock()
        return mock

    @pytest.fixture
    def service(self, mock_db):
        """Create a PodcastSubscriptionService instance."""
        return PodcastSubscriptionService(mock_db)

    def _create_execute_result(self, scalar_value=None, scalar_one=None, scalars_all=None):
        """Helper to create mock execute result."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = scalar_value
        if scalar_one is not None:
            mock_result.scalar_one.return_value = scalar_one
        if scalars_all is not None:
            mock_result.unique.return_value.scalars.return_value.all.return_value = scalars_all
        return mock_result

    @pytest.mark.asyncio
    async def test_subscribe_creates_subscription(self, service, mock_db):
        """Test subscribing to a public podcast creates a subscription."""
        # Mock podcast exists and is public
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = True
        mock_podcast.user_id = 99  # Different from subscriber

        # Set up sequential return values for execute calls
        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalar_value=None),  # No existing subscription
                MagicMock(),  # Atomic increment
            ]
        )

        subscription = await service.subscribe(user_id=10, podcast_id=1)

        assert subscription is not None
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_subscribe_fails_for_nonexistent_podcast(self, service, mock_db):
        """Test subscribing to nonexistent podcast raises error."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        with pytest.raises(ValueError, match="Podcast not found"):
            await service.subscribe(user_id=10, podcast_id=999)

    @pytest.mark.asyncio
    async def test_subscribe_fails_for_private_podcast(self, service, mock_db):
        """Test subscribing to private podcast raises error."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = False

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_podcast)
        )

        with pytest.raises(ValueError, match="Cannot subscribe to private podcast"):
            await service.subscribe(user_id=10, podcast_id=1)

    @pytest.mark.asyncio
    async def test_subscribe_fails_for_own_podcast(self, service, mock_db):
        """Test subscribing to own podcast raises error."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = True
        mock_podcast.user_id = 10  # Same as subscriber

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_podcast)
        )

        with pytest.raises(ValueError, match="Cannot subscribe to your own podcast"):
            await service.subscribe(user_id=10, podcast_id=1)

    @pytest.mark.asyncio
    async def test_subscribe_reactivates_inactive_subscription(self, service, mock_db):
        """Test subscribing reactivates an inactive subscription."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = True
        mock_podcast.user_id = 99

        mock_existing = MagicMock()
        mock_existing.is_active = False

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalar_value=mock_existing),  # Existing subscription
                MagicMock(),  # Atomic increment
            ]
        )

        subscription = await service.subscribe(user_id=10, podcast_id=1)

        assert mock_existing.is_active is True
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_subscribe_returns_existing_active_subscription(self, service, mock_db):
        """Test subscribing returns existing active subscription."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = True
        mock_podcast.user_id = 99

        mock_existing = MagicMock()
        mock_existing.is_active = True

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(
                    scalar_value=mock_existing
                ),  # Existing active subscription
            ]
        )

        subscription = await service.subscribe(user_id=10, podcast_id=1)

        assert subscription == mock_existing
        # Should not call add since subscription exists
        mock_db.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_unsubscribe_deactivates_subscription(self, service, mock_db):
        """Test unsubscribing deactivates a subscription."""
        mock_subscription = MagicMock()
        mock_subscription.is_active = True
        mock_subscription.podcast_id = 1

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_subscription),  # Subscription lookup
                MagicMock(),  # Atomic decrement
            ]
        )

        result = await service.unsubscribe(user_id=10, podcast_id=1)

        assert result is True
        assert mock_subscription.is_active is False
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_unsubscribe_returns_false_for_no_subscription(self, service, mock_db):
        """Test unsubscribing with no subscription returns False."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        result = await service.unsubscribe(user_id=10, podcast_id=999)

        assert result is False

    @pytest.mark.asyncio
    async def test_get_subscriptions_returns_paginated_list(self, service, mock_db):
        """Test getting subscriptions returns paginated list."""
        mock_subscription = MagicMock()
        mock_subscription.subscription_id = 1
        mock_subscription.podcast_id = 20
        mock_subscription.subscribed_at = datetime.now(timezone.utc)
        mock_subscription.is_active = True
        mock_subscription.notification_enabled = True
        mock_subscription.podcast = MagicMock()
        mock_subscription.podcast.title = "Test Podcast"
        mock_subscription.podcast.description = "Test Description"
        mock_subscription.podcast.cover_image = None
        mock_subscription.podcast.subscriber_count = 100

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_one=1),  # Count query
                self._create_execute_result(scalars_all=[mock_subscription]),  # Items query
                self._create_execute_result(scalar_one=5),  # Episode count query
                self._create_execute_result(
                    scalar_value=datetime.now(timezone.utc)
                ),  # Latest episode date
            ]
        )

        result = await service.get_subscriptions(user_id=10, page=1, per_page=20)

        assert "items" in result
        assert "total" in result
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_get_subscription_feed_empty(self, service, mock_db):
        """Test getting subscription feed when no subscriptions."""
        # Empty subscriptions
        mock_db.execute = AsyncMock(return_value=MagicMock(all=MagicMock(return_value=[])))

        result = await service.get_subscription_feed(user_id=10, page=1, per_page=20)

        assert "items" in result
        assert "total" in result
        assert "has_new_episodes" in result
        assert result["total"] == 0
        assert result["has_new_episodes"] is False

    @pytest.mark.asyncio
    async def test_check_is_subscribed(self, service, mock_db):
        """Test checking if user is subscribed to a podcast."""
        mock_subscription = MagicMock()
        mock_subscription.is_active = True

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_subscription)
        )

        result = await service.is_subscribed(user_id=10, podcast_id=1)

        assert result is True

    @pytest.mark.asyncio
    async def test_check_is_not_subscribed(self, service, mock_db):
        """Test checking subscription when not subscribed."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        result = await service.is_subscribed(user_id=10, podcast_id=1)

        assert result is False

    @pytest.mark.asyncio
    async def test_update_notification_settings(self, service, mock_db):
        """Test updating notification settings for a subscription."""
        mock_subscription = MagicMock()
        mock_subscription.notification_enabled = True
        mock_subscription.is_active = True

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_subscription)
        )

        result = await service.update_notification_settings(user_id=10, podcast_id=1, enabled=False)

        assert result is True
        assert mock_subscription.notification_enabled is False
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_atomic_subscriber_count_increment(self, service, mock_db):
        """Test that subscriber count is atomically incremented."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.is_public = True
        mock_podcast.user_id = 99

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalar_value=None),  # No existing subscription
                MagicMock(),  # Atomic increment
            ]
        )

        await service.subscribe(user_id=10, podcast_id=1)

        # Verify execute was called 3 times (lookup, sub lookup, increment)
        assert mock_db.execute.call_count == 3

    @pytest.mark.asyncio
    async def test_atomic_subscriber_count_decrement(self, service, mock_db):
        """Test that subscriber count is atomically decremented on unsubscribe."""
        mock_subscription = MagicMock()
        mock_subscription.is_active = True
        mock_subscription.podcast_id = 1

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_subscription),  # Subscription lookup
                MagicMock(),  # Atomic decrement
            ]
        )

        await service.unsubscribe(user_id=10, podcast_id=1)

        # Verify execute was called 2 times (lookup, decrement)
        assert mock_db.execute.call_count == 2
