"""
UserProfileService (DD-17 Phase 9).

Service layer for user profile management operations.
Enhanced with user details, preferences, and avatar support.
"""

from datetime import datetime
from io import BytesIO
from typing import Optional, Tuple

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from PIL import Image

from app.models.user import User
from app.models.user_preference import UserPreference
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
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "timezone": user.timezone,
            "country": user.country,
            "preferred_language": user.preferred_language,
            "has_avatar": user.has_avatar,
            "avatar_updated_date": user.avatar_updated_date,
            "created_date": user.created_date,
            "last_login": user.last_login,
        }

    async def update_user_profile(
        self,
        user_id: int,
        email: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        timezone: str | None = None,
        country: str | None = None,
        preferred_language: str | None = None,
    ) -> dict | None:
        """Update user profile fields.

        Args:
            user_id: ID of the user
            email: New email address (optional)
            first_name: New first name (optional)
            last_name: New last name (optional)
            timezone: New timezone (optional)
            country: New country code (optional)
            preferred_language: New language code (optional)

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
        if first_name is not None:
            user.first_name = first_name
        if last_name is not None:
            user.last_name = last_name
        if timezone is not None:
            user.timezone = timezone
        if country is not None:
            user.country = country
        if preferred_language is not None:
            user.preferred_language = preferred_language

        user.updated_date = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(user)

        return {
            "user_id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "timezone": user.timezone,
            "country": user.country,
            "preferred_language": user.preferred_language,
            "has_avatar": user.has_avatar,
            "avatar_updated_date": user.avatar_updated_date,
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

        # Get last active date (most recent podcast creation)
        if podcast_ids:
            last_active_query = select(func.max(Podcast.created_date)).where(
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

    async def get_user_preferences(self, user_id: int) -> dict | None:
        """Get user preferences (theme + notifications).

        Args:
            user_id: ID of the user

        Returns:
            Dict with user preferences, or None if user not found.
            Creates default preferences if none exist.
        """
        # Get user with preferences eagerly loaded
        query = select(User).options(selectinload(User.preferences)).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None

        # If no preferences exist, create defaults
        if not user.preferences:
            new_prefs = UserPreference(
                user_id=user_id,
                theme="system",
                email_on_episode_complete=True,
                email_on_episode_error=True,
                email_on_podcast_invite=True,
                email_weekly_digest=False,
                email_marketing=False,
            )
            self.session.add(new_prefs)
            await self.session.commit()
            await self.session.refresh(new_prefs)
            user.preferences = new_prefs

        prefs = user.preferences
        return {
            "preference_id": prefs.preference_id,
            "user_id": prefs.user_id,
            "theme": prefs.theme,
            "email_on_episode_complete": prefs.email_on_episode_complete,
            "email_on_episode_error": prefs.email_on_episode_error,
            "email_on_podcast_invite": prefs.email_on_podcast_invite,
            "email_weekly_digest": prefs.email_weekly_digest,
            "email_marketing": prefs.email_marketing,
            "created_date": prefs.created_date,
            "updated_date": prefs.updated_date,
        }

    async def update_user_preferences(
        self,
        user_id: int,
        theme: str | None = None,
        email_on_episode_complete: bool | None = None,
        email_on_episode_error: bool | None = None,
        email_on_podcast_invite: bool | None = None,
        email_weekly_digest: bool | None = None,
        email_marketing: bool | None = None,
    ) -> dict | None:
        """Update user preferences (partial update).

        Args:
            user_id: ID of the user
            theme: Theme preference ('light', 'dark', 'system')
            email_on_episode_complete: Email when episode completes
            email_on_episode_error: Email when episode generation fails
            email_on_podcast_invite: Email when invited to podcast
            email_weekly_digest: Weekly digest email
            email_marketing: Marketing emails

        Returns:
            Dict with updated preferences, or None if user not found
        """
        # Get user with preferences eagerly loaded
        query = select(User).options(selectinload(User.preferences)).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None

        # Create preferences if they don't exist
        if not user.preferences:
            user.preferences = UserPreference(
                user_id=user_id,
                theme="system",
                email_on_episode_complete=True,
                email_on_episode_error=True,
                email_on_podcast_invite=True,
                email_weekly_digest=False,
                email_marketing=False,
            )
            self.session.add(user.preferences)

        prefs = user.preferences

        # Update only provided fields
        if theme is not None:
            prefs.theme = theme
        if email_on_episode_complete is not None:
            prefs.email_on_episode_complete = email_on_episode_complete
        if email_on_episode_error is not None:
            prefs.email_on_episode_error = email_on_episode_error
        if email_on_podcast_invite is not None:
            prefs.email_on_podcast_invite = email_on_podcast_invite
        if email_weekly_digest is not None:
            prefs.email_weekly_digest = email_weekly_digest
        if email_marketing is not None:
            prefs.email_marketing = email_marketing

        prefs.updated_date = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(prefs)

        return {
            "preference_id": prefs.preference_id,
            "user_id": prefs.user_id,
            "theme": prefs.theme,
            "email_on_episode_complete": prefs.email_on_episode_complete,
            "email_on_episode_error": prefs.email_on_episode_error,
            "email_on_podcast_invite": prefs.email_on_podcast_invite,
            "email_weekly_digest": prefs.email_weekly_digest,
            "email_marketing": prefs.email_marketing,
            "created_date": prefs.created_date,
            "updated_date": prefs.updated_date,
        }

    # Avatar operations
    async def upload_avatar(
        self, user_id: int, avatar_data: bytes, mime_type: str
    ) -> dict:
        """Upload and process user avatar.

        Args:
            user_id: ID of the user
            avatar_data: Raw image bytes
            mime_type: MIME type of the image

        Returns:
            Dict with upload result

        Raises:
            ValueError: If image is invalid or too large
        """
        # Validate size (max 5MB)
        max_size = 5 * 1024 * 1024
        if len(avatar_data) > max_size:
            raise ValueError("Avatar file too large. Maximum size is 5MB.")

        # Validate format
        allowed_types = ["image/jpeg", "image/png", "image/webp"]
        if mime_type not in allowed_types:
            raise ValueError(
                f"Invalid avatar format. Allowed: {', '.join(allowed_types)}"
            )

        # Open and validate image
        try:
            img = Image.open(BytesIO(avatar_data))
            img.verify()  # Verify it's a valid image
            img = Image.open(BytesIO(avatar_data))  # Re-open after verify

            # Resize to 512x512 (square crop from center)
            size = 512
            img = img.convert("RGB")  # Convert to RGB for consistency

            # Crop to square from center
            width, height = img.size
            if width != height:
                min_dim = min(width, height)
                left = (width - min_dim) // 2
                top = (height - min_dim) // 2
                right = left + min_dim
                bottom = top + min_dim
                img = img.crop((left, top, right, bottom))

            # Resize to target size
            img = img.resize((size, size), Image.Resampling.LANCZOS)

            # Save to bytes
            output = BytesIO()
            img.save(output, format="JPEG", quality=85, optimize=True)
            processed_data = output.getvalue()

        except Exception as e:
            raise ValueError(f"Invalid image file: {str(e)}")

        # Get user and update avatar
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            raise ValueError("User not found")

        user.avatar_data = processed_data
        user.avatar_mime_type = "image/jpeg"  # Always JPEG after processing
        user.avatar_updated_date = datetime.utcnow()

        await self.session.commit()

        return {
            "success": True,
            "message": "Avatar uploaded successfully",
            "has_avatar": True,
            "avatar_updated_date": user.avatar_updated_date,
        }

    async def get_avatar(self, user_id: int) -> Optional[Tuple[bytes, str]]:
        """Get user avatar data.

        Args:
            user_id: ID of the user

        Returns:
            Tuple of (avatar_data, mime_type) or None if no avatar
        """
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user or not user.avatar_data:
            return None

        return (user.avatar_data, user.avatar_mime_type or "image/jpeg")

    async def delete_avatar(self, user_id: int) -> bool:
        """Delete user avatar.

        Args:
            user_id: ID of the user

        Returns:
            True if deleted, False if user not found
        """
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return False

        user.avatar_data = None
        user.avatar_mime_type = None
        user.avatar_updated_date = datetime.utcnow()  # Record deletion time

        await self.session.commit()

        return True
