"""
Integration tests for PodcastStatsService.

Tests podcast statistics retrieval with real database.
"""

import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.podcast_stats_service import PodcastStatsService
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.user_podcast_subscription import UserPodcastSubscription

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestPodcastStatsService:
    """Tests for PodcastStatsService."""

    @pytest.fixture
    def stats_service(self, session: AsyncSession) -> PodcastStatsService:
        """Create PodcastStatsService with database session."""
        return PodcastStatsService(session)

    @pytest.fixture
    async def owner_user(self, session: AsyncSession, factory) -> dict:
        """Create a user who will own podcasts."""
        user = await factory.create_user(session, email="owner@example.com")
        return {"id": user.user_id, "email": user.email}

    @pytest.fixture
    async def other_user(self, session: AsyncSession, factory) -> dict:
        """Create another user (non-owner)."""
        user = await factory.create_user(session, email="other@example.com")
        return {"id": user.user_id, "email": user.email}

    @pytest.fixture
    async def public_podcast(
        self, session: AsyncSession, owner_user: dict
    ) -> Podcast:
        """Create a public podcast with stats."""
        podcast = Podcast(
            user_id=owner_user["id"],
            title="My Public Podcast",
            description="A test podcast",
            is_public=True,
            is_active=True,
            subscriber_count=50,
            total_play_count=500,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)
        return podcast

    @pytest.fixture
    async def private_podcast(
        self, session: AsyncSession, owner_user: dict
    ) -> Podcast:
        """Create a private podcast."""
        podcast = Podcast(
            user_id=owner_user["id"],
            title="My Private Podcast",
            description="A private test podcast",
            is_public=False,
            is_active=True,
            subscriber_count=0,
            total_play_count=100,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)
        return podcast

    @pytest.fixture
    async def episodes_for_podcast(
        self, session: AsyncSession, public_podcast: Podcast
    ) -> list[Episode]:
        """Create episodes for the public podcast."""
        episodes = []
        for i in range(5):
            episode = Episode(
                podcast_id=public_podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                is_active=True,
                is_public=True,  # Required when published_at is set
                play_count=(i + 1) * 100,  # 100, 200, 300, 400, 500
                published_at=datetime.now(timezone.utc) - timedelta(days=5 - i),
                audio_duration_seconds=1800 + (i * 60),  # 30, 31, 32, 33, 34 min
            )
            session.add(episode)
            episodes.append(episode)
        await session.commit()
        for e in episodes:
            await session.refresh(e)
        return episodes

    @pytest.fixture
    async def subscriptions_for_podcast(
        self, session: AsyncSession, public_podcast: Podcast, factory
    ) -> list[UserPodcastSubscription]:
        """Create subscriptions for the public podcast over the last 30 days."""
        subscriptions = []
        # Create 10 subscribers over the last 30 days
        for i in range(10):
            user = await factory.create_user(session, email=f"subscriber{i}@example.com")
            subscription = UserPodcastSubscription(
                user_id=user.user_id,
                podcast_id=public_podcast.podcast_id,
                subscribed_at=datetime.now(timezone.utc) - timedelta(days=i * 3),
            )
            session.add(subscription)
            subscriptions.append(subscription)
        await session.commit()
        return subscriptions

    # =========================================================================
    # get_podcast_stats Tests
    # =========================================================================

    async def test_get_podcast_stats_success(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        episodes_for_podcast: list[Episode],
        owner_user: dict,
    ):
        """Test getting podcast stats as owner."""
        stats = await stats_service.get_podcast_stats(
            public_podcast.podcast_id, owner_user["id"]
        )

        assert stats["podcast_id"] == public_podcast.podcast_id
        assert stats["subscriber_count"] == 50
        assert stats["total_play_count"] == 500
        assert stats["episode_count"] == 5
        # 500 plays / 5 episodes = 100 average
        assert stats["average_plays_per_episode"] == 100.0

    async def test_get_podcast_stats_no_episodes(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test stats calculation when podcast has no completed episodes."""
        # Create podcast with no episodes
        podcast = Podcast(
            user_id=owner_user["id"],
            title="Empty Podcast",
            description="No episodes",
            is_public=True,
            is_active=True,
            subscriber_count=10,
            total_play_count=0,
        )
        session.add(podcast)
        await session.commit()

        stats = await stats_service.get_podcast_stats(
            podcast.podcast_id, owner_user["id"]
        )

        assert stats["episode_count"] == 0
        assert stats["average_plays_per_episode"] == 0.0

    async def test_get_podcast_stats_not_owner(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        other_user: dict,
    ):
        """Test stats access denied for non-owner."""
        with pytest.raises(ValueError, match="Access denied"):
            await stats_service.get_podcast_stats(
                public_podcast.podcast_id, other_user["id"]
            )

    async def test_get_podcast_stats_not_found(
        self,
        stats_service: PodcastStatsService,
        owner_user: dict,
    ):
        """Test stats for non-existent podcast."""
        with pytest.raises(ValueError, match="Podcast not found"):
            await stats_service.get_podcast_stats(999999, owner_user["id"])

    async def test_get_podcast_stats_excludes_draft_episodes(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        public_podcast: Podcast,
        owner_user: dict,
    ):
        """Test that draft/pending episodes are not counted."""
        # Create one completed and one pending episode
        completed = Episode(
            podcast_id=public_podcast.podcast_id,
            episode_number=1,
            title="Completed Episode",
            status="completed",
            is_active=True,
            play_count=100,
        )
        pending = Episode(
            podcast_id=public_podcast.podcast_id,
            episode_number=2,
            title="Pending Episode",
            status="pending",
            is_active=True,
            play_count=0,
        )
        session.add_all([completed, pending])
        await session.commit()

        stats = await stats_service.get_podcast_stats(
            public_podcast.podcast_id, owner_user["id"]
        )

        # Should only count the completed episode
        assert stats["episode_count"] == 1

    # =========================================================================
    # get_my_public_podcasts_stats Tests
    # =========================================================================

    async def test_get_my_public_podcasts_stats_success(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        private_podcast: Podcast,
        episodes_for_podcast: list[Episode],
        owner_user: dict,
    ):
        """Test getting aggregate stats for all public podcasts."""
        stats = await stats_service.get_my_public_podcasts_stats(owner_user["id"])

        # Should only include public podcast
        assert len(stats["items"]) == 1
        assert stats["items"][0]["podcast_id"] == public_podcast.podcast_id
        assert stats["items"][0]["title"] == "My Public Podcast"
        assert stats["items"][0]["subscriber_count"] == 50
        assert stats["items"][0]["episode_count"] == 5
        assert stats["total_subscribers"] == 50
        assert stats["total_plays"] == 500

    async def test_get_my_public_podcasts_stats_multiple_podcasts(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test aggregate stats with multiple public podcasts."""
        # Create two public podcasts
        podcast1 = Podcast(
            user_id=owner_user["id"],
            title="Podcast One",
            is_public=True,
            is_active=True,
            subscriber_count=30,
            total_play_count=300,
        )
        podcast2 = Podcast(
            user_id=owner_user["id"],
            title="Podcast Two",
            is_public=True,
            is_active=True,
            subscriber_count=70,
            total_play_count=700,
        )
        session.add_all([podcast1, podcast2])
        await session.commit()

        stats = await stats_service.get_my_public_podcasts_stats(owner_user["id"])

        assert len(stats["items"]) == 2
        assert stats["total_subscribers"] == 100  # 30 + 70
        assert stats["total_plays"] == 1000  # 300 + 700
        # Should be ordered by subscriber count desc
        assert stats["items"][0]["subscriber_count"] >= stats["items"][1]["subscriber_count"]

    async def test_get_my_public_podcasts_stats_no_podcasts(
        self,
        stats_service: PodcastStatsService,
        other_user: dict,
    ):
        """Test stats when user has no public podcasts."""
        stats = await stats_service.get_my_public_podcasts_stats(other_user["id"])

        assert stats["items"] == []
        assert stats["total_subscribers"] == 0
        assert stats["total_plays"] == 0

    async def test_get_my_public_podcasts_stats_excludes_inactive(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test that inactive podcasts are excluded."""
        # Create active and inactive public podcasts
        active = Podcast(
            user_id=owner_user["id"],
            title="Active Podcast",
            is_public=True,
            is_active=True,
            subscriber_count=50,
            total_play_count=500,
        )
        inactive = Podcast(
            user_id=owner_user["id"],
            title="Inactive Podcast",
            is_public=True,
            is_active=False,
            subscriber_count=100,
            total_play_count=1000,
        )
        session.add_all([active, inactive])
        await session.commit()

        stats = await stats_service.get_my_public_podcasts_stats(owner_user["id"])

        # Should only include active podcast
        assert len(stats["items"]) == 1
        assert stats["items"][0]["title"] == "Active Podcast"
        assert stats["total_subscribers"] == 50

    async def test_get_my_public_podcasts_stats_counts_only_public_episodes(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test that episode count only includes public episodes.

        Regression test: Previously, get_my_public_podcasts_stats counted all
        completed episodes regardless of is_public status. This test verifies
        that only episodes with is_public=True are counted.
        """
        # Create a public podcast
        podcast = Podcast(
            user_id=owner_user["id"],
            title="Innovation Ways Podcast",
            is_public=True,
            is_active=True,
            subscriber_count=100,
            total_play_count=5000,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create 9 completed episodes: 3 public, 6 private
        for i in range(9):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                is_active=True,
                is_public=(i < 3),  # Only first 3 episodes are public
                play_count=100,
            )
            session.add(episode)
        await session.commit()

        # Get stats
        stats = await stats_service.get_my_public_podcasts_stats(owner_user["id"])

        # Verify: episode_count should be 3 (only public episodes), not 9
        assert len(stats["items"]) == 1
        assert stats["items"][0]["title"] == "Innovation Ways Podcast"
        assert stats["items"][0]["episode_count"] == 3  # NOT 9

    # =========================================================================
    # get_episode_stats Tests
    # =========================================================================

    async def test_get_episode_stats_success(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        episodes_for_podcast: list[Episode],
        owner_user: dict,
    ):
        """Test getting episode stats for a podcast."""
        stats = await stats_service.get_episode_stats(
            public_podcast.podcast_id, owner_user["id"]
        )

        assert stats["podcast_id"] == public_podcast.podcast_id
        assert len(stats["episodes"]) == 5
        # Should be ordered by episode number desc
        assert stats["episodes"][0]["episode_number"] > stats["episodes"][-1]["episode_number"]
        # Check episode fields
        episode = stats["episodes"][0]
        assert "episode_id" in episode
        assert "title" in episode
        assert "play_count" in episode
        assert "published_at" in episode
        assert "audio_duration_seconds" in episode

    async def test_get_episode_stats_empty(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test episode stats for podcast with no episodes."""
        podcast = Podcast(
            user_id=owner_user["id"],
            title="Empty Podcast",
            is_public=True,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()

        stats = await stats_service.get_episode_stats(
            podcast.podcast_id, owner_user["id"]
        )

        assert stats["episodes"] == []

    async def test_get_episode_stats_not_owner(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        other_user: dict,
    ):
        """Test episode stats access denied for non-owner."""
        with pytest.raises(ValueError, match="Access denied"):
            await stats_service.get_episode_stats(
                public_podcast.podcast_id, other_user["id"]
            )

    # =========================================================================
    # get_subscriber_growth Tests
    # =========================================================================

    async def test_get_subscriber_growth_success(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        subscriptions_for_podcast: list[UserPodcastSubscription],
        owner_user: dict,
    ):
        """Test getting subscriber growth data."""
        growth = await stats_service.get_subscriber_growth(
            public_podcast.podcast_id, owner_user["id"], days=30
        )

        assert growth["podcast_id"] == public_podcast.podcast_id
        assert growth["days"] == 30
        assert "start_date" in growth
        assert "end_date" in growth
        assert "data" in growth
        # Should have data points for dates with subscriptions
        assert len(growth["data"]) > 0
        for point in growth["data"]:
            assert "date" in point
            assert "new_subscribers" in point
            assert point["new_subscribers"] > 0

    async def test_get_subscriber_growth_custom_days(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        subscriptions_for_podcast: list[UserPodcastSubscription],
        owner_user: dict,
    ):
        """Test subscriber growth with custom day range."""
        # Only look back 7 days - should get fewer subscriptions
        growth = await stats_service.get_subscriber_growth(
            public_podcast.podcast_id, owner_user["id"], days=7
        )

        assert growth["days"] == 7
        # Data should be limited to 7-day range

    async def test_get_subscriber_growth_no_subscriptions(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        owner_user: dict,
    ):
        """Test growth data when no subscriptions exist."""
        growth = await stats_service.get_subscriber_growth(
            public_podcast.podcast_id, owner_user["id"], days=30
        )

        assert growth["data"] == []

    async def test_get_subscriber_growth_not_owner(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        other_user: dict,
    ):
        """Test growth data access denied for non-owner."""
        with pytest.raises(ValueError, match="Access denied"):
            await stats_service.get_subscriber_growth(
                public_podcast.podcast_id, other_user["id"]
            )

    # =========================================================================
    # get_top_episodes Tests
    # =========================================================================

    async def test_get_top_episodes_success(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        episodes_for_podcast: list[Episode],
        owner_user: dict,
    ):
        """Test getting top episodes by play count."""
        top = await stats_service.get_top_episodes(
            public_podcast.podcast_id, owner_user["id"], limit=3
        )

        assert top["podcast_id"] == public_podcast.podcast_id
        assert len(top["episodes"]) == 3
        # Should be ordered by play count desc
        assert top["episodes"][0]["play_count"] >= top["episodes"][1]["play_count"]
        assert top["episodes"][1]["play_count"] >= top["episodes"][2]["play_count"]

    async def test_get_top_episodes_default_limit(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        episodes_for_podcast: list[Episode],
        owner_user: dict,
    ):
        """Test top episodes uses default limit of 10."""
        top = await stats_service.get_top_episodes(
            public_podcast.podcast_id, owner_user["id"]
        )

        # We only have 5 episodes, should return all
        assert len(top["episodes"]) == 5

    async def test_get_top_episodes_empty(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test top episodes for podcast with no episodes."""
        podcast = Podcast(
            user_id=owner_user["id"],
            title="Empty Podcast",
            is_public=True,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()

        top = await stats_service.get_top_episodes(
            podcast.podcast_id, owner_user["id"]
        )

        assert top["episodes"] == []

    async def test_get_top_episodes_not_owner(
        self,
        stats_service: PodcastStatsService,
        public_podcast: Podcast,
        other_user: dict,
    ):
        """Test top episodes access denied for non-owner."""
        with pytest.raises(ValueError, match="Access denied"):
            await stats_service.get_top_episodes(
                public_podcast.podcast_id, other_user["id"]
            )

    async def test_get_top_episodes_excludes_inactive(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        public_podcast: Podcast,
        owner_user: dict,
    ):
        """Test that inactive episodes are excluded from top list."""
        # Create active and inactive episodes
        active = Episode(
            podcast_id=public_podcast.podcast_id,
            episode_number=1,
            title="Active Episode",
            status="completed",
            is_active=True,
            play_count=1000,
        )
        inactive = Episode(
            podcast_id=public_podcast.podcast_id,
            episode_number=2,
            title="Inactive Episode",
            status="completed",
            is_active=False,
            play_count=5000,  # Higher play count but inactive
        )
        session.add_all([active, inactive])
        await session.commit()

        top = await stats_service.get_top_episodes(
            public_podcast.podcast_id, owner_user["id"]
        )

        # Should only include active episode
        assert len(top["episodes"]) == 1
        assert top["episodes"][0]["title"] == "Active Episode"

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_private_podcast_stats_work_for_owner(
        self,
        stats_service: PodcastStatsService,
        private_podcast: Podcast,
        owner_user: dict,
    ):
        """Test that owner can see stats for private podcasts."""
        stats = await stats_service.get_podcast_stats(
            private_podcast.podcast_id, owner_user["id"]
        )

        assert stats["podcast_id"] == private_podcast.podcast_id
        assert stats["total_play_count"] == 100

    async def test_episode_with_zero_plays(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        public_podcast: Podcast,
        owner_user: dict,
    ):
        """Test episode stats include episodes with zero plays."""
        episode = Episode(
            podcast_id=public_podcast.podcast_id,
            episode_number=1,
            title="Unpopular Episode",
            status="completed",
            is_active=True,
            play_count=0,
        )
        session.add(episode)
        await session.commit()

        stats = await stats_service.get_episode_stats(
            public_podcast.podcast_id, owner_user["id"]
        )

        assert len(stats["episodes"]) == 1
        assert stats["episodes"][0]["play_count"] == 0

    async def test_stats_with_large_numbers(
        self,
        stats_service: PodcastStatsService,
        session: AsyncSession,
        owner_user: dict,
    ):
        """Test stats handle large play counts correctly."""
        podcast = Podcast(
            user_id=owner_user["id"],
            title="Popular Podcast",
            is_public=True,
            is_active=True,
            subscriber_count=1000000,  # 1 million
            total_play_count=500000000,  # 500 million
        )
        session.add(podcast)
        await session.commit()

        # Create episode with large play count
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Viral Episode",
            status="completed",
            is_active=True,
            play_count=100000000,  # 100 million
        )
        session.add(episode)
        await session.commit()

        stats = await stats_service.get_podcast_stats(
            podcast.podcast_id, owner_user["id"]
        )

        assert stats["subscriber_count"] == 1000000
        assert stats["total_play_count"] == 500000000
        assert stats["average_plays_per_episode"] == 500000000.0

