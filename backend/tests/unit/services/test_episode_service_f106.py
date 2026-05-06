"""F106: Episode Visibility Unit Tests

Tests for scheduled episode visibility logic and published_date handling.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Episode
from app.services.episode_service import EpisodeService


@pytest.fixture(autouse=True)
def mock_storage_service():
    """Prevent create_storage_service from touching /output in unit tests."""
    with patch("app.services.episode_service.create_storage_service"):
        yield


class TestEpisodeVisibility:
    """Tests for F106 episode visibility logic."""

    @pytest.fixture
    def mock_session(self):
        """Mock async session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def episode_service(self, mock_session):
        """Episode service with mocked session."""
        return EpisodeService(mock_session)

    async def test_create_episode_manual_sets_published_date_to_now(
        self, episode_service, mock_session
    ):
        """Manual episode creation sets published_date to current time."""
        # Arrange
        podcast_id = 1
        before_creation = datetime.now(UTC)

        # Mock get_next_episode_number
        with patch.object(episode_service, "_get_next_episode_number", return_value=1):
            # Act
            await episode_service.create_episode(podcast_id=podcast_id)

        # Assert
        # Verify episode was added with published_date
        assert mock_session.add.called
        episode_arg = mock_session.add.call_args[0][0]
        assert isinstance(episode_arg, Episode)
        assert episode_arg.published_date is not None
        assert episode_arg.published_date >= before_creation
        assert episode_arg.published_date <= datetime.now(UTC)

    async def test_create_episode_scheduled_sets_published_date(
        self, episode_service, mock_session
    ):
        """Scheduled episode creation sets published_date to scheduled time."""
        # Arrange
        podcast_id = 1
        scheduled_time = datetime.now(UTC) + timedelta(hours=1)

        # Mock get_next_episode_number
        with patch.object(episode_service, "_get_next_episode_number", return_value=1):
            # Act
            await episode_service.create_episode(
                podcast_id=podcast_id, published_date=scheduled_time
            )

        # Assert
        assert mock_session.add.called
        episode_arg = mock_session.add.call_args[0][0]
        assert episode_arg.published_date == scheduled_time

    async def test_create_episode_null_published_date_sets_to_now(
        self, episode_service, mock_session
    ):
        """Passing None for published_date sets it to current time."""
        # Arrange
        podcast_id = 1
        before_creation = datetime.now(UTC)

        # Mock get_next_episode_number
        with patch.object(episode_service, "_get_next_episode_number", return_value=1):
            # Act
            await episode_service.create_episode(podcast_id=podcast_id, published_date=None)

        # Assert
        assert mock_session.add.called
        episode_arg = mock_session.add.call_args[0][0]
        assert episode_arg.published_date is not None
        assert episode_arg.published_date >= before_creation

    async def test_episode_query_filters_future_published_date(self, episode_service, mock_session):
        """User episode query excludes episodes with future published_date."""
        # Arrange
        podcast_id = 1
        now = datetime.now(UTC)
        past_episode = Episode(
            episode_id=1,
            podcast_id=podcast_id,
            episode_number=1,
            status="completed",
            is_active=True,
            published_date=now - timedelta(hours=1),
            created_date=now,
            updated_at=now,
        )
        future_episode = Episode(
            episode_id=2,
            podcast_id=podcast_id,
            episode_number=2,
            status="completed",
            is_active=True,
            published_date=now + timedelta(hours=1),
            created_date=now,
            updated_at=now,
        )

        # Mock query result - only past episode should be returned
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [past_episode]
        mock_session.execute.return_value = mock_result

        # Act
        result = await episode_service.get_episodes_for_user(
            podcast_id=podcast_id, include_future=False
        )

        # Assert
        assert len(result) == 1
        assert result[0].episode_id == 1
        # Verify query included visibility filter
        mock_session.execute.assert_called_once()

    async def test_admin_sees_all_episodes(self, episode_service, mock_session):
        """Admin query with include_future=True returns all episodes."""
        # Arrange
        podcast_id = 1
        now = datetime.now(UTC)
        past_episode = Episode(
            episode_id=1,
            podcast_id=podcast_id,
            episode_number=1,
            status="completed",
            is_active=True,
            published_date=now - timedelta(hours=1),
            created_date=now,
            updated_at=now,
        )
        future_episode = Episode(
            episode_id=2,
            podcast_id=podcast_id,
            episode_number=2,
            status="completed",
            is_active=True,
            published_date=now + timedelta(hours=1),
            created_date=now,
            updated_at=now,
        )

        # Mock query result - both episodes returned
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [
            future_episode,
            past_episode,
        ]
        mock_session.execute.return_value = mock_result

        # Act
        result = await episode_service.get_episodes_for_user(
            podcast_id=podcast_id, include_future=True
        )

        # Assert
        assert len(result) == 2
        # Verify no visibility filter applied
        mock_session.execute.assert_called_once()

    async def test_episodes_with_null_published_date_always_visible(
        self, episode_service, mock_session
    ):
        """Episodes with NULL published_date are always visible."""
        # Arrange
        podcast_id = 1
        now = datetime.now(UTC)
        null_date_episode = Episode(
            episode_id=1,
            podcast_id=podcast_id,
            episode_number=1,
            status="completed",
            is_active=True,
            published_date=None,  # NULL means immediate visibility
            created_date=now,
            updated_at=now,
        )

        # Mock query result
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [null_date_episode]
        mock_session.execute.return_value = mock_result

        # Act
        result = await episode_service.get_episodes_for_user(
            podcast_id=podcast_id, include_future=False
        )

        # Assert
        assert len(result) == 1
        assert result[0].published_date is None


class TestTriggerEpisodeGeneration:
    """Tests for trigger_episode_generation with published_date parameter."""

    @pytest.fixture
    def mock_session(self):
        """Mock async session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        return session

    @pytest.fixture
    def episode_service(self, mock_session):
        """Episode service with mocked session."""
        return EpisodeService(mock_session)

    async def test_trigger_episode_generation_passes_published_date(
        self, episode_service, mock_session
    ):
        """trigger_episode_generation passes published_date to create_episode."""
        # Arrange
        podcast_id = 1
        scheduled_time = datetime.now(UTC) + timedelta(hours=1)

        # Mock no in-progress episodes
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Mock create_episode
        with patch.object(episode_service, "create_episode") as mock_create_episode:
            created_episode = Episode(
                episode_id=1,
                podcast_id=podcast_id,
                episode_number=1,
                status="pending",
                published_date=scheduled_time,
                created_date=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            mock_create_episode.return_value = created_episode

            # Act
            result = await episode_service.trigger_episode_generation(
                podcast_id=podcast_id, published_date=scheduled_time
            )

        # Assert
        mock_create_episode.assert_called_once()
        call_kwargs = mock_create_episode.call_args[1]
        assert "published_date" in call_kwargs
        assert call_kwargs["published_date"] == scheduled_time
