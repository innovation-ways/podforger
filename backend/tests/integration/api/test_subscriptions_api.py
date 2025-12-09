"""
Integration tests for Subscription API endpoints (F083).

Tests the subscription API including subscribe, unsubscribe, feed, and notification settings.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podcast import Podcast
from app.models.user import User
from app.models.user_podcast_subscription import UserPodcastSubscription


@pytest.fixture
async def public_podcast(db_session: AsyncSession, other_user: User) -> Podcast:
    """Create a public podcast owned by another user."""
    podcast = Podcast(
        user_id=other_user.user_id,
        title="Public Test Podcast",
        description="A public podcast for testing",
        is_public=True,
        status="active",
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def private_podcast(db_session: AsyncSession, other_user: User) -> Podcast:
    """Create a private podcast owned by another user."""
    podcast = Podcast(
        user_id=other_user.user_id,
        title="Private Test Podcast",
        description="A private podcast for testing",
        is_public=False,
        status="active",
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def own_podcast(db_session: AsyncSession, test_user: User) -> Podcast:
    """Create a public podcast owned by the test user."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="My Public Podcast",
        description="My own public podcast",
        is_public=True,
        status="active",
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


class TestSubscribeEndpoint:
    """Tests for POST /api/v1/subscriptions"""

    @pytest.mark.asyncio
    async def test_subscribe_to_public_podcast(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test subscribing to a public podcast."""
        response = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        assert response.status_code == 201
        data = response.json()
        assert "subscriptionId" in data
        assert data["podcastId"] == public_podcast.podcast_id
        assert data["isActive"] is True

    @pytest.mark.asyncio
    async def test_subscribe_to_private_podcast_fails(
        self,
        authenticated_client: AsyncClient,
        private_podcast: Podcast,
    ):
        """Test subscribing to a private podcast returns 400."""
        response = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": private_podcast.podcast_id},
        )

        assert response.status_code == 400
        assert "private" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_subscribe_to_own_podcast_fails(
        self,
        authenticated_client: AsyncClient,
        own_podcast: Podcast,
    ):
        """Test subscribing to own podcast returns 400."""
        response = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": own_podcast.podcast_id},
        )

        assert response.status_code == 400
        assert "own" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_subscribe_to_nonexistent_podcast_fails(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test subscribing to nonexistent podcast returns 404."""
        response = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": 99999},
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_subscribe_idempotent(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test subscribing twice returns existing subscription."""
        # First subscription
        response1 = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )
        assert response1.status_code == 201
        subscription_id = response1.json()["subscriptionId"]

        # Second subscription
        response2 = await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )
        assert response2.status_code == 200
        assert response2.json()["subscriptionId"] == subscription_id

    @pytest.mark.asyncio
    async def test_subscribe_requires_authentication(
        self,
        client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test subscribing without auth returns 401."""
        response = await client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        assert response.status_code == 401


class TestUnsubscribeEndpoint:
    """Tests for DELETE /api/v1/subscriptions/{podcast_id}"""

    @pytest.mark.asyncio
    async def test_unsubscribe_from_podcast(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test unsubscribing from a podcast."""
        # First subscribe
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        # Then unsubscribe
        response = await authenticated_client.delete(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}",
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

    @pytest.mark.asyncio
    async def test_unsubscribe_when_not_subscribed(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test unsubscribing when not subscribed returns 404."""
        response = await authenticated_client.delete(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}",
        )

        assert response.status_code == 404


class TestGetSubscriptionsEndpoint:
    """Tests for GET /api/v1/subscriptions"""

    @pytest.mark.asyncio
    async def test_get_subscriptions_empty(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting subscriptions when none exist."""
        response = await authenticated_client.get("/api/v1/subscriptions")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_subscriptions_with_data(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test getting subscriptions returns subscribed podcasts."""
        # Subscribe first
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        response = await authenticated_client.get("/api/v1/subscriptions")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["podcastId"] == public_podcast.podcast_id

    @pytest.mark.asyncio
    async def test_get_subscriptions_pagination(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test pagination of subscriptions."""
        # Create multiple public podcasts
        for i in range(5):
            podcast = Podcast(
                user_id=other_user.user_id,
                title=f"Test Podcast {i}",
                is_public=True,
                status="active",
            )
            db_session.add(podcast)
        await db_session.commit()

        # Subscribe to all
        podcasts = await db_session.execute(
            text("SELECT podcast_id FROM podcasts WHERE is_public = true")
        )
        for (podcast_id,) in podcasts:
            await authenticated_client.post(
                "/api/v1/subscriptions",
                json={"podcastId": podcast_id},
            )

        # Test pagination
        response = await authenticated_client.get(
            "/api/v1/subscriptions",
            params={"page": 1, "perPage": 2},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["pages"] >= 2


class TestGetSubscriptionFeedEndpoint:
    """Tests for GET /api/v1/subscriptions/feed"""

    @pytest.mark.asyncio
    async def test_get_feed_empty(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting feed when no subscriptions."""
        response = await authenticated_client.get("/api/v1/subscriptions/feed")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_feed_has_new_episodes_flag(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test feed includes has_new_episodes flag."""
        # Subscribe
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        response = await authenticated_client.get("/api/v1/subscriptions/feed")

        assert response.status_code == 200
        assert "hasNewEpisodes" in response.json()


class TestUpdateNotificationSettingsEndpoint:
    """Tests for PATCH /api/v1/subscriptions/{podcast_id}/notifications"""

    @pytest.mark.asyncio
    async def test_update_notification_settings(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test updating notification settings."""
        # Subscribe first
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        # Update notifications
        response = await authenticated_client.patch(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}/notifications",
            json={"notificationEnabled": False},
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_update_notification_when_not_subscribed(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test updating notifications when not subscribed returns 404."""
        response = await authenticated_client.patch(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}/notifications",
            json={"notificationEnabled": False},
        )

        assert response.status_code == 404


class TestCheckSubscriptionEndpoint:
    """Tests for GET /api/v1/subscriptions/{podcast_id}/status"""

    @pytest.mark.asyncio
    async def test_check_subscribed(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test checking subscription status when subscribed."""
        # Subscribe
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        response = await authenticated_client.get(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}/status"
        )

        assert response.status_code == 200
        assert response.json()["isSubscribed"] is True

    @pytest.mark.asyncio
    async def test_check_not_subscribed(
        self,
        authenticated_client: AsyncClient,
        public_podcast: Podcast,
    ):
        """Test checking subscription status when not subscribed."""
        response = await authenticated_client.get(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}/status"
        )

        assert response.status_code == 200
        assert response.json()["isSubscribed"] is False


class TestSubscriberCountUpdates:
    """Tests for atomic subscriber count updates."""

    @pytest.mark.asyncio
    async def test_subscriber_count_incremented_on_subscribe(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        public_podcast: Podcast,
    ):
        """Test that subscriber count is incremented on subscribe."""
        initial_count = public_podcast.subscriber_count

        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        # Refresh podcast to get updated count
        await db_session.refresh(public_podcast)
        assert public_podcast.subscriber_count == initial_count + 1

    @pytest.mark.asyncio
    async def test_subscriber_count_decremented_on_unsubscribe(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        public_podcast: Podcast,
    ):
        """Test that subscriber count is decremented on unsubscribe."""
        # Subscribe first
        await authenticated_client.post(
            "/api/v1/subscriptions",
            json={"podcastId": public_podcast.podcast_id},
        )

        await db_session.refresh(public_podcast)
        count_after_subscribe = public_podcast.subscriber_count

        # Unsubscribe
        await authenticated_client.delete(
            f"/api/v1/subscriptions/{public_podcast.podcast_id}",
        )

        await db_session.refresh(public_podcast)
        assert public_podcast.subscriber_count == count_after_subscribe - 1
