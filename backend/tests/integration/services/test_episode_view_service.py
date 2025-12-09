"""
Integration tests for EpisodeViewService (F083).

Tests episode view tracking, play recording, playback position updates,
and view history retrieval.
"""

import pytest
from datetime import datetime, timezone

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user_episode_view import UserEpisodeView
from app.services.episode_view_service import EpisodeViewService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestRecordView:
    """Tests for recording episode views."""

    async def test_record_view_creates_new_record(self, session, test_user, test_episode):
        """Test recording a view creates a new UserEpisodeView."""
        service = EpisodeViewService(session)

        view = await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert view.view_id is not None
        assert view.user_id == test_user.user_id
        assert view.episode_id == test_episode.episode_id
        assert view.podcast_id == test_episode.podcast_id
        assert view.view_count == 1
        assert view.completed is False

    async def test_record_view_increments_existing(self, session, test_user, test_episode):
        """Test recording a view increments existing view count."""
        service = EpisodeViewService(session)

        # First view
        view1 = await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        assert view1.view_count == 1

        # Second view
        view2 = await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        assert view2.view_count == 2
        assert view2.view_id == view1.view_id  # Same record

    async def test_record_view_episode_not_found(self, session, test_user):
        """Test recording view for non-existent episode raises ValueError."""
        service = EpisodeViewService(session)

        with pytest.raises(ValueError, match="Episode not found"):
            await service.record_view(
                user_id=test_user.user_id,
                episode_id=99999
            )

    async def test_record_view_updates_last_viewed_at(self, session, test_user, test_episode):
        """Test recording view updates last_viewed_at timestamp."""
        service = EpisodeViewService(session)

        view1 = await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        first_viewed = view1.last_viewed_at

        # Record another view
        view2 = await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert view2.last_viewed_at >= first_viewed


class TestRecordPlay:
    """Tests for recording episode plays."""

    async def test_record_play_creates_view_and_increments_counts(
        self, session, test_user, test_episode
    ):
        """Test recording play creates view and increments play counts."""
        service = EpisodeViewService(session)

        # Get initial counts
        await session.refresh(test_episode)
        initial_episode_plays = test_episode.play_count or 0

        view = await service.record_play(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert view.view_count == 1

        # Verify episode play count incremented
        await session.refresh(test_episode)
        assert test_episode.play_count == initial_episode_plays + 1

    async def test_record_play_increments_podcast_total(
        self, session, test_user, test_episode, test_podcast
    ):
        """Test recording play increments podcast total_play_count."""
        service = EpisodeViewService(session)

        await session.refresh(test_podcast)
        initial_total = test_podcast.total_play_count or 0

        await service.record_play(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        await session.refresh(test_podcast)
        assert test_podcast.total_play_count == initial_total + 1

    async def test_record_play_episode_not_found(self, session, test_user):
        """Test recording play for non-existent episode raises ValueError."""
        service = EpisodeViewService(session)

        with pytest.raises(ValueError, match="Episode not found"):
            await service.record_play(
                user_id=test_user.user_id,
                episode_id=99999
            )


class TestPlaybackPosition:
    """Tests for playback position tracking."""

    async def test_update_playback_position(self, session, test_user, test_episode):
        """Test updating playback position."""
        service = EpisodeViewService(session)

        # Create view first
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        # Update position
        result = await service.update_playback_position(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id,
            position_seconds=120
        )

        assert result is True

        # Verify position stored
        view = await service.get_view_for_episode(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        assert view.playback_position_seconds == 120

    async def test_update_playback_position_no_view(self, session, test_user, test_episode):
        """Test updating position without existing view returns False."""
        service = EpisodeViewService(session)

        result = await service.update_playback_position(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id,
            position_seconds=60
        )

        assert result is False

    async def test_update_playback_position_multiple_times(
        self, session, test_user, test_episode
    ):
        """Test updating position multiple times."""
        service = EpisodeViewService(session)

        await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        for position in [30, 60, 90, 120]:
            result = await service.update_playback_position(
                user_id=test_user.user_id,
                episode_id=test_episode.episode_id,
                position_seconds=position
            )
            assert result is True

        view = await service.get_view_for_episode(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        assert view.playback_position_seconds == 120


class TestMarkCompleted:
    """Tests for marking episodes as completed."""

    async def test_mark_completed(self, session, test_user, test_episode):
        """Test marking an episode as completed."""
        service = EpisodeViewService(session)

        # Create view first
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        result = await service.mark_completed(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert result is True

        view = await service.get_view_for_episode(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )
        assert view.completed is True

    async def test_mark_completed_no_view(self, session, test_user, test_episode):
        """Test marking completed without existing view returns False."""
        service = EpisodeViewService(session)

        result = await service.mark_completed(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert result is False


class TestViewHistory:
    """Tests for view history retrieval."""

    async def test_get_view_history_empty(self, session, test_user):
        """Test getting view history when empty."""
        service = EpisodeViewService(session)

        result = await service.get_view_history(
            user_id=test_user.user_id
        )

        assert result["items"] == []
        assert result["total"] == 0
        assert result["page"] == 1
        assert result["pages"] == 0

    async def test_get_view_history_with_data(self, session, test_user, factory):
        """Test getting view history with views."""
        service = EpisodeViewService(session)

        # Create multiple episodes and views
        podcast = await factory.create_podcast(session, user=test_user)
        for i in range(3):
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {i}"
            )
            await service.record_view(
                user_id=test_user.user_id,
                episode_id=episode.episode_id
            )

        result = await service.get_view_history(
            user_id=test_user.user_id
        )

        assert result["total"] == 3
        assert len(result["items"]) == 3
        assert result["page"] == 1

    async def test_get_view_history_pagination(self, session, test_user, factory):
        """Test view history pagination."""
        service = EpisodeViewService(session)

        podcast = await factory.create_podcast(session, user=test_user)
        for i in range(5):
            episode = await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {i}"
            )
            await service.record_view(
                user_id=test_user.user_id,
                episode_id=episode.episode_id
            )

        # First page
        result1 = await service.get_view_history(
            user_id=test_user.user_id,
            page=1,
            per_page=2
        )

        assert len(result1["items"]) == 2
        assert result1["total"] == 5
        assert result1["pages"] == 3

        # Second page
        result2 = await service.get_view_history(
            user_id=test_user.user_id,
            page=2,
            per_page=2
        )

        assert len(result2["items"]) == 2


class TestGetViewForEpisode:
    """Tests for getting view for specific episode."""

    async def test_get_view_for_episode_exists(self, session, test_user, test_episode):
        """Test getting existing view record."""
        service = EpisodeViewService(session)

        await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        view = await service.get_view_for_episode(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert view is not None
        assert view.episode_id == test_episode.episode_id

    async def test_get_view_for_episode_not_exists(self, session, test_user, test_episode):
        """Test getting non-existent view record."""
        service = EpisodeViewService(session)

        view = await service.get_view_for_episode(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        assert view is None


class TestContinueWatching:
    """Tests for continue watching functionality."""

    async def test_get_continue_watching_empty(self, session, test_user):
        """Test continue watching when empty."""
        service = EpisodeViewService(session)

        items = await service.get_continue_watching(
            user_id=test_user.user_id
        )

        assert items == []

    async def test_get_continue_watching_in_progress_episodes(
        self, session, test_user, factory
    ):
        """Test getting episodes that are in progress."""
        service = EpisodeViewService(session)

        podcast = await factory.create_podcast(session, user=test_user)
        episode = await factory.create_episode(
            session,
            podcast=podcast,
            audio_duration_seconds=600  # 10 minutes
        )

        # Create view and update position
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=episode.episode_id
        )
        await service.update_playback_position(
            user_id=test_user.user_id,
            episode_id=episode.episode_id,
            position_seconds=300  # 5 minutes in
        )

        items = await service.get_continue_watching(
            user_id=test_user.user_id
        )

        assert len(items) == 1
        assert items[0]["episode_id"] == episode.episode_id
        assert items[0]["playback_position_seconds"] == 300
        assert items[0]["progress_percent"] == 50.0

    async def test_get_continue_watching_excludes_completed(
        self, session, test_user, factory
    ):
        """Test continue watching excludes completed episodes."""
        service = EpisodeViewService(session)

        podcast = await factory.create_podcast(session, user=test_user)

        # Create completed episode
        episode1 = await factory.create_episode(
            session,
            podcast=podcast,
            audio_duration_seconds=600
        )
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=episode1.episode_id
        )
        await service.update_playback_position(
            user_id=test_user.user_id,
            episode_id=episode1.episode_id,
            position_seconds=300
        )
        await service.mark_completed(
            user_id=test_user.user_id,
            episode_id=episode1.episode_id
        )

        # Create in-progress episode
        episode2 = await factory.create_episode(
            session,
            podcast=podcast,
            audio_duration_seconds=600
        )
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=episode2.episode_id
        )
        await service.update_playback_position(
            user_id=test_user.user_id,
            episode_id=episode2.episode_id,
            position_seconds=150
        )

        items = await service.get_continue_watching(
            user_id=test_user.user_id
        )

        assert len(items) == 1
        assert items[0]["episode_id"] == episode2.episode_id

    async def test_get_continue_watching_excludes_zero_position(
        self, session, test_user, test_episode
    ):
        """Test continue watching excludes episodes with position 0."""
        service = EpisodeViewService(session)

        # View only, no position update
        await service.record_view(
            user_id=test_user.user_id,
            episode_id=test_episode.episode_id
        )

        items = await service.get_continue_watching(
            user_id=test_user.user_id
        )

        assert len(items) == 0
