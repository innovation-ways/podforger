"""
Unit tests for UserPodcastService (DD-17 Phase 5).

Comprehensive unit tests with mocked database session following TDD principles.
Target: 80%+ code coverage with all methods tested.
"""

import pytest
from datetime import datetime, date
from unittest.mock import AsyncMock, MagicMock, Mock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.user_podcast_service import UserPodcastService
from app.models.associations import UserPodcast
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.user import User


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def mock_db_session():
    """Create a mock database session for unit tests."""
    session = AsyncMock(spec=AsyncSession)
    session.add = MagicMock()
    session.delete = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    return session


@pytest.fixture
def user_podcast_service(mock_db_session):
    """Create UserPodcastService with mocked session."""
    return UserPodcastService(mock_db_session)


@pytest.fixture
def sample_podcast_data():
    """Sample podcast data for tests."""
    return {
        "podcast_id": 1,
        "title": "Test Podcast",
        "description": "Test Description",
        "language_code": "en",
        "target_duration_minutes": 30,
        "topic_focus": "technology",
        "is_public": False,
        "created_date": datetime.now(),
        "eligible_host_casters": [],
        "eligible_guest_casters": [],
    }


@pytest.fixture
def sample_user_podcast_data():
    """Sample user_podcast association data."""
    return {
        "user_id": 1,
        "podcast_id": 1,
        "role": "owner",
    }


# ============================================================================
# Helper Functions
# ============================================================================

def create_mock_podcast(**kwargs):
    """Create a mock Podcast object."""
    defaults = {
        "podcast_id": 1,
        "title": "Test Podcast",
        "description": "Test Description",
        "language_code": "en",
        "target_duration_minutes": 30,
        "topic_focus": "technology",
        "is_public": False,
        "created_date": datetime.now(),
        "eligible_host_casters": [],
        "eligible_guest_casters": [],
    }
    defaults.update(kwargs)

    podcast = Mock(spec=Podcast)
    for key, value in defaults.items():
        setattr(podcast, key, value)
    return podcast


def create_mock_user_podcast(**kwargs):
    """Create a mock UserPodcast object."""
    defaults = {
        "user_id": 1,
        "podcast_id": 1,
        "role": "owner",
    }
    defaults.update(kwargs)

    user_podcast = Mock(spec=UserPodcast)
    for key, value in defaults.items():
        setattr(user_podcast, key, value)
    return user_podcast


def create_mock_user(**kwargs):
    """Create a mock User object."""
    defaults = {
        "user_id": 1,
        "email": "test@example.com",
    }
    defaults.update(kwargs)

    user = Mock(spec=User)
    for key, value in defaults.items():
        setattr(user, key, value)
    return user


def create_mock_episode(**kwargs):
    """Create a mock Episode object."""
    defaults = {
        "episode_id": 1,
        "podcast_id": 1,
        "title": "Test Episode",
        "created_date": datetime.now(),
        "audio_duration_seconds": 1800,
    }
    defaults.update(kwargs)

    episode = Mock(spec=Episode)
    for key, value in defaults.items():
        setattr(episode, key, value)
    return episode


# ============================================================================
# Test: get_user_podcasts
# ============================================================================

class TestGetUserPodcasts:
    """Test suite for get_user_podcasts method."""

    @pytest.mark.asyncio
    async def test_get_user_podcasts_returns_paginated_list(
        self, user_podcast_service, mock_db_session
    ):
        """Should return paginated list of user's podcasts."""
        # Arrange
        podcast1 = create_mock_podcast(podcast_id=1, title="Podcast 1")
        podcast2 = create_mock_podcast(podcast_id=2, title="Podcast 2")

        # Mock count query
        count_result = Mock()  # scalar_one is NOT async
        count_result.scalar_one.return_value = 2

        # Mock data query
        data_result = Mock()  # all() is NOT async
        data_result.all.return_value = [
            (podcast1, "owner"),
            (podcast2, "editor"),
        ]

        # Configure execute to return different results for different queries
        mock_db_session.execute.side_effect = [count_result, data_result]

        # Act
        result = await user_podcast_service.get_user_podcasts(
            user_id=1, limit=20, offset=0
        )

        # Assert
        assert "items" in result
        assert "total" in result
        assert result["total"] == 2
        assert len(result["items"]) == 2
        assert result["items"][0]["podcast_id"] == 1
        assert result["items"][0]["user_role"] == "owner"
        assert result["items"][1]["podcast_id"] == 2
        assert result["items"][1]["user_role"] == "editor"

    @pytest.mark.asyncio
    async def test_get_user_podcasts_with_custom_pagination(
        self, user_podcast_service, mock_db_session
    ):
        """Should apply custom limit and offset."""
        # Arrange
        podcast = create_mock_podcast(podcast_id=1)

        count_result = Mock()  # scalar_one is NOT async
        count_result.scalar_one.return_value = 10

        data_result = Mock()  # all() is NOT async
        data_result.all.return_value = [(podcast, "owner")]

        mock_db_session.execute.side_effect = [count_result, data_result]

        # Act
        result = await user_podcast_service.get_user_podcasts(
            user_id=1, limit=5, offset=3
        )

        # Assert
        assert result["total"] == 10
        assert len(result["items"]) == 1

    @pytest.mark.asyncio
    async def test_get_user_podcasts_empty_result(
        self, user_podcast_service, mock_db_session
    ):
        """Should return empty list when user has no podcasts."""
        # Arrange
        count_result = Mock()  # scalar_one is NOT async
        count_result.scalar_one.return_value = 0

        data_result = Mock()  # all() is NOT async
        data_result.all.return_value = []

        mock_db_session.execute.side_effect = [count_result, data_result]

        # Act
        result = await user_podcast_service.get_user_podcasts(user_id=999)

        # Assert
        assert result["total"] == 0
        assert result["items"] == []


# ============================================================================
# Test: get_user_podcast
# ============================================================================

class TestGetUserPodcast:
    """Test suite for get_user_podcast method."""

    @pytest.mark.asyncio
    async def test_get_user_podcast_returns_podcast_details(
        self, user_podcast_service, mock_db_session
    ):
        """Should return single podcast with details."""
        # Arrange
        podcast = create_mock_podcast(podcast_id=1, title="My Podcast")

        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.one_or_none.return_value = (podcast, "owner")
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.get_user_podcast(
            user_id=1, podcast_id=1
        )

        # Assert
        assert result is not None
        assert result["podcast_id"] == 1
        assert result["title"] == "My Podcast"
        assert result["user_role"] == "owner"
        assert "eligible_host_casters" in result
        assert "eligible_guest_casters" in result

    @pytest.mark.asyncio
    async def test_get_user_podcast_returns_none_when_not_found(
        self, user_podcast_service, mock_db_session
    ):
        """Should return None when podcast not found or no access."""
        # Arrange
        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.one_or_none.return_value = None
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.get_user_podcast(
            user_id=1, podcast_id=999
        )

        # Assert
        assert result is None


# ============================================================================
# Test: set_podcast_privacy
# ============================================================================

class TestSetPodcastPrivacy:
    """Test suite for set_podcast_privacy method."""

    @pytest.mark.asyncio
    async def test_set_podcast_privacy_owner_can_change(
        self, user_podcast_service, mock_db_session
    ):
        """Should allow owner to change podcast privacy."""
        # Arrange
        user_podcast = create_mock_user_podcast(role="owner")
        podcast = create_mock_podcast(podcast_id=1, is_public=False)

        # Mock user_podcast query
        user_podcast_result = Mock()  # scalar_one_or_none is NOT async
        user_podcast_result.scalar_one_or_none.return_value = user_podcast

        # Mock podcast query
        podcast_result = Mock()  # scalar_one_or_none is NOT async
        podcast_result.scalar_one_or_none.return_value = podcast

        mock_db_session.execute.side_effect = [
            user_podcast_result,
            podcast_result,
        ]

        # Act
        result = await user_podcast_service.set_podcast_privacy(
            user_id=1, podcast_id=1, is_public=True
        )

        # Assert
        assert result["podcast_id"] == 1
        assert result["is_public"] is True
        assert podcast.is_public is True
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_podcast_privacy_non_owner_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when non-owner tries to change privacy."""
        # Arrange
        user_podcast = create_mock_user_podcast(role="editor")

        user_podcast_result = Mock()  # scalar_one_or_none is NOT async
        user_podcast_result.scalar_one_or_none.return_value = user_podcast
        mock_db_session.execute.return_value = user_podcast_result

        # Act & Assert
        with pytest.raises(ValueError, match="owner permission required"):
            await user_podcast_service.set_podcast_privacy(
                user_id=2, podcast_id=1, is_public=True
            )

    @pytest.mark.asyncio
    async def test_set_podcast_privacy_no_access_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when user has no access."""
        # Arrange
        user_podcast_result = Mock()  # scalar_one_or_none is NOT async
        user_podcast_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = user_podcast_result

        # Act & Assert
        with pytest.raises(ValueError, match="owner permission required"):
            await user_podcast_service.set_podcast_privacy(
                user_id=999, podcast_id=1, is_public=True
            )


# ============================================================================
# Test: add_collaborator
# ============================================================================

class TestAddCollaborator:
    """Test suite for add_collaborator method."""

    @pytest.mark.asyncio
    async def test_add_collaborator_owner_can_add(
        self, user_podcast_service, mock_db_session
    ):
        """Should allow owner to add collaborator."""
        # Arrange
        owner_check = create_mock_user_podcast(role="owner")

        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = owner_check
        mock_db_session.execute.return_value = owner_result

        # Act
        result = await user_podcast_service.add_collaborator(
            owner_user_id=1,
            podcast_id=1,
            collaborator_user_id=2,
            role="editor",
        )

        # Assert
        assert result["user_id"] == 2
        assert result["podcast_id"] == 1
        assert result["role"] == "editor"
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_collaborator_invalid_role_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error for invalid role."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await user_podcast_service.add_collaborator(
                owner_user_id=1,
                podcast_id=1,
                collaborator_user_id=2,
                role="invalid_role",
            )

    @pytest.mark.asyncio
    async def test_add_collaborator_non_owner_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when non-owner tries to add collaborator."""
        # Arrange
        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = owner_result

        # Act & Assert
        with pytest.raises(ValueError, match="owner permission required"):
            await user_podcast_service.add_collaborator(
                owner_user_id=2,
                podcast_id=1,
                collaborator_user_id=3,
                role="editor",
            )


# ============================================================================
# Test: remove_collaborator
# ============================================================================

class TestRemoveCollaborator:
    """Test suite for remove_collaborator method."""

    @pytest.mark.asyncio
    async def test_remove_collaborator_owner_can_remove(
        self, user_podcast_service, mock_db_session
    ):
        """Should allow owner to remove collaborator."""
        # Arrange
        owner_check = create_mock_user_podcast(user_id=1, role="owner")
        collaborator = create_mock_user_podcast(user_id=2, role="editor")

        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = owner_check

        collab_result = Mock()  # scalar_one_or_none and all() are NOT async
        collab_result.scalar_one_or_none.return_value = collaborator

        mock_db_session.execute.side_effect = [owner_result, collab_result]

        # Act
        result = await user_podcast_service.remove_collaborator(
            owner_user_id=1, podcast_id=1, collaborator_user_id=2
        )

        # Assert
        assert result is True
        mock_db_session.delete.assert_called_once_with(collaborator)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_collaborator_not_found_returns_false(
        self, user_podcast_service, mock_db_session
    ):
        """Should return False when collaborator not found."""
        # Arrange
        owner_check = create_mock_user_podcast(role="owner")

        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = owner_check

        collab_result = Mock()  # scalar_one_or_none and all() are NOT async
        collab_result.scalar_one_or_none.return_value = None

        mock_db_session.execute.side_effect = [owner_result, collab_result]

        # Act
        result = await user_podcast_service.remove_collaborator(
            owner_user_id=1, podcast_id=1, collaborator_user_id=999
        )

        # Assert
        assert result is False
        mock_db_session.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_remove_collaborator_non_owner_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when non-owner tries to remove collaborator."""
        # Arrange
        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = owner_result

        # Act & Assert
        with pytest.raises(ValueError, match="owner permission required"):
            await user_podcast_service.remove_collaborator(
                owner_user_id=2, podcast_id=1, collaborator_user_id=3
            )


# ============================================================================
# Test: list_collaborators
# ============================================================================

class TestListCollaborators:
    """Test suite for list_collaborators method."""

    @pytest.mark.asyncio
    async def test_list_collaborators_returns_all(
        self, user_podcast_service, mock_db_session
    ):
        """Should return all collaborators for a podcast."""
        # Arrange
        user_podcast1 = create_mock_user_podcast(user_id=1, role="owner")
        user_podcast2 = create_mock_user_podcast(user_id=2, role="editor")
        user_podcast3 = create_mock_user_podcast(user_id=3, role="viewer")

        # Mock access check
        access_result = Mock()  # scalar_one_or_none is NOT async
        access_result.scalar_one_or_none.return_value = user_podcast1

        # Mock collaborators query
        collab_result = Mock()  # scalar_one_or_none and all() are NOT async
        collab_result.all.return_value = [
            (user_podcast1, "owner@example.com"),
            (user_podcast2, "editor@example.com"),
            (user_podcast3, "viewer@example.com"),
        ]

        mock_db_session.execute.side_effect = [access_result, collab_result]

        # Act
        result = await user_podcast_service.list_collaborators(
            user_id=1, podcast_id=1
        )

        # Assert
        assert len(result) == 3
        assert result[0]["user_id"] == 1
        assert result[0]["username"] == "owner@example.com"
        assert result[0]["role"] == "owner"

    @pytest.mark.asyncio
    async def test_list_collaborators_no_access_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when user has no access."""
        # Arrange
        access_result = Mock()  # scalar_one_or_none is NOT async
        access_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = access_result

        # Act & Assert
        with pytest.raises(ValueError, match="access denied"):
            await user_podcast_service.list_collaborators(
                user_id=999, podcast_id=1
            )


# ============================================================================
# Test: update_collaborator_role
# ============================================================================

class TestUpdateCollaboratorRole:
    """Test suite for update_collaborator_role method."""

    @pytest.mark.asyncio
    async def test_update_collaborator_role_owner_can_update(
        self, user_podcast_service, mock_db_session
    ):
        """Should allow owner to update collaborator role."""
        # Arrange
        owner_check = create_mock_user_podcast(user_id=1, role="owner")
        collaborator = create_mock_user_podcast(user_id=2, role="viewer")

        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = owner_check

        collab_result = Mock()  # scalar_one_or_none and all() are NOT async
        collab_result.scalar_one.return_value = collaborator

        mock_db_session.execute.side_effect = [owner_result, collab_result]

        # Act
        result = await user_podcast_service.update_collaborator_role(
            owner_user_id=1,
            podcast_id=1,
            collaborator_user_id=2,
            new_role="editor",
        )

        # Assert
        assert result["user_id"] == 2
        assert result["role"] == "editor"
        assert collaborator.role == "editor"
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_collaborator_role_invalid_role_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error for invalid role."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await user_podcast_service.update_collaborator_role(
                owner_user_id=1,
                podcast_id=1,
                collaborator_user_id=2,
                new_role="invalid",
            )

    @pytest.mark.asyncio
    async def test_update_collaborator_role_non_owner_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when non-owner tries to update role."""
        # Arrange
        owner_result = Mock()  # scalar_one_or_none is NOT async
        owner_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = owner_result

        # Act & Assert
        with pytest.raises(ValueError, match="owner permission required"):
            await user_podcast_service.update_collaborator_role(
                owner_user_id=2,
                podcast_id=1,
                collaborator_user_id=3,
                new_role="editor",
            )


# ============================================================================
# Test: get_podcast_stats
# ============================================================================

class TestGetPodcastStats:
    """Test suite for get_podcast_stats method."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats_returns_statistics(
        self, user_podcast_service, mock_db_session
    ):
        """Should return podcast statistics."""
        # Arrange
        user_podcast = create_mock_user_podcast(user_id=1, role="owner")

        # Mock access check
        access_result = Mock()  # scalar_one_or_none is NOT async
        access_result.scalar_one_or_none.return_value = user_podcast

        # Mock episode count
        count_result = Mock()  # scalar_one is NOT async
        count_result.scalar_one.return_value = 10

        # Mock last episode date
        date_result = Mock()  # scalar_one_or_none is NOT async
        date_result.scalar_one_or_none.return_value = date(2025, 11, 15)

        # Mock total duration
        duration_result = Mock()  # scalar_one is NOT async
        duration_result.scalar_one.return_value = 18000  # 300 minutes

        mock_db_session.execute.side_effect = [
            access_result,
            count_result,
            date_result,
            duration_result,
        ]

        # Act
        result = await user_podcast_service.get_podcast_stats(
            user_id=1, podcast_id=1
        )

        # Assert
        assert result["episode_count"] == 10
        assert result["total_duration_minutes"] == 300
        assert result["last_episode_date"] == date(2025, 11, 15)
        assert result["subscriber_count"] == 0  # Placeholder

    @pytest.mark.asyncio
    async def test_get_podcast_stats_no_access_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error when user has no access."""
        # Arrange
        access_result = Mock()  # scalar_one_or_none is NOT async
        access_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = access_result

        # Act & Assert
        with pytest.raises(ValueError, match="access denied"):
            await user_podcast_service.get_podcast_stats(
                user_id=999, podcast_id=1
            )

    @pytest.mark.asyncio
    async def test_get_podcast_stats_no_episodes(
        self, user_podcast_service, mock_db_session
    ):
        """Should handle podcast with no episodes."""
        # Arrange
        user_podcast = create_mock_user_podcast(user_id=1, role="owner")

        access_result = Mock()  # scalar_one_or_none is NOT async
        access_result.scalar_one_or_none.return_value = user_podcast

        count_result = Mock()  # scalar_one is NOT async
        count_result.scalar_one.return_value = 0

        date_result = Mock()  # scalar_one_or_none is NOT async
        date_result.scalar_one_or_none.return_value = None

        duration_result = Mock()  # scalar_one is NOT async
        duration_result.scalar_one.return_value = None

        mock_db_session.execute.side_effect = [
            access_result,
            count_result,
            date_result,
            duration_result,
        ]

        # Act
        result = await user_podcast_service.get_podcast_stats(
            user_id=1, podcast_id=1
        )

        # Assert
        assert result["episode_count"] == 0
        assert result["total_duration_minutes"] == 0
        assert result["last_episode_date"] is None


# ============================================================================
# Test: get_user_dashboard
# ============================================================================

class TestGetUserDashboard:
    """Test suite for get_user_dashboard method."""

    @pytest.mark.asyncio
    async def test_get_user_dashboard_returns_summary(
        self, user_podcast_service, mock_db_session
    ):
        """Should return user dashboard summary."""
        # Arrange
        # Mock total podcasts
        total_result = Mock()  # scalar_one is NOT async
        total_result.scalar_one.return_value = 5

        # Mock public podcasts
        public_result = Mock()  # scalar_one is NOT async
        public_result.scalar_one.return_value = 3

        # Mock total episodes
        episodes_result = Mock()  # scalar_one is NOT async
        episodes_result.scalar_one.return_value = 20

        # Mock recent episodes (5 values: ep_id, ep_title, created_date, pod_id, pod_title)
        recent_result = Mock()  # all() is NOT async
        recent_result.all.return_value = [
            (1, "Episode 1", date(2025, 11, 15), 100, "Podcast A"),
            (2, "Episode 2", date(2025, 11, 14), 101, "Podcast B"),
        ]

        mock_db_session.execute.side_effect = [
            total_result,
            public_result,
            episodes_result,
            recent_result,
        ]

        # Act
        result = await user_podcast_service.get_user_dashboard(user_id=1)

        # Assert
        assert result["total_podcasts"] == 5
        assert result["public_podcasts"] == 3
        assert result["total_episodes"] == 20
        assert len(result["recent_episodes"]) == 2
        assert result["recent_episodes"][0]["episode_id"] == 1
        assert result["recent_episodes"][0]["title"] == "Episode 1"

    @pytest.mark.asyncio
    async def test_get_user_dashboard_empty_account(
        self, user_podcast_service, mock_db_session
    ):
        """Should handle user with no podcasts."""
        # Arrange
        total_result = Mock()  # scalar_one is NOT async
        total_result.scalar_one.return_value = 0

        public_result = Mock()  # scalar_one is NOT async
        public_result.scalar_one.return_value = 0

        episodes_result = Mock()  # scalar_one is NOT async
        episodes_result.scalar_one.return_value = 0

        recent_result = Mock()  # all() is NOT async
        recent_result.all.return_value = []

        mock_db_session.execute.side_effect = [
            total_result,
            public_result,
            episodes_result,
            recent_result,
        ]

        # Act
        result = await user_podcast_service.get_user_dashboard(user_id=999)

        # Assert
        assert result["total_podcasts"] == 0
        assert result["public_podcasts"] == 0
        assert result["total_episodes"] == 0
        assert result["recent_episodes"] == []


# ============================================================================
# Test: add_user_to_podcast
# ============================================================================

class TestAddUserToPodcast:
    """Test suite for add_user_to_podcast method."""

    @pytest.mark.asyncio
    async def test_add_user_to_podcast_creates_new_association(
        self, user_podcast_service, mock_db_session
    ):
        """Should create new user-podcast association."""
        # Arrange
        existing_result = Mock()  # scalar_one_or_none is NOT async
        existing_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = existing_result

        # Act
        result = await user_podcast_service.add_user_to_podcast(
            user_id=1, podcast_id=1, role="owner"
        )

        # Assert
        assert result["user_id"] == 1
        assert result["podcast_id"] == 1
        assert result["role"] == "owner"
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_user_to_podcast_updates_existing(
        self, user_podcast_service, mock_db_session
    ):
        """Should update role if association already exists."""
        # Arrange
        existing = create_mock_user_podcast(user_id=1, role="viewer")

        existing_result = Mock()  # scalar_one_or_none is NOT async
        existing_result.scalar_one_or_none.return_value = existing
        mock_db_session.execute.return_value = existing_result

        # Act
        result = await user_podcast_service.add_user_to_podcast(
            user_id=1, podcast_id=1, role="editor"
        )

        # Assert
        assert result["role"] == "editor"
        assert existing.role == "editor"
        mock_db_session.add.assert_not_called()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_user_to_podcast_invalid_role_raises_error(
        self, user_podcast_service, mock_db_session
    ):
        """Should raise error for invalid role."""
        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await user_podcast_service.add_user_to_podcast(
                user_id=1, podcast_id=1, role="superadmin"
            )


# ============================================================================
# Test: remove_user_from_podcast
# ============================================================================

class TestRemoveUserFromPodcast:
    """Test suite for remove_user_from_podcast method."""

    @pytest.mark.asyncio
    async def test_remove_user_from_podcast_removes_association(
        self, user_podcast_service, mock_db_session
    ):
        """Should remove user-podcast association."""
        # Arrange
        user_podcast = create_mock_user_podcast(user_id=1, podcast_id=1)

        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.scalar_one_or_none.return_value = user_podcast
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.remove_user_from_podcast(
            user_id=1, podcast_id=1
        )

        # Assert
        assert result is True
        mock_db_session.delete.assert_called_once_with(user_podcast)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_user_from_podcast_not_found_returns_false(
        self, user_podcast_service, mock_db_session
    ):
        """Should return False when association not found."""
        # Arrange
        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.remove_user_from_podcast(
            user_id=999, podcast_id=1
        )

        # Assert
        assert result is False
        mock_db_session.delete.assert_not_called()


# ============================================================================
# Test: get_user_role
# ============================================================================

class TestGetUserRole:
    """Test suite for get_user_role method."""

    @pytest.mark.asyncio
    async def test_get_user_role_returns_role(
        self, user_podcast_service, mock_db_session
    ):
        """Should return user's role for podcast."""
        # Arrange
        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.scalar_one_or_none.return_value = "owner"
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.get_user_role(
            user_id=1, podcast_id=1
        )

        # Assert
        assert result == "owner"

    @pytest.mark.asyncio
    async def test_get_user_role_returns_none_when_no_access(
        self, user_podcast_service, mock_db_session
    ):
        """Should return None when user has no access."""
        # Arrange
        result_mock = Mock()  # one_or_none and scalar methods are NOT async
        result_mock.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = result_mock

        # Act
        result = await user_podcast_service.get_user_role(
            user_id=999, podcast_id=1
        )

        # Assert
        assert result is None


# ============================================================================
# Test: Service Constants
# ============================================================================

class TestServiceConstants:
    """Test suite for service class constants."""

    def test_valid_roles_constant(self, user_podcast_service):
        """Should define valid roles."""
        assert user_podcast_service.VALID_ROLES == {"owner", "editor", "viewer"}

    def test_role_hierarchy_constant(self, user_podcast_service):
        """Should define role hierarchy."""
        assert user_podcast_service.ROLE_HIERARCHY == {
            "owner": 3,
            "editor": 2,
            "viewer": 1,
        }
