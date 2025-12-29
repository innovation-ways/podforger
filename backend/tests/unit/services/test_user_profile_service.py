"""
Unit tests for UserProfileService (DD-17 Phase 9).

Following strict TDD - comprehensive tests for user profile management.
Tests cover user profile viewing, updating, activity stats, preferences, and avatars.

Coverage target: 80%+ with all edge cases and error conditions tested.
"""

import pytest
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession
from PIL import Image

from app.models.user import User
from app.models.user_preference import UserPreference
from app.models.associations import UserPodcast
from app.models.podcast import Podcast
from app.models.episode import Episode
from app.services.user_profile_service import UserProfileService


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def sample_user():
    """Sample user for testing."""
    return User(
        id=1,
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role="user",
        is_active=True,
        is_verified=True,
        timezone="UTC",
        country="US",
        preferred_language="en",
        avatar_data=None,  # has_avatar is computed from this
        avatar_updated_date=None,
        created_date=datetime(2024, 1, 1),
        last_login=datetime(2024, 1, 15),
        updated_date=datetime(2024, 1, 1),
    )


@pytest.fixture
def sample_user_with_avatar():
    """Sample user with avatar for testing."""
    return User(
        id=2,
        email="avatar@example.com",
        first_name="Jane",
        last_name="Smith",
        role="user",
        is_active=True,
        is_verified=True,
        avatar_data=b"fake_image_data",
        avatar_mime_type="image/jpeg",
        avatar_updated_date=datetime(2024, 1, 15),
        created_date=datetime(2024, 1, 1),
        updated_date=datetime(2024, 1, 1),
    )


@pytest.fixture
def sample_preferences():
    """Sample user preferences for testing."""
    return UserPreference(
        preference_id=1,
        user_id=1,
        theme="dark",
        email_on_episode_complete=True,
        email_on_episode_error=True,
        email_on_podcast_invite=True,
        email_weekly_digest=False,
        email_marketing=False,
        created_date=datetime(2024, 1, 1),
        updated_date=datetime(2024, 1, 1),
    )


@pytest.fixture
def mock_session():
    """Mock AsyncSession for unit tests."""
    session = AsyncMock(spec=AsyncSession)
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    session.close = AsyncMock()
    return session


# ============================================================================
# Test Classes
# ============================================================================


class TestUserProfileRetrieval:
    """Test user profile viewing operations."""

    @pytest.mark.asyncio
    async def test_get_user_profile_success(self, mock_session, sample_user):
        """Should return user profile dict when user exists."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        profile = await service.get_user_profile(user_id=1)

        # Assert
        assert profile is not None
        assert profile["user_id"] == 1
        assert profile["email"] == "test@example.com"
        assert profile["first_name"] == "John"
        assert profile["last_name"] == "Doe"
        assert profile["role"] == "user"
        assert profile["is_active"] is True
        assert profile["is_verified"] is True
        assert profile["timezone"] == "UTC"
        assert profile["country"] == "US"
        assert profile["preferred_language"] == "en"
        assert profile["has_avatar"] is False
        assert profile["avatar_updated_date"] is None
        assert profile["created_date"] == datetime(2024, 1, 1)
        assert profile["last_login"] == datetime(2024, 1, 15)

    @pytest.mark.asyncio
    async def test_get_user_profile_not_found(self, mock_session):
        """Should return None when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        profile = await service.get_user_profile(user_id=9999)

        # Assert
        assert profile is None

    @pytest.mark.asyncio
    async def test_get_user_profile_with_avatar(self, mock_session, sample_user_with_avatar):
        """Should return profile with avatar info when user has avatar."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        profile = await service.get_user_profile(user_id=2)

        # Assert
        assert profile is not None
        assert profile["user_id"] == 2
        assert profile["has_avatar"] is True
        assert profile["avatar_updated_date"] == datetime(2024, 1, 15)


class TestUserProfileUpdate:
    """Test user profile update operations."""

    @pytest.mark.asyncio
    async def test_update_user_profile_single_field(self, mock_session, sample_user):
        """Should update single field when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            first_name="Jane",
        )

        # Assert
        assert updated is not None
        assert sample_user.first_name == "Jane"
        assert sample_user.updated_date is not None
        mock_session.commit.assert_called_once()
        mock_session.refresh.assert_called_once_with(sample_user)

    @pytest.mark.asyncio
    async def test_update_user_profile_multiple_fields(self, mock_session, sample_user):
        """Should update multiple fields when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            first_name="Jane",
            last_name="Smith",
            timezone="America/New_York",
            country="GB",
        )

        # Assert
        assert updated is not None
        assert sample_user.first_name == "Jane"
        assert sample_user.last_name == "Smith"
        assert sample_user.timezone == "America/New_York"
        assert sample_user.country == "GB"
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_profile_email(self, mock_session, sample_user):
        """Should update email when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            email="newemail@example.com",
        )

        # Assert
        assert updated is not None
        assert sample_user.email == "newemail@example.com"

    @pytest.mark.asyncio
    async def test_update_user_profile_timezone(self, mock_session, sample_user):
        """Should update timezone when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            timezone="Europe/London",
        )

        # Assert
        assert updated is not None
        assert sample_user.timezone == "Europe/London"

    @pytest.mark.asyncio
    async def test_update_user_profile_country(self, mock_session, sample_user):
        """Should update country when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            country="CA",
        )

        # Assert
        assert updated is not None
        assert sample_user.country == "CA"

    @pytest.mark.asyncio
    async def test_update_user_profile_preferred_language(self, mock_session, sample_user):
        """Should update preferred language when provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(
            user_id=1,
            preferred_language="es",
        )

        # Assert
        assert updated is not None
        assert sample_user.preferred_language == "es"

    @pytest.mark.asyncio
    async def test_update_user_profile_not_found(self, mock_session):
        """Should return None when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.update_user_profile(
            user_id=9999,
            first_name="Test",
        )

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_update_user_profile_no_fields(self, mock_session, sample_user):
        """Should handle update with no fields provided."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        original_first_name = sample_user.first_name

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_profile(user_id=1)

        # Assert
        assert updated is not None
        assert sample_user.first_name == original_first_name
        assert sample_user.updated_date is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_profile_updates_timestamp(self, mock_session, sample_user):
        """Should update updated_date timestamp."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        original_updated_date = sample_user.updated_date

        # Act
        service = UserProfileService(mock_session)
        with patch("app.services.user_profile_service.datetime") as mock_datetime:
            mock_now = datetime(2024, 2, 15, 10, 30, 0, tzinfo=UTC)
            mock_datetime.now.return_value = mock_now

            updated = await service.update_user_profile(
                user_id=1,
                first_name="Updated",
            )

        # Assert
        assert updated is not None
        assert sample_user.updated_date == mock_now
        assert sample_user.updated_date != original_updated_date


class TestUserActivityStats:
    """Test user activity statistics."""

    @pytest.mark.asyncio
    async def test_get_user_activity_stats_with_data(self, mock_session):
        """Should return activity stats with podcast and episode data."""
        # Arrange
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = 2

        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = 1

        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = [(1,), (2,), (3,)]

        mock_episodes_result = MagicMock()
        mock_episodes_result.scalar.return_value = 10

        mock_last_active_result = MagicMock()
        mock_last_active_result.scalar.return_value = datetime(2024, 1, 15)

        mock_session.execute.side_effect = [
            mock_owner_result,
            mock_collab_result,
            mock_podcast_ids_result,
            mock_episodes_result,
            mock_last_active_result,
        ]

        # Act
        service = UserProfileService(mock_session)
        stats = await service.get_user_activity_stats(user_id=1)

        # Assert
        assert stats["podcasts_created"] == 2
        assert stats["podcasts_collaborating"] == 1
        assert stats["total_episodes"] == 10
        assert stats["total_listening_time_minutes"] == 300  # 10 * 30
        assert stats["last_active_date"] == datetime(2024, 1, 15)

    @pytest.mark.asyncio
    async def test_get_user_activity_stats_no_podcasts(self, mock_session):
        """Should return zeros when user has no podcasts."""
        # Arrange
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = 0

        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = 0

        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = []

        mock_session.execute.side_effect = [
            mock_owner_result,
            mock_collab_result,
            mock_podcast_ids_result,
        ]

        # Act
        service = UserProfileService(mock_session)
        stats = await service.get_user_activity_stats(user_id=1)

        # Assert
        assert stats["podcasts_created"] == 0
        assert stats["podcasts_collaborating"] == 0
        assert stats["total_episodes"] == 0
        assert stats["total_listening_time_minutes"] == 0
        assert stats["last_active_date"] is None

    @pytest.mark.asyncio
    async def test_get_user_activity_stats_null_counts(self, mock_session):
        """Should handle null counts from database."""
        # Arrange
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = None

        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = None

        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = []

        mock_session.execute.side_effect = [
            mock_owner_result,
            mock_collab_result,
            mock_podcast_ids_result,
        ]

        # Act
        service = UserProfileService(mock_session)
        stats = await service.get_user_activity_stats(user_id=1)

        # Assert
        assert stats["podcasts_created"] == 0
        assert stats["podcasts_collaborating"] == 0

    @pytest.mark.asyncio
    async def test_get_user_activity_stats_calculates_listening_time(self, mock_session):
        """Should calculate total listening time as episodes * 30 minutes."""
        # Arrange
        mock_owner_result = MagicMock()
        mock_owner_result.scalar.return_value = 1

        mock_collab_result = MagicMock()
        mock_collab_result.scalar.return_value = 0

        mock_podcast_ids_result = MagicMock()
        mock_podcast_ids_result.all.return_value = [(1,)]

        mock_episodes_result = MagicMock()
        mock_episodes_result.scalar.return_value = 5

        mock_last_active_result = MagicMock()
        mock_last_active_result.scalar.return_value = None

        mock_session.execute.side_effect = [
            mock_owner_result,
            mock_collab_result,
            mock_podcast_ids_result,
            mock_episodes_result,
            mock_last_active_result,
        ]

        # Act
        service = UserProfileService(mock_session)
        stats = await service.get_user_activity_stats(user_id=1)

        # Assert
        assert stats["total_episodes"] == 5
        assert stats["total_listening_time_minutes"] == 150  # 5 * 30


class TestUserPreferences:
    """Test user preferences management."""

    @pytest.mark.asyncio
    async def test_get_user_preferences_existing(
        self, mock_session, sample_user, sample_preferences
    ):
        """Should return existing preferences when available."""
        # Arrange
        sample_user.preferences = sample_preferences
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        prefs = await service.get_user_preferences(user_id=1)

        # Assert
        assert prefs is not None
        assert prefs["preference_id"] == 1
        assert prefs["user_id"] == 1
        assert prefs["theme"] == "dark"
        assert prefs["email_on_episode_complete"] is True
        assert prefs["email_on_episode_error"] is True
        assert prefs["email_on_podcast_invite"] is True
        assert prefs["email_weekly_digest"] is False
        assert prefs["email_marketing"] is False

    @pytest.mark.asyncio
    async def test_get_user_preferences_creates_defaults(self, mock_session, sample_user):
        """Should create default preferences when none exist."""
        # Arrange
        sample_user.preferences = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Mock refresh to set preference_id
        async def mock_refresh(obj):
            if isinstance(obj, UserPreference):
                obj.preference_id = 1
                sample_user.preferences = obj

        mock_session.refresh.side_effect = mock_refresh

        # Act
        service = UserProfileService(mock_session)
        prefs = await service.get_user_preferences(user_id=1)

        # Assert
        assert prefs is not None
        assert prefs["theme"] == "system"
        assert prefs["email_on_episode_complete"] is True
        assert prefs["email_on_episode_error"] is True
        assert prefs["email_on_podcast_invite"] is True
        assert prefs["email_weekly_digest"] is False
        assert prefs["email_marketing"] is False
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_user_preferences_user_not_found(self, mock_session):
        """Should return None when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        prefs = await service.get_user_preferences(user_id=9999)

        # Assert
        assert prefs is None

    @pytest.mark.asyncio
    async def test_update_user_preferences_existing(
        self, mock_session, sample_user, sample_preferences
    ):
        """Should update existing preferences."""
        # Arrange
        sample_user.preferences = sample_preferences
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_preferences(
            user_id=1,
            theme="light",
            email_on_episode_complete=False,
        )

        # Assert
        assert updated is not None
        assert sample_preferences.theme == "light"
        assert sample_preferences.email_on_episode_complete is False
        assert sample_preferences.updated_date is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_preferences_creates_if_missing(self, mock_session, sample_user):
        """Should create preferences if they don't exist."""
        # Arrange
        sample_user.preferences = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Mock refresh to set preference_id
        async def mock_refresh(obj):
            if isinstance(obj, UserPreference):
                obj.preference_id = 1

        mock_session.refresh.side_effect = mock_refresh

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_preferences(
            user_id=1,
            theme="dark",
        )

        # Assert
        assert updated is not None
        assert updated["theme"] == "dark"
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_user_preferences_partial_update(
        self, mock_session, sample_user, sample_preferences
    ):
        """Should only update specified fields, leaving others unchanged."""
        # Arrange
        sample_user.preferences = sample_preferences
        original_theme = sample_preferences.theme
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_preferences(
            user_id=1,
            email_weekly_digest=True,
        )

        # Assert
        assert updated is not None
        assert sample_preferences.email_weekly_digest is True
        assert sample_preferences.theme == original_theme

    @pytest.mark.asyncio
    async def test_update_user_preferences_all_email_flags(
        self, mock_session, sample_user, sample_preferences
    ):
        """Should update all email notification flags."""
        # Arrange
        sample_user.preferences = sample_preferences
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        updated = await service.update_user_preferences(
            user_id=1,
            email_on_episode_complete=False,
            email_on_episode_error=False,
            email_on_podcast_invite=False,
            email_weekly_digest=True,
            email_marketing=True,
        )

        # Assert
        assert updated is not None
        assert sample_preferences.email_on_episode_complete is False
        assert sample_preferences.email_on_episode_error is False
        assert sample_preferences.email_on_podcast_invite is False
        assert sample_preferences.email_weekly_digest is True
        assert sample_preferences.email_marketing is True

    @pytest.mark.asyncio
    async def test_update_user_preferences_user_not_found(self, mock_session):
        """Should return None when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.update_user_preferences(
            user_id=9999,
            theme="dark",
        )

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_update_user_preferences_updates_timestamp(
        self, mock_session, sample_user, sample_preferences
    ):
        """Should update updated_date timestamp."""
        # Arrange
        sample_user.preferences = sample_preferences
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        with patch("app.services.user_profile_service.datetime") as mock_datetime:
            mock_now = datetime(2024, 2, 15, 10, 30, 0, tzinfo=UTC)
            mock_datetime.now.return_value = mock_now

            updated = await service.update_user_preferences(
                user_id=1,
                theme="light",
            )

        # Assert
        assert updated is not None
        assert sample_preferences.updated_date == mock_now


class TestAvatarUpload:
    """Test avatar upload operations."""

    @pytest.mark.asyncio
    async def test_upload_avatar_success(self, mock_session, sample_user):
        """Should successfully upload and process avatar."""
        # Arrange
        img = Image.new("RGB", (100, 100), color="red")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.upload_avatar(
            user_id=1,
            avatar_data=avatar_data,
            mime_type="image/jpeg",
        )

        # Assert
        assert result["success"] is True
        assert result["has_avatar"] is True
        assert "avatar_updated_date" in result
        assert sample_user.avatar_data is not None
        assert sample_user.avatar_mime_type == "image/jpeg"
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_upload_avatar_too_large(self, mock_session):
        """Should raise ValueError when file exceeds 5MB."""
        # Arrange
        large_data = b"x" * (6 * 1024 * 1024)
        service = UserProfileService(mock_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Avatar file too large"):
            await service.upload_avatar(
                user_id=1,
                avatar_data=large_data,
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_invalid_mime_type(self, mock_session):
        """Should raise ValueError for invalid MIME type."""
        # Arrange
        service = UserProfileService(mock_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid avatar format"):
            await service.upload_avatar(
                user_id=1,
                avatar_data=b"fake_data",
                mime_type="image/bmp",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_invalid_image_data(self, mock_session, sample_user):
        """Should raise ValueError for invalid image data."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        service = UserProfileService(mock_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid image file"):
            await service.upload_avatar(
                user_id=1,
                avatar_data=b"not_an_image",
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_user_not_found(self, mock_session):
        """Should raise ValueError when user does not exist."""
        # Arrange
        img = Image.new("RGB", (100, 100), color="red")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        service = UserProfileService(mock_session)

        # Act & Assert
        with pytest.raises(ValueError, match="User not found"):
            await service.upload_avatar(
                user_id=9999,
                avatar_data=avatar_data,
                mime_type="image/jpeg",
            )

    @pytest.mark.asyncio
    async def test_upload_avatar_resizes_to_512x512(self, mock_session, sample_user):
        """Should resize large images to 512x512."""
        # Arrange
        img = Image.new("RGB", (1000, 1000), color="blue")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.upload_avatar(
            user_id=1,
            avatar_data=avatar_data,
            mime_type="image/jpeg",
        )

        # Assert
        assert result["success"] is True
        assert sample_user.avatar_data is not None
        # Verify image was resized (processed data should be smaller)
        processed_img = Image.open(BytesIO(sample_user.avatar_data))
        assert processed_img.size == (512, 512)

    @pytest.mark.asyncio
    async def test_upload_avatar_crops_non_square(self, mock_session, sample_user):
        """Should crop non-square images from center."""
        # Arrange
        img = Image.new("RGB", (1000, 500), color="green")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.upload_avatar(
            user_id=1,
            avatar_data=avatar_data,
            mime_type="image/jpeg",
        )

        # Assert
        assert result["success"] is True
        processed_img = Image.open(BytesIO(sample_user.avatar_data))
        assert processed_img.size == (512, 512)

    @pytest.mark.asyncio
    async def test_upload_avatar_converts_to_jpeg(self, mock_session, sample_user):
        """Should convert PNG to JPEG."""
        # Arrange
        img = Image.new("RGB", (100, 100), color="yellow")
        img_bytes = BytesIO()
        img.save(img_bytes, format="PNG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.upload_avatar(
            user_id=1,
            avatar_data=avatar_data,
            mime_type="image/png",
        )

        # Assert
        assert result["success"] is True
        assert sample_user.avatar_mime_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_upload_avatar_handles_webp(self, mock_session, sample_user):
        """Should accept and process WebP images."""
        # Arrange
        img = Image.new("RGB", (100, 100), color="purple")
        img_bytes = BytesIO()
        img.save(img_bytes, format="WEBP")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.upload_avatar(
            user_id=1,
            avatar_data=avatar_data,
            mime_type="image/webp",
        )

        # Assert
        assert result["success"] is True
        assert sample_user.avatar_mime_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_upload_avatar_updates_timestamp(self, mock_session, sample_user):
        """Should update avatar_updated_date."""
        # Arrange
        img = Image.new("RGB", (100, 100), color="red")
        img_bytes = BytesIO()
        img.save(img_bytes, format="JPEG")
        avatar_data = img_bytes.getvalue()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        with patch("app.services.user_profile_service.datetime") as mock_datetime:
            mock_now = datetime(2024, 2, 15, 10, 30, 0, tzinfo=UTC)
            mock_datetime.now.return_value = mock_now

            result = await service.upload_avatar(
                user_id=1,
                avatar_data=avatar_data,
                mime_type="image/jpeg",
            )

        # Assert
        assert result["avatar_updated_date"] == mock_now
        assert sample_user.avatar_updated_date == mock_now


class TestAvatarRetrieval:
    """Test avatar retrieval operations."""

    @pytest.mark.asyncio
    async def test_get_avatar_success(self, mock_session, sample_user_with_avatar):
        """Should return avatar data and MIME type when avatar exists."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.get_avatar(user_id=2)

        # Assert
        assert result is not None
        avatar_data, mime_type = result
        assert avatar_data == b"fake_image_data"
        assert mime_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_get_avatar_user_not_found(self, mock_session):
        """Should return None when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.get_avatar(user_id=9999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_avatar_no_avatar_data(self, mock_session, sample_user):
        """Should return None when user has no avatar."""
        # Arrange
        sample_user.avatar_data = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.get_avatar(user_id=1)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_avatar_defaults_mime_type(self, mock_session, sample_user_with_avatar):
        """Should default to image/jpeg if mime_type is None."""
        # Arrange
        sample_user_with_avatar.avatar_mime_type = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.get_avatar(user_id=2)

        # Assert
        assert result is not None
        avatar_data, mime_type = result
        assert mime_type == "image/jpeg"


class TestAvatarDeletion:
    """Test avatar deletion operations."""

    @pytest.mark.asyncio
    async def test_delete_avatar_success(self, mock_session, sample_user_with_avatar):
        """Should successfully delete avatar."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.delete_avatar(user_id=2)

        # Assert
        assert result is True
        assert sample_user_with_avatar.avatar_data is None
        assert sample_user_with_avatar.avatar_mime_type is None
        assert sample_user_with_avatar.avatar_updated_date is not None
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_avatar_user_not_found(self, mock_session):
        """Should return False when user does not exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.delete_avatar(user_id=9999)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_avatar_updates_timestamp(self, mock_session, sample_user_with_avatar):
        """Should update avatar_updated_date on deletion."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user_with_avatar
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        with patch("app.services.user_profile_service.datetime") as mock_datetime:
            mock_now = datetime(2024, 2, 15, 10, 30, 0, tzinfo=UTC)
            mock_datetime.now.return_value = mock_now

            result = await service.delete_avatar(user_id=2)

        # Assert
        assert result is True
        assert sample_user_with_avatar.avatar_updated_date == mock_now

    @pytest.mark.asyncio
    async def test_delete_avatar_when_none_exists(self, mock_session, sample_user):
        """Should succeed even when no avatar exists."""
        # Arrange
        sample_user.avatar_data = None
        sample_user.avatar_mime_type = None
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result

        # Act
        service = UserProfileService(mock_session)
        result = await service.delete_avatar(user_id=1)

        # Assert
        assert result is True
        assert sample_user.avatar_data is None
        mock_session.commit.assert_called_once()
