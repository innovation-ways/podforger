"""
PublicPodcastService for public podcast discovery (DD-17 Phase 3).

Service layer for publicly accessible podcast browsing and search.
No authentication required - exposes only public podcasts.
"""

import json
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.associations import UserPodcast
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User, UserStatus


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
        query = select(Podcast).where(Podcast.is_public, Podcast.status != "deleted")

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
        order_col: Any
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
                .where(Episode.is_public)
            )
            episode_count_result = await self.session.execute(episode_count_query)
            episode_count = episode_count_result.scalar_one()

            # Get last episode date
            last_episode_query = (
                select(Episode.created_date)
                .where(Episode.podcast_id == podcast.podcast_id)
                .where(Episode.status == "completed")
                .where(Episode.is_public)
                .order_by(Episode.created_date.desc())
                .limit(1)
            )
            last_episode_result = await self.session.execute(last_episode_query)
            last_episode_date = last_episode_result.scalar_one_or_none()

            # Get owner name (first_name + last_name, fallback to username)
            # F092: Exclude deleted users from owner display
            owner_query = (
                select(User.first_name, User.last_name, User.email)
                .select_from(UserPodcast)
                .join(User, UserPodcast.user_id == User.id)
                .where(UserPodcast.podcast_id == podcast.podcast_id)
                .where(UserPodcast.role == "owner")
                .where(User.status != UserStatus.DELETED)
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
            Podcast.podcast_id == podcast_id, Podcast.is_public, Podcast.status != "deleted"
        )

        result = await self.session.execute(query)
        podcast = result.scalar_one_or_none()

        if not podcast:
            return None

        # Get owner username (email) via UserPodcast junction table
        # F092: Exclude deleted users from owner display
        owner_query = (
            select(User.email)
            .select_from(UserPodcast)
            .join(User, UserPodcast.user_id == User.id)
            .where(UserPodcast.podcast_id == podcast.podcast_id)
            .where(UserPodcast.role == "owner")
            .where(User.status != UserStatus.DELETED)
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
            .where(Episode.is_public)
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
            Podcast.is_public,
            Podcast.status != "deleted",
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
                Episode.is_public,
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
                Episode.is_public,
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
                    "published_date": ep.published_date,
                    "public_published_date": ep.public_published_date,
                    "created_at": ep.created_date,
                }
                for ep in episodes
            ],
            "total": total,
        }

    # =========================================================================
    # F093: Enhanced Segment Data Helpers
    # =========================================================================

    async def _build_enhanced_segments_public(self, segments: list, episode_id: int) -> list[dict]:
        """
        Build enhanced segment data for public episode display.

        F093: Adds topic_info, news_articles, casters, and start_time to segments.

        Timing calculation accounts for:
        1. Silence delays added at the start of each segment during concatenation
        2. Crossfade overlap between consecutive segments

        Args:
            segments: List of EpisodeSegment objects
            episode_id: Episode ID for fetching articles

        Returns:
            List of segment dicts with enhanced data
        """
        from app.core.utils import extract_domain_from_url
        from app.models.caster import Caster
        from app.models.rss import RSSArticle
        from app.models.topic import EpisodeArticle
        from app.services.config_service import get_config_value

        enhanced_segments: list[dict[str, Any]] = []
        cumulative_duration: float = 0.0  # Sum of segment durations
        cumulative_delay: float = 0.0  # Sum of delays

        # Get min relevance threshold from config
        min_relevance = await get_config_value(
            self.session, "research", "research_min_relevance", default=75
        )

        # Fetch segment delay configs and crossfade value
        segment_delays = await self._get_segment_delay_configs()
        crossfade_ms = await get_config_value(self.session, "tts", "crossfade_ms", default=0)
        crossfade_seconds = int(crossfade_ms) / 1000.0

        # Pre-fetch all news articles for this episode
        articles_result = await self.session.execute(
            select(RSSArticle)
            .join(EpisodeArticle, RSSArticle.article_id == EpisodeArticle.article_id)
            .where(EpisodeArticle.episode_id == episode_id)
            .order_by(EpisodeArticle.assigned_date)
        )
        articles = articles_result.all()
        news_articles_data = []
        for idx, (article,) in enumerate(articles, start=1):
            news_articles_data.append(
                {
                    "article_id": article.article_id,
                    "title": article.title,
                    "url": article.url,
                    "source": extract_domain_from_url(article.url),
                    "author": article.author,
                    "summary": article.summary,
                    "published_date": article.published_date,
                    "article_order": idx,
                }
            )

        for idx, seg in enumerate(segments):
            # Get delay for this segment type (in seconds)
            delay_ms = segment_delays.get(seg.segment_type, 0)
            delay_seconds = delay_ms / 1000.0

            # Calculate content start time
            # - First segment: content starts after its delay
            # - Subsequent segments: account for crossfade overlap
            if idx == 0:
                content_start_time = delay_seconds
            else:
                # Content starts after: all previous durations + all delays so far + this delay - crossfades
                content_start_time = (
                    cumulative_duration
                    + cumulative_delay
                    + delay_seconds
                    - (idx * crossfade_seconds)
                )

            # Round to avoid floating point precision issues
            content_start_time = round(content_start_time, 3)

            segment_data = {
                "segment_id": seg.segment_id,
                "segment_type": seg.segment_type,
                "segment_order": seg.segment_order,
                "script_text": seg.script_text,
                "participating_casters": seg.participating_casters or [],
                "audio_duration_seconds": seg.audio_duration_seconds,
                "topic_id": seg.topic_id,
                "start_time_seconds": content_start_time,
                "topic_info": None,
                "news_articles": [],
                "casters": [],
            }

            # Add topic_info for topic segments
            if seg.topic_id:
                topic_info = await self._get_topic_info_public(seg.topic_id, min_relevance)
                if topic_info:
                    segment_data["topic_info"] = topic_info

            # Add news_articles for news segments
            if seg.segment_type == "news":
                segment_data["news_articles"] = news_articles_data

            # Add caster info
            if seg.participating_casters:
                casters_result = await self.session.execute(
                    select(Caster).where(Caster.caster_id.in_(seg.participating_casters))
                )
                casters = casters_result.scalars().all()
                segment_data["casters"] = [
                    {
                        "caster_id": c.caster_id,
                        "caster_name": c.caster_name,
                        "caster_bio": c.caster_bio,
                        "role": c.role or "guest",
                        "personality_traits": c.personality_traits,
                        "expertise_areas": c.expertise_areas,  # Already a list (ARRAY in DB)
                        "avatar_url": f"/api/v1/casters/{c.caster_id}/avatar"
                        if c.has_profile_pic
                        else None,
                    }
                    for c in casters
                ]

            enhanced_segments.append(segment_data)

            # Update cumulative values for next segment
            cumulative_delay += delay_seconds
            cumulative_duration += seg.audio_duration_seconds or 0

        return enhanced_segments

    async def _get_segment_delay_configs(self) -> dict[str, int]:
        """
        Fetch segment delay configs from podforger_config table.

        Returns:
            Dictionary mapping segment types to delay in milliseconds.
            Missing configs default to 0.
        """
        from app.services.config_service import get_config_value

        # Mapping of segment types to their delay config keys
        delay_config_map = {
            "intro": "intro_delay",
            "news": "news_delay",
            "main_transition": "main_trans_delay",
            "topic": "topics_delay",
            "quick_transition": "quick_trans_delay",
            "outro": "outro_delay",
        }

        delays = {}
        for segment_type, config_key in delay_config_map.items():
            delay_ms = await get_config_value(self.session, "tts", config_key, default=0)
            delays[segment_type] = int(delay_ms) if delay_ms else 0

        return delays

    async def _get_topic_info_public(self, topic_id: int, min_relevance: int) -> dict | None:
        """
        Get topic information with filtered research references.

        F093: Fetches topic details and search results above relevance threshold.

        Args:
            topic_id: Topic ID
            min_relevance: Minimum relevance score for references

        Returns:
            Dict with topic info and references, or None if not found
        """
        from app.core.utils import extract_domain_from_url
        from app.models.llm_extended import TopicSearchResult
        from app.models.topic import Topic

        # Get topic
        result = await self.session.execute(select(Topic).where(Topic.topic_id == topic_id))
        topic = result.scalar_one_or_none()

        if not topic:
            return None

        # Get filtered search results

        refs_result = await self.session.execute(
            select(TopicSearchResult)
            .where(
                TopicSearchResult.topic_id == topic_id,
                TopicSearchResult.relevance_score >= min_relevance,
            )
            .order_by(TopicSearchResult.relevance_score.desc())
        )
        search_results = refs_result.scalars().all()

        references = []
        for sr in search_results:
            # Extract summary from JSON result_summary field
            summary = None
            if sr.result_summary:
                try:
                    summary_data = json.loads(sr.result_summary)
                    if isinstance(summary_data, dict):
                        summary = summary_data.get("summary")
                except (json.JSONDecodeError, TypeError):
                    summary = sr.result_snippet

            references.append(
                {
                    "result_id": sr.result_id,
                    "title": sr.result_title,
                    "url": sr.result_url,
                    "source": extract_domain_from_url(sr.result_url),
                    "summary": summary,
                    "fetched_date": sr.fetched_date.isoformat() if sr.fetched_date else None,
                    "relevance_score": sr.relevance_score,
                }
            )

        return {
            "topic_id": topic.topic_id,
            "title": topic.topic_title,
            "description": topic.topic_description,
            "references": references,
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
                Episode.is_public,
                Episode.status == "completed",
                Podcast.is_public,
                Podcast.status != "deleted",
            )
        )
        result = await self.session.execute(query)
        episode = result.scalar_one_or_none()

        if not episode:
            return None

        # Get podcast title (exclude deleted)
        podcast_query = select(Podcast.title).where(
            Podcast.podcast_id == podcast_id, Podcast.status != "deleted"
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

        # F093: Build enhanced segments with topic_info, news_articles, casters, start_time
        enhanced_segments = await self._build_enhanced_segments_public(list(segments), episode_id)

        return {
            "episode_id": episode.episode_id,
            "podcast_id": episode.podcast_id,
            "podcast_title": podcast_title,
            "episode_number": episode.episode_number,
            "title": episode.title,
            "description": episode.description,
            "status": episode.status,
            "audio_duration_seconds": episode.audio_duration_seconds,
            "published_date": episode.published_date,
            "public_published_date": episode.public_published_date,
            "created_at": episode.created_date,
            "segments": enhanced_segments,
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
            - casters: list of host and guest casters with avatars
        """
        from app.models.caster import Caster

        # Query podcasts eligible for landing page
        query = (
            select(Podcast)
            .where(
                Podcast.landing_page_eligible,
                Podcast.is_public,
                Podcast.status == "active",
            )
            .order_by(Podcast.updated_at.desc())
            .limit(limit)
        )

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
                    Episode.is_public,
                )
                .order_by(Episode.public_published_date.desc().nulls_last())
                .limit(1)
            )
            episode_result = await self.session.execute(episode_query)
            episode = episode_result.scalar_one_or_none()

            if episode:
                # Build audio URL (F091: Fixed path to include /v1/)
                audio_url = f"/api/v1/episodes/{episode.episode_id}/audio"
                latest_episode = {
                    "episode_id": episode.episode_id,
                    "title": episode.title,
                    "description": episode.description,
                    "duration_seconds": episode.audio_duration_seconds,
                    "audio_url": audio_url,
                    "published_date": episode.published_date,
                    "public_published_date": episode.public_published_date,
                }

            # Build cover image URL if image exists
            cover_image_url = None
            if podcast.cover_image:
                cover_image_url = f"/api/v1/podcasts/{podcast.podcast_id}/cover"

            # Fetch casters (hosts and guests)
            casters_data = []
            all_caster_ids = []

            # Add host casters
            if podcast.eligible_host_casters:
                all_caster_ids.extend(podcast.eligible_host_casters)

            # Add guest casters
            if podcast.eligible_guest_casters:
                all_caster_ids.extend(podcast.eligible_guest_casters)

            if all_caster_ids:
                casters_query = select(Caster).where(Caster.caster_id.in_(all_caster_ids))
                casters_result = await self.session.execute(casters_query)
                casters = casters_result.scalars().all()

                for caster in casters:
                    # Determine role based on which list the caster belongs to
                    role = (
                        "host"
                        if (
                            podcast.eligible_host_casters
                            and caster.caster_id in podcast.eligible_host_casters
                        )
                        else "guest"
                    )

                    # Build avatar URL
                    # F105: Always provide avatar URL - endpoint handles redirect
                    # to profile_pic or default avatar
                    avatar_url = f"/api/v1/casters/{caster.caster_id}/avatar"

                    # Keep personality_traits as dict for Pydantic validation
                    casters_data.append(
                        {
                            "caster_id": caster.caster_id,
                            "caster_name": caster.caster_name,
                            "role": role,
                            "avatar_url": avatar_url,
                            "personality_traits": caster.personality_traits,
                        }
                    )

            landing_page_podcasts.append(
                {
                    "podcast_id": podcast.podcast_id,
                    "title": podcast.title,
                    "description": podcast.description,
                    "cover_image_url": cover_image_url,
                    "subscriber_count": podcast.subscriber_count or 0,
                    "total_play_count": podcast.total_play_count or 0,
                    "latest_episode": latest_episode,
                    "casters": casters_data,
                }
            )

        return landing_page_podcasts
