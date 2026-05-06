"""Unit tests for User Preference schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user_preference import (
    ThemeType,
    UserPreferencesRead,
    UserPreferencesUpdate,
    UserPreferencesReplace,
    AvatarUploadResponse,
    AvatarInfoResponse,
)


class TestThemeType:
    """Tests for ThemeType literal."""

    def test_valid_themes(self):
        """Test all valid theme values."""
        prefs = UserPreferencesReplace(theme="light")
        assert prefs.theme == "light"

        prefs = UserPreferencesReplace(theme="dark")
        assert prefs.theme == "dark"

        prefs = UserPreferencesReplace(theme="system")
        assert prefs.theme == "system"

    def test_invalid_theme_rejected(self):
        """Test invalid theme value is rejected."""
        with pytest.raises(ValidationError):
            UserPreferencesReplace(theme="invalid")


class TestUserPreferencesRead:
    """Tests for UserPreferencesRead schema."""

    def test_valid_preferences_read(self):
        """Test valid preferences read with all required fields."""
        now = datetime.now()
        prefs = UserPreferencesRead(
            preference_id=1,
            user_id=5,
            theme="dark",
            email_on_episode_complete=True,
            email_on_episode_error=False,
            email_on_podcast_invite=True,
            email_weekly_digest=False,
            email_marketing=False,
            created_date=now,
            updated_date=now,
        )
        assert prefs.preference_id == 1
        assert prefs.user_id == 5
        assert prefs.theme == "dark"

    def test_default_theme(self):
        """Test default theme is system."""
        now = datetime.now()
        prefs = UserPreferencesRead(
            preference_id=1,
            user_id=1,
            created_date=now,
            updated_date=now,
        )
        assert prefs.theme == "system"

    def test_default_email_preferences(self):
        """Test default email notification preferences."""
        now = datetime.now()
        prefs = UserPreferencesRead(
            preference_id=1,
            user_id=1,
            created_date=now,
            updated_date=now,
        )
        assert prefs.email_on_episode_complete is True
        assert prefs.email_on_episode_error is True
        assert prefs.email_on_podcast_invite is True
        assert prefs.email_weekly_digest is False
        assert prefs.email_marketing is False

    def test_camelcase_alias_input(self):
        """Test camelCase input is accepted."""
        now = datetime.now()
        prefs = UserPreferencesRead(
            preferenceId=1,
            userId=1,
            emailOnEpisodeComplete=False,
            emailOnEpisodeError=True,
            createdDate=now,
            updatedDate=now,
        )
        assert prefs.preference_id == 1
        assert prefs.user_id == 1
        assert prefs.email_on_episode_complete is False

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        prefs = UserPreferencesRead(
            preference_id=1,
            user_id=1,
            created_date=now,
            updated_date=now,
        )
        data = prefs.model_dump(by_alias=True)
        assert "preferenceId" in data
        assert "userId" in data
        assert "emailOnEpisodeComplete" in data
        assert "createdDate" in data


class TestUserPreferencesUpdate:
    """Tests for UserPreferencesUpdate schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        update = UserPreferencesUpdate()
        assert update.theme is None
        assert update.email_on_episode_complete is None
        assert update.email_on_episode_error is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        update = UserPreferencesUpdate(theme="dark")
        assert update.theme == "dark"
        assert update.email_on_episode_complete is None

    def test_update_email_preferences(self):
        """Test updating email notification preferences."""
        update = UserPreferencesUpdate(
            emailOnEpisodeComplete=False,
            emailWeeklyDigest=True,
        )
        assert update.email_on_episode_complete is False
        assert update.email_weekly_digest is True

    def test_invalid_theme_rejected(self):
        """Test invalid theme is rejected."""
        with pytest.raises(ValidationError):
            UserPreferencesUpdate(theme="invalid_theme")

    def test_snake_case_input(self):
        """Test snake_case input works."""
        update = UserPreferencesUpdate(email_on_podcast_invite=False)
        assert update.email_on_podcast_invite is False


class TestUserPreferencesReplace:
    """Tests for UserPreferencesReplace schema."""

    def test_default_values(self):
        """Test default values for full replace."""
        replace = UserPreferencesReplace()
        assert replace.theme == "system"
        assert replace.email_on_episode_complete is True
        assert replace.email_on_episode_error is True
        assert replace.email_on_podcast_invite is True
        assert replace.email_weekly_digest is False
        assert replace.email_marketing is False

    def test_custom_values(self):
        """Test custom values for full replace."""
        replace = UserPreferencesReplace(
            theme="dark",
            email_on_episode_complete=False,
            email_on_episode_error=False,
            email_on_podcast_invite=False,
            email_weekly_digest=True,
            email_marketing=True,
        )
        assert replace.theme == "dark"
        assert replace.email_on_episode_complete is False
        assert replace.email_weekly_digest is True

    def test_camelcase_input(self):
        """Test camelCase input is accepted."""
        replace = UserPreferencesReplace(
            theme="light",
            emailOnEpisodeComplete=True,
            emailOnEpisodeError=False,
        )
        assert replace.email_on_episode_complete is True
        assert replace.email_on_episode_error is False


class TestAvatarUploadResponse:
    """Tests for AvatarUploadResponse schema."""

    def test_successful_upload(self):
        """Test successful upload response."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=True,
            message="Avatar uploaded successfully",
            hasAvatar=True,
            avatarUpdatedDate=now,
        )
        assert response.success is True
        assert response.has_avatar is True
        assert response.avatar_updated_date == now

    def test_failed_upload(self):
        """Test failed upload response."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=False,
            message="Upload failed: file too large",
            hasAvatar=False,
            avatarUpdatedDate=now,
        )
        assert response.success is False
        assert "file too large" in response.message

    def test_snake_case_input(self):
        """Test snake_case input works."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=True,
            message="Done",
            has_avatar=True,
            avatar_updated_date=now,
        )
        assert response.has_avatar is True

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=True,
            message="Done",
            hasAvatar=True,
            avatarUpdatedDate=now,
        )
        data = response.model_dump(by_alias=True)
        assert "hasAvatar" in data
        assert "avatarUpdatedDate" in data


class TestAvatarInfoResponse:
    """Tests for AvatarInfoResponse schema."""

    def test_with_avatar(self):
        """Test response when user has avatar."""
        now = datetime.now()
        response = AvatarInfoResponse(
            hasAvatar=True,
            avatarUrl="https://example.com/avatar.jpg",
            avatarUpdatedDate=now,
        )
        assert response.has_avatar is True
        assert response.avatar_url == "https://example.com/avatar.jpg"
        assert response.avatar_updated_date == now

    def test_without_avatar(self):
        """Test response when user has no avatar."""
        response = AvatarInfoResponse(hasAvatar=False)
        assert response.has_avatar is False
        assert response.avatar_url is None
        assert response.avatar_updated_date is None

    def test_snake_case_input(self):
        """Test snake_case input works."""
        now = datetime.now()
        response = AvatarInfoResponse(
            has_avatar=True,
            avatar_url="https://example.com/avatar.png",
            avatar_updated_date=now,
        )
        assert response.has_avatar is True
        assert response.avatar_url == "https://example.com/avatar.png"

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        response = AvatarInfoResponse(hasAvatar=False)
        data = response.model_dump(by_alias=True)
        assert "hasAvatar" in data
        assert "avatarUrl" in data
        assert "avatarUpdatedDate" in data
