"""
PublicPodcastService for public podcast discovery (DD-17 Phase 3).

Service layer for publicly accessible podcast browsing and search.
No authentication required - exposes only public podcasts.
"""

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.associations import UserPodcast
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User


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
        exclude_user_id: int | None = None,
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
            exclude_user_id: If provided, exclude podcasts owned by this user

        Returns:
            Dict with keys: podcasts (list), total (int)
        """
        # Base query - only public, non-deleted podcasts
        query = select(Podcast).where(
            Podcast.is_public == True,
            Podcast.status != 'deleted'
        )

        # Exclude podcasts owned by the specified user (for "hide own podcasts" feature)
        if exclude_user_id is not None:
            # Get podcast IDs owned by this user
            owned_podcast_ids_subquery = (
                select(UserPodcast.podcast_id)
                .where(UserPodcast.user_id == exclude_user_id)
                .where(UserPodcast.role == "owner")
            )
            query = query.where(Podcast.podcast_id.not_in(owned_podcast_ids_subquery))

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

        # Enrich with episode count and additional metadata
        enriched_podcasts = []
        for podcast in podcasts:
            # Get episode count (only public episodes)
            episode_count_query = (
                select(func.count())
                .select_from(Episode)
                .where(Episode.podcast_id == podcast.podcast_id)
                .where(Episode.status == "completed")
                .where(Episode.is_public == True)
            )
            episode_count_result = await self.session.execute(episode_count_query)
            episode_count = episode_count_result.scalar_one()

            # Get last episode date
            last_episode_query = (
                select(Episode.created_date)
                .where(Episode.podcast_id == podcast.podcast_id)
                .where(Episode.status == "completed")
                .where(Episode.is_public == True)
                .order_by(Episode.created_date.desc())
                .limit(1)
            )
            last_episode_result = await self.session.execute(last_episode_query)
            last_episode_date = last_episode_result.scalar_one_or_none()

            # Get owner name (first_name + last_name, fallback to username)
            owner_query = (
                select(User.first_name, User.last_name, User.email)
                .select_from(UserPodcast)
                .join(User, UserPodcast.user_id == User.id)
                .where(UserPodcast.podcast_id == podcast.podcast_id)
                .where(UserPodcast.role == "owner")
                .limit(1)
            )
            owner_result = await self.session.execute(owner_query)
            owner_row = owner_result.first()

            owner_display_name = None
            if owner_row:
                first_name = owner_row.first_name or ""
                last_name = owner_row.last_name or ""
                if first_name or last_name:
                    owner_display_name = f"{first_name} {last_name}".strip()
                else:
                    # Fallback: extract name from email (before @)
                    email = owner_row.email or ""
                    owner_display_name = email.split("@")[0] if email else "Unknown"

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
                    "target_duration_minutes": podcast.target_duration_minutes,
                    "last_episode_date": last_episode_date,
                    "owner_display_name": owner_display_name,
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
            Podcast dict or None if not found/not public/deleted
        """
        query = select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.is_public == True,
            Podcast.status != 'deleted'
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

        # Get episode count (only public episodes)
        episode_count_query = (
            select(func.count())
            .select_from(Episode)
            .where(Episode.podcast_id == podcast.podcast_id)
            .where(Episode.status == "completed")
            .where(Episode.is_public == True)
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

    # =========================================================================
    # F083: Public Podcast Episodes
    # =========================================================================

    async def get_public_podcast_episodes(
        self,
        podcast_id: int,
        limit: int = 20,
        offset: int = 0,
    ) -> dict | None:
        """
        Get published episodes for a public podcast.

        Args:
            podcast_id: Podcast ID
            limit: Maximum number of results
            offset: Pagination offset

        Returns:
            Dict with episodes list and total count, or None if podcast not public/deleted
        """
        # First verify the podcast is public and not deleted
        podcast_query = select(Podcast).where(
            Podcast.podcast_id == podcast_id,
            Podcast.is_public == True,
            Podcast.status != 'deleted',
        )
        podcast_result = await self.session.execute(podcast_query)
        podcast = podcast_result.scalar_one_or_none()

        if not podcast:
            return None

        # Count total published episodes
        count_query = (
            select(func.count())
            .select_from(Episode)
            .where(
                Episode.podcast_id == podcast_id,
                Episode.is_public == True,
                Episode.status == "completed",
            )
        )
        count_result = await self.session.execute(count_query)
        total = count_result.scalar_one()

        # Get published episodes ordered by creation date (newest first)
        episodes_query = (
            select(Episode)
            .where(
                Episode.podcast_id == podcast_id,
                Episode.is_public == True,
                Episode.status == "completed",
            )
            .order_by(Episode.created_date.desc())
            .limit(limit)
            .offset(offset)
        )
        episodes_result = await self.session.execute(episodes_query)
        episodes = episodes_result.scalars().all()

        return {
            "episodes": [
                {
                    "episode_id": ep.episode_id,
                    "episode_number": ep.episode_number,
                    "title": ep.title,
                    "description": ep.description,
                    "audio_duration_seconds": ep.audio_duration_seconds,
                    "published_at": ep.published_at,
                    "created_at": ep.created_date,
                }
                for ep in episodes
            ],
            "total": total,
        }

    async def get_public_episode_detail(
        self,
        podcast_id: int,
        episode_id: int,
    ) -> dict | None:
        """
        Get detailed information about a single published episode.

        Args:
            podcast_id: Podcast ID (must be public)
            episode_id: Episode ID (must be published)

        Returns:
            Episode dict with segments and topics, or None if not found/not public
        """
        from app.models.episode import EpisodeSegment
        from app.models.topic import Topic

        # Verify podcast is public AND episode belongs to it AND episode is published
        # Also ensure podcast is not deleted
        query = (
            select(Episode)
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(
                Episode.episode_id == episode_id,
                Episode.podcast_id == podcast_id,
                Episode.is_public == True,
                Episode.status == "completed",
                Podcast.is_public == True,
                Podcast.status != 'deleted',
            )
        )
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            return None

        # Get podcast title (exclude deleted)
        podcast_query = select(Podcast.title).where(
            Podcast.podcast_id == podcast_id,
            Podcast.status != 'deleted'
        )
        podcast_result = await self.session.execute(podcast_query)
        podcast_title = podcast_result.scalar_one_or_none() or "Unknown Podcast"

        # Get segments ordered by segment_order
        segments_query = (
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments_result = await self.session.execute(segments_query)
        segments = segments_result.scalars().all()

        # Get topics via episode_topics junction table
        from sqlalchemy import Table, MetaData
        from app.core.database import Base

        # Query topics associated with this episode
        topics_query = (
            select(Topic)
            .join(
                Base.metadata.tables["episode_topics"],
                Topic.topic_id == Base.metadata.tables["episode_topics"].c.topic_id,
            )
            .where(Base.metadata.tables["episode_topics"].c.episode_id == episode_id)
        )
        topics_result = await self.session.execute(topics_query)
        topics = topics_result.scalars().all()

        # Build topics list (research sources not implemented yet - return empty)
        topics_with_sources = [
            {
                "topic_id": topic.topic_id,
                "title": topic.title,
                "description": topic.description,
                "research_sources": [],  # Research sources feature not implemented yet
            }
            for topic in topics
        ]

        return {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "podcast_title": podcast_title,
            "episode_number": episode.episode_number,
            "title": episode.title,
            "description": episode.description,
            "status": episode.status,
            "audio_duration_seconds": episode.audio_duration_seconds,
            "published_at": episode.published_at,
            "created_at": episode.created_date,
            "segments": [
                {
                    "segment_id": seg.segment_id,
                    "segment_type": seg.segment_type,
                    "segment_order": seg.segment_order,
                    "script_text": seg.script_text,
                    "participating_casters": seg.participating_casters or [],
                    "audio_duration_seconds": seg.audio_duration_seconds,
                    "topic_id": seg.topic_id,
                }
                for seg in segments
            ],
            "topics": topics_with_sources,
        }

    # =========================================================================
    # F091: Landing Page Podcasts
    # =========================================================================

    async def get_landing_page_podcasts(self, limit: int = 10) -> list[dict]:
        """
        Get podcasts marked for landing page display with their latest completed episode.

        Criteria:
        - landing_page_eligible = TRUE
        - is_public = TRUE
        - status = 'active'

        Args:
            limit: Maximum number of podcasts to return (default 10)

        Returns:
            List of dicts matching LandingPagePodcast schema:
            - podcast_id, title, description
            - cover_image_url, subscriber_count, total_play_count
            - latest_episode (if exists): episode_id, title, description,
              duration_seconds, audio_url, published_at
        """
        # Query podcasts eligible for landing page
        query = select(Podcast).where(
            Podcast.landing_page_eligible == True,
            Podcast.is_public == True,
            Podcast.status == "active",
        ).order_by(
            Podcast.updated_at.desc()
        ).limit(limit)

        result = await self.session.execute(query)
        podcasts = result.scalars().all()

        # Build response for each podcast
        landing_page_podcasts = []
        for podcast in podcasts:
            # Get latest completed episode
            latest_episode = None
            episode_query = (
                select(Episode)
                .where(
                    Episode.podcast_id == podcast.podcast_id,
                    Episode.status == "completed",
                    Episode.is_public == True,
                )
                .order_by(Episode.published_at.desc().nulls_last())
                .limit(1)
            )
            episode_result = await self.session.execute(episode_query)
            episode = episode_result.scalar_one_or_none()

            if episode:
                # Build audio URL
                audio_url = f"/api/episodes/{episode.episode_id}/audio"
                latest_episode = {
                    "episode_id": episode.episode_id,
                    "title": episode.title,
                    "description": episode.description,
                    "duration_seconds": episode.audio_duration_seconds,
                    "audio_url": audio_url,
                    "published_at": episode.published_at,
                }

            # Build cover image URL if image exists
            cover_image_url = None
            if podcast.cover_image:
                cover_image_url = f"/api/podcasts/{podcast.podcast_id}/cover"

            landing_page_podcasts.append({
                "podcast_id": podcast.podcast_id,
                "title": podcast.title,
                "description": podcast.description,
                "cover_image_url": cover_image_url,
                "subscriber_count": podcast.subscriber_count or 0,
                "total_play_count": podcast.total_play_count or 0,
                "latest_episode": latest_episode,
            })

        return landing_page_podcasts
