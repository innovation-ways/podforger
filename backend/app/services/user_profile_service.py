"""
UserProfileService (DD-17 Phase 9).

Service layer for user profile management operations.
"""

from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.associations import UserPodcast
from app.models.podcast import Podcast
from app.models.episode import Episode


class UserProfileService:
    """Service for user profile management."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_profile(self, user_id: int) -> dict | None:
        """Get user profile by ID.

        Args:
            user_id: ID of the user

        Returns:
            Dict with user profile data, or None if not found
        """
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None

        return {
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "created_date": user.created_date,
            "last_login": user.last_login,
        }

    async def update_user_profile(
        self,
        user_id: int,
        email: str | None = None,
        full_name: str | None = None,
    ) -> dict | None:
        """Update user profile fields.

        Args:
            user_id: ID of the user
            email: New email address (optional)
            full_name: New full name (optional)

        Returns:
            Dict with updated user profile data, or None if user not found
        """
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None

        # Update fields if provided
        if email is not None:
            user.email = email
        if full_name is not None:
            user.full_name = full_name

        user.updated_date = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(user)

        return {
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "created_date": user.created_date,
            "last_login": user.last_login,
        }

    async def get_user_activity_stats(self, user_id: int) -> dict:
        """Get user activity statistics.

        Args:
            user_id: ID of the user

        Returns:
            Dict with activity statistics
        """
        # Count podcasts created (owner role)
        owner_query = select(func.count()).select_from(UserPodcast).where(
            UserPodcast.user_id == user_id,
            UserPodcast.role == "owner"
        )
        owner_result = await self.session.execute(owner_query)
        podcasts_created = owner_result.scalar() or 0

        # Count podcasts collaborating on (non-owner roles)
        collab_query = select(func.count()).select_from(UserPodcast).where(
            UserPodcast.user_id == user_id,
            UserPodcast.role != "owner"
        )
        collab_result = await self.session.execute(collab_query)
        podcasts_collaborating = collab_result.scalar() or 0

        # Get all podcast IDs user has access to
        podcast_ids_query = select(UserPodcast.podcast_id).where(
            UserPodcast.user_id == user_id
        )
        podcast_ids_result = await self.session.execute(podcast_ids_query)
        podcast_ids = [row[0] for row in podcast_ids_result.all()]

        # Count total episodes across user's podcasts
        if podcast_ids:
            episodes_query = select(func.count()).select_from(Episode).where(
                Episode.podcast_id.in_(podcast_ids)
            )
            episodes_result = await self.session.execute(episodes_query)
            total_episodes = episodes_result.scalar() or 0

            # Sum total duration of completed episodes (assuming 30 min average)
            total_listening_time_minutes = total_episodes * 30
        else:
            total_episodes = 0
            total_listening_time_minutes = 0

        # Get last active date (most recent podcast update)
        if podcast_ids:
            last_active_query = select(func.max(Podcast.updated_date)).where(
                Podcast.podcast_id.in_(podcast_ids)
            )
            last_active_result = await self.session.execute(last_active_query)
            last_active_date = last_active_result.scalar()
        else:
            last_active_date = None

        return {
            "podcasts_created": podcasts_created,
            "podcasts_collaborating": podcasts_collaborating,
            "total_episodes": total_episodes,
            "total_listening_time_minutes": total_listening_time_minutes,
            "last_active_date": last_active_date,
        }

    async def get_notification_preferences(self, user_id: int) -> dict:
        """Get user notification preferences.

        Args:
            user_id: ID of the user

        Returns:
            Dict with notification preferences (defaults if not set)
        """
        # For now, return defaults since we don't have a preferences table
        # This would query a user_preferences table in a full implementation
        return {
            "email_on_episode_complete": True,
            "email_on_podcast_invite": True,
            "email_on_system_updates": False,
        }

    async def update_notification_preferences(
        self,
        user_id: int,
        email_on_episode_complete: bool | None = None,
        email_on_podcast_invite: bool | None = None,
        email_on_system_updates: bool | None = None,
    ) -> dict:
        """Update user notification preferences.

        Args:
            user_id: ID of the user
            email_on_episode_complete: Email preference (optional)
            email_on_podcast_invite: Email preference (optional)
            email_on_system_updates: Email preference (optional)

        Returns:
            Dict with updated notification preferences
        """
        # Get current preferences
        current_prefs = await self.get_notification_preferences(user_id)

        # Update only provided fields
        if email_on_episode_complete is not None:
            current_prefs["email_on_episode_complete"] = email_on_episode_complete
        if email_on_podcast_invite is not None:
            current_prefs["email_on_podcast_invite"] = email_on_podcast_invite
        if email_on_system_updates is not None:
            current_prefs["email_on_system_updates"] = email_on_system_updates

        # In a full implementation, this would save to a user_preferences table
        # For now, we just return the updated preferences

        return current_prefs
