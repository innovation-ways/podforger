"""
Unit tests for PodcastStatsService (F083).

Tests podcast stats retrieval for owners including subscriber count and play counts.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.podcast_stats_service import PodcastStatsService


class TestPodcastStatsService:
    """Tests for PodcastStatsService."""

    @pytest.fixture
    def mock_db(self):
        """Create a mock database session."""
        mock = AsyncMock()
        return mock

    @pytest.fixture
    def service(self, mock_db):
        """Create a PodcastStatsService instance."""
        return PodcastStatsService(mock_db)

    def _create_execute_result(
        self, scalar_value=None, scalar_one=None, scalars_all=None, all_rows=None
    ):
        """Helper to create mock execute result."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = scalar_value
        if scalar_one is not None:
            mock_result.scalar_one.return_value = scalar_one
        if scalars_all is not None:
            mock_result.scalars.return_value.all.return_value = scalars_all
        if all_rows is not None:
            mock_result.all.return_value = all_rows
        return mock_result

    @pytest.mark.asyncio
    async def test_get_podcast_stats_returns_stats(self, service, mock_db):
        """Test getting podcast stats returns all metrics."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 10
        mock_podcast.subscriber_count = 500
        mock_podcast.total_play_count = 10000

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalar_one=50),  # Episode count
            ]
        )

        result = await service.get_podcast_stats(podcast_id=1, user_id=10)

        assert result["podcast_id"] == 1
        assert result["subscriber_count"] == 500
        assert result["total_play_count"] == 10000
        assert result["episode_count"] == 50
        assert result["average_plays_per_episode"] == 200.0

    @pytest.mark.asyncio
    async def test_get_podcast_stats_fails_for_nonexistent(self, service, mock_db):
        """Test getting stats for nonexistent podcast raises error."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        with pytest.raises(ValueError, match="Podcast not found"):
            await service.get_podcast_stats(podcast_id=999, user_id=10)

    @pytest.mark.asyncio
    async def test_get_podcast_stats_fails_for_non_owner(self, service, mock_db):
        """Test getting stats for podcast you don't own raises error."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 99  # Different owner

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_podcast)
        )

        with pytest.raises(ValueError, match="Access denied"):
            await service.get_podcast_stats(podcast_id=1, user_id=10)

    @pytest.mark.asyncio
    async def test_get_podcast_stats_handles_zero_episodes(self, service, mock_db):
        """Test stats calculation handles zero episodes correctly."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 10
        mock_podcast.subscriber_count = 100
        mock_podcast.total_play_count = 0

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalar_one=0),  # Episode count
            ]
        )

        result = await service.get_podcast_stats(podcast_id=1, user_id=10)

        assert result["episode_count"] == 0
        assert result["average_plays_per_episode"] == 0.0

    @pytest.mark.asyncio
    async def test_get_my_public_podcasts_stats(self, service, mock_db):
        """Test getting stats for all public podcasts owned by user."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.title = "My Public Podcast"
        mock_podcast.subscriber_count = 100
        mock_podcast.total_play_count = 5000

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalars_all=[mock_podcast])
        )

        result = await service.get_my_public_podcasts_stats(user_id=10)

        assert "items" in result
        assert "total_subscribers" in result
        assert "total_plays" in result
        assert len(result["items"]) == 1
        assert result["total_subscribers"] == 100
        assert result["total_plays"] == 5000

    @pytest.mark.asyncio
    async def test_get_my_public_podcasts_stats_empty(self, service, mock_db):
        """Test getting stats when user has no public podcasts."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalars_all=[]))

        result = await service.get_my_public_podcasts_stats(user_id=10)

        assert result["items"] == []
        assert result["total_subscribers"] == 0
        assert result["total_plays"] == 0

    @pytest.mark.asyncio
    async def test_get_my_public_podcasts_stats_counts_only_public_episodes(self, service, mock_db):
        """Test that episode count only includes public episodes.

        Regression test: Previously, the episode count included all completed episodes
        regardless of is_public status. Now it should only count episodes where
        status='completed', is_active=True, AND is_public=True.
        """
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.title = "My Public Podcast"
        mock_podcast.subscriber_count = 100
        mock_podcast.total_play_count = 5000

        # First call returns podcast list, second call returns episode count (3 public episodes)
        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalars_all=[mock_podcast]),  # Podcast list
                self._create_execute_result(scalar_one=3),  # Episode count (only public)
            ]
        )

        result = await service.get_my_public_podcasts_stats(user_id=10)

        # Verify the result contains the correct episode count
        assert len(result["items"]) == 1
        assert result["items"][0]["episode_count"] == 3

        # Verify two DB calls were made (podcast list + episode count per podcast)
        assert mock_db.execute.call_count == 2

    @pytest.mark.asyncio
    async def test_get_episode_stats(self, service, mock_db):
        """Test getting stats for all episodes in a podcast."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 10

        mock_episode = MagicMock()
        mock_episode.episode_id = 100
        mock_episode.episode_number = 1
        mock_episode.title = "Episode 1"
        mock_episode.play_count = 250
        mock_episode.public_published_date = datetime.now(timezone.utc)

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalars_all=[mock_episode]),  # Episodes
            ]
        )

        result = await service.get_episode_stats(podcast_id=1, user_id=10)

        assert "episodes" in result
        assert len(result["episodes"]) == 1
        assert result["episodes"][0]["play_count"] == 250

    @pytest.mark.asyncio
    async def test_get_subscriber_growth(self, service, mock_db):
        """Test getting subscriber growth over time."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 10

        # Create a mock row with named attributes (date and count)
        mock_row = MagicMock()
        mock_row.date = datetime(2024, 1, 15, tzinfo=timezone.utc).date()
        mock_row.count = 10

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(all_rows=[mock_row]),  # Growth data
            ]
        )

        result = await service.get_subscriber_growth(podcast_id=1, user_id=10, days=30)

        assert "data" in result
        assert len(result["data"]) == 1
        assert result["data"][0]["new_subscribers"] == 10

    @pytest.mark.asyncio
    async def test_get_top_episodes(self, service, mock_db):
        """Test getting top episodes by play count."""
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 1
        mock_podcast.user_id = 10

        mock_episode = MagicMock()
        mock_episode.episode_id = 100
        mock_episode.episode_number = 1
        mock_episode.title = "Popular Episode"
        mock_episode.play_count = 1000
        mock_episode.public_published_date = datetime.now(timezone.utc)

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_podcast),  # Podcast lookup
                self._create_execute_result(scalars_all=[mock_episode]),  # Top episodes
            ]
        )

        result = await service.get_top_episodes(podcast_id=1, user_id=10, limit=10)

        assert "episodes" in result
        assert len(result["episodes"]) == 1
        assert result["episodes"][0]["play_count"] == 1000
