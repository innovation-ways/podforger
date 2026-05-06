"""
Integration tests for Podcast Stats API endpoints (F083).

Tests the owner-only stats endpoints including subscriber growth and play counts.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from datetime import UTC, datetime, timedelta

from app.models.associations import UserPodcast
from app.models.billing import Subscription, SubscriptionPlan
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User


@pytest.fixture
async def public_podcast_with_stats(db_session: AsyncSession, test_user: User) -> Podcast:
    """Create a public podcast with some stats for testing."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Stats Test Podcast",
        description="A podcast for testing stats",
        is_public=True,
        status="active",
        subscriber_count=150,
        total_play_count=5000,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create UserPodcast relationship for ownership access check
    user_podcast = UserPodcast(
        user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    db_session.add(user_podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def podcast_with_episodes(
    db_session: AsyncSession, test_user: User
) -> tuple[Podcast, list[Episode]]:
    """Create a podcast with multiple episodes for stats testing."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Multi-Episode Podcast",
        description="Podcast with multiple episodes",
        is_public=True,
        status="active",
        subscriber_count=100,
        total_play_count=3000,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create UserPodcast relationship for ownership access check
    user_podcast = UserPodcast(
        user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    db_session.add(user_podcast)

    episodes = []
    for i in range(5):
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i + 1}",
            description=f"Description for episode {i + 1}",
            status="completed",
            is_active=True,
            is_public=True,
            play_count=(i + 1) * 100,
            audio_duration_seconds=1800,
        )
        db_session.add(episode)
        episodes.append(episode)

    await db_session.commit()
    for ep in episodes:
        await db_session.refresh(ep)
    await db_session.refresh(podcast)

    return podcast, episodes


class TestGetPodcastStatsEndpoint:
    """Tests for GET /api/v1/podcasts/{podcast_id}/stats"""

    @pytest.mark.asyncio
    async def test_get_stats_as_owner(
        self,
        authenticated_client: AsyncClient,
        public_podcast_with_stats: Podcast,
    ):
        """Test getting stats for owned podcast."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/{public_podcast_with_stats.podcast_id}/stats"
        )

        assert response.status_code == 200
        data = response.json()
        # The /stats endpoint returns camelCase: episodeCount, totalDurationMinutes, lastEpisodeDate
        assert "episodeCount" in data
        assert "totalDurationMinutes" in data
        assert data["episodeCount"] >= 0
        assert data["totalDurationMinutes"] >= 0

    @pytest.mark.asyncio
    async def test_get_stats_as_non_owner_fails(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test getting stats for podcast you don't own returns 403."""
        # Create podcast owned by other user
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other User Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        response = await authenticated_client.get(f"/api/v1/podcasts/{podcast.podcast_id}/stats")

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_stats_requires_authentication(
        self,
        client: AsyncClient,
        public_podcast_with_stats: Podcast,
    ):
        """Test getting stats without auth returns 401."""
        response = await client.get(
            f"/api/v1/podcasts/{public_podcast_with_stats.podcast_id}/stats"
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_stats_for_nonexistent_podcast(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting stats for nonexistent podcast returns 404."""
        response = await authenticated_client.get("/api/v1/podcasts/99999/stats")

        assert response.status_code == 404


class TestGetMyPublicPodcastsStatsEndpoint:
    """Tests for GET /api/v1/podcasts/my-public/stats

    Note: This endpoint requires Pro tier or higher subscription.
    """

    @pytest.fixture(autouse=True)
    async def pro_subscription(self, db_session: AsyncSession, test_user: User):
        """Give test user a Pro subscription for these tests."""
        from sqlalchemy import select

        # Get or create a pro plan
        result = await db_session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        pro_plan = result.scalar_one_or_none()
        if not pro_plan:
            pro_plan = SubscriptionPlan(
                name="pro",
                display_name="Pro",
                price_cents=999,
                monthly_minutes=240,
                is_active=True,
            )
            db_session.add(pro_plan)
            await db_session.flush()

        # Create the subscription (used by TierService)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            stripe_customer_id=f"cus_test_{test_user.user_id}",
            status="active",
            tier="pro",
            current_period_start=datetime.now(UTC),
            current_period_end=datetime.now(UTC) + timedelta(days=30),
        )
        db_session.add(subscription)
        await db_session.commit()
        return subscription

    @pytest.mark.asyncio
    async def test_get_my_public_stats(
        self,
        authenticated_client: AsyncClient,
        public_podcast_with_stats: Podcast,
    ):
        """Test getting aggregate stats for all public podcasts."""
        response = await authenticated_client.get("/api/v1/podcasts/my-public/stats")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "totalSubscribers" in data
        assert "totalPlays" in data
        assert data["totalSubscribers"] >= 150
        assert data["totalPlays"] >= 5000

    @pytest.mark.asyncio
    async def test_get_my_public_stats_empty(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting stats when no public podcasts exist."""
        response = await authenticated_client.get("/api/v1/podcasts/my-public/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["totalSubscribers"] == 0
        assert data["totalPlays"] == 0

    @pytest.mark.asyncio
    async def test_get_my_public_stats_requires_authentication(
        self,
        client: AsyncClient,
    ):
        """Test getting my public stats without auth returns 401."""
        response = await client.get("/api/v1/podcasts/my-public/stats")

        assert response.status_code == 401


class TestGetMyPublicPodcastsStatsFreeTier:
    """Tests for free tier users accessing GET /api/v1/podcasts/my-public/stats"""

    @pytest.mark.asyncio
    async def test_get_my_public_stats_free_tier_denied(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test that free tier users get 403 for my-public stats."""
        response = await authenticated_client.get("/api/v1/podcasts/my-public/stats")

        assert response.status_code == 403
        data = response.json()
        assert data["detail"]["error"] == "PRO_TIER_REQUIRED"
        assert data["detail"]["upgrade_required"] is True


class TestGetEpisodeStatsEndpoint:
    """Tests for GET /api/v1/podcasts/{podcast_id}/episodes/stats"""

    @pytest.mark.asyncio
    async def test_get_episode_stats(
        self,
        authenticated_client: AsyncClient,
        podcast_with_episodes: tuple[Podcast, list[Episode]],
    ):
        """Test getting episode stats for owned podcast."""
        podcast, episodes = podcast_with_episodes

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/episodes/stats"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["podcastId"] == podcast.podcast_id
        assert "episodes" in data
        assert len(data["episodes"]) == 5

    @pytest.mark.asyncio
    async def test_get_episode_stats_as_non_owner_fails(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test getting episode stats for podcast you don't own returns 403."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/episodes/stats"
        )

        assert response.status_code == 403


class TestGetSubscriberGrowthEndpoint:
    """Tests for GET /api/v1/podcasts/{podcast_id}/subscriber-growth"""

    @pytest.mark.asyncio
    async def test_get_subscriber_growth(
        self,
        authenticated_client: AsyncClient,
        public_podcast_with_stats: Podcast,
    ):
        """Test getting subscriber growth data."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/{public_podcast_with_stats.podcast_id}/subscriber-growth"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["podcastId"] == public_podcast_with_stats.podcast_id
        assert "data" in data
        assert "startDate" in data
        assert "endDate" in data
        assert "days" in data

    @pytest.mark.asyncio
    async def test_get_subscriber_growth_custom_days(
        self,
        authenticated_client: AsyncClient,
        public_podcast_with_stats: Podcast,
    ):
        """Test getting subscriber growth with custom day range."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/{public_podcast_with_stats.podcast_id}/subscriber-growth",
            params={"days": 7},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["days"] == 7

    @pytest.mark.asyncio
    async def test_get_subscriber_growth_as_non_owner_fails(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test getting subscriber growth for podcast you don't own returns 403."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/subscriber-growth"
        )

        assert response.status_code == 403


class TestGetTopEpisodesEndpoint:
    """Tests for GET /api/v1/podcasts/{podcast_id}/top-episodes"""

    @pytest.mark.asyncio
    async def test_get_top_episodes(
        self,
        authenticated_client: AsyncClient,
        podcast_with_episodes: tuple[Podcast, list[Episode]],
    ):
        """Test getting top episodes by play count."""
        podcast, episodes = podcast_with_episodes

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/top-episodes"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["podcastId"] == podcast.podcast_id
        assert "episodes" in data
        # Episodes should be sorted by play_count descending
        play_counts = [ep["playCount"] for ep in data["episodes"]]
        assert play_counts == sorted(play_counts, reverse=True)

    @pytest.mark.asyncio
    async def test_get_top_episodes_with_limit(
        self,
        authenticated_client: AsyncClient,
        podcast_with_episodes: tuple[Podcast, list[Episode]],
    ):
        """Test getting top episodes with custom limit."""
        podcast, _ = podcast_with_episodes

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/top-episodes",
            params={"limit": 3},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["episodes"]) == 3

    @pytest.mark.asyncio
    async def test_get_top_episodes_as_non_owner_fails(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test getting top episodes for podcast you don't own returns 403."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}/top-episodes"
        )

        assert response.status_code == 403


class TestRecordEpisodeViewEndpoint:
    """Tests for POST /api/v1/episodes/{episode_id}/view"""

    @pytest.fixture
    async def public_episode(self, db_session: AsyncSession, other_user: User) -> Episode:
        """Create a public episode for view tracking tests."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Public Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Public Episode",
            status="completed",
            is_active=True,
            is_public=True,
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)
        return episode

    @pytest.mark.asyncio
    async def test_record_view(
        self,
        authenticated_client: AsyncClient,
        public_episode: Episode,
    ):
        """Test recording an episode view."""
        response = await authenticated_client.post(
            f"/api/v1/episodes/{public_episode.episode_id}/view"
        )

        assert response.status_code == 201
        data = response.json()
        assert data["episodeId"] == public_episode.episode_id
        assert data["viewCount"] == 1

    @pytest.mark.asyncio
    async def test_record_view_increments_count(
        self,
        authenticated_client: AsyncClient,
        public_episode: Episode,
    ):
        """Test that viewing again increments view count."""
        # First view
        await authenticated_client.post(f"/api/v1/episodes/{public_episode.episode_id}/view")

        # Second view
        response = await authenticated_client.post(
            f"/api/v1/episodes/{public_episode.episode_id}/view"
        )

        # The endpoint returns 201 for both new and incremented views
        assert response.status_code == 201
        assert response.json()["viewCount"] == 2


class TestRecordEpisodePlayEndpoint:
    """Tests for POST /api/v1/episodes/{episode_id}/play"""

    @pytest.fixture
    async def public_episode(self, db_session: AsyncSession, other_user: User) -> Episode:
        """Create a public episode for play tracking tests."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Public Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Public Episode",
            status="completed",
            is_active=True,
            is_public=True,
            play_count=0,
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)
        return episode

    @pytest.mark.asyncio
    async def test_record_play(
        self,
        authenticated_client: AsyncClient,
        public_episode: Episode,
        db_session: AsyncSession,
    ):
        """Test recording an episode play increments play counts."""
        response = await authenticated_client.post(
            f"/api/v1/episodes/{public_episode.episode_id}/play"
        )

        assert response.status_code == 201

        # Verify episode play count was incremented
        await db_session.refresh(public_episode)
        assert public_episode.play_count == 1


class TestUpdatePlaybackPositionEndpoint:
    """Tests for PATCH /api/v1/episodes/{episode_id}/playback"""

    @pytest.fixture
    async def viewed_episode(
        self, authenticated_client: AsyncClient, db_session: AsyncSession, other_user: User
    ) -> Episode:
        """Create an episode that has been viewed."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Public Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Public Episode",
            status="completed",
            is_active=True,
            is_public=True,
            audio_duration_seconds=3600,
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        # Record a view first
        await authenticated_client.post(f"/api/v1/episodes/{episode.episode_id}/view")

        return episode

    @pytest.mark.asyncio
    async def test_update_playback_position(
        self,
        authenticated_client: AsyncClient,
        viewed_episode: Episode,
    ):
        """Test updating playback position."""
        response = await authenticated_client.patch(
            f"/api/v1/episodes/{viewed_episode.episode_id}/playback",
            params={"positionSeconds": 1800},
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

    @pytest.mark.asyncio
    async def test_update_playback_position_no_view_fails(
        self,
        authenticated_client: AsyncClient,
        db_session: AsyncSession,
        other_user: User,
    ):
        """Test updating playback for episode not viewed returns 404."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Episode",
            status="completed",
            is_active=True,
            is_public=True,
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        response = await authenticated_client.patch(
            f"/api/v1/episodes/{episode.episode_id}/playback",
            params={"positionSeconds": 1800},
        )

        assert response.status_code == 404


class TestMarkEpisodeCompletedEndpoint:
    """Tests for POST /api/v1/episodes/{episode_id}/completed"""

    @pytest.fixture
    async def viewed_episode(
        self, authenticated_client: AsyncClient, db_session: AsyncSession, other_user: User
    ) -> Episode:
        """Create an episode that has been viewed."""
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Public Podcast",
            is_public=True,
            status="active",
        )
        db_session.add(podcast)
        await db_session.flush()

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Public Episode",
            status="completed",
            is_active=True,
            is_public=True,
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        # Record a view first
        await authenticated_client.post(f"/api/v1/episodes/{episode.episode_id}/view")

        return episode

    @pytest.mark.asyncio
    async def test_mark_completed(
        self,
        authenticated_client: AsyncClient,
        viewed_episode: Episode,
    ):
        """Test marking episode as completed."""
        response = await authenticated_client.post(
            f"/api/v1/episodes/{viewed_episode.episode_id}/completed"
        )

        assert response.status_code == 200
        assert response.json()["success"] is True


class TestGetContinueWatchingEndpoint:
    """Tests for GET /api/v1/episodes/continue-watching"""

    @pytest.mark.asyncio
    async def test_get_continue_watching_empty(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting continue watching when no episodes in progress."""
        response = await authenticated_client.get("/api/v1/episodes/continue-watching")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []

    @pytest.mark.asyncio
    async def test_get_continue_watching_requires_auth(
        self,
        client: AsyncClient,
    ):
        """Test getting continue watching without auth returns 401."""
        response = await client.get("/api/v1/episodes/continue-watching")

        assert response.status_code == 401


class TestGetViewHistoryEndpoint:
    """Tests for GET /api/v1/episodes/history"""

    @pytest.mark.asyncio
    async def test_get_view_history_empty(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test getting view history when no views exist."""
        response = await authenticated_client.get("/api/v1/episodes/history")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_view_history_requires_auth(
        self,
        client: AsyncClient,
    ):
        """Test getting view history without auth returns 401."""
        response = await client.get("/api/v1/episodes/history")

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_view_history_pagination(
        self,
        authenticated_client: AsyncClient,
    ):
        """Test view history supports pagination."""
        response = await authenticated_client.get(
            "/api/v1/episodes/history",
            params={"page": 1, "perPage": 5},
        )

        assert response.status_code == 200
        data = response.json()
        assert "page" in data
        # The API returns snake_case per_page in the response
        assert "per_page" in data
        assert "pages" in data
