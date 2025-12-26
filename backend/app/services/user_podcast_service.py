"""
UserPodcastService for authenticated user podcast management (DD-17 Phase 5).

Service layer for user-specific podcast operations including privacy settings,
collaborator management, and statistics.
"""

from datetime import UTC, datetime

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.associations import UserPodcast
from app.models.episode import Episode, EpisodeStatus
from app.models.podcast import Podcast
from app.models.user import User

logger = structlog.get_logger()


class UserPodcastService:
    """Service for user podcast management operations."""

    VALID_ROLES = {"owner", "editor", "viewer"}
    ROLE_HIERARCHY = {"owner": 3, "editor": 2, "viewer": 1}

    def __init__(self, session: AsyncSession):
        """Initialize service with database session."""
        self.session = session

    async def get_user_podcasts(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> dict:
        """Get all podcasts owned by user with pagination."""
        query = (
            select(Podcast, UserPodcast.role)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(UserPodcast.user_id == user_id)
            .order_by(Podcast.created_date.desc())
        )

        # Count total
        count_query = (
            select(func.count())
            .select_from(Podcast)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(UserPodcast.user_id == user_id)
        )
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        # Apply pagination
        query = query.limit(limit).offset(offset)
        result = await self.session.execute(query)
        rows = result.all()

        items = [
            {
                "podcast_id": podcast.podcast_id,
                "title": podcast.title,
                "description": podcast.description,
                "description_llm": podcast.description_llm,
                "language_code": podcast.language_code,
                "target_duration_minutes": podcast.target_duration_minutes,
                "topic_focus": podcast.topic_focus,
                "is_public": podcast.is_public,
                "user_role": role,
                "created_at": podcast.created_date,
            }
            for podcast, role in rows
        ]

        return {"items": items, "total": total}

    async def get_user_podcast(self, user_id: int, podcast_id: int) -> dict | None:
        """Get single podcast with user access check."""
        query = (
            select(Podcast, UserPodcast.role)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(
                and_(
                    UserPodcast.user_id == user_id,
                    Podcast.podcast_id == podcast_id,
                )
            )
        )

        result = await self.session.execute(query)
        row = result.one_or_none()

        if not row:
            return None

        podcast, role = row

        return {
            "podcast_id": podcast.podcast_id,
            "title": podcast.title,
            "description": podcast.description,
            "language_code": podcast.language_code,
            "target_duration_minutes": podcast.target_duration_minutes,
            "topic_focus": podcast.topic_focus,
            "is_public": podcast.is_public,
            "user_role": role,
            "created_at": podcast.created_date,
            "eligible_host_casters": podcast.eligible_host_casters,
            "eligible_guest_casters": podcast.eligible_guest_casters,
        }

    async def set_podcast_privacy(
        self, user_id: int, podcast_id: int, is_public: bool
    ) -> dict:
        """Set podcast privacy (owner only)."""
        # Check ownership
        user_podcast_query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        user_podcast_result = await self.session.execute(user_podcast_query)
        user_podcast = user_podcast_result.scalar_one_or_none()

        if not user_podcast or user_podcast.role != "owner":
            raise ValueError("owner permission required")

        # Update podcast (exclude deleted)
        podcast_query = select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
        podcast_result = await self.session.execute(podcast_query)
        podcast = podcast_result.scalar_one_or_none()

        if not podcast:
            raise ValueError("Podcast not found")

        podcast.is_public = is_public
        await self.session.commit()

        logger.info(
            "podcast_privacy_updated",
            podcast_id=podcast_id,
            user_id=user_id,
            is_public=is_public,
        )

        return {"podcast_id": podcast_id, "is_public": is_public}

    async def add_collaborator(
        self, owner_user_id: int, podcast_id: int, collaborator_user_id: int, role: str
    ) -> dict:
        """Add collaborator to podcast (owner only)."""
        if role not in self.VALID_ROLES:
            raise ValueError(f"Invalid role: {role}. Must be one of {self.VALID_ROLES}")

        # Check owner permission
        owner_check = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == owner_user_id,
                UserPodcast.podcast_id == podcast_id,
                UserPodcast.role == "owner",
            )
        )
        owner_result = await self.session.execute(owner_check)
        if not owner_result.scalar_one_or_none():
            raise ValueError("owner permission required")

        # Create collaborator entry
        user_podcast = UserPodcast(
            user_id=collaborator_user_id,
            podcast_id=podcast_id,
            role=role,
        )
        self.session.add(user_podcast)
        await self.session.commit()

        logger.info(
            "collaborator_added",
            podcast_id=podcast_id,
            owner_id=owner_user_id,
            collaborator_id=collaborator_user_id,
            role=role,
        )

        return {"user_id": collaborator_user_id, "podcast_id": podcast_id, "role": role}

    async def remove_collaborator(
        self, owner_user_id: int, podcast_id: int, collaborator_user_id: int
    ) -> bool:
        """Remove collaborator from podcast (owner only)."""
        # Check owner permission
        owner_check = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == owner_user_id,
                UserPodcast.podcast_id == podcast_id,
                UserPodcast.role == "owner",
            )
        )
        owner_result = await self.session.execute(owner_check)
        if not owner_result.scalar_one_or_none():
            raise ValueError("owner permission required")

        # Delete collaborator
        delete_query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == collaborator_user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        result = await self.session.execute(delete_query)
        user_podcast = result.scalar_one_or_none()

        if user_podcast:
            await self.session.delete(user_podcast)
            await self.session.commit()

            logger.info(
                "collaborator_removed",
                podcast_id=podcast_id,
                owner_id=owner_user_id,
                collaborator_id=collaborator_user_id,
            )
            return True

        return False

    async def list_collaborators(self, user_id: int, podcast_id: int) -> list[dict]:
        """List all collaborators for a podcast."""
        # Verify user has access
        access_check = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        access_result = await self.session.execute(access_check)
        if not access_result.scalar_one_or_none():
            raise ValueError("access denied")

        # Get all collaborators
        query = (
            select(UserPodcast, User.email)
            .join(User, UserPodcast.user_id == User.id)
            .where(UserPodcast.podcast_id == podcast_id)
        )
        result = await self.session.execute(query)
        rows = result.all()

        return [
            {
                "user_id": user_podcast.user_id,
                "username": email,  # Using email as username
                "role": user_podcast.role,
            }
            for user_podcast, email in rows
        ]

    async def update_collaborator_role(
        self,
        owner_user_id: int,
        podcast_id: int,
        collaborator_user_id: int,
        new_role: str,
    ) -> dict:
        """Update collaborator role (owner only)."""
        if new_role not in self.VALID_ROLES:
            raise ValueError(f"Invalid role: {new_role}")

        # Check owner permission
        owner_check = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == owner_user_id,
                UserPodcast.podcast_id == podcast_id,
                UserPodcast.role == "owner",
            )
        )
        owner_result = await self.session.execute(owner_check)
        if not owner_result.scalar_one_or_none():
            raise ValueError("owner permission required")

        # Update role
        collab_query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == collaborator_user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        collab_result = await self.session.execute(collab_query)
        user_podcast = collab_result.scalar_one()

        user_podcast.role = new_role
        await self.session.commit()

        logger.info(
            "collaborator_role_updated",
            podcast_id=podcast_id,
            collaborator_id=collaborator_user_id,
            new_role=new_role,
        )

        return {"user_id": collaborator_user_id, "podcast_id": podcast_id, "role": new_role}

    async def get_podcast_stats(self, user_id: int, podcast_id: int) -> dict:
        """Get podcast statistics."""
        # Verify access
        access_check = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        access_result = await self.session.execute(access_check)
        if not access_result.scalar_one_or_none():
            raise ValueError("access denied")

        # Get episode count
        episode_count_query = (
            select(func.count())
            .select_from(Episode)
            .where(Episode.podcast_id == podcast_id)
        )
        episode_count_result = await self.session.execute(episode_count_query)
        episode_count = episode_count_result.scalar_one()

        # Get last episode date
        last_episode_query = (
            select(Episode.created_date)
            .where(Episode.podcast_id == podcast_id)
            .order_by(Episode.created_date.desc())
            .limit(1)
        )
        last_episode_result = await self.session.execute(last_episode_query)
        last_episode_date = last_episode_result.scalar_one_or_none()

        # Get total duration
        duration_query = (
            select(func.sum(Episode.audio_duration_seconds))
            .where(Episode.podcast_id == podcast_id)
        )
        duration_result = await self.session.execute(duration_query)
        total_duration_seconds = duration_result.scalar_one() or 0

        return {
            "episode_count": episode_count,
            "total_duration_minutes": int(total_duration_seconds / 60),
            "last_episode_date": last_episode_date,
            "subscriber_count": 0,  # Placeholder for future feature
        }

    async def get_user_dashboard(self, user_id: int) -> dict:
        """Get user dashboard summary."""
        # Count total podcasts
        total_query = (
            select(func.count())
            .select_from(UserPodcast)
            .where(UserPodcast.user_id == user_id)
        )
        total_result = await self.session.execute(total_query)
        total_podcasts = total_result.scalar_one()

        # Count public podcasts
        public_query = (
            select(func.count())
            .select_from(Podcast)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(and_(UserPodcast.user_id == user_id, Podcast.is_public == True))
        )
        public_result = await self.session.execute(public_query)
        public_podcasts = public_result.scalar_one()

        # Count total episodes
        episodes_query = (
            select(func.count())
            .select_from(Episode)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(UserPodcast.user_id == user_id)
        )
        episodes_result = await self.session.execute(episodes_query)
        total_episodes = episodes_result.scalar_one()

        # Get recent episodes
        recent_query = (
            select(Episode.episode_id, Episode.title, Episode.created_date, Podcast.podcast_id, Podcast.title)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(UserPodcast.user_id == user_id)
            .order_by(Episode.created_date.desc())
            .limit(5)
        )
        recent_result = await self.session.execute(recent_query)
        recent_episodes = [
            {
                "episode_id": ep_id,
                "title": ep_title,
                "created_date": ep_created_date,
                "podcast_id": pod_id,
                "podcast_title": pod_title,
            }
            for ep_id, ep_title, ep_created_date, pod_id, pod_title in recent_result.all()
        ]

        return {
            "total_podcasts": total_podcasts,
            "public_podcasts": public_podcasts,
            "total_episodes": total_episodes,
            "recent_episodes": recent_episodes,
        }

    async def add_user_to_podcast(
        self, user_id: int, podcast_id: int, role: str = "owner"
    ) -> dict:
        """
        Add user to podcast with specified role.

        Args:
            user_id: User ID to add
            podcast_id: Podcast ID
            role: User role (owner, editor, viewer)

        Returns:
            Dict with user_id, podcast_id, and role

        Raises:
            ValueError: If role is invalid
        """
        if role not in self.VALID_ROLES:
            raise ValueError(f"Invalid role: {role}. Must be one of {self.VALID_ROLES}")

        # Check if already exists
        existing_query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        existing_result = await self.session.execute(existing_query)
        existing = existing_result.scalar_one_or_none()

        if existing:
            # Update role if exists
            existing.role = role
        else:
            # Create new association
            user_podcast = UserPodcast(
                user_id=user_id,
                podcast_id=podcast_id,
                role=role,
            )
            self.session.add(user_podcast)

        await self.session.commit()

        logger.info(
            "user_added_to_podcast",
            user_id=user_id,
            podcast_id=podcast_id,
            role=role,
        )

        return {"user_id": user_id, "podcast_id": podcast_id, "role": role}

    async def remove_user_from_podcast(
        self, user_id: int, podcast_id: int
    ) -> bool:
        """
        Remove user from podcast.

        Args:
            user_id: User ID to remove
            podcast_id: Podcast ID

        Returns:
            True if removed, False if not found
        """
        query = select(UserPodcast).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        result = await self.session.execute(query)
        user_podcast = result.scalar_one_or_none()

        if user_podcast:
            await self.session.delete(user_podcast)
            await self.session.commit()

            logger.info(
                "user_removed_from_podcast",
                user_id=user_id,
                podcast_id=podcast_id,
            )
            return True

        return False

    async def get_user_role(self, user_id: int, podcast_id: int) -> str | None:
        """
        Get user's role for a podcast.

        Args:
            user_id: User ID
            podcast_id: Podcast ID

        Returns:
            Role string (owner, editor, viewer) or None if no access
        """
        query = select(UserPodcast.role).where(
            and_(
                UserPodcast.user_id == user_id,
                UserPodcast.podcast_id == podcast_id,
            )
        )
        result = await self.session.execute(query)
        role = result.scalar_one_or_none()
        return role

    async def get_monthly_stats(self, user_id: int) -> dict:
        """
        Get user's monthly episode statistics for the current month.

        Calculates completed episodes, total audio duration, and active podcasts
        for the authenticated user since the first day of the current month.

        Args:
            user_id: User ID to get stats for

        Returns:
            Dict with episodes_count, total_minutes, active_podcasts,
            period_start, and period_end
        """
        # Calculate first day of current month (UTC)
        now = datetime.now(UTC)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Single query for all aggregates
        # JOIN episodes → podcasts → user_podcasts to filter by user
        stmt = (
            select(
                func.count(Episode.episode_id).label("episodes_count"),
                func.coalesce(func.sum(Episode.audio_duration_seconds), 0).label(
                    "total_seconds"
                ),
                func.count(func.distinct(Podcast.podcast_id)).label("active_podcasts"),
            )
            .select_from(Episode)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id)
            .where(
                and_(
                    UserPodcast.user_id == user_id,
                    Episode.status == EpisodeStatus.COMPLETED.value,
                    Episode.completed_date >= period_start,
                    Episode.is_active == True,
                )
            )
        )

        result = await self.session.execute(stmt)
        row = result.one()

        logger.info(
            "monthly_stats_calculated",
            user_id=user_id,
            episodes_count=row.episodes_count,
            total_seconds=row.total_seconds,
            active_podcasts=row.active_podcasts,
        )

        return {
            "episodes_count": row.episodes_count,
            "total_minutes": int(row.total_seconds) // 60,
            "active_podcasts": row.active_podcasts,
            "period_start": period_start,
            "period_end": now,
        }
