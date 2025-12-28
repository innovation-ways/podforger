"""
Unit tests for Episode Service.

Tests episode lifecycle management, state transitions, and article associations.
"""

from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

import pytest

from app.services.episode_service import EpisodeService
from app.services.episode_state_machine import EpisodeStatus, InvalidTransitionError


class TestEpisodeServiceInit:
    """Tests for EpisodeService initialization."""

    def test_init_creates_dependencies(self):
        """Test initialization creates required dependencies."""
        mock_session = AsyncMock()

        with (
            patch("app.services.episode_service.EpisodeStateMachine") as mock_state_machine,
            patch("app.services.episode_service.ArticleSelectionService") as mock_article_service,
            patch("app.services.episode_service.create_storage_service") as mock_storage,
        ):
            service = EpisodeService(mock_session)

            assert service.session == mock_session
            mock_state_machine.assert_called_once()
            mock_article_service.assert_called_once_with(mock_session)
            mock_storage.assert_called_once()


class TestConvertAudioPath:
    """Tests for audio path conversion."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service") as mock_storage,
        ):
            mock_storage.return_value.generate_public_url.return_value = (
                "http://example.com/audio.mp3"
            )
            service = EpisodeService(mock_session)
            return service

    def test_convert_audio_path_none(self, service):
        """Test converting None audio path."""
        result = service._convert_audio_path_to_url(None)
        assert result is None

    def test_convert_audio_path_file_uri(self, service):
        """Test converting file:// URI to HTTP URL."""
        result = service._convert_audio_path_to_url("file:///output/audio.mp3")
        assert result == "http://example.com/audio.mp3"

    def test_convert_audio_path_absolute(self, service):
        """Test converting absolute path to HTTP URL."""
        result = service._convert_audio_path_to_url("/output/audio.mp3")
        assert result == "http://example.com/audio.mp3"

    def test_convert_audio_path_http_unchanged(self, service):
        """Test HTTP URLs are returned unchanged."""
        http_url = "http://cdn.example.com/audio.mp3"
        result = service._convert_audio_path_to_url(http_url)
        assert result == http_url


class TestCreateEpisode:
    """Tests for episode creation."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_create_episode_success(self, service):
        """Test successful episode creation."""
        service._get_next_episode_number = AsyncMock(return_value=5)

        mock_episode = MagicMock()
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.episode_number = 5
        mock_episode.status = "pending"

        service.session.add = MagicMock()
        service.session.commit = AsyncMock()
        service.session.refresh = AsyncMock()

        # Mock the Episode class
        with patch("app.services.episode_service.Episode") as MockEpisode:
            MockEpisode.return_value = mock_episode

            result = await service.create_episode(
                podcast_id=1, title="Test Episode", description="Test description"
            )

            assert result == mock_episode
            service.session.add.assert_called_once()
            service.session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_episode_increments_episode_number(self, service):
        """Test episode number is auto-incremented."""
        service._get_next_episode_number = AsyncMock(return_value=10)
        service.session.add = MagicMock()
        service.session.commit = AsyncMock()
        service.session.refresh = AsyncMock()

        with patch("app.services.episode_service.Episode") as MockEpisode:
            mock_episode = MagicMock()
            MockEpisode.return_value = mock_episode

            await service.create_episode(podcast_id=1)

            # Verify Episode was created with correct episode_number
            MockEpisode.assert_called_once()
            call_kwargs = MockEpisode.call_args.kwargs
            assert call_kwargs["episode_number"] == 10


class TestGetNextEpisodeNumber:
    """Tests for getting next episode number."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked session."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_get_next_episode_number_first_episode(self, service):
        """Test getting episode number when no episodes exist."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_next_episode_number(podcast_id=1)

        assert result == 1

    @pytest.mark.asyncio
    async def test_get_next_episode_number_increments(self, service):
        """Test episode number increments from existing max."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service._get_next_episode_number(podcast_id=1)

        assert result == 6


class TestTransitionState:
    """Tests for episode state transitions."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine") as MockStateMachine,
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            service.state_machine = MagicMock()
            return service

    @pytest.mark.asyncio
    async def test_transition_state_success(self, service):
        """Test successful state transition."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "pending"
        mock_episode.podcast_id = 1

        service.session.get = AsyncMock(return_value=mock_episode)
        service.session.commit = AsyncMock()
        service.session.refresh = AsyncMock()
        service.state_machine.transition = MagicMock()

        with patch("app.services.episode_service.langfuse_client") as mock_langfuse:
            mock_langfuse.log_state_transition.return_value = "trace-123"

            result = await service.transition_state(episode_id=1, new_state="processing")

            assert mock_episode.status == "processing"
            service.state_machine.transition.assert_called_once_with("pending", "processing")

    @pytest.mark.asyncio
    async def test_transition_state_episode_not_found(self, service):
        """Test transition fails when episode not found."""
        service.session.get = AsyncMock(return_value=None)

        with pytest.raises(ValueError) as exc_info:
            await service.transition_state(episode_id=999, new_state="processing")

        assert "Episode 999 not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_transition_state_invalid_transition(self, service):
        """Test invalid state transition is rejected."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.podcast_id = 1

        service.session.get = AsyncMock(return_value=mock_episode)
        service.state_machine.transition.side_effect = InvalidTransitionError(
            "Cannot transition from completed to pending"
        )

        with patch("app.services.episode_service.langfuse_client"):
            with pytest.raises(InvalidTransitionError):
                await service.transition_state(episode_id=1, new_state="pending")

    @pytest.mark.asyncio
    async def test_transition_to_completed_sets_completed_date(self, service):
        """Test transitioning to completed sets completed_date."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "generating_audio"
        mock_episode.podcast_id = 1
        mock_episode.completed_date = None

        service.session.get = AsyncMock(return_value=mock_episode)
        service.session.commit = AsyncMock()
        service.session.refresh = AsyncMock()
        service.state_machine.transition = MagicMock()

        with patch("app.services.episode_service.langfuse_client"):
            await service.transition_state(episode_id=1, new_state="completed")

        assert mock_episode.completed_date is not None


class TestCanTransitionTo:
    """Tests for checking if transition is allowed."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            service.state_machine = MagicMock()
            return service

    @pytest.mark.asyncio
    async def test_can_transition_to_true(self, service):
        """Test returns True when transition is allowed."""
        mock_episode = MagicMock()
        mock_episode.status = "pending"

        service.session.get = AsyncMock(return_value=mock_episode)
        service.state_machine.can_transition.return_value = True

        result = await service.can_transition_to(episode_id=1, new_state="processing")

        assert result is True

    @pytest.mark.asyncio
    async def test_can_transition_to_false(self, service):
        """Test returns False when transition is not allowed."""
        mock_episode = MagicMock()
        mock_episode.status = "completed"

        service.session.get = AsyncMock(return_value=mock_episode)
        service.state_machine.can_transition.return_value = False

        result = await service.can_transition_to(episode_id=1, new_state="pending")

        assert result is False

    @pytest.mark.asyncio
    async def test_can_transition_to_episode_not_found(self, service):
        """Test returns False when episode not found."""
        service.session.get = AsyncMock(return_value=None)

        result = await service.can_transition_to(episode_id=999, new_state="processing")

        assert result is False


class TestGetAllowedTransitions:
    """Tests for getting allowed state transitions."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            service.state_machine = MagicMock()
            return service

    @pytest.mark.asyncio
    async def test_get_allowed_transitions(self, service):
        """Test getting allowed transitions for episode."""
        mock_episode = MagicMock()
        mock_episode.status = "pending"

        service.session.get = AsyncMock(return_value=mock_episode)
        service.state_machine.get_allowed_transitions.return_value = ["processing", "failed"]

        result = await service.get_allowed_transitions(episode_id=1)

        assert result == ["processing", "failed"]

    @pytest.mark.asyncio
    async def test_get_allowed_transitions_episode_not_found(self, service):
        """Test returns empty list when episode not found."""
        service.session.get = AsyncMock(return_value=None)

        result = await service.get_allowed_transitions(episode_id=999)

        assert result == []


class TestGetEpisodeStatus:
    """Tests for getting episode status."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_get_episode_status(self, service):
        """Test getting episode status."""
        mock_episode = MagicMock()
        mock_episode.status = "processing"

        service.session.get = AsyncMock(return_value=mock_episode)

        result = await service.get_episode_status(episode_id=1)

        assert result == "processing"

    @pytest.mark.asyncio
    async def test_get_episode_status_not_found(self, service):
        """Test returns None when episode not found."""
        service.session.get = AsyncMock(return_value=None)

        result = await service.get_episode_status(episode_id=999)

        assert result is None


class TestRetryEpisode:
    """Tests for retrying failed episodes."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_retry_episode_success(self, service):
        """Test successfully retrying failed episode."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "failed"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        service.session.execute = AsyncMock(return_value=mock_result)
        service.session.commit = AsyncMock()

        result = await service.retry_episode(episode_id=1)

        assert result["episode_id"] == 1
        assert mock_episode.status == "pending"

    @pytest.mark.asyncio
    async def test_retry_episode_not_found(self, service):
        """Test retry fails when episode not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError) as exc_info:
            await service.retry_episode(episode_id=999)

        assert "Episode 999 not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_retry_episode_not_failed(self, service):
        """Test retry fails when episode is not in failed state."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        service.session.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError) as exc_info:
            await service.retry_episode(episode_id=1)

        assert "Only failed episodes can be retried" in str(exc_info.value)


class TestDeleteEpisode:
    """Tests for episode deletion (soft delete)."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_delete_episode_soft_delete(self, service):
        """Test episode is soft deleted."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_active = True
        mock_episode.archived_at = None

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        service.session.execute = AsyncMock(return_value=mock_result)
        service.session.flush = AsyncMock()
        service.session.commit = AsyncMock()

        await service.delete_episode(episode_id=1)

        assert mock_episode.is_active is False
        assert mock_episode.archived_at is not None

    @pytest.mark.asyncio
    async def test_delete_episode_not_found(self, service):
        """Test delete fails when episode not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError) as exc_info:
            await service.delete_episode(episode_id=999)

        assert "Episode 999 not found" in str(exc_info.value)


class TestCheckPodcastAccess:
    """Tests for podcast access checking."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_check_podcast_access_owner(self, service):
        """Test owner has access."""
        mock_user_podcast = MagicMock()
        mock_user_podcast.role = "owner"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_podcast_access(user_id=1, podcast_id=1, required_role="viewer")

        assert result is True

    @pytest.mark.asyncio
    async def test_check_podcast_access_insufficient_role(self, service):
        """Test viewer cannot access owner-only resources."""
        mock_user_podcast = MagicMock()
        mock_user_podcast.role = "viewer"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user_podcast
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_podcast_access(user_id=1, podcast_id=1, required_role="owner")

        assert result is False

    @pytest.mark.asyncio
    async def test_check_podcast_access_no_relationship(self, service):
        """Test no access when no user-podcast relationship."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_podcast_access(user_id=1, podcast_id=1, required_role="viewer")

        assert result is False


class TestCheckEpisodeAccess:
    """Tests for episode access checking (F025)."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_check_episode_access_public_episode(self, service):
        """Test any authenticated user can access public episode."""
        mock_episode = MagicMock()
        mock_episode.is_public = True

        mock_result = MagicMock()
        mock_result.one_or_none.return_value = (mock_episode, 999)  # Different owner
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_episode_access(user_id=1, episode_id=1)

        assert result is True

    @pytest.mark.asyncio
    async def test_check_episode_access_private_episode_owner(self, service):
        """Test owner can access private episode."""
        mock_episode = MagicMock()
        mock_episode.is_public = False

        mock_result = MagicMock()
        mock_result.one_or_none.return_value = (mock_episode, 1)  # Same as user_id
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_episode_access(user_id=1, episode_id=1)

        assert result is True

    @pytest.mark.asyncio
    async def test_check_episode_access_private_episode_non_owner(self, service):
        """Test non-owner cannot access private episode."""
        mock_episode = MagicMock()
        mock_episode.is_public = False

        mock_result = MagicMock()
        mock_result.one_or_none.return_value = (mock_episode, 999)  # Different owner
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_episode_access(user_id=1, episode_id=1)

        assert result is False

    @pytest.mark.asyncio
    async def test_check_episode_access_not_found(self, service):
        """Test returns False when episode not found."""
        mock_result = MagicMock()
        mock_result.one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.check_episode_access(user_id=1, episode_id=999)

        assert result is False


class TestValidateEpisodePodcast:
    """Tests for episode-podcast validation."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_validate_episode_podcast_valid(self, service):
        """Test validation passes when episode belongs to podcast."""
        mock_episode = MagicMock()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.validate_episode_podcast(episode_id=1, podcast_id=1)

        assert result is True

    @pytest.mark.asyncio
    async def test_validate_episode_podcast_invalid(self, service):
        """Test validation fails when episode doesn't belong to podcast."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        result = await service.validate_episode_podcast(episode_id=1, podcast_id=999)

        assert result is False


class TestGenerateShareToken:
    """Tests for share token generation (F058)."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_generate_share_token_success(self, service):
        """Test successful share token generation."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        service.session.execute = AsyncMock(return_value=mock_result)

        with patch.dict("os.environ", {"SECRET_KEY": "test-secret-key"}):
            token = await service.generate_share_token(episode_id=1, expires_hours=72)

        assert isinstance(token, str)
        assert len(token) > 0

    @pytest.mark.asyncio
    async def test_generate_share_token_episode_not_found(self, service):
        """Test token generation fails when episode not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        service.session.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError) as exc_info:
            await service.generate_share_token(episode_id=999)

        assert "Episode 999 not found" in str(exc_info.value)


class TestCalculateEpisodeStatistics:
    """Tests for episode statistics calculation."""

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_calculate_episode_statistics(self, service):
        """Test calculating episode statistics from segments."""
        mock_segment1 = MagicMock()
        mock_segment1.audio_duration_seconds = 60
        mock_segment1.llm_cost = Decimal("0.05")

        mock_segment2 = MagicMock()
        mock_segment2.audio_duration_seconds = 120
        mock_segment2.llm_cost = Decimal("0.10")

        # First call returns segments, second call checks episode exists
        mock_result1 = MagicMock()
        mock_result1.scalars.return_value.all.return_value = [mock_segment1, mock_segment2]

        service.session.execute = AsyncMock(return_value=mock_result1)

        result = await service.calculate_episode_statistics(episode_id=1)

        assert result["total_segments"] == 2
        assert result["total_duration_seconds"] == 180
        assert result["total_cost_usd"] == 0.15

    @pytest.mark.asyncio
    async def test_calculate_episode_statistics_no_segments(self, service):
        """Test statistics with no segments but episode exists."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []

        mock_episode_result = MagicMock()
        mock_episode_result.scalar_one_or_none.return_value = MagicMock()

        service.session.execute = AsyncMock(side_effect=[mock_result, mock_episode_result])

        result = await service.calculate_episode_statistics(episode_id=1)

        assert result["total_segments"] == 0
        assert result["total_duration_seconds"] == 0
        assert result["total_cost_usd"] == 0.0

    @pytest.mark.asyncio
    async def test_calculate_episode_statistics_not_found(self, service):
        """Test statistics fails when episode not found."""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []

        mock_episode_result = MagicMock()
        mock_episode_result.scalar_one_or_none.return_value = None

        service.session.execute = AsyncMock(side_effect=[mock_result, mock_episode_result])

        with pytest.raises(ValueError) as exc_info:
            await service.calculate_episode_statistics(episode_id=999)

        assert "Episode 999 not found" in str(exc_info.value)


class TestGetNewsDurationFromSegmentMix:
    """Tests for _get_news_duration_from_segment_mix method.

    This is critical for ensuring article selection uses the correct
    news segment duration from segment_mix configuration.
    """

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            return service

    def test_format_a_news_enabled(self, service):
        """Test Format A with news segment enabled."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": True, "targetMinutes": 2},
                "news": {"included": True, "targetMinutes": 10},
                "topics": {"included": True, "targetMinutes": 15},
                "outro": {"included": True, "targetMinutes": 1},
            }
        }

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        assert result == 10

    def test_format_a_news_disabled(self, service):
        """Test Format A with news segment disabled returns 0."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": False, "targetMinutes": 0.5},
                "news": {"included": False, "targetMinutes": 0},
                "topics": {"included": True, "targetMinutes": 4},
                "outro": {"included": False, "targetMinutes": 0},
            }
        }

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        assert result == 0

    def test_format_b_news_enabled(self, service):
        """Test Format B with news segment enabled."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {
            "segments": {
                "introSegment": {"enabled": True, "targetDuration": 2},
                "newsSegment": {"enabled": True, "targetDuration": 8},
                "topicSegments": [{"enabled": True, "targetDuration": 15}],
                "outroSegment": {"enabled": True, "targetDuration": 1},
            }
        }

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        assert result == 8

    def test_format_b_news_disabled(self, service):
        """Test Format B with news segment disabled returns 0."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {
            "segments": {
                "introSegment": {"enabled": True, "targetDuration": 2},
                "newsSegment": {"enabled": False, "targetDuration": 10},
                "topicSegments": [{"enabled": True, "targetDuration": 5}],
                "outroSegment": {"enabled": True, "targetDuration": 1},
            }
        }

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        assert result == 0

    def test_no_segment_mix_fallback(self, service):
        """Test fallback to 66% of calculated duration when no segment_mix."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = None
        mock_podcast.get_calculated_duration_minutes.return_value = 15

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        # 15 * 0.66 = 9.9 -> int = 9
        assert result == 9

    def test_empty_segment_mix_fallback(self, service):
        """Test fallback when segment_mix is empty dict."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {}
        mock_podcast.get_calculated_duration_minutes.return_value = 20

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        # 20 * 0.66 = 13.2 -> int = 13
        assert result == 13

    def test_no_segments_key_fallback(self, service):
        """Test fallback when segment_mix has no 'segments' key."""
        mock_podcast = MagicMock()
        mock_podcast.segment_mix = {"totalDurationMinutes": 30}
        mock_podcast.get_calculated_duration_minutes.return_value = 30

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        # 30 * 0.66 = 19.8 -> int = 19
        assert result == 19

    def test_podcast_13_scenario(self, service):
        """Test the exact podcast_id=13 scenario that caused the bug."""
        mock_podcast = MagicMock()
        mock_podcast.target_duration_minutes = 20  # Stale value
        mock_podcast.segment_mix = {
            "segments": {
                "intro": {"included": False, "targetMinutes": 0.5},
                "news": {"included": False, "targetMinutes": 0},
                "topics": {"included": True, "targetMinutes": 4},
                "outro": {"included": False, "targetMinutes": 0},
            },
            "totalDurationMinutes": 20,
        }

        result = service._get_news_duration_from_segment_mix(mock_podcast)
        # News is disabled, should return 0 (not articles needed)
        assert result == 0


class TestSelectAndAssociateArticles:
    """Tests for select_and_associate_articles method.

    This method is critical for linking RSS articles to episodes during generation.
    The bug that caused missing article references in News segments was due to
    this method not being called properly during episode generation.
    """

    @pytest.fixture
    def service(self):
        """Create EpisodeService with mocked dependencies."""
        mock_session = AsyncMock()
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService") as MockArticleService,
            patch("app.services.episode_service.create_storage_service"),
        ):
            service = EpisodeService(mock_session)
            service.article_selector = MagicMock()
            return service

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_success(self, service):
        """Test successful article selection and association."""
        # Arrange
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.segment_mix = {"segments": {"news": {"included": True, "targetMinutes": 14}}}

        # Mock classifications
        mock_class1 = MagicMock()
        mock_class1.article_id = 101
        mock_class2 = MagicMock()
        mock_class2.article_id = 102

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.calculate_target_article_count.return_value = 7
        service.article_selector.select_articles_for_episode = AsyncMock(
            return_value=[mock_class1, mock_class2]
        )
        service.session.add = MagicMock()
        service.session.commit = AsyncMock()

        with (
            patch("app.services.episode_service.EpisodeArticle") as MockEpisodeArticle,
            patch("app.services.episode_service.articles_selected"),
        ):
            # Act
            result = await service.select_and_associate_articles(episode_id=1)

        # Assert
        assert result["selected_count"] == 2
        assert result["article_ids"] == [101, 102]
        assert service.session.add.call_count == 2
        service.session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_episode_not_found(self, service):
        """Test raises ValueError when episode not found."""
        service.session.get = AsyncMock(return_value=None)

        with pytest.raises(ValueError) as exc_info:
            await service.select_and_associate_articles(episode_id=999)

        assert "Episode 999 not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_podcast_not_found(self, service):
        """Test raises ValueError when podcast not found."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 999

        service.session.get = AsyncMock(side_effect=[mock_episode, None])

        with pytest.raises(ValueError) as exc_info:
            await service.select_and_associate_articles(episode_id=1)

        assert "Podcast 999 not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_calculates_target_from_segment_mix(self, service):
        """Test target count is calculated from segment_mix when not provided."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.segment_mix = {"segments": {"news": {"included": True, "targetMinutes": 20}}}

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.calculate_target_article_count.return_value = 10
        service.article_selector.select_articles_for_episode = AsyncMock(return_value=[])
        service.session.commit = AsyncMock()

        with patch("app.services.episode_service.articles_selected"):
            await service.select_and_associate_articles(episode_id=1)

        # Verify calculate_target_article_count was called with news duration
        service.article_selector.calculate_target_article_count.assert_called_once_with(
            target_duration_minutes=20
        )

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_uses_provided_target_count(self, service):
        """Test uses provided target_count instead of calculating."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(return_value=[])
        service.session.commit = AsyncMock()

        with patch("app.services.episode_service.articles_selected"):
            await service.select_and_associate_articles(episode_id=1, target_count=15)

        # Verify calculate_target_article_count was NOT called
        service.article_selector.calculate_target_article_count.assert_not_called()
        # Verify select_articles_for_episode was called with provided count
        service.article_selector.select_articles_for_episode.assert_called_once()
        call_args = service.article_selector.select_articles_for_episode.call_args
        assert call_args.kwargs["target_article_count"] == 15

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_uses_min_confidence_score(self, service):
        """Test min_confidence_score is passed to article selector."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(return_value=[])
        service.session.commit = AsyncMock()

        with patch("app.services.episode_service.articles_selected"):
            await service.select_and_associate_articles(
                episode_id=1, target_count=5, min_confidence_score=80
            )

        call_args = service.article_selector.select_articles_for_episode.call_args
        assert call_args.kwargs["min_confidence_score"] == 80

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_no_articles_selected(self, service):
        """Test handling when no articles meet selection criteria."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(return_value=[])
        service.session.commit = AsyncMock()

        with patch("app.services.episode_service.articles_selected"):
            result = await service.select_and_associate_articles(episode_id=1, target_count=5)

        assert result["selected_count"] == 0
        assert result["article_ids"] == []
        service.session.add.assert_not_called()
        service.session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_creates_episode_article_associations(
        self, service
    ):
        """Test EpisodeArticle records are created correctly."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 42
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        mock_class1 = MagicMock()
        mock_class1.article_id = 101
        mock_class2 = MagicMock()
        mock_class2.article_id = 102
        mock_class3 = MagicMock()
        mock_class3.article_id = 103

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(
            return_value=[mock_class1, mock_class2, mock_class3]
        )
        service.session.add = MagicMock()
        service.session.commit = AsyncMock()

        created_associations = []

        with patch("app.services.episode_service.EpisodeArticle") as MockEpisodeArticle:

            def track_creation(**kwargs):
                created_associations.append(kwargs)
                return MagicMock()

            MockEpisodeArticle.side_effect = track_creation

            with patch("app.services.episode_service.articles_selected"):
                result = await service.select_and_associate_articles(episode_id=42, target_count=5)

        # Verify 3 associations were created
        assert len(created_associations) == 3
        # All associations should have episode_id=42
        assert all(a["episode_id"] == 42 for a in created_associations)
        # Article IDs should match
        article_ids = [a["article_id"] for a in created_associations]
        assert 101 in article_ids
        assert 102 in article_ids
        assert 103 in article_ids

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_commits_session(self, service):
        """Test session is committed after adding associations."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        mock_class = MagicMock()
        mock_class.article_id = 101

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(return_value=[mock_class])
        service.session.add = MagicMock()
        service.session.commit = AsyncMock()

        with (
            patch("app.services.episode_service.EpisodeArticle"),
            patch("app.services.episode_service.articles_selected"),
        ):
            await service.select_and_associate_articles(episode_id=1, target_count=5)

        service.session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_select_and_associate_articles_tracks_metrics(self, service):
        """Test Prometheus metrics are tracked."""
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10

        mock_class1 = MagicMock()
        mock_class1.article_id = 101
        mock_class2 = MagicMock()
        mock_class2.article_id = 102

        service.session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        service.article_selector.select_articles_for_episode = AsyncMock(
            return_value=[mock_class1, mock_class2]
        )
        service.session.add = MagicMock()
        service.session.commit = AsyncMock()

        with (
            patch("app.services.episode_service.EpisodeArticle"),
            patch("app.services.episode_service.articles_selected") as mock_metric,
        ):
            await service.select_and_associate_articles(episode_id=1, target_count=5)

        mock_metric.labels.assert_called_once_with(podcast_id="10")
        mock_metric.labels.return_value.inc.assert_called_once_with(2)
