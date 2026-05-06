"""
Integration tests for F025 Episode Publishing Control.

Tests complete HTTP workflows for:
- POST /episodes/{id}/publish (Pro tier only)
- POST /episodes/{id}/unpublish (owner or admin)
- GET /episodes/{id} (updated access control)
- GET /episodes/{id}/audio (updated access control)

NOTE: These tests are temporarily skipped due to MissingGreenlet async context issues.
The test fixtures need to be refactored to properly share async context with the
FastAPI application's database session. See conftest.py for working patterns.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import UTC, datetime

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.billing import Subscription, TierConfiguration, SubscriptionPlan


async def get_or_create_tier(session, tier_name: str, **kwargs) -> TierConfiguration:
    """Get existing tier or create if not exists."""
    result = await session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == tier_name)
    )
    tier = result.scalar_one_or_none()
    if tier:
        return tier

    # Create new tier without specifying ID
    tier = TierConfiguration(tier_name=tier_name, **kwargs)
    session.add(tier)
    await session.flush()
    return tier


# F025 episode publishing endpoints are now implemented
# The MissingGreenlet async context issue has been fixed by using selectinload()
# instead of join() for eager loading the podcast relationship


@pytest_asyncio.fixture
async def pro_user(session: AsyncSession) -> User:
    """Create a Pro tier user with active subscription."""
    user = User(
        email="pro@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)

    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan_f025", display_name="Pro Plan", price_cents=1900, monthly_minutes=240
    )
    session.add(plan)
    await session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription
    subscription = Subscription(
        user_id=user.user_id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_pro_f025",
        tier="pro",
        status="active",
        current_period_start=datetime.now(UTC),
        current_period_end=datetime(2099, 12, 31),  # Far future
        stripe_subscription_id="sub_test_pro_f025",
    )
    session.add(subscription)
    await session.flush()

    return user


@pytest_asyncio.fixture
async def free_user(session: AsyncSession) -> User:
    """Create a Free tier user (no subscription)."""
    user = User(
        email="free@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(session: AsyncSession) -> User:
    """Create an admin user."""
    user = User(
        email="admin@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_pro_user(session: AsyncSession) -> User:
    """Create a second Pro tier user for non-owner tests."""
    from app.models.billing import Subscription, SubscriptionPlan

    user = User(
        email="other_pro@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)

    # Create Pro subscription plan
    plan = SubscriptionPlan(
        name="pro_plan_other", display_name="Pro Plan", price_cents=1900, monthly_minutes=240
    )
    session.add(plan)
    await session.flush()

    # Create active Pro subscription
    subscription = Subscription(
        user_id=user.user_id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_other_pro",
        tier="pro",
        status="active",
        current_period_start=datetime.now(UTC),
        current_period_end=datetime(2099, 12, 31),
        stripe_subscription_id="sub_test_other_pro",
    )
    session.add(subscription)
    await session.flush()

    return user


@pytest_asyncio.fixture
async def other_pro_user_token(other_pro_user: User) -> str:
    """JWT token for other_pro_user."""
    from app.auth.jwt_manager import JWTManager

    return JWTManager().create_access_token(user_id=other_pro_user.user_id)


@pytest_asyncio.fixture
async def completed_episode(session: AsyncSession, pro_user: User) -> Episode:
    """Create a completed episode owned by pro_user on a public podcast."""
    from app.models.associations import UserPodcast

    # Create a PUBLIC podcast (required for direct episode publishing with F101)
    podcast = Podcast(
        user_id=pro_user.user_id,
        title="Test Podcast",
        description="Test",
        language_code="en",
        target_duration_minutes=20,
        is_public=True,  # F101: Podcast must be public to publish episodes directly
    )
    session.add(podcast)
    await session.flush()
    await session.refresh(podcast)

    # Create UserPodcast association with owner role
    user_podcast = UserPodcast(
        user_id=pro_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    session.add(user_podcast)
    await session.flush()

    episode = Episode(
        podcast_id=podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
        is_public=False,
        public_published_date=None,
    )
    session.add(episode)
    await session.flush()
    await session.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def tier_configs(session: AsyncSession):
    """Get or create tier configurations."""
    # Get or create free tier
    await get_or_create_tier(
        session,
        tier_name="free",
        display_name="Free Tier",
        description="Basic features",
        monthly_minutes_quota=30,
        max_podcasts=1,
        max_episode_duration_minutes=10,
        retention_days=7,
        can_publish_publicly=False,  # Free cannot publish
        has_analytics=False,
        has_youtube_integration=False,
        has_rss_feeds=False,
        is_active=True,
        sort_order=1,
    )

    # Get or create pro tier
    await get_or_create_tier(
        session,
        tier_name="pro",
        display_name="Pro Tier",
        description="Advanced features",
        monthly_minutes_quota=180,
        max_podcasts=5,
        max_episode_duration_minutes=60,
        retention_days=90,
        can_publish_publicly=True,  # Pro can publish
        has_analytics=True,
        has_youtube_integration=False,
        has_rss_feeds=True,
        is_active=True,
        sort_order=2,
    )
    await session.flush()


@pytest_asyncio.fixture
async def pro_user_token(pro_user: User) -> str:
    """Generate JWT token for pro user using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=pro_user.user_id)
    return token


@pytest_asyncio.fixture
async def free_user_token(free_user: User) -> str:
    """Generate JWT token for free user using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=free_user.user_id)
    return token


@pytest_asyncio.fixture
async def admin_user_token(admin_user: User) -> str:
    """Generate JWT token for admin user using JWTManager."""
    from app.auth.jwt_manager import JWTManager

    jwt_manager = JWTManager()
    token = jwt_manager.create_access_token(user_id=admin_user.user_id)
    return token


class TestPublishEndpoint:
    """Test suite for POST /episodes/{id}/publish endpoint."""

    @pytest.mark.asyncio
    async def test_publish_success_pro_user(
        self,
        client: AsyncClient,
        session: AsyncSession,
        pro_user: User,
        completed_episode: Episode,
        tier_configs,
        pro_user_token: str,  # Assuming fixture exists
    ):
        """
        Pro user successfully publishes completed episode.

        Given: Pro user owns completed episode
        When: POST /episodes/{id}/publish
        Then: Episode is published, 200 OK returned
        """
        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == completed_episode.episode_id
        assert data["isPublic"] is True
        assert data["publicPublishedDate"] is not None
        assert "successfully" in data["message"].lower()

        # Verify database updated (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        updated_episode = result.scalar_one()
        assert updated_episode.is_public is True
        assert updated_episode.public_published_date is not None

    @pytest.mark.asyncio
    async def test_publish_rejected_free_user(
        self,
        client: AsyncClient,
        session: AsyncSession,
        free_user: User,
        free_user_token: str,
        tier_configs,
    ):
        """
        Free user cannot publish episode.

        Given: Free user owns completed episode
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden with tier restriction error
        """
        from app.models.associations import UserPodcast

        # Create episode owned by free_user
        podcast = Podcast(user_id=free_user.user_id, title="Free Podcast", language_code="en")
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=free_user.user_id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Free Episode",
            status="completed",
        )
        session.add(episode)
        await session.flush()

        # Act
        response = await client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        assert response.status_code == 403
        data = response.json()
        assert "TIER_RESTRICTION" in str(data.get("detail", ""))
        assert "Pro subscription" in str(data.get("detail", ""))

    @pytest.mark.asyncio
    async def test_publish_rejected_not_owner(
        self,
        client: AsyncClient,
        completed_episode: Episode,
        other_pro_user: User,
        other_pro_user_token: str,  # Pro user who doesn't own the episode
    ):
        """
        Non-owner cannot publish episode.

        Given: User does NOT own episode (but has Pro tier to pass tier check)
        When: POST /episodes/{id}/publish
        Then: 403 Forbidden with permission error
        """
        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {other_pro_user_token}"},
        )

        # Assert
        assert response.status_code == 403
        detail = response.json().get("detail", "")
        # Handle both string and dict detail formats
        detail_str = str(detail)
        assert (
            "permission" in detail_str.lower()
            or "access" in detail_str.lower()
            or "owner" in detail_str.lower()
        )

    @pytest.mark.asyncio
    async def test_publish_rejected_incomplete_episode(
        self,
        client: AsyncClient,
        session: AsyncSession,
        pro_user: User,
        tier_configs,
        pro_user_token: str,
    ):
        """
        Cannot publish incomplete episode.

        Given: Episode status != 'completed'
        When: POST /episodes/{id}/publish
        Then: 400 Bad Request with status error
        """
        from app.models.associations import UserPodcast

        # Create incomplete episode
        podcast = Podcast(user_id=pro_user.user_id, title="Test Podcast", language_code="en")
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=pro_user.user_id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Incomplete",
            status="pending",  # Not completed
        )
        session.add(episode)
        await session.flush()

        # Act
        response = await client.post(
            f"/api/v1/episodes/{episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert "INVALID_STATUS" in str(data.get("detail", ""))
        assert "completed" in str(data.get("detail", "")).lower()

    @pytest.mark.asyncio
    async def test_publish_idempotent_already_published(
        self,
        client: AsyncClient,
        session: AsyncSession,
        completed_episode: Episode,
        tier_configs,
        pro_user_token: str,
    ):
        """
        Publishing already-public episode is idempotent.

        Given: Episode is already published
        When: POST /episodes/{id}/publish
        Then: 200 OK with "already published" message
        """
        # Pre-publish episode (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        episode = result.scalar_one()
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)
        await session.flush()

        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/publish",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] is True
        assert "already published" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_publish_episode_not_found(self, client: AsyncClient, pro_user_token: str):
        """
        404 when episode doesn't exist.

        Given: Episode ID does not exist
        When: POST /episodes/{id}/publish
        Then: 404 Not Found
        """
        # Act
        response = await client.post(
            "/api/v1/episodes/999999/publish", headers={"Authorization": f"Bearer {pro_user_token}"}
        )

        # Assert
        assert response.status_code == 404
        detail = response.json().get("detail", "")
        detail_str = str(detail) if isinstance(detail, dict) else str(detail)
        assert "not found" in detail_str.lower()


class TestUnpublishEndpoint:
    """Test suite for POST /episodes/{id}/unpublish endpoint."""

    @pytest.mark.asyncio
    async def test_unpublish_success_owner(
        self,
        client: AsyncClient,
        session: AsyncSession,
        completed_episode: Episode,
        pro_user_token: str,
    ):
        """
        Owner successfully unpublishes episode.

        Given: User owns published episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished, 200 OK
        """
        # Pre-publish episode (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        episode = result.scalar_one()
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)
        await session.flush()

        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == completed_episode.episode_id
        assert data["isPublic"] is False
        assert data["publicPublishedDate"] is None
        # F101 returns "Episode unpublished. Podcast is now private..." when last episode
        assert "unpublished" in data["message"].lower()

        # Verify database updated (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        updated_episode = result.scalar_one()
        assert updated_episode.is_public is False
        assert updated_episode.public_published_date is None

    @pytest.mark.asyncio
    async def test_unpublish_success_admin(
        self,
        client: AsyncClient,
        session: AsyncSession,
        completed_episode: Episode,
        admin_user_token: str,  # Admin token
    ):
        """
        Admin can unpublish any episode.

        Given: Admin user (not owner) unpublishes episode
        When: POST /episodes/{id}/unpublish
        Then: Episode unpublished
        """
        # Pre-publish episode (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        episode = result.scalar_one()
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)
        await session.flush()

        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {admin_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] is False

        # Verify database updated (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        updated_episode = result.scalar_one()
        assert updated_episode.is_public is False

    @pytest.mark.asyncio
    async def test_unpublish_rejected_not_owner_not_admin(
        self,
        client: AsyncClient,
        completed_episode: Episode,
        free_user_token: str,  # Different user
    ):
        """
        Non-owner, non-admin cannot unpublish.

        Given: User does not own episode and is not admin
        When: POST /episodes/{id}/unpublish
        Then: 403 Forbidden
        """
        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unpublish_idempotent_already_private(
        self, client: AsyncClient, completed_episode: Episode, pro_user_token: str
    ):
        """
        Unpublishing already-private episode is idempotent.

        Given: Episode is already private
        When: POST /episodes/{id}/unpublish
        Then: 200 OK with "already private" message
        """
        # Episode is already private (default state)
        assert completed_episode.is_public is False

        # Act
        response = await client.post(
            f"/api/v1/episodes/{completed_episode.episode_id}/unpublish",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["isPublic"] is False
        assert "already private" in data["message"].lower()


class TestGetEpisodeAccessControl:
    """Test suite for GET /episodes/{id} access control updates."""

    @pytest.mark.asyncio
    async def test_owner_can_access_private_episode(
        self, client: AsyncClient, completed_episode: Episode, pro_user_token: str
    ):
        """
        Owner can access their private episode.

        Given: User owns private episode
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Episode is private by default
        assert completed_episode.is_public is False

        # Act
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}",
            headers={"Authorization": f"Bearer {pro_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == completed_episode.episode_id
        assert data["isPublic"] is False

    @pytest.mark.asyncio
    async def test_free_user_can_access_public_episode(
        self,
        client: AsyncClient,
        session: AsyncSession,
        completed_episode: Episode,
        free_user_token: str,
    ):
        """
        Free user can access public episode.

        Given: Public episode exists, user is not owner
        When: GET /episodes/{id}
        Then: 200 OK with episode data
        """
        # Make episode public (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        episode = result.scalar_one()
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)
        await session.flush()

        # Act
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["episodeId"] == completed_episode.episode_id
        assert data["isPublic"] is True

    @pytest.mark.asyncio
    async def test_free_user_cannot_access_private_episode(
        self, client: AsyncClient, completed_episode: Episode, free_user_token: str
    ):
        """
        Free user cannot access private episode they don't own.

        Given: Private episode exists, user is not owner
        When: GET /episodes/{id}
        Then: 403 Forbidden
        """
        # Episode is private by default
        assert completed_episode.is_public is False

        # Act
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        assert response.status_code == 403


class TestStreamEpisodeAudioAccessControl:
    """Test suite for GET /episodes/{id}/audio access control updates."""

    @pytest.mark.asyncio
    async def test_anyone_can_stream_public_episode(
        self,
        client: AsyncClient,
        session: AsyncSession,
        completed_episode: Episode,
        free_user_token: str,
    ):
        """
        Any user can stream public episode audio.

        Given: Episode is public with audio file
        When: GET /episodes/{id}/audio
        Then: Audio streaming succeeds (or 404 if no audio)
        """
        # Make episode public (use fresh query to avoid MissingGreenlet)
        result = await session.execute(
            select(Episode).where(Episode.episode_id == completed_episode.episode_id)
        )
        episode = result.scalar_one()
        episode.is_public = True
        episode.public_published_date = datetime.now(UTC)
        episode.audio_file_path = "/test/audio.mp3"
        await session.flush()

        # Act
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}/audio",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        # Will be 404 if file doesn't exist, but should NOT be 403
        assert response.status_code != 403

    @pytest.mark.asyncio
    async def test_non_owner_cannot_stream_private_episode(
        self, client: AsyncClient, completed_episode: Episode, free_user_token: str
    ):
        """
        Non-owner cannot stream private episode audio.

        Given: Episode is private, user is not owner
        When: GET /episodes/{id}/audio
        Then: 403 Forbidden
        """
        # Episode is private by default
        assert completed_episode.is_public is False

        # Act
        response = await client.get(
            f"/api/v1/episodes/{completed_episode.episode_id}/audio",
            headers={"Authorization": f"Bearer {free_user_token}"},
        )

        # Assert
        assert response.status_code == 403
