"""
PublicPodcastService for public podcast discovery (DD-17 Phase 3).

Service layer for publicly accessible podcast browsing and search.
No authentication required - exposes only public podcasts.
"""

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podcast import Podcast
from app.models.user import User
from app.models.associations import UserPodcast
from app.models.episode import Episode


class PublicPodcastService:
    """Service for public podcast discovery and browsing."""

    def __init__(self, session: AsyncSession):
        """Initialize service with database session."""
        self.session = session

    async def get_public_podcasts(
        self,
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
        language: str | None = None,
        topic: str | None = None,
        order_by: str = "created_at",
        order_direction: str = "desc",
    ) -> dict:
        """
        Get paginated list of public podcasts with optional filtering.

        Args:
            limit: Maximum number of results (1-100)
            offset: Pagination offset
            search: Search term for title/description
            language: ISO 639-1 language code filter
            topic: Topic keyword filter
            order_by: Sort field (created_at, title, episode_count)
            order_direction: Sort direction (asc, desc)

        Returns:
            Dict with keys: podcasts (list), total (int)
        """
        # Base query - only public podcasts
        query = select(Podcast).where(Podcast.is_public == True)

        # Apply filters
        if search:
            search_pattern = f"%{search.lower()}%"
            query = query.where(
                or_(
                    func.lower(Podcast.title).like(search_pattern),
                    func.lower(Podcast.description).like(search_pattern),
                )
            )

        if language:
            query = query.where(Podcast.language_code == language)

        if topic:
            # Check if topic keyword is in the topic_keywords array (stored as JSONB or similar)
            # Note: Assuming topic_keywords is available or derived from topic_focus
            topic_pattern = f"%{topic.lower()}%"
            query = query.where(func.lower(Podcast.topic_focus).like(topic_pattern))

        # Count total before pagination
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        # Apply ordering
        if order_by == "title":
            order_col = Podcast.title
        elif order_by == "created_at":
            order_col = Podcast.created_date
        else:
            order_col = Podcast.created_date

        if order_direction == "desc":
            query = query.order_by(order_col.desc())
        else:
            query = query.order_by(order_col.asc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        # Execute query
        result = await self.session.execute(query)
        podcasts = result.scalars().all()

        # Enrich with episode count (NO user data - security requirement)
        enriched_podcasts = []
        for podcast in podcasts:
            # Get episode count
            episode_count_query = (
                select(func.count())
                .select_from(Episode)
                .where(Episode.podcast_id == podcast.podcast_id)
                .where(Episode.status == "completed")
            )
            episode_count_result = await self.session.execute(episode_count_query)
            episode_count = episode_count_result.scalar_one()

            # Parse topic keywords from topic_focus
            topic_keywords = []
            if podcast.topic_focus:
                topic_keywords = [kw.strip() for kw in podcast.topic_focus.split(",")]

            enriched_podcasts.append(
                {
                    "podcast_id": podcast.podcast_id,
                    "title": podcast.title,
                    "description": podcast.description,
                    "language_code": podcast.language_code,
                    "topic_keywords": topic_keywords,
                    "episode_count": episode_count,
                    "created_at": podcast.created_date,
                    "is_public": True,
                }
            )

        return {"podcasts": enriched_podcasts, "total": total}

    async def get_public_podcast_by_id(self, podcast_id: int) -> dict | None:
        """
        Get detailed information about a single public podcast.

        Args:
            podcast_id: Podcast ID

        Returns:
            Podcast dict or None if not found/not public
        """
        query = select(Podcast).where(
            Podcast.podcast_id == podcast_id, Podcast.is_public == True
        )

        result = await self.session.execute(query)
        podcast = result.scalar_one_or_none()

        if not podcast:
            return None

        # Get owner username (email) via UserPodcast junction table
        owner_query = (
            select(User.email)
            .select_from(UserPodcast)
            .join(User, UserPodcast.user_id == User.id)
            .where(UserPodcast.podcast_id == podcast.podcast_id)
            .where(UserPodcast.role == "owner")
            .limit(1)
        )
        owner_result = await self.session.execute(owner_query)
        owner_username = owner_result.scalar_one_or_none()

        # Get episode count
        episode_count_query = (
            select(func.count())
            .select_from(Episode)
            .where(Episode.podcast_id == podcast.podcast_id)
            .where(Episode.status == "completed")
        )
        episode_count_result = await self.session.execute(episode_count_query)
        episode_count = episode_count_result.scalar_one()

        # Get last episode date
        last_episode_query = (
            select(Episode.created_date)
            .where(Episode.podcast_id == podcast.podcast_id)
            .where(Episode.status == "completed")
            .order_by(Episode.created_date.desc())
            .limit(1)
        )
        last_episode_result = await self.session.execute(last_episode_query)
        last_episode_date = last_episode_result.scalar_one_or_none()

        # Parse topic keywords
        topic_keywords = []
        if podcast.topic_focus:
            topic_keywords = [kw.strip() for kw in podcast.topic_focus.split(",")]

        return {
            "podcast_id": podcast.podcast_id,
            "title": podcast.title,
            "description": podcast.description,
            "language_code": podcast.language_code,
            "target_duration_minutes": podcast.target_duration_minutes,
            "topic_focus": podcast.topic_focus,
            "topic_keywords": topic_keywords,
            "owner_username": owner_username,
            "episode_count": episode_count,
            "created_at": podcast.created_date,
            "last_episode_date": last_episode_date,
            "is_public": True,
        }

    async def search_public_podcasts(
        self,
        search_query: str | None = None,
        language: str | None = None,
        topic: str | None = None,
        limit: int = 20,
        offset: int = 0,
        order_by: str = "created_at",
        order_direction: str = "desc",
    ) -> dict:
        """
        Search public podcasts with multiple filter criteria.

        This is a convenience method that wraps get_public_podcasts.

        Args:
            search_query: Search term for title/description
            language: ISO 639-1 language code filter
            topic: Topic keyword filter
            limit: Maximum results per page
            offset: Pagination offset
            order_by: Sort field
            order_direction: Sort direction

        Returns:
            Dict with keys: podcasts (list), total (int)
        """
        return await self.get_public_podcasts(
            limit=limit,
            offset=offset,
            search=search_query,
            language=language,
            topic=topic,
            order_by=order_by,
            order_direction=order_direction,
        )
