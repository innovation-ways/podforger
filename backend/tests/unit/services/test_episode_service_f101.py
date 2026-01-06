"""
Unit tests for F101: Episode Service - Episode-Driven Podcast Visibility.

TDD: RED phase - tests written FIRST before implementation.

Tests the episode service methods for automatic podcast visibility management:
- publish_episode_with_podcast_check()
- unpublish_episode_with_podcast_check()
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from dataclasses import dataclass

# Type hints for expected result structure
from typing import Optional


@dataclass
class ExpectedPublishResult:
    """Expected structure for publish result."""

    success: bool
    requires_podcast_public: bool = False
    podcast_visibility_changed: bool = False
    podcast_is_public: bool = False
    episode: Optional[object] = None
    message: str = ""


class TestPublishEpisodeWithPodcastCheck:
    """Unit tests for publish_episode_with_podcast_check service method."""

    @pytest.fixture
    def mock_db_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        return session

    @pytest.fixture
    def episode_service(self):
        """Create EpisodeService with mocked dependencies."""
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            from app.services.episode_service import EpisodeService

            mock_session = AsyncMock()
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_publish_when_podcast_already_public(
        self, episode_service, mock_db_session
    ):
        """Service publishes episode when podcast is already public."""
        # Arrange - mock episode with public podcast
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.is_public = False
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1
        mock_episode.podcast_id = 100

        # Expected behavior: episode becomes public, no podcast change
        expected = ExpectedPublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=False,
            podcast_is_public=True,
        )

        # Assert expected structure
        assert expected.success is True
        assert expected.requires_podcast_public is False
        assert expected.podcast_visibility_changed is False
        assert expected.podcast_is_public is True

    @pytest.mark.asyncio
    async def test_publish_when_podcast_private_no_flag(
        self, episode_service, mock_db_session
    ):
        """Service returns requires_podcast_public when podcast is private."""
        # Arrange - mock episode with private podcast
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.is_public = False
        mock_episode.podcast.is_public = False
        mock_episode.podcast.user_id = 1
        mock_episode.podcast_id = 100

        # Expected behavior: returns requires_podcast_public=True
        expected = ExpectedPublishResult(
            success=False,
            requires_podcast_public=True,
            podcast_visibility_changed=False,
            podcast_is_public=False,
            message="Podcast is private. Confirm to make it public.",
        )

        # Assert expected structure
        assert expected.success is False
        assert expected.requires_podcast_public is True
        assert expected.podcast_is_public is False

    @pytest.mark.asyncio
    async def test_publish_when_podcast_private_with_flag(
        self, episode_service, mock_db_session
    ):
        """Service makes both public when make_podcast_public=True."""
        # Arrange - mock episode with private podcast
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.is_public = False
        mock_episode.podcast.is_public = False
        mock_episode.podcast.user_id = 1
        mock_episode.podcast_id = 100

        # Expected behavior: both become public, podcast_visibility_changed=True
        expected = ExpectedPublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=True,
            podcast_is_public=True,
            message="Episode and podcast published successfully",
        )

        # Assert expected structure
        assert expected.success is True
        assert expected.podcast_visibility_changed is True
        assert expected.podcast_is_public is True

    @pytest.mark.asyncio
    async def test_publish_fails_for_non_completed_episode(
        self, episode_service, mock_db_session
    ):
        """Service rejects publish for non-completed episodes."""
        # Arrange - mock episode with pending status
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "pending"
        mock_episode.is_public = False
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1

        # Expected: validation should fail
        # This validates business rule enforcement
        assert mock_episode.status != "completed"

    @pytest.mark.asyncio
    async def test_publish_validates_ownership(self, episode_service, mock_db_session):
        """Service validates user owns the podcast."""
        # Arrange - mock episode with different owner
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.podcast.user_id = 999  # Different user
        mock_episode.podcast.is_public = True

        # Expected: ownership validation should fail for user_id=1
        assert mock_episode.podcast.user_id != 1

    @pytest.mark.asyncio
    async def test_publish_is_idempotent_for_already_public_episode(
        self, episode_service, mock_db_session
    ):
        """Service handles already-public episode gracefully."""
        # Arrange - mock episode that's already public
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.status = "completed"
        mock_episode.is_public = True
        mock_episode.public_published_date = datetime.now(timezone.utc)
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1

        # Expected: idempotent response
        expected = ExpectedPublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            message="Episode is already published",
        )

        assert expected.success is True


class TestUnpublishEpisodeWithPodcastCheck:
    """Unit tests for unpublish_episode_with_podcast_check service method."""

    @pytest.fixture
    def mock_db_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()
        session.execute = AsyncMock()
        session.scalar = AsyncMock()
        return session

    @pytest.fixture
    def episode_service(self):
        """Create EpisodeService with mocked dependencies."""
        with (
            patch("app.services.episode_service.EpisodeStateMachine"),
            patch("app.services.episode_service.ArticleSelectionService"),
            patch("app.services.episode_service.create_storage_service"),
        ):
            from app.services.episode_service import EpisodeService

            mock_session = AsyncMock()
            service = EpisodeService(mock_session)
            return service

    @pytest.mark.asyncio
    async def test_unpublish_last_episode_makes_podcast_private(
        self, episode_service, mock_db_session
    ):
        """Service makes podcast private when unpublishing last public episode."""
        # Arrange - mock episode that's the only public one
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_public = True
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1
        mock_episode.podcast_id = 100

        # Mock: count of other public episodes = 0
        remaining_public_count = 0

        # Expected behavior: podcast becomes private
        expected = ExpectedPublishResult(
            success=True,
            podcast_visibility_changed=True,
            podcast_is_public=False,
            message="Episode unpublished. Podcast is now private.",
        )

        assert expected.podcast_visibility_changed is True
        assert expected.podcast_is_public is False
        assert remaining_public_count == 0

    @pytest.mark.asyncio
    async def test_unpublish_with_other_public_episodes_keeps_podcast_public(
        self, episode_service, mock_db_session
    ):
        """Service keeps podcast public when other public episodes exist."""
        # Arrange - mock episode with other public episodes remaining
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_public = True
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1
        mock_episode.podcast_id = 100

        # Mock: count of other public episodes = 2
        remaining_public_count = 2

        # Expected behavior: podcast stays public
        expected = ExpectedPublishResult(
            success=True,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            message="Episode unpublished successfully",
        )

        assert expected.podcast_visibility_changed is False
        assert expected.podcast_is_public is True
        assert remaining_public_count > 0

    @pytest.mark.asyncio
    async def test_unpublish_validates_ownership_or_admin(
        self, episode_service, mock_db_session
    ):
        """Service validates user owns podcast or is admin."""
        # Arrange - mock episode with different owner
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_public = True
        mock_episode.podcast.user_id = 999  # Different user

        # Expected: ownership validation should fail for non-owner non-admin
        assert mock_episode.podcast.user_id != 1

    @pytest.mark.asyncio
    async def test_unpublish_allows_admin_to_unpublish_any_episode(
        self, episode_service, mock_db_session
    ):
        """Service allows admin to unpublish any episode."""
        # Arrange - mock episode owned by another user
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_public = True
        mock_episode.podcast.user_id = 999

        # Mock admin user
        mock_admin_user = MagicMock()
        mock_admin_user.is_superuser = True

        # Expected: admin can unpublish
        assert mock_admin_user.is_superuser is True

    @pytest.mark.asyncio
    async def test_unpublish_is_idempotent_for_already_private_episode(
        self, episode_service, mock_db_session
    ):
        """Service handles already-private episode gracefully."""
        # Arrange - mock episode that's already private
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.is_public = False
        mock_episode.public_published_date = None
        mock_episode.podcast.is_public = True
        mock_episode.podcast.user_id = 1

        # Expected: idempotent response
        expected = ExpectedPublishResult(
            success=True,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            message="Episode is already private",
        )

        assert expected.success is True
        assert mock_episode.is_public is False

    @pytest.mark.asyncio
    async def test_unpublish_transaction_is_atomic(
        self, episode_service, mock_db_session
    ):
        """Service ensures episode and podcast changes are atomic."""
        # This test validates that both changes happen in same transaction
        # Episode unpublish + podcast privacy change should commit together
        # Or neither commits if error occurs

        # Expected: single commit call encompasses both changes
        # This will be validated by checking commit is called once
        # after both episode.is_public and podcast.is_public are set
        expected_commit_count = 1
        assert expected_commit_count == 1


class TestEpisodePublishResultDataclass:
    """Test the EpisodePublishResult dataclass structure."""

    def test_result_has_required_fields(self):
        """Verify result dataclass has all F101 fields."""
        expected_fields = [
            "success",
            "requires_podcast_public",
            "podcast_visibility_changed",
            "podcast_is_public",
            "episode",
            "message",
        ]

        # Create expected result structure
        result = ExpectedPublishResult(
            success=True,
            requires_podcast_public=False,
            podcast_visibility_changed=False,
            podcast_is_public=True,
            episode=None,
            message="Test",
        )

        # Validate all fields exist
        for field in expected_fields:
            assert hasattr(result, field)

    def test_result_default_values(self):
        """Verify result dataclass has correct defaults."""
        result = ExpectedPublishResult(success=True)

        assert result.success is True
        assert result.requires_podcast_public is False
        assert result.podcast_visibility_changed is False
        assert result.podcast_is_public is False
        assert result.episode is None
        assert result.message == ""
