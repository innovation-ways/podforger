"""
Unit tests for UserProfileService (DD-17 Phase 8).

Following strict TDD - write tests FIRST, implementation SECOND.
Tests cover user profile viewing, updating, activity stats, and preferences.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


class TestUserProfileRetrieval:
    """Test user profile viewing operations."""

    @pytest.mark.asyncio
    async def test_get_user_profile(self, session: AsyncSession):
        """Test fetching user profile."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Get user profile
        profile = await service.get_user_profile(user_id=1)

        assert profile is not None
        assert profile["user_id"] == 1
        assert "email" in profile
        assert "full_name" in profile
        assert "role" in profile
        assert "is_active" in profile
        assert "created_date" in profile

    @pytest.mark.asyncio
    async def test_get_nonexistent_user_returns_none(self, session: AsyncSession):
        """Test getting nonexistent user profile returns None."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Get nonexistent user
        profile = await service.get_user_profile(user_id=9999)

        assert profile is None


class TestUserProfileUpdate:
    """Test user profile update operations."""

    @pytest.mark.asyncio
    async def test_update_user_profile(self, session: AsyncSession):
        """Test updating user profile fields."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Update profile
        updated = await service.update_user_profile(
            user_id=1,
            full_name="Updated Name",
        )

        assert updated is not None
        assert updated["full_name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_nonexistent_user_returns_none(self, session: AsyncSession):
        """Test updating nonexistent user returns None."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Update nonexistent user
        result = await service.update_user_profile(
            user_id=9999,
            full_name="Test Name",
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_update_email(self, session: AsyncSession):
        """Test updating user email."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Update email
        updated = await service.update_user_profile(
            user_id=1,
            email="newemail@example.com",
        )

        assert updated is not None
        assert updated["email"] == "newemail@example.com"


class TestUserActivityStats:
    """Test user activity statistics."""

    @pytest.mark.asyncio
    async def test_get_user_activity_stats(self, session: AsyncSession):
        """Test getting user activity statistics."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Get activity stats
        stats = await service.get_user_activity_stats(user_id=1)

        assert "podcasts_created" in stats
        assert "podcasts_collaborating" in stats
        assert "total_episodes" in stats
        assert "total_listening_time_minutes" in stats
        assert "last_active_date" in stats

    @pytest.mark.asyncio
    async def test_activity_stats_for_inactive_user(self, session: AsyncSession):
        """Test activity stats for user with no activity."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Get stats for inactive user
        stats = await service.get_user_activity_stats(user_id=1)

        # Should return zeros for user with no activity
        assert stats["podcasts_created"] == 0
        assert stats["podcasts_collaborating"] == 0
        assert stats["total_episodes"] == 0


class TestNotificationPreferences:
    """Test notification preference management."""

    @pytest.mark.asyncio
    async def test_get_notification_preferences(self, session: AsyncSession):
        """Test getting notification preferences."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Get preferences (should return defaults if not set)
        prefs = await service.get_notification_preferences(user_id=1)

        assert "email_on_episode_complete" in prefs
        assert "email_on_podcast_invite" in prefs
        assert "email_on_system_updates" in prefs

    @pytest.mark.asyncio
    async def test_update_notification_preferences(self, session: AsyncSession):
        """Test updating notification preferences."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Update preferences
        updated = await service.update_notification_preferences(
            user_id=1,
            email_on_episode_complete=True,
            email_on_podcast_invite=False,
        )

        assert updated["email_on_episode_complete"] is True
        assert updated["email_on_podcast_invite"] is False

    @pytest.mark.asyncio
    async def test_notification_preferences_partial_update(
        self, session: AsyncSession
    ):
        """Test partial update of notification preferences."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_profile_service import UserProfileService

        service = UserProfileService(session)

        # Update only one preference
        updated = await service.update_notification_preferences(
            user_id=1,
            email_on_system_updates=False,
        )

        # Only specified field should change
        assert updated["email_on_system_updates"] is False
        # Other fields should remain unchanged
        assert "email_on_episode_complete" in updated
