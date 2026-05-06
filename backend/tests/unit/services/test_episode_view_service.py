"""
Unit tests for EpisodeViewService (F083).

Tests episode view and play tracking operations.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.episode_view_service import EpisodeViewService


class TestEpisodeViewService:
    """Tests for EpisodeViewService."""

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
        """Create an EpisodeViewService instance."""
        return EpisodeViewService(mock_db)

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
    async def test_record_view_creates_new_view(self, service, mock_db):
        """Test recording a view creates a new view record."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 20
        mock_episode.is_public = True

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_episode),  # Episode lookup
                self._create_execute_result(scalar_value=None),  # No existing view
            ]
        )

        view = await service.record_view(user_id=10, episode_id=1)

        assert view is not None
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_record_view_updates_existing(self, service, mock_db):
        """Test recording a view updates existing view count."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 20
        mock_episode.is_public = True

        mock_view = MagicMock()
        mock_view.view_count = 5
        mock_view.last_viewed_at = datetime.now(timezone.utc)

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_value=mock_episode),  # Episode lookup
                self._create_execute_result(scalar_value=mock_view),  # Existing view
            ]
        )

        view = await service.record_view(user_id=10, episode_id=1)

        assert mock_view.view_count == 6
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_record_view_fails_for_nonexistent_episode(self, service, mock_db):
        """Test recording view for nonexistent episode raises error."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        with pytest.raises(ValueError, match="Episode not found"):
            await service.record_view(user_id=10, episode_id=999)

    @pytest.mark.asyncio
    async def test_record_play_increments_counts(self, service, mock_db):
        """Test recording a play increments episode and podcast play counts."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 20
        mock_episode.is_public = True

        # record_play does:
        # 1. _get_episode (record_play itself)
        # 2. record_view() which calls:
        #    - _get_episode
        #    - _get_view
        # 3. _atomic_increment_play_counts (2 executes)
        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(
                    scalar_value=mock_episode
                ),  # Episode lookup in record_play
                self._create_execute_result(
                    scalar_value=mock_episode
                ),  # Episode lookup in record_view
                self._create_execute_result(scalar_value=None),  # No existing view in record_view
                MagicMock(),  # Atomic increment episode play count
                MagicMock(),  # Atomic increment podcast play count
            ]
        )

        view = await service.record_play(user_id=10, episode_id=1)

        assert view is not None
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_update_playback_position(self, service, mock_db):
        """Test updating playback position."""
        mock_view = MagicMock()
        mock_view.playback_position_seconds = 0

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_view)
        )

        result = await service.update_playback_position(
            user_id=10, episode_id=1, position_seconds=300
        )

        assert result is True
        assert mock_view.playback_position_seconds == 300
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_update_playback_position_fails_for_no_view(self, service, mock_db):
        """Test updating position when no view exists returns False."""
        mock_db.execute = AsyncMock(return_value=self._create_execute_result(scalar_value=None))

        result = await service.update_playback_position(
            user_id=10, episode_id=999, position_seconds=300
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_mark_completed(self, service, mock_db):
        """Test marking an episode as completed."""
        mock_view = MagicMock()
        mock_view.completed = False

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_view)
        )

        result = await service.mark_completed(user_id=10, episode_id=1)

        assert result is True
        assert mock_view.completed is True
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_get_view_history(self, service, mock_db):
        """Test getting user's episode view history."""
        mock_view = MagicMock()
        mock_view.view_id = 1
        mock_view.episode_id = 10
        mock_view.podcast_id = 20
        mock_view.first_viewed_at = datetime.now(timezone.utc)
        mock_view.last_viewed_at = datetime.now(timezone.utc)
        mock_view.view_count = 1
        mock_view.playback_position_seconds = 120
        mock_view.completed = False
        mock_view.episode = MagicMock()
        mock_view.episode.title = "Test Episode"
        mock_view.episode.episode_number = 1
        mock_view.podcast = MagicMock()
        mock_view.podcast.title = "Test Podcast"

        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(scalar_one=1),  # Count query
                self._create_execute_result(scalars_all=[mock_view]),  # Items query
            ]
        )

        result = await service.get_view_history(user_id=10, page=1, per_page=20)

        assert "items" in result
        assert "total" in result
        assert result["total"] == 1

    @pytest.mark.asyncio
    async def test_get_view_for_episode(self, service, mock_db):
        """Test getting view record for a specific episode."""
        mock_view = MagicMock()
        mock_view.view_id = 1
        mock_view.episode_id = 10
        mock_view.playback_position_seconds = 120

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalar_value=mock_view)
        )

        result = await service.get_view_for_episode(user_id=10, episode_id=10)

        assert result is not None
        assert result.playback_position_seconds == 120

    @pytest.mark.asyncio
    async def test_atomic_play_count_increment(self, service, mock_db):
        """Test that play counts are atomically incremented."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 20
        mock_episode.is_public = True

        # record_play does:
        # 1. _get_episode (record_play itself)
        # 2. record_view() which calls:
        #    - _get_episode
        #    - _get_view
        # 3. _atomic_increment_play_counts (2 executes)
        mock_db.execute = AsyncMock(
            side_effect=[
                self._create_execute_result(
                    scalar_value=mock_episode
                ),  # Episode lookup in record_play
                self._create_execute_result(
                    scalar_value=mock_episode
                ),  # Episode lookup in record_view
                self._create_execute_result(scalar_value=None),  # No existing view
                MagicMock(),  # Atomic increment episode
                MagicMock(),  # Atomic increment podcast
            ]
        )

        await service.record_play(user_id=10, episode_id=1)

        # Verify execute was called 5 times (2 lookups, view lookup, 2x increment)
        assert mock_db.execute.call_count == 5

    @pytest.mark.asyncio
    async def test_get_continue_watching(self, service, mock_db):
        """Test getting continue watching list."""
        mock_view = MagicMock()
        mock_view.episode_id = 10
        mock_view.podcast_id = 20
        mock_view.playback_position_seconds = 120
        mock_view.last_viewed_at = datetime.now(timezone.utc)
        mock_view.episode = MagicMock()
        mock_view.episode.title = "Test Episode"
        mock_view.episode.episode_number = 1
        mock_view.episode.audio_duration_seconds = 600
        mock_view.podcast = MagicMock()
        mock_view.podcast.title = "Test Podcast"
        mock_view.podcast.cover_image = None

        mock_db.execute = AsyncMock(
            return_value=self._create_execute_result(scalars_all=[mock_view])
        )

        result = await service.get_continue_watching(user_id=10, limit=10)

        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["episode_id"] == 10
        assert result[0]["progress_percent"] == 20.0
