"""
Unit tests for UserProfileService (DD-17 Phase 8).

Following strict TDD - comprehensive tests for user profile management.
Tests cover user profile viewing, updating, activity stats, preferences, and avatars.
"""

import pytest
import pytest_asyncio
from datetime import datetime
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from PIL import Image

from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.associations import UserPodcast
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.services.user_profile_service import UserProfileService
from tests.utils.factories import TestDataFactory


@pytest_asyncio.fixture
async def sample_user(session, factory):
    """Sample user for testing."""
    user = await factory.create_user(
        session,
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role="user",
        is_active=True,
        is_verified=True,
        timezone="UTC",
        country="US",
        preferred_language="en",
        created_date=datetime(2024, 1, 1),
        last_login=datetime(2024, 1, 15),
    )
    return user


@pytest_asyncio.fixture
async def sample_user_with_avatar(session, factory):
    """Sample user with avatar for testing."""
    user = await factory.create_user(
        session,
        email="avatar@example.com",
        first_name="John",
        last_name="Doe",
        role="user",
        is_active=True,
        is_verified=True,
        avatar_data=b"fake_image_data",
        avatar_mime_type="image/jpeg",
        avatar_updated_date=datetime(2024, 1, 15),
    )
    return user


@pytest_asyncio.fixture
async def sample_preferences(session, sample_user):
    """Sample user preferences for testing."""
    return UserPreference(
        preference_id=1,
        user_id=sample_user.id,
        theme="dark",
        email_on_episode_complete=True,
        email_on_episode_error=True,
        email_on_podcast_invite=True,
        email_weekly_digest=False,
        email_marketing=False,
        created_date=datetime(2024, 1, 1),
        updated_date=datetime(2024, 1, 1),
    )


class TestUserProfileRetrieval:
    """Test user profile viewing operations."""

    @pytest.mark.asyncio
    async def test_get_user_profile(self, sample_user):
        """Test fetching user profile."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        profile = await service.get_user_profile(user_id=sample_user.id)

        assert profile is not None
        # Service returns camelCase keys to match schema aliases
        assert profile["userId"] == sample_user.id
        assert profile["email"] == "test@example.com"
        assert profile["firstName"] == "John"
        assert profile["lastName"] == "Doe"
        assert profile["role"] == "user"
        assert profile["isActive"] is True
        assert profile["timezone"] == "UTC"
        assert profile["country"] == "US"
        assert profile["preferredLanguage"] == "en"
        assert profile["hasAvatar"] is False

    @pytest.mark.asyncio
    async def test_get_nonexistent_user_returns_none(self):
        """Test getting nonexistent user profile returns None."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        profile = await service.get_user_profile(user_id=9999)

        assert profile is None

    @pytest.mark.asyncio
    async def test_get_user_profile_with_avatar(self, sample_user_with_avatar):
        """Test fetching user profile with avatar."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        profile = await service.get_user_profile(user_id=sample_user_with_avatar.id)

        assert profile is not None
        # Service returns camelCase keys to match schema aliases
        assert profile["hasAvatar"] is True
        # Note: avatar_updated_date is not included in get_user_profile response
        # It's available via upload_avatar response or direct user model access


class TestUserProfileUpdate:
    """Test user profile update operations."""

    @pytest.mark.asyncio
    async def test_update_user_profile_first_name(self, sample_user):
        """Test updating user first name."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.first_name = "Jane"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            first_name="Jane",
        )

        assert updated is not None
        # Service returns camelCase keys to match schema aliases
        assert updated["firstName"] == "Jane"
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_profile_last_name(self, sample_user):
        """Test updating user last name."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.last_name = "Smith"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            last_name="Smith",
        )

        assert updated is not None
        # Service returns camelCase keys to match schema aliases
        assert updated["lastName"] == "Smith"

    @pytest.mark.asyncio
    async def test_update_nonexistent_user_returns_none(self):
        """Test updating nonexistent user returns None."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.update_user_profile(
            user_id=9999,
            first_name="Test",
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_update_email(self, sample_user):
        """Test updating user email."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.email = "newemail@example.com"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            email="newemail@example.com",
        )

        assert updated is not None
        assert updated["email"] == "newemail@example.com"

    @pytest.mark.asyncio
    async def test_update_timezone(self, sample_user):
        """Test updating user timezone."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.timezone = "America/New_York"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            timezone="America/New_York",
        )

        assert updated is not None
        assert updated["timezone"] == "America/New_York"

    @pytest.mark.asyncio
    async def test_update_country(self, sample_user):
        """Test updating user country."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.country = "GB"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            country="GB",
        )

        assert updated is not None
        assert updated["country"] == "GB"

    @pytest.mark.asyncio
    async def test_update_preferred_language(self, sample_user):
        """Test updating user preferred language."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.preferred_language = "es"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            preferred_language="es",
        )

        assert updated is not None
        # Service returns camelCase keys to match schema aliases
        assert updated["preferredLanguage"] == "es"

    @pytest.mark.asyncio
    async def test_update_multiple_fields(self, sample_user):
        """Test updating multiple profile fields at once."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        sample_user.first_name = "Jane"
        sample_user.last_name = "Smith"
        sample_user.timezone = "Europe/London"
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_profile(
            user_id=sample_user.id,
            first_name="Jane",
            last_name="Smith",
            timezone="Europe/London",
        )

        assert updated is not None
        # Service returns camelCase keys to match schema aliases
        assert updated["firstName"] == "Jane"
        assert updated["lastName"] == "Smith"
        assert updated["timezone"] == "Europe/London"


class TestUserActivityStats:
    """Test user activity statistics."""

    @pytest.mark.asyncio
    async def test_get_user_activity_stats_with_podcasts(self, sample_user):
        """Test getting user activity statistics with podcasts."""
        session = AsyncMock(spec=AsyncSession)

        # Mock owner count query
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = 2

        # Mock collaborator count query
        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = 1

        # Mock podcast IDs query
        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = [(1,), (2,), (3,)]

        # Mock episodes count query
        mock_episodes_result = MagicMock()
        mock_episodes_result.scalar.return_value = 10

        # Mock last active query
        mock_last_active_result = MagicMock()
        mock_last_active_result.scalar.return_value = datetime(2024, 1, 15)

        # Setup execute to return different mocks based on call order
        session.execute = AsyncMock(
            side_effect=[
                mock_owner_result,
                mock_collab_result,
                mock_podcast_ids_result,
                mock_episodes_result,
                mock_last_active_result,
            ]
        )

        service = UserProfileService(session)
        stats = await service.get_user_activity_stats(user_id=sample_user.id)

        assert "podcasts_created" in stats
        assert stats["podcasts_created"] == 2
        assert "podcasts_collaborating" in stats
        assert stats["podcasts_collaborating"] == 1
        assert "total_episodes" in stats
        assert stats["total_episodes"] == 10
        assert "total_listening_time_minutes" in stats
        assert stats["total_listening_time_minutes"] == 300  # 10 * 30
        assert "last_active_date" in stats
        assert stats["last_active_date"] == datetime(2024, 1, 15)

    @pytest.mark.asyncio
    async def test_activity_stats_for_inactive_user(self, sample_user):
        """Test activity stats for user with no activity."""
        session = AsyncMock(spec=AsyncSession)

        # Mock owner count query
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = 0

        # Mock collaborator count query
        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = 0

        # Mock podcast IDs query (empty)
        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = []

        # Setup execute to return different mocks based on call order
        session.execute = AsyncMock(
            side_effect=[
                mock_owner_result,
                mock_collab_result,
                mock_podcast_ids_result,
            ]
        )

        service = UserProfileService(session)
        stats = await service.get_user_activity_stats(user_id=sample_user.id)

        # Should return zeros for user with no activity
        assert stats["podcasts_created"] == 0
        assert stats["podcasts_collaborating"] == 0
        assert stats["total_episodes"] == 0
        assert stats["total_listening_time_minutes"] == 0
        assert stats["last_active_date"] is None


class TestUserPreferences:
    """Test user preferences management."""

    @pytest.mark.asyncio
    async def test_get_user_preferences_existing(self, sample_user, sample_preferences):
        """Test getting existing user preferences."""
        session = AsyncMock(spec=AsyncSession)

        # Set user preferences
        sample_user.preferences = sample_preferences

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        prefs = await service.get_user_preferences(user_id=sample_user.id)

        assert prefs is not None
        assert prefs["preference_id"] == 1
        assert prefs["user_id"] == sample_user.id
        assert prefs["theme"] == "dark"
        assert prefs["email_on_episode_complete"] is True
        assert prefs["email_on_episode_error"] is True
        assert prefs["email_on_podcast_invite"] is True
        assert prefs["email_weekly_digest"] is False
        assert prefs["email_marketing"] is False

    @pytest.mark.asyncio
    async def test_get_user_preferences_creates_defaults(self, sample_user):
        """Test getting preferences creates defaults if none exist."""
        session = AsyncMock(spec=AsyncSession)

        # User has no preferences
        sample_user.preferences = None

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.add = MagicMock()
        session.commit = AsyncMock()

        # Mock the refresh to set preferences
        async def mock_refresh(obj):
            if isinstance(obj, UserPreference):
                obj.preference_id = 1
                sample_user.preferences = obj

        session.refresh = AsyncMock(side_effect=mock_refresh)

        service = UserProfileService(session)
        prefs = await service.get_user_preferences(user_id=sample_user.id)

        assert prefs is not None
        assert prefs["theme"] == "system"
        assert prefs["email_on_episode_complete"] is True
        assert prefs["email_on_episode_error"] is True
        assert prefs["email_on_podcast_invite"] is True
        assert prefs["email_weekly_digest"] is False
        assert prefs["email_marketing"] is False
        session.add.assert_called_once()
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_preferences_for_nonexistent_user(self):
        """Test getting preferences for nonexistent user returns None."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        prefs = await service.get_user_preferences(user_id=9999)

        assert prefs is None

    @pytest.mark.asyncio
    async def test_update_user_preferences(self, sample_user, sample_preferences):
        """Test updating user preferences."""
        session = AsyncMock(spec=AsyncSession)

        # Set user preferences
        sample_user.preferences = sample_preferences

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            theme="light",
            email_on_episode_complete=False,
        )

        assert updated is not None
        assert updated["theme"] == "light"
        assert updated["email_on_episode_complete"] is False
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_preferences_creates_if_missing(self, sample_user):
        """Test updating preferences creates them if they don't exist."""
        session = AsyncMock(spec=AsyncSession)

        # User has no preferences
        sample_user.preferences = None

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.add = MagicMock()
        session.commit = AsyncMock()

        # Mock the refresh to set preference_id
        async def mock_refresh(obj):
            if isinstance(obj, UserPreference):
                obj.preference_id = 1

        session.refresh = AsyncMock(side_effect=mock_refresh)

        service = UserProfileService(session)
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            theme="dark",
        )

        assert updated is not None
        assert updated["theme"] == "dark"
        session.add.assert_called_once()
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_preferences_partial_update(self, sample_user, sample_preferences):
        """Test partial update of preferences only changes specified fields."""
        session = AsyncMock(spec=AsyncSession)

        # Set user preferences
        sample_user.preferences = sample_preferences
        original_theme = sample_preferences.theme

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_weekly_digest=True,  # Only update this field
        )

        assert updated is not None
        assert updated["email_weekly_digest"] is True
        # Other fields should remain unchanged
        assert updated["theme"] == original_theme
        assert updated["email_on_episode_complete"] is True

    @pytest.mark.asyncio
    async def test_update_preferences_for_nonexistent_user(self):
        """Test updating preferences for nonexistent user returns None."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.update_user_preferences(
            user_id=9999,
            theme="dark",
        )

        assert result is None


class TestNotificationPreferencesToggle:
    """
    Test individual notification toggle updates.

    These tests verify that each notification preference can be updated
    independently using snake_case field names (as sent by the frontend
    after the camelCase to snake_case conversion fix).

    Bug fix regression tests - see: notification toggle persistence issue
    """

    @pytest.mark.asyncio
    async def test_toggle_email_on_episode_complete(self, sample_user, sample_preferences):
        """Test toggling email_on_episode_complete notification."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # Toggle from True to False
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_on_episode_complete=False,
        )

        assert updated is not None
        assert updated["email_on_episode_complete"] is False
        # Other notification settings should remain unchanged
        assert updated["email_on_episode_error"] is True
        assert updated["email_on_podcast_invite"] is True
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_toggle_email_on_episode_error(self, sample_user, sample_preferences):
        """Test toggling email_on_episode_error notification."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # Toggle from True to False
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_on_episode_error=False,
        )

        assert updated is not None
        assert updated["email_on_episode_error"] is False
        assert updated["email_on_episode_complete"] is True
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_toggle_email_on_podcast_invite(self, sample_user, sample_preferences):
        """Test toggling email_on_podcast_invite notification."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # Toggle from True to False
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_on_podcast_invite=False,
        )

        assert updated is not None
        assert updated["email_on_podcast_invite"] is False
        assert updated["email_on_episode_complete"] is True
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_toggle_email_weekly_digest(self, sample_user, sample_preferences):
        """Test toggling email_weekly_digest notification."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # Toggle from False to True
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_weekly_digest=True,
        )

        assert updated is not None
        assert updated["email_weekly_digest"] is True
        assert updated["email_marketing"] is False  # Should remain unchanged
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_toggle_email_marketing(self, sample_user, sample_preferences):
        """Test toggling email_marketing notification."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # Toggle from False to True
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_marketing=True,
        )

        assert updated is not None
        assert updated["email_marketing"] is True
        assert updated["email_weekly_digest"] is False  # Should remain unchanged
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_toggle_multiple_notifications_sequentially(
        self, sample_user, sample_preferences
    ):
        """Test toggling multiple notifications one at a time (like the UI does)."""
        session = AsyncMock(spec=AsyncSession)
        sample_user.preferences = sample_preferences

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        service = UserProfileService(session)

        # First toggle: email_weekly_digest True
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_weekly_digest=True,
        )
        assert updated["email_weekly_digest"] is True

        # Second toggle: email_marketing True
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_marketing=True,
        )
        assert updated["email_marketing"] is True
        # email_weekly_digest should still be True
        assert updated["email_weekly_digest"] is True

        # Third toggle: email_on_episode_complete False
        updated = await service.update_user_preferences(
            user_id=sample_user.id,
            email_on_episode_complete=False,
        )
        assert updated["email_on_episode_complete"] is False
        # Previous changes should persist
        assert updated["email_weekly_digest"] is True
        assert updated["email_marketing"] is True


class TestAvatarOperations:
    """Test avatar upload, retrieval, and deletion."""

    @pytest.mark.asyncio
    async def test_upload_avatar_success(self, sample_user):
        """Test successful avatar upload."""
        session = AsyncMock(spec=AsyncSession)

        # Create a simple test image
        img = Image.new("RGB", (100, 100), color="red")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()

        service = UserProfileService(session)
        result = await service.upload_avatar(
            user_id=sample_user.id,
            avatar_data=avatar_data,
            mime_type="image/jpeg",
        )

        assert result["success"] is True
        assert result["has_avatar"] is True
        assert "avatar_updated_date" in result
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_avatar_too_large(self, sample_user):
        """Test avatar upload with file too large."""
        session = AsyncMock(spec=AsyncSession)
        service = UserProfileService(session)

        # Create data larger than 5MB
        large_data = b"x" * (6 * 1024 * 1024)

        with pytest.raises(ValueError, match="Avatar file too large"):
            await service.upload_avatar(
                user_id=sample_user.id,
                avatar_data=large_data,
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_invalid_format(self, sample_user):
        """Test avatar upload with invalid format."""
        session = AsyncMock(spec=AsyncSession)
        service = UserProfileService(session)

        with pytest.raises(ValueError, match="Invalid avatar format"):
            await service.upload_avatar(
                user_id=sample_user.id,
                avatar_data=b"fake_data",
                mime_type="image/bmp",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_invalid_image(self, sample_user):
        """Test avatar upload with invalid image data."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)

        with pytest.raises(ValueError, match="Invalid image file"):
            await service.upload_avatar(
                user_id=sample_user.id,
                avatar_data=b"not_an_image",
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_user_not_found(self):
        """Test avatar upload for nonexistent user."""
        session = AsyncMock(spec=AsyncSession)

        # Create a simple test image
        img = Image.new("RGB", (100, 100), color="red")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)

        with pytest.raises(ValueError, match="User not found"):
            await service.upload_avatar(
                user_id=9999,
                avatar_data=avatar_data,
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_resizes_correctly(self, sample_user):
        """Test avatar upload resizes image to 512x512."""
        session = AsyncMock(spec=AsyncSession)

        # Create a large test image
        img = Image.new("RGB", (1000, 1000), color="blue")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()

        service = UserProfileService(session)
        result = await service.upload_avatar(
            user_id=sample_user.id,
            avatar_data=avatar_data,
            mime_type="image/jpeg",
        )

        assert result["success"] is True
        # Check that avatar_data was set (resized image)
        assert sample_user.avatar_data is not None
        assert sample_user.avatar_mime_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_get_avatar_success(self, sample_user_with_avatar):
        """Test successful avatar retrieval."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.get_avatar(user_id=sample_user_with_avatar.id)

        assert result is not None
        avatar_data, mime_type = result
        assert avatar_data == b"fake_image_data"
        assert mime_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_get_avatar_user_not_found(self):
        """Test avatar retrieval for nonexistent user."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.get_avatar(user_id=9999)

        assert result is None

    @pytest.mark.asyncio
    async def test_get_avatar_no_avatar(self, sample_user):
        """Test avatar retrieval when user has no avatar."""
        session = AsyncMock(spec=AsyncSession)

        # User has no avatar
        sample_user.avatar_data = None

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.get_avatar(user_id=sample_user.id)

        assert result is None

    @pytest.mark.asyncio
    async def test_delete_avatar_success(self, sample_user_with_avatar):
        """Test successful avatar deletion."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        session.execute = AsyncMock(return_value=mock_result)
        session.commit = AsyncMock()

        service = UserProfileService(session)
        result = await service.delete_avatar(user_id=sample_user_with_avatar.id)

        assert result is True
        assert sample_user_with_avatar.avatar_data is None
        assert sample_user_with_avatar.avatar_mime_type is None
        assert sample_user_with_avatar.avatar_updated_date is not None
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_avatar_user_not_found(self):
        """Test avatar deletion for nonexistent user."""
        session = AsyncMock(spec=AsyncSession)

        # Mock database query returning None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=mock_result)

        service = UserProfileService(session)
        result = await service.delete_avatar(user_id=9999)

        assert result is False
