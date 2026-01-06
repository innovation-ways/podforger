"""
Integration tests for F101: Episode-Driven Podcast Visibility.

TDD: RED phase - tests written FIRST before implementation.

Tests the full flow with real database:
- Publish episode on private podcast → confirm → both public
- Unpublish last public episode → podcast becomes private
- Deprecation of podcast privacy endpoint
"""

import pytest
import pytest_asyncio
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def create_user_with_tier(session: AsyncSession, factory, tier: str = "pro"):
    """Create a user with the specified subscription tier."""
    from app.models.billing import Subscription, SubscriptionPlan
    import uuid

    # Create user
    user = await factory.create_user(session)

    if tier == "free":
        # Free users have no subscription
        return user

    # Create subscription plan for Pro
    plan = SubscriptionPlan(
        name=f"plan_{uuid.uuid4().hex[:8]}",
        display_name=f"{tier.title()} Plan",
        price_cents=1900 if tier == "pro" else 0,
        monthly_minutes=240 if tier == "pro" else 30,
    )
    session.add(plan)
    await session.flush()

    # Create active subscription
    subscription = Subscription(
        user_id=user.id,
        plan_id=plan.plan_id,
        stripe_customer_id=f"cus_test_{uuid.uuid4().hex[:8]}",
        tier=tier,
        status="active",
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime(2099, 12, 31, tzinfo=timezone.utc),
        stripe_subscription_id=f"sub_test_{uuid.uuid4().hex[:8]}",
    )
    session.add(subscription)
    await session.flush()

    return user


class TestEpisodePublishF101Integration:
    """Integration tests for F101 with real database."""

    @pytest_asyncio.fixture
    async def pro_user_with_private_podcast(self, session: AsyncSession, factory):
        """Create a Pro user with a private podcast and completed episode."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        # Create user with Pro tier
        user = await create_user_with_tier(session, factory, tier="pro")

        # Create private podcast
        podcast = Podcast(
            user_id=user.id,
            title="Test Private Podcast",
            description="A private podcast for testing",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Create completed episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Test Episode",
            description="A test episode",
            episode_number=1,
            status="completed",
            is_public=False,
            is_active=True,
        )
        session.add(episode)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, episode, token

    @pytest_asyncio.fixture
    async def pro_user_with_public_podcast_single_episode(
        self, session: AsyncSession, factory
    ):
        """Create Pro user with public podcast having one public episode."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Public Podcast",
            description="A public podcast for testing",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Public Episode",
            description="A public test episode",
            episode_number=1,
            status="completed",
            is_public=True,
            is_active=True,
            public_published_date=datetime.now(timezone.utc),
        )
        session.add(episode)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, episode, token

    @pytest_asyncio.fixture
    async def pro_user_with_public_podcast_multiple_episodes(
        self, session: AsyncSession, factory
    ):
        """Create Pro user with public podcast having multiple public episodes."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Public Podcast",
            description="A public podcast with multiple episodes",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Create two public episodes
        episode1 = Episode(
            podcast_id=podcast.podcast_id,
            title="Public Episode 1",
            description="First public episode",
            episode_number=1,
            status="completed",
            is_public=True,
            is_active=True,
            public_published_date=datetime.now(timezone.utc),
        )
        episode2 = Episode(
            podcast_id=podcast.podcast_id,
            title="Public Episode 2",
            description="Second public episode",
            episode_number=2,
            status="completed",
            is_public=True,
            is_active=True,
            public_published_date=datetime.now(timezone.utc),
        )
        session.add(episode1)
        session.add(episode2)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, [episode1, episode2], token

    async def test_publish_on_private_podcast_requires_confirmation(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_private_podcast,
    ):
        """Publishing on private podcast returns requires_podcast_public."""
        user, podcast, episode, token = pro_user_with_private_podcast

        # Attempt to publish without makePodcastPublic flag
        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should return 200 with requires_podcast_public=true
        assert response.status_code == 200
        data = response.json()
        assert data.get("requiresPodcastPublic") is True
        assert data.get("isPublic") is False
        assert data.get("podcastIsPublic") is False

        # Verify database state unchanged
        await session.refresh(episode)
        await session.refresh(podcast)
        assert episode.is_public is False
        assert podcast.is_public is False

    async def test_publish_with_make_podcast_public_flag(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_private_podcast,
    ):
        """Publishing with makePodcastPublic=true makes both public."""
        user, podcast, episode, token = pro_user_with_private_podcast

        # Publish with confirmation
        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            json={"makePodcastPublic": True},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("isPublic") is True
        assert data.get("podcastVisibilityChanged") is True
        assert data.get("podcastIsPublic") is True
        assert data.get("requiresPodcastPublic") is False

        # Verify database state
        await session.refresh(episode)
        await session.refresh(podcast)
        assert episode.is_public is True
        assert episode.public_published_date is not None
        assert podcast.is_public is True

    async def test_unpublish_last_episode_makes_podcast_private(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_public_podcast_single_episode,
    ):
        """Unpublishing the last public episode makes podcast private."""
        user, podcast, episode, token = pro_user_with_public_podcast_single_episode

        # Unpublish the only public episode
        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("isPublic") is False
        assert data.get("podcastVisibilityChanged") is True
        assert data.get("podcastIsPublic") is False

        # Verify database state
        await session.refresh(episode)
        await session.refresh(podcast)
        assert episode.is_public is False
        assert episode.public_published_date is None
        assert podcast.is_public is False

    async def test_unpublish_with_others_remaining_keeps_podcast_public(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_public_podcast_multiple_episodes,
    ):
        """Unpublishing one episode when others remain keeps podcast public."""
        user, podcast, episodes, token = pro_user_with_public_podcast_multiple_episodes
        episode_to_unpublish = episodes[0]

        # Unpublish one episode
        response = await async_client.post(
            f"/api/v1/episodes/{episode_to_unpublish.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("isPublic") is False
        assert data.get("podcastVisibilityChanged") is False
        assert data.get("podcastIsPublic") is True

        # Verify database state
        await session.refresh(episode_to_unpublish)
        await session.refresh(podcast)
        assert episode_to_unpublish.is_public is False
        assert podcast.is_public is True  # Still public

    async def test_podcast_privacy_endpoint_returns_410(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_private_podcast,
    ):
        """PATCH /users/me/podcasts/{id}/privacy returns 410 Gone."""
        user, podcast, episode, token = pro_user_with_private_podcast

        response = await async_client.patch(
            f"/api/v1/users/me/podcasts/{podcast.podcast_id}/privacy",
            json={"is_public": True},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 410
        data = response.json()
        assert "deprecated" in data.get("detail", {}).get("error", "").lower()


class TestEpisodePublishF101EdgeCases:
    """Edge case tests for F101."""

    @pytest_asyncio.fixture
    async def free_user_with_podcast(self, session: AsyncSession, factory):
        """Create a Free tier user with a podcast."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="free")

        podcast = Podcast(
            user_id=user.id,
            title="Free User Podcast",
            description="A podcast for free user",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Test Episode",
            description="A test episode",
            episode_number=1,
            status="completed",
            is_public=False,
            is_active=True,
        )
        session.add(episode)
        await session.flush()

        # Generate token for the free user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, episode, token

    async def test_free_user_cannot_publish(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        free_user_with_podcast,
    ):
        """Free tier users cannot publish episodes."""
        user, podcast, episode, token = free_user_with_podcast

        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should return 403 for tier restriction
        assert response.status_code == 403

    async def test_publish_non_completed_episode_fails(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Cannot publish non-completed episodes."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Podcast",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Create pending episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Pending Episode",
            episode_number=1,
            status="pending",  # Not completed
            is_public=False,
            is_active=True,
        )
        session.add(episode)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should return 400 for invalid status
        assert response.status_code == 400

    async def test_publish_already_public_episode_is_idempotent(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Publishing already-public episode returns success."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Podcast",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Already public episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Public Episode",
            episode_number=1,
            status="completed",
            is_public=True,
            is_active=True,
            public_published_date=datetime.now(timezone.utc),
        )
        session.add(episode)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("isPublic") is True

    async def test_unpublish_already_private_episode_is_idempotent(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Unpublishing already-private episode returns success."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Podcast",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Already private episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Private Episode",
            episode_number=1,
            status="completed",
            is_public=False,
            is_active=True,
        )
        session.add(episode)
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data.get("isPublic") is False

    async def test_non_owner_cannot_publish(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Non-owners cannot publish episodes."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        # Create podcast owned by different user
        owner = await create_user_with_tier(session, factory, tier="pro")
        other_user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=owner.id,
            title="Owner's Podcast",
            is_public=True,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role for owner (not other_user)
        user_podcast = UserPodcast(
            user_id=owner.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            title="Episode",
            episode_number=1,
            status="completed",
            is_public=False,
            is_active=True,
        )
        session.add(episode)
        await session.flush()

        # Generate token for the other_user (non-owner)
        jwt_manager = JWTManager()
        other_user_token = jwt_manager.create_access_token(user_id=other_user.id)

        # Try to publish as non-owner
        response = await async_client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {other_user_token}"},  # Non-owner's token
        )

        assert response.status_code == 403
