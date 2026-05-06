"""Unit tests for User Profile schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user_profile import (
    UserProfile,
    UserProfileUpdate,
    UserActivityStats,
    NotificationPreferences,
    NotificationPreferencesUpdate,
)


class TestUserProfile:
    """Tests for UserProfile schema."""

    def test_valid_profile(self):
        """Test creating valid user profile."""
        now = datetime.now()
        profile = UserProfile(
            userId=1,
            email="test@example.com",
            firstName="John",
            lastName="Doe",
            role="user",
            isActive=True,
            isVerified=True,
            timezone="America/New_York",
            country="US",
            preferredLanguage="en",
            hasAvatar=True,
            createdDate=now,
            lastLogin=now,
        )
        assert profile.user_id == 1
        assert profile.email == "test@example.com"
        assert profile.first_name == "John"
        assert profile.role == "user"

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        profile = UserProfile(
            userId=1,
            email="test@example.com",
            firstName=None,
            lastName=None,
            role="user",
            isActive=True,
            isVerified=False,
            timezone="UTC",
            country=None,
            preferredLanguage="en",
            hasAvatar=False,
            createdDate=now,
            lastLogin=None,
        )
        assert profile.first_name is None
        assert profile.last_name is None
        assert profile.country is None
        assert profile.last_login is None

    def test_snake_case_input(self):
        """Test snake_case input works."""
        now = datetime.now()
        profile = UserProfile(
            user_id=1,
            email="test@example.com",
            first_name="Jane",
            last_name="Smith",
            role="admin",
            is_active=True,
            is_verified=True,
            timezone="Europe/London",
            country="GB",
            preferred_language="en-GB",
            has_avatar=False,
            created_date=now,
            last_login=now,
        )
        assert profile.user_id == 1
        assert profile.first_name == "Jane"
        assert profile.is_active is True

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        now = datetime.now()
        profile = UserProfile(
            userId=1,
            email="test@example.com",
            role="user",
            isActive=True,
            isVerified=True,
            timezone="UTC",
            country=None,
            preferredLanguage="en",
            hasAvatar=False,
            createdDate=now,
        )
        data = profile.model_dump(by_alias=True)
        assert "userId" in data
        assert "firstName" in data
        assert "isActive" in data
        assert "createdDate" in data


class TestUserProfileUpdate:
    """Tests for UserProfileUpdate schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        update = UserProfileUpdate()
        assert update.email is None
        assert update.first_name is None
        assert update.last_name is None
        assert update.timezone is None
        assert update.country is None
        assert update.preferred_language is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        update = UserProfileUpdate(firstName="John", lastName="Doe")
        assert update.first_name == "John"
        assert update.last_name == "Doe"
        assert update.email is None

    def test_valid_email_update(self):
        """Test valid email update."""
        update = UserProfileUpdate(email="newemail@example.com")
        assert update.email == "newemail@example.com"

    def test_invalid_email_rejected(self):
        """Test invalid email is rejected."""
        with pytest.raises(ValidationError):
            UserProfileUpdate(email="not-an-email")

    def test_name_max_length(self):
        """Test name maximum length validation."""
        with pytest.raises(ValidationError):
            UserProfileUpdate(firstName="A" * 101)

        with pytest.raises(ValidationError):
            UserProfileUpdate(lastName="B" * 101)

    def test_timezone_max_length(self):
        """Test timezone maximum length validation."""
        with pytest.raises(ValidationError):
            UserProfileUpdate(timezone="A" * 51)

    def test_country_code_constraints(self):
        """Test country code length constraints."""
        # Valid 2-character code
        update = UserProfileUpdate(country="US")
        assert update.country == "US"

        # Too short
        with pytest.raises(ValidationError):
            UserProfileUpdate(country="U")

        # Too long
        with pytest.raises(ValidationError):
            UserProfileUpdate(country="USA")

    def test_language_code_max_length(self):
        """Test language code maximum length."""
        with pytest.raises(ValidationError):
            UserProfileUpdate(preferredLanguage="A" * 11)

    def test_camelcase_input(self):
        """Test camelCase input is accepted."""
        update = UserProfileUpdate(
            firstName="Test",
            lastName="User",
            preferredLanguage="en-US",
        )
        assert update.first_name == "Test"
        assert update.preferred_language == "en-US"


class TestUserActivityStats:
    """Tests for UserActivityStats schema."""

    def test_valid_stats(self):
        """Test valid activity stats."""
        now = datetime.now()
        stats = UserActivityStats(
            podcastsCreated=5,
            podcastsCollaborating=3,
            totalEpisodes=50,
            totalListeningTimeMinutes=1500,
            lastActiveDate=now,
        )
        assert stats.podcasts_created == 5
        assert stats.podcasts_collaborating == 3
        assert stats.total_episodes == 50
        assert stats.total_listening_time_minutes == 1500

    def test_nullable_last_active_date(self):
        """Test last_active_date can be null."""
        stats = UserActivityStats(
            podcastsCreated=0,
            podcastsCollaborating=0,
            totalEpisodes=0,
            totalListeningTimeMinutes=0,
            lastActiveDate=None,
        )
        assert stats.last_active_date is None

    def test_snake_case_input(self):
        """Test snake_case input works."""
        now = datetime.now()
        stats = UserActivityStats(
            podcasts_created=2,
            podcasts_collaborating=1,
            total_episodes=20,
            total_listening_time_minutes=600,
            last_active_date=now,
        )
        assert stats.podcasts_created == 2
        assert stats.total_listening_time_minutes == 600

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        stats = UserActivityStats(
            podcastsCreated=1,
            podcastsCollaborating=1,
            totalEpisodes=10,
            totalListeningTimeMinutes=300,
        )
        data = stats.model_dump(by_alias=True)
        assert "podcastsCreated" in data
        assert "podcastsCollaborating" in data
        assert "totalEpisodes" in data
        assert "totalListeningTimeMinutes" in data


class TestNotificationPreferences:
    """Tests for NotificationPreferences schema (deprecated)."""

    def test_default_values(self):
        """Test default notification preference values."""
        prefs = NotificationPreferences()
        assert prefs.email_on_episode_complete is True
        assert prefs.email_on_episode_error is True
        assert prefs.email_on_podcast_invite is True
        assert prefs.email_weekly_digest is False
        assert prefs.email_marketing is False

    def test_custom_values(self):
        """Test custom notification preferences."""
        prefs = NotificationPreferences(
            emailOnEpisodeComplete=False,
            emailOnEpisodeError=False,
            emailOnPodcastInvite=False,
            emailWeeklyDigest=True,
            emailMarketing=True,
        )
        assert prefs.email_on_episode_complete is False
        assert prefs.email_weekly_digest is True
        assert prefs.email_marketing is True

    def test_snake_case_input(self):
        """Test snake_case input works."""
        prefs = NotificationPreferences(
            email_on_episode_complete=False,
            email_on_episode_error=True,
        )
        assert prefs.email_on_episode_complete is False
        assert prefs.email_on_episode_error is True

    def test_serialization_by_alias(self):
        """Test serialization uses correct aliases."""
        prefs = NotificationPreferences()
        data = prefs.model_dump(by_alias=True)
        assert "emailOnEpisodeComplete" in data
        assert "emailOnEpisodeError" in data


class TestNotificationPreferencesUpdate:
    """Tests for NotificationPreferencesUpdate schema (deprecated)."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        update = NotificationPreferencesUpdate()
        assert update.email_on_episode_complete is None
        assert update.email_on_episode_error is None
        assert update.email_on_podcast_invite is None
        assert update.email_weekly_digest is None
        assert update.email_marketing is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        update = NotificationPreferencesUpdate(
            emailOnEpisodeComplete=False,
            emailMarketing=True,
        )
        assert update.email_on_episode_complete is False
        assert update.email_marketing is True
        assert update.email_on_episode_error is None

    def test_snake_case_input(self):
        """Test snake_case input works."""
        update = NotificationPreferencesUpdate(
            email_weekly_digest=True,
        )
        assert update.email_weekly_digest is True
