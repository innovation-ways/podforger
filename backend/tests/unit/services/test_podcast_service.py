"""
Unit tests for PodcastService (DD-11).

Pure unit tests with mocked database session - NO DATABASE.
Tests cover CRUD operations, ownership validation, caster assignment, and statistics.

Target: 80%+ code coverage with comprehensive test cases.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.podcast_service import PodcastService
from app.models.podcast import Podcast
from app.models.associations import UserPodcast
from app.models.caster import Caster


# ============================================================================
# Test Data Factories
# ============================================================================


def create_mock_podcast(**kwargs):
    """Create mock Podcast object with defaults."""
    defaults = {
        "podcast_id": 1,
        "user_id": 1,
        "title": "Test Podcast",
        "description": "Test Description",
        "language_code": "en",
        "target_duration_minutes": 15,
        "topic_focus": None,
        "eligible_host_casters": [],
        "eligible_guest_casters": [],
        "is_active": True,
        "episode_frequency": None,
        "publication_schedule": None,
        "cover_image": None,
        "cover_image_content_type": None,
        "content_areas": [],
        "created_date": datetime.now(),
    }
    defaults.update(kwargs)

    mock_podcast = MagicMock(spec=Podcast)
    for key, value in defaults.items():
        setattr(mock_podcast, key, value)

    return mock_podcast


def create_mock_user_podcast(**kwargs):
    """Create mock UserPodcast object with defaults."""
    defaults = {
        "user_id": 1,
        "podcast_id": 1,
        "role": "owner",
    }
    defaults.update(kwargs)

    mock_up = MagicMock(spec=UserPodcast)
    for key, value in defaults.items():
        setattr(mock_up, key, value)

    return mock_up


def create_mock_caster(**kwargs):
    """Create mock Caster object with defaults."""
    defaults = {
        "caster_id": 1,
        "caster_name": "Test Caster",
        "is_active": True,
    }
    defaults.update(kwargs)

    mock_caster = MagicMock(spec=Caster)
    for key, value in defaults.items():
        setattr(mock_caster, key, value)

    return mock_caster


# ============================================================================
# Test Class: Podcast Creation
# ============================================================================


class TestPodcastCreation:
    """Test podcast creation with validation and ownership."""

    @pytest.mark.asyncio
    async def test_create_podcast_basic_success(self, mock_db_session):
        """Should create podcast with minimal required fields."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock flush to set podcast_id
        async def mock_flush():
            # Simulate database setting the ID
            for call in mock_db_session.add.call_args_list:
                obj = call[0][0]
                if isinstance(obj, Podcast):
                    obj.podcast_id = 1

        mock_db_session.flush.side_effect = mock_flush

        # Act
        podcast = await service.create_podcast(user_id=1, title="Tech News Daily")

        # Assert
        assert podcast is not None
        assert podcast.title == "Tech News Daily"
        assert podcast.language_code == "en"  # default
        assert podcast.target_duration_minutes == 15  # default
        assert podcast.is_active is True
        assert podcast.user_id == 1

        # Verify database calls
        assert mock_db_session.add.call_count == 2  # Podcast + UserPodcast
        mock_db_session.flush.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_podcast_full_configuration(self, mock_db_session):
        """Should create podcast with all configuration fields."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock caster validation
        mock_caster = create_mock_caster(caster_id=10, is_active=True)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_caster
        mock_db_session.execute.return_value = mock_result

        # Mock flush to set podcast_id
        async def mock_flush():
            for call in mock_db_session.add.call_args_list:
                obj = call[0][0]
                if isinstance(obj, Podcast):
                    obj.podcast_id = 1

        mock_db_session.flush.side_effect = mock_flush

        # Act
        podcast = await service.create_podcast(
            user_id=1,
            title="Tech News Daily",
            description="Daily tech news podcast",
            language_code="es",
            target_duration_minutes=30,
            topic_focus="Technology, AI, startups",
            eligible_host_casters=[10],
            eligible_guest_casters=[10],
        )

        # Assert
        assert podcast.title == "Tech News Daily"
        assert podcast.description == "Daily tech news podcast"
        assert podcast.language_code == "es"
        assert podcast.target_duration_minutes == 30
        assert podcast.topic_focus == "Technology, AI, startups"
        assert podcast.eligible_host_casters == [10]
        assert podcast.eligible_guest_casters == [10]

    @pytest.mark.asyncio
    async def test_create_podcast_invalid_language_code(self, mock_db_session):
        """Should reject invalid language code."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid language code"):
            await service.create_podcast(user_id=1, title="Podcast", language_code="invalid_lang")

        # Verify no database operations
        mock_db_session.add.assert_not_called()
        mock_db_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_podcast_duration_too_short(self, mock_db_session):
        """Should reject duration below minimum."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Duration must be between"):
            await service.create_podcast(user_id=1, title="Podcast", target_duration_minutes=3)

    @pytest.mark.asyncio
    async def test_create_podcast_duration_too_long(self, mock_db_session):
        """Should reject duration above maximum."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Duration must be between"):
            await service.create_podcast(user_id=1, title="Podcast", target_duration_minutes=200)

    @pytest.mark.asyncio
    async def test_create_podcast_nonexistent_caster(self, mock_db_session):
        """Should reject non-existent caster IDs."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock caster not found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Caster.*not found"):
            await service.create_podcast(user_id=1, title="Podcast", eligible_host_casters=[99999])

    @pytest.mark.asyncio
    async def test_create_podcast_inactive_caster(self, mock_db_session):
        """Should reject inactive caster IDs."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock inactive caster
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # is_active filter fails
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Caster.*not found or inactive"):
            await service.create_podcast(user_id=1, title="Podcast", eligible_host_casters=[10])

    @pytest.mark.asyncio
    async def test_create_podcast_creates_ownership_entry(self, mock_db_session):
        """Should create UserPodcast ownership entry with owner role."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock flush to set podcast_id
        async def mock_flush():
            for call in mock_db_session.add.call_args_list:
                obj = call[0][0]
                if isinstance(obj, Podcast):
                    obj.podcast_id = 123

        mock_db_session.flush.side_effect = mock_flush

        # Act
        await service.create_podcast(user_id=1, title="Podcast")

        # Assert - verify UserPodcast was created
        add_calls = mock_db_session.add.call_args_list
        assert len(add_calls) == 2  # Podcast + UserPodcast

        # Second call should be UserPodcast
        user_podcast_obj = add_calls[1][0][0]
        assert user_podcast_obj.user_id == 1
        assert user_podcast_obj.podcast_id == 123
        assert user_podcast_obj.role == "owner"


# ============================================================================
# Test Class: Podcast Retrieval
# ============================================================================


class TestPodcastRetrieval:
    """Test podcast retrieval operations."""

    @pytest.mark.asyncio
    async def test_get_podcast_found(self, mock_db_session):
        """Should return podcast when found."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1, title="Found Podcast")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        podcast = await service.get_podcast(podcast_id=1)

        # Assert
        assert podcast is not None
        assert podcast.podcast_id == 1
        assert podcast.title == "Found Podcast"
        mock_db_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_podcast_not_found(self, mock_db_session):
        """Should return None when podcast not found."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        podcast = await service.get_podcast(podcast_id=99999)

        # Assert
        assert podcast is None

    @pytest.mark.asyncio
    async def test_list_podcasts_all(self, mock_db_session):
        """Should list all podcasts when no user filter."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar.return_value = 3

        # Mock podcasts query
        podcasts_result = MagicMock()
        mock_podcasts = [
            create_mock_podcast(podcast_id=i, title=f"Podcast {i}") for i in range(1, 4)
        ]
        podcasts_result.scalars.return_value.all.return_value = mock_podcasts

        # Mock episode stats queries (completed count + public count + last date for each podcast)
        stats_results = []
        for _ in range(3):
            # Completed episodes count
            completed_result = MagicMock()
            completed_result.scalar.return_value = 0
            stats_results.append(completed_result)

            # Public episodes count
            public_result = MagicMock()
            public_result.scalar.return_value = 0
            stats_results.append(public_result)

            # Last episode date
            last_date_result = MagicMock()
            last_date_result.scalar.return_value = None
            stats_results.append(last_date_result)

        # Execute returns count, podcasts, then stats for each podcast
        mock_db_session.execute.side_effect = [count_result, podcasts_result] + stats_results

        # Act
        result = await service.list_podcasts()

        # Assert
        assert result["total_count"] == 3
        assert len(result["items"]) == 3
        assert result["page"] == 1
        assert result["page_size"] == 20

    @pytest.mark.asyncio
    async def test_list_podcasts_by_user(self, mock_db_session):
        """Should filter podcasts by user ownership."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar.return_value = 2

        # Mock podcasts query
        podcasts_result = MagicMock()
        mock_podcasts = [
            create_mock_podcast(podcast_id=1, user_id=1),
            create_mock_podcast(podcast_id=2, user_id=1),
        ]
        podcasts_result.scalars.return_value.all.return_value = mock_podcasts

        # Mock episode stats queries (completed count + public count + last date for each podcast)
        stats_results = []
        for _ in range(2):
            # Completed episodes count
            completed_result = MagicMock()
            completed_result.scalar.return_value = 0
            stats_results.append(completed_result)

            # Public episodes count
            public_result = MagicMock()
            public_result.scalar.return_value = 0
            stats_results.append(public_result)

            # Last episode date
            last_date_result = MagicMock()
            last_date_result.scalar.return_value = None
            stats_results.append(last_date_result)

        mock_db_session.execute.side_effect = [count_result, podcasts_result] + stats_results

        # Act
        result = await service.list_podcasts(user_id=1)

        # Assert
        assert result["total_count"] == 2
        assert len(result["items"]) == 2

    @pytest.mark.asyncio
    async def test_list_podcasts_pagination(self, mock_db_session):
        """Should apply pagination correctly."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar.return_value = 25

        # Mock podcasts query (page 2, size 10)
        podcasts_result = MagicMock()
        mock_podcasts = [
            create_mock_podcast(podcast_id=i)
            for i in range(11, 21)  # Second page
        ]
        podcasts_result.scalars.return_value.all.return_value = mock_podcasts

        # Mock episode stats queries (completed count + public count + last date for each podcast)
        stats_results = []
        for _ in range(10):
            # Completed episodes count
            completed_result = MagicMock()
            completed_result.scalar.return_value = 0
            stats_results.append(completed_result)

            # Public episodes count
            public_result = MagicMock()
            public_result.scalar.return_value = 0
            stats_results.append(public_result)

            # Last episode date
            last_date_result = MagicMock()
            last_date_result.scalar.return_value = None
            stats_results.append(last_date_result)

        mock_db_session.execute.side_effect = [count_result, podcasts_result] + stats_results

        # Act
        result = await service.list_podcasts(page=2, page_size=10)

        # Assert
        assert result["total_count"] == 25
        assert len(result["items"]) == 10
        assert result["page"] == 2
        assert result["page_size"] == 10

    @pytest.mark.asyncio
    async def test_list_podcasts_filter_active(self, mock_db_session):
        """Should filter by active status."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar.return_value = 3

        # Mock podcasts query
        podcasts_result = MagicMock()
        mock_podcasts = [create_mock_podcast(podcast_id=i, is_active=True) for i in range(1, 4)]
        podcasts_result.scalars.return_value.all.return_value = mock_podcasts

        # Mock episode stats queries (completed count + public count + last date for each podcast)
        stats_results = []
        for _ in range(3):
            # Completed episodes count
            completed_result = MagicMock()
            completed_result.scalar.return_value = 0
            stats_results.append(completed_result)

            # Public episodes count
            public_result = MagicMock()
            public_result.scalar.return_value = 0
            stats_results.append(public_result)

            # Last episode date
            last_date_result = MagicMock()
            last_date_result.scalar.return_value = None
            stats_results.append(last_date_result)

        mock_db_session.execute.side_effect = [count_result, podcasts_result] + stats_results

        # Act
        result = await service.list_podcasts(is_active=True)

        # Assert
        assert result["total_count"] == 3
        assert all(p.is_active for p in result["items"])


# ============================================================================
# Test Class: Access Control
# ============================================================================


class TestAccessControl:
    """Test user access control and role hierarchy."""

    @pytest.mark.asyncio
    async def test_check_user_access_owner_role(self, mock_db_session):
        """Should grant access to owner."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_up = create_mock_user_podcast(user_id=1, podcast_id=1, role="owner")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_up
        mock_db_session.execute.return_value = mock_result

        # Act
        has_access = await service.check_user_access(user_id=1, podcast_id=1, required_role="owner")

        # Assert
        assert has_access is True

    @pytest.mark.asyncio
    async def test_check_user_access_role_hierarchy(self, mock_db_session):
        """Should respect role hierarchy (owner > editor > viewer)."""
        # Arrange
        service = PodcastService(mock_db_session)

        # User has editor role
        mock_up = create_mock_user_podcast(role="editor")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_up
        mock_db_session.execute.return_value = mock_result

        # Act - should have viewer access
        has_viewer = await service.check_user_access(
            user_id=1, podcast_id=1, required_role="viewer"
        )

        # Act - should have editor access
        has_editor = await service.check_user_access(
            user_id=1, podcast_id=1, required_role="editor"
        )

        # Act - should NOT have owner access
        has_owner = await service.check_user_access(user_id=1, podcast_id=1, required_role="owner")

        # Assert
        assert has_viewer is True
        assert has_editor is True
        assert has_owner is False

    @pytest.mark.asyncio
    async def test_check_user_access_no_relationship(self, mock_db_session):
        """Should deny access when no user-podcast relationship exists."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        has_access = await service.check_user_access(
            user_id=99, podcast_id=1, required_role="viewer"
        )

        # Assert
        assert has_access is False

    @pytest.mark.asyncio
    async def test_get_user_podcast_role_found(self, mock_db_session):
        """Should return user's role for podcast."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = "editor"
        mock_db_session.execute.return_value = mock_result

        # Act
        role = await service.get_user_podcast_role(user_id=1, podcast_id=1)

        # Assert
        assert role == "editor"

    @pytest.mark.asyncio
    async def test_get_user_podcast_role_not_found(self, mock_db_session):
        """Should return None when no relationship exists."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act
        role = await service.get_user_podcast_role(user_id=99, podcast_id=1)

        # Assert
        assert role is None


# ============================================================================
# Test Class: Podcast Update
# ============================================================================


class TestPodcastUpdate:
    """Test podcast update operations with validation."""

    @pytest.mark.asyncio
    async def test_update_podcast_title(self, mock_db_session):
        """Should update podcast title."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1, title="Old Title")
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        updated = await service.update_podcast(podcast_id=1, title="New Title")

        # Assert
        assert updated.title == "New Title"
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_podcast_multiple_fields(self, mock_db_session):
        """Should update multiple fields at once."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.update_podcast(
            podcast_id=1,
            title="Updated Title",
            description="Updated Description",
            target_duration_minutes=30,
        )

        # Assert
        assert mock_podcast.title == "Updated Title"
        assert mock_podcast.description == "Updated Description"
        assert mock_podcast.target_duration_minutes == 30

    @pytest.mark.asyncio
    async def test_update_podcast_not_found(self, mock_db_session):
        """Should raise error when podcast not found."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.update_podcast(podcast_id=99999, title="New Title")

    @pytest.mark.asyncio
    async def test_update_podcast_validates_language_code(self, mock_db_session):
        """Should validate language code on update."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid language code"):
            await service.update_podcast(podcast_id=1, language_code="invalid")

    @pytest.mark.asyncio
    async def test_update_podcast_validates_duration(self, mock_db_session):
        """Should validate duration on update."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Duration must be between"):
            await service.update_podcast(podcast_id=1, target_duration_minutes=200)

    @pytest.mark.asyncio
    async def test_update_podcast_validates_casters(self, mock_db_session):
        """Should validate caster IDs on update."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)

        # First call: get_podcast
        get_result = MagicMock()
        get_result.scalar_one_or_none.return_value = mock_podcast

        # Second call: check if caster_id exists in casters table for this podcast (not found)
        check_caster_id_result = MagicMock()
        check_caster_id_result.scalar_one_or_none.return_value = None

        # Third call: validate_casters - check caster_ref_id in casters_ref (not found)
        validate_result = MagicMock()
        validate_result.scalar_one_or_none.return_value = None

        mock_db_session.execute.side_effect = [get_result, check_caster_id_result, validate_result]

        # Act & Assert
        with pytest.raises(ValueError, match="Caster.*not found"):
            await service.update_podcast(podcast_id=1, eligible_host_casters=[99999])


# ============================================================================
# Test Class: Podcast Deletion
# ============================================================================


class TestPodcastDeletion:
    """Test podcast deletion (soft delete)."""

    @pytest.mark.asyncio
    async def test_delete_podcast_soft_delete(self, mock_db_session):
        """Should set is_active to False (soft delete)."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1, is_active=True)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.delete_podcast(podcast_id=1)

        # Assert
        assert mock_podcast.is_active is False
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_podcast_not_found(self, mock_db_session):
        """Should raise error when podcast not found."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await service.delete_podcast(podcast_id=99999)


# ============================================================================
# Test Class: Collaboration Management
# ============================================================================


class TestCollaboration:
    """Test user collaboration features (add/remove users)."""

    @pytest.mark.asyncio
    async def test_add_user_to_podcast_viewer_role(self, mock_db_session):
        """Should add user with viewer role."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock check for existing relationship
        check_result = MagicMock()
        check_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = check_result

        # Act
        user_podcast = await service.add_user_to_podcast(podcast_id=1, user_id=2, role="viewer")

        # Assert
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_user_to_podcast_editor_role(self, mock_db_session):
        """Should add user with editor role."""
        # Arrange
        service = PodcastService(mock_db_session)

        check_result = MagicMock()
        check_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = check_result

        # Act
        await service.add_user_to_podcast(podcast_id=1, user_id=2, role="editor")

        # Assert
        mock_db_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_user_invalid_role(self, mock_db_session):
        """Should reject invalid role."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid role"):
            await service.add_user_to_podcast(podcast_id=1, user_id=2, role="invalid_role")

        mock_db_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_add_user_already_exists(self, mock_db_session):
        """Should reject duplicate user addition."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock existing relationship
        check_result = MagicMock()
        check_result.scalar_one_or_none.return_value = "viewer"
        mock_db_session.execute.return_value = check_result

        # Act & Assert
        with pytest.raises(ValueError, match="already has role"):
            await service.add_user_to_podcast(podcast_id=1, user_id=2, role="editor")

    @pytest.mark.asyncio
    async def test_remove_user_from_podcast_success(self, mock_db_session):
        """Should remove user from podcast."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock existing viewer relationship
        mock_up = create_mock_user_podcast(user_id=2, podcast_id=1, role="viewer")

        # First execute: find UserPodcast
        find_result = MagicMock()
        find_result.scalar_one_or_none.return_value = mock_up

        mock_db_session.execute.return_value = find_result

        # Act
        await service.remove_user_from_podcast(podcast_id=1, user_id=2)

        # Assert
        mock_db_session.delete.assert_called_once_with(mock_up)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_user_not_associated(self, mock_db_session):
        """Should raise error when user not associated."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not associated"):
            await service.remove_user_from_podcast(podcast_id=1, user_id=99)

    @pytest.mark.asyncio
    async def test_remove_last_owner_rejected(self, mock_db_session):
        """Should not allow removing last owner."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_up = create_mock_user_podcast(user_id=1, podcast_id=1, role="owner")

        # First execute: find UserPodcast
        find_result = MagicMock()
        find_result.scalar_one_or_none.return_value = mock_up

        # Second execute: count owners (only 1)
        count_result = MagicMock()
        count_result.scalar.return_value = 1

        mock_db_session.execute.side_effect = [find_result, count_result]

        # Act & Assert
        with pytest.raises(ValueError, match="Cannot remove last owner"):
            await service.remove_user_from_podcast(podcast_id=1, user_id=1)


# ============================================================================
# Test Class: Statistics
# ============================================================================


class TestStatistics:
    """Test podcast statistics retrieval."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats_with_episodes(self, mock_db_session):
        """Should calculate statistics from episodes."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock episode count
        count_result = MagicMock()
        count_result.scalar.return_value = 5

        # Mock last episode date
        date_result = MagicMock()
        date_result.scalar_one_or_none.return_value = datetime(2025, 10, 25)

        # Mock total duration (5 episodes * 1800 seconds = 9000 seconds)
        duration_result = MagicMock()
        duration_result.scalar.return_value = 9000

        mock_db_session.execute.side_effect = [count_result, date_result, duration_result]

        # Act
        stats = await service.get_podcast_stats(podcast_id=1)

        # Assert
        assert stats["episode_count"] == 5
        assert stats["last_episode_date"] == datetime(2025, 10, 25)
        assert stats["total_duration_minutes"] == 150  # 9000 / 60

    @pytest.mark.asyncio
    async def test_get_podcast_stats_no_episodes(self, mock_db_session):
        """Should return zero stats when no episodes."""
        # Arrange
        service = PodcastService(mock_db_session)

        # Mock episode count = 0
        count_result = MagicMock()
        count_result.scalar.return_value = 0

        # Mock no last episode
        date_result = MagicMock()
        date_result.scalar_one_or_none.return_value = None

        # Mock total duration = 0
        duration_result = MagicMock()
        duration_result.scalar.return_value = 0

        mock_db_session.execute.side_effect = [count_result, date_result, duration_result]

        # Act
        stats = await service.get_podcast_stats(podcast_id=1)

        # Assert
        assert stats["episode_count"] == 0
        assert stats["last_episode_date"] is None
        assert stats["total_duration_minutes"] == 0

    @pytest.mark.asyncio
    async def test_get_podcast_count(self, mock_db_session):
        """Should return podcast count for user."""
        # Arrange
        service = PodcastService(mock_db_session)

        count_result = MagicMock()
        count_result.scalar.return_value = 3
        mock_db_session.execute.return_value = count_result

        # Act
        result = await service.get_podcast_count(user_id=1)

        # Assert
        assert result["count"] == 3
        assert result["has_podcasts"] is True

    @pytest.mark.asyncio
    async def test_get_podcast_count_empty(self, mock_db_session):
        """Should indicate no podcasts when count is zero."""
        # Arrange
        service = PodcastService(mock_db_session)

        count_result = MagicMock()
        count_result.scalar.return_value = 0
        mock_db_session.execute.return_value = count_result

        # Act
        result = await service.get_podcast_count(user_id=99)

        # Assert
        assert result["count"] == 0
        assert result["has_podcasts"] is False


# ============================================================================
# Test Class: F058 Features
# ============================================================================


class TestF058Features:
    """Test F058 enhanced features (cover image, publication schedule, etc.)."""

    @pytest.mark.asyncio
    async def test_update_daily_publication_schedule(self, mock_db_session):
        """Should validate daily schedule requires time_of_day."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.update_podcast(
            podcast_id=1, episode_frequency="daily", publication_schedule={"time_of_day": "09:00"}
        )

        # Assert
        assert mock_podcast.episode_frequency == "daily"
        assert mock_podcast.publication_schedule == {"time_of_day": "09:00"}

    @pytest.mark.asyncio
    async def test_update_daily_schedule_missing_time(self, mock_db_session):
        """Should reject daily schedule without time_of_day."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="time_of_day"):
            await service.update_podcast(
                podcast_id=1, episode_frequency="daily", publication_schedule={}
            )

    @pytest.mark.asyncio
    async def test_update_weekly_publication_schedule(self, mock_db_session):
        """Should validate weekly schedule requires day_of_week and time_of_day."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.update_podcast(
            podcast_id=1,
            episode_frequency="weekly",
            publication_schedule={"day_of_week": "monday", "time_of_day": "09:00"},
        )

        # Assert
        assert mock_podcast.episode_frequency == "weekly"
        assert mock_podcast.publication_schedule["day_of_week"] == "monday"

    @pytest.mark.asyncio
    async def test_update_weekly_schedule_missing_fields(self, mock_db_session):
        """Should reject weekly schedule without required fields."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="day_of_week.*time_of_day"):
            await service.update_podcast(
                podcast_id=1,
                episode_frequency="weekly",
                publication_schedule={"time_of_day": "09:00"},  # Missing day_of_week
            )

    @pytest.mark.asyncio
    async def test_update_content_areas_max_limit(self, mock_db_session):
        """Should enforce maximum 5 content areas."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Maximum.*content areas"):
            await service.update_podcast(
                podcast_id=1,
                content_area_ids=[1, 2, 3, 4, 5, 6],  # 6 areas (exceeds limit)
            )

    @pytest.mark.asyncio
    async def test_get_cover_image_returns_default_when_none(self, mock_db_session):
        """Should return default logo when no cover image exists."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(podcast_id=1, cover_image=None)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        with patch("app.services.cover_image_service.get_default_podcast_logo") as mock_default:
            mock_default.return_value = (b"default_logo", "image/png")
            result = await service.get_cover_image(podcast_id=1)

        # Assert - returns default logo when no custom cover
        assert result == (b"default_logo", "image/png")
        mock_default.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_cover_image_success(self, mock_db_session):
        """Should retrieve cover image binary data."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_image_bytes = b"fake_image_data"
        mock_podcast = create_mock_podcast(
            podcast_id=1, cover_image=mock_image_bytes, cover_image_content_type="image/jpeg"
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        image_bytes, content_type = await service.get_cover_image(podcast_id=1)

        # Assert
        assert image_bytes == mock_image_bytes
        assert content_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_get_enhanced_detail_not_found(self, mock_db_session):
        """Should raise error when podcast not found."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Podcast.*not found"):
            await service.get_enhanced_detail(podcast_id=99999)


# ============================================================================
# Test Class: Schedule Synchronization (F099)
# ============================================================================


class TestScheduleSynchronization:
    """Test that schedule changes sync to scheduled_tasks table via EpisodeSchedulingService."""

    @pytest.mark.asyncio
    async def test_update_schedule_frequency_calls_scheduling_service(self, mock_db_session):
        """Should call EpisodeSchedulingService when episode_frequency changes."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(
            podcast_id=13,
            episode_frequency="daily",
            publication_schedule={"time_of_day": "09:00"},
            target_duration_minutes=15,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act - change frequency from daily to weekly
        with patch(
            "app.services.episode_scheduling_service.EpisodeSchedulingService"
        ) as mock_scheduling_class:
            mock_scheduling_service = AsyncMock()
            mock_scheduling_class.return_value = mock_scheduling_service

            await service.update_podcast(
                podcast_id=13,
                episode_frequency="weekly",
                publication_schedule={"day_of_week": 0, "time_of_day": "09:00"},
            )

            # Assert - EpisodeSchedulingService should be called
            mock_scheduling_service.update_episode_schedules.assert_called_once()
            call_kwargs = mock_scheduling_service.update_episode_schedules.call_args.kwargs
            assert call_kwargs["podcast_id"] == 13
            assert call_kwargs["episode_frequency"] == "weekly"

    @pytest.mark.asyncio
    async def test_update_schedule_time_calls_scheduling_service(self, mock_db_session):
        """Should call EpisodeSchedulingService when publication_schedule changes."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(
            podcast_id=13,
            episode_frequency="daily",
            publication_schedule={"time_of_day": "09:00"},
            target_duration_minutes=15,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act - change time from 09:00 to 14:00
        with patch(
            "app.services.episode_scheduling_service.EpisodeSchedulingService"
        ) as mock_scheduling_class:
            mock_scheduling_service = AsyncMock()
            mock_scheduling_class.return_value = mock_scheduling_service

            await service.update_podcast(
                podcast_id=13,
                publication_schedule={"time_of_day": "14:00"},
            )

            # Assert - EpisodeSchedulingService should be called
            mock_scheduling_service.update_episode_schedules.assert_called_once()
            call_kwargs = mock_scheduling_service.update_episode_schedules.call_args.kwargs
            assert call_kwargs["podcast_id"] == 13

    @pytest.mark.asyncio
    async def test_update_non_schedule_fields_does_not_call_scheduling_service(
        self, mock_db_session
    ):
        """Should NOT call EpisodeSchedulingService when non-schedule fields change."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(
            podcast_id=13,
            title="Old Title",
            episode_frequency="daily",
            publication_schedule={"time_of_day": "09:00"},
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act - only change title, not schedule
        with patch(
            "app.services.episode_scheduling_service.EpisodeSchedulingService"
        ) as mock_scheduling_class:
            mock_scheduling_service = AsyncMock()
            mock_scheduling_class.return_value = mock_scheduling_service

            await service.update_podcast(
                podcast_id=13,
                title="New Title",
            )

            # Assert - EpisodeSchedulingService should NOT be called
            mock_scheduling_service.update_episode_schedules.assert_not_called()

    @pytest.mark.asyncio
    async def test_schedule_update_failure_does_not_fail_podcast_update(
        self, mock_db_session
    ):
        """Should log error but not fail podcast update if EpisodeSchedulingService fails."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(
            podcast_id=13,
            episode_frequency="daily",
            publication_schedule={"time_of_day": "09:00"},
            target_duration_minutes=15,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act - scheduling service raises error
        with patch(
            "app.services.episode_scheduling_service.EpisodeSchedulingService"
        ) as mock_scheduling_class:
            mock_scheduling_service = AsyncMock()
            mock_scheduling_service.update_episode_schedules.side_effect = Exception(
                "Database error"
            )
            mock_scheduling_class.return_value = mock_scheduling_service

            # Should not raise - error is caught and logged
            result = await service.update_podcast(
                podcast_id=13,
                episode_frequency="weekly",
                publication_schedule={"day_of_week": 0, "time_of_day": "09:00"},
            )

            # Assert - podcast update should succeed despite scheduling error
            assert result.episode_frequency == "weekly"
            mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_schedule_update_converts_snake_case_to_camel_case(self, mock_db_session):
        """Should convert snake_case keys to camelCase for EpisodeSchedulingService."""
        # Arrange
        service = PodcastService(mock_db_session)

        mock_podcast = create_mock_podcast(
            podcast_id=13,
            episode_frequency="weekly",
            publication_schedule={"day_of_week": 1, "time_of_day": "10:00"},
            target_duration_minutes=15,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_podcast
        mock_db_session.execute.return_value = mock_result

        # Act
        with patch(
            "app.services.episode_scheduling_service.EpisodeSchedulingService"
        ) as mock_scheduling_class:
            mock_scheduling_service = AsyncMock()
            mock_scheduling_class.return_value = mock_scheduling_service

            await service.update_podcast(
                podcast_id=13,
                publication_schedule={"day_of_week": 2, "time_of_day": "11:00"},
            )

            # Assert - schedule should be passed with camelCase keys
            call_kwargs = mock_scheduling_service.update_episode_schedules.call_args.kwargs
            schedule = call_kwargs.get("publication_schedule", {})
            assert "dayOfWeek" in schedule or "day_of_week" not in schedule
