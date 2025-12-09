"""
Integration tests for PodcastSubscriptionService (F083).

Tests subscribe, unsubscribe, subscription management, and feed operations.
"""

import pytest
from datetime import datetime, timezone, timedelta

from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.user_podcast_subscription import UserPodcastSubscription
from app.services.podcast_subscription_service import PodcastSubscriptionService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def public_podcast(session, factory, other_user):
    """Create a public podcast owned by another user."""
    podcast = await factory.create_podcast(
        session,
        user=other_user,
        title="Public Test Podcast",
        is_public=True
    )
    return podcast


@pytest.fixture
async def private_podcast(session, factory, other_user):
    """Create a private podcast owned by another user."""
    podcast = await factory.create_podcast(
        session,
        user=other_user,
        title="Private Test Podcast",
        is_public=False
    )
    return podcast


class TestSubscribe:
    """Tests for subscribing to podcasts."""

    async def test_subscribe_to_public_podcast(self, session, test_user, public_podcast):
        """Test subscribing to a public podcast."""
        service = PodcastSubscriptionService(session)

        subscription = await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert subscription.subscription_id is not None
        assert subscription.user_id == test_user.user_id
        assert subscription.podcast_id == public_podcast.podcast_id
        assert subscription.is_active is True
        assert subscription.notification_enabled is True

    async def test_subscribe_increments_subscriber_count(
        self, session, test_user, public_podcast
    ):
        """Test subscribing increments podcast subscriber count."""
        service = PodcastSubscriptionService(session)

        await session.refresh(public_podcast)
        initial_count = public_podcast.subscriber_count or 0

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        await session.refresh(public_podcast)
        assert public_podcast.subscriber_count == initial_count + 1

    async def test_subscribe_to_private_podcast_raises(
        self, session, test_user, private_podcast
    ):
        """Test subscribing to private podcast raises ValueError."""
        service = PodcastSubscriptionService(session)

        with pytest.raises(ValueError, match="Cannot subscribe to private podcast"):
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=private_podcast.podcast_id
            )

    async def test_subscribe_to_own_podcast_raises(self, session, test_user, factory):
        """Test subscribing to own podcast raises ValueError."""
        service = PodcastSubscriptionService(session)

        # Create podcast owned by test_user
        own_podcast = await factory.create_podcast(
            session,
            user=test_user,
            is_public=True
        )

        with pytest.raises(ValueError, match="Cannot subscribe to your own podcast"):
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=own_podcast.podcast_id
            )

    async def test_subscribe_podcast_not_found(self, session, test_user):
        """Test subscribing to non-existent podcast raises ValueError."""
        service = PodcastSubscriptionService(session)

        with pytest.raises(ValueError, match="Podcast not found"):
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=99999
            )

    async def test_subscribe_idempotent(self, session, test_user, public_podcast):
        """Test subscribing twice returns existing subscription."""
        service = PodcastSubscriptionService(session)

        sub1 = await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        sub2 = await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert sub1.subscription_id == sub2.subscription_id

    async def test_subscribe_reactivates_inactive(self, session, test_user, public_podcast):
        """Test subscribing reactivates inactive subscription."""
        service = PodcastSubscriptionService(session)

        # Subscribe and unsubscribe
        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        # Resubscribe
        resubscribed = await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert resubscribed.is_active is True


class TestUnsubscribe:
    """Tests for unsubscribing from podcasts."""

    async def test_unsubscribe(self, session, test_user, public_podcast):
        """Test unsubscribing from a podcast."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        result = await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is True

        # Verify subscription is inactive
        sub = await service.get_subscription(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        assert sub.is_active is False

    async def test_unsubscribe_decrements_subscriber_count(
        self, session, test_user, public_podcast
    ):
        """Test unsubscribing decrements podcast subscriber count."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        await session.refresh(public_podcast)
        count_after_sub = public_podcast.subscriber_count

        await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        await session.refresh(public_podcast)

        assert public_podcast.subscriber_count == count_after_sub - 1

    async def test_unsubscribe_not_subscribed(self, session, test_user, public_podcast):
        """Test unsubscribing when not subscribed returns False."""
        service = PodcastSubscriptionService(session)

        result = await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is False

    async def test_unsubscribe_already_inactive(self, session, test_user, public_podcast):
        """Test unsubscribing when already inactive returns True."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        # Try unsubscribing again
        result = await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is True


class TestIsSubscribed:
    """Tests for checking subscription status."""

    async def test_is_subscribed_true(self, session, test_user, public_podcast):
        """Test is_subscribed returns True when subscribed."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        result = await service.is_subscribed(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is True

    async def test_is_subscribed_false_not_subscribed(
        self, session, test_user, public_podcast
    ):
        """Test is_subscribed returns False when not subscribed."""
        service = PodcastSubscriptionService(session)

        result = await service.is_subscribed(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is False

    async def test_is_subscribed_false_when_inactive(
        self, session, test_user, public_podcast
    ):
        """Test is_subscribed returns False when subscription is inactive."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        result = await service.is_subscribed(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert result is False


class TestGetSubscriptions:
    """Tests for getting user subscriptions."""

    async def test_get_subscriptions_empty(self, session, test_user):
        """Test getting subscriptions when none exist."""
        service = PodcastSubscriptionService(session)

        result = await service.get_subscriptions(
            user_id=test_user.user_id
        )

        assert result["items"] == []
        assert result["total"] == 0
        assert result["pages"] == 0

    async def test_get_subscriptions_with_data(
        self, session, test_user, other_user, factory
    ):
        """Test getting subscriptions with data."""
        service = PodcastSubscriptionService(session)

        # Create multiple public podcasts and subscribe
        for i in range(3):
            podcast = await factory.create_podcast(
                session,
                user=other_user,
                title=f"Public Podcast {i}",
                is_public=True
            )
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=podcast.podcast_id
            )

        result = await service.get_subscriptions(
            user_id=test_user.user_id
        )

        assert result["total"] == 3
        assert len(result["items"]) == 3

    async def test_get_subscriptions_pagination(
        self, session, test_user, other_user, factory
    ):
        """Test subscription list pagination."""
        service = PodcastSubscriptionService(session)

        # Create 5 podcasts and subscribe
        for i in range(5):
            podcast = await factory.create_podcast(
                session,
                user=other_user,
                title=f"Public Podcast {i}",
                is_public=True
            )
            await service.subscribe(
                user_id=test_user.user_id,
                podcast_id=podcast.podcast_id
            )

        # First page
        result1 = await service.get_subscriptions(
            user_id=test_user.user_id,
            page=1,
            per_page=2
        )

        assert len(result1["items"]) == 2
        assert result1["total"] == 5
        assert result1["pages"] == 3

    async def test_get_subscriptions_excludes_inactive(
        self, session, test_user, other_user, factory
    ):
        """Test subscription list excludes inactive subscriptions."""
        service = PodcastSubscriptionService(session)

        podcast1 = await factory.create_podcast(
            session,
            user=other_user,
            is_public=True
        )
        podcast2 = await factory.create_podcast(
            session,
            user=other_user,
            is_public=True
        )

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=podcast1.podcast_id
        )
        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=podcast2.podcast_id
        )

        # Unsubscribe from one
        await service.unsubscribe(
            user_id=test_user.user_id,
            podcast_id=podcast1.podcast_id
        )

        result = await service.get_subscriptions(
            user_id=test_user.user_id
        )

        assert result["total"] == 1


class TestNotificationSettings:
    """Tests for notification settings."""

    async def test_update_notification_settings(
        self, session, test_user, public_podcast
    ):
        """Test updating notification settings."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        # Disable notifications
        result = await service.update_notification_settings(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id,
            enabled=False
        )

        assert result is True

        sub = await service.get_subscription(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )
        assert sub.notification_enabled is False

    async def test_update_notification_settings_not_subscribed(
        self, session, test_user, public_podcast
    ):
        """Test updating notifications when not subscribed returns False."""
        service = PodcastSubscriptionService(session)

        result = await service.update_notification_settings(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id,
            enabled=False
        )

        assert result is False


class TestSubscriptionFeed:
    """Tests for subscription feed functionality."""

    async def test_get_subscription_feed_empty(self, session, test_user):
        """Test getting feed when no subscriptions."""
        service = PodcastSubscriptionService(session)

        result = await service.get_subscription_feed(
            user_id=test_user.user_id
        )

        assert result["items"] == []
        assert result["total"] == 0
        assert result["has_new_episodes"] is False

    async def test_get_subscription_feed_with_episodes(
        self, session, test_user, public_podcast, factory
    ):
        """Test getting feed with episodes from subscribed podcasts."""
        service = PodcastSubscriptionService(session)

        # Subscribe to podcast
        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        # Create completed, public episodes
        for i in range(3):
            await factory.create_episode(
                session,
                podcast=public_podcast,
                title=f"Episode {i}",
                status="completed",
                is_public=True,
                is_active=True
            )

        result = await service.get_subscription_feed(
            user_id=test_user.user_id
        )

        assert result["total"] == 3
        assert len(result["items"]) == 3


class TestUnreadCount:
    """Tests for unread episode count."""

    async def test_get_unread_count_no_subscriptions(self, session, test_user):
        """Test unread count with no subscriptions."""
        service = PodcastSubscriptionService(session)

        count = await service.get_unread_count(
            user_id=test_user.user_id
        )

        assert count == 0


class TestMarkFeedAsViewed:
    """Tests for marking feed as viewed."""

    async def test_mark_feed_as_viewed(self, session, test_user, public_podcast):
        """Test marking feed as viewed updates last_viewed_at."""
        service = PodcastSubscriptionService(session)

        await service.subscribe(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        await service.mark_feed_as_viewed(
            user_id=test_user.user_id
        )

        sub = await service.get_subscription(
            user_id=test_user.user_id,
            podcast_id=public_podcast.podcast_id
        )

        assert sub.last_viewed_at is not None
