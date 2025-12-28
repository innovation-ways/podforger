"""
RSS Source Service for managing RSS feed sources.

Handles CRUD operations, URL validation, and manual fetch triggering.
"""

from typing import Any, cast

import structlog
import validators
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rss import RSSSource
from app.services.task_queue_service import TaskQueueService

logger = structlog.get_logger()


class RSSSourceService:
    """
    Service for RSS source management.

    Features:
    - CRUD operations with validation
    - URL validation (prevent SSRF)
    - Fetch interval constraints (15-1440 minutes)
    - Soft delete (is_active flag)
    - Manual fetch triggering
    - Pagination and filtering
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize RSSSourceService.

        Args:
            session: Async SQLAlchemy session
        """
        self.session = session

    async def create_rss_source(
        self,
        rss_name: str,
        feed_url: str,
        rss_areas: list[str] | None = None,
        fetch_interval_minutes: int = 60,
    ) -> RSSSource:
        """
        Create RSS source with validation.

        Args:
            rss_name: Name of the RSS source
            feed_url: URL of the RSS feed
            rss_areas: Content areas/categories
            fetch_interval_minutes: Fetch interval (15-1440)

        Returns:
            Created RSSSource

        Raises:
            ValueError: Invalid URL or fetch interval
        """
        # Additional security: whitelist schemes (check FIRST before validators.url)
        if not feed_url.startswith(("http://", "https://")):
            logger.warning("invalid_url_scheme", feed_url=feed_url, rss_name=rss_name)
            raise ValueError("Only http:// and https:// URLs are allowed")

        # Validate URL to prevent SSRF
        if not validators.url(feed_url):
            logger.warning("invalid_rss_url", feed_url=feed_url, rss_name=rss_name)
            raise ValueError(f"Invalid URL: {feed_url}")

        # Validate fetch interval
        if not (15 <= fetch_interval_minutes <= 1440):
            logger.warning(
                "invalid_fetch_interval",
                fetch_interval_minutes=fetch_interval_minutes,
                rss_name=rss_name,
            )
            raise ValueError("Fetch interval must be between 15 and 1440 minutes")

        # Create RSS source
        rss_source = RSSSource(
            rss_name=rss_name,
            feed_url=feed_url,
            rss_areas=rss_areas or [],
            fetch_interval_minutes=fetch_interval_minutes,
            is_active=True,
        )

        self.session.add(rss_source)
        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info(
            "rss_source_created",
            rss_id=rss_source.rss_id,
            rss_name=rss_name,
            feed_url=feed_url,
        )

        return rss_source

    async def get_rss_source(self, rss_id: int) -> RSSSource | None:
        """
        Get RSS source by ID.

        Args:
            rss_id: RSS source ID

        Returns:
            RSSSource or None if not found
        """
        result = await self.session.execute(select(RSSSource).where(RSSSource.rss_id == rss_id))
        return cast(RSSSource | None, result.scalar_one_or_none())

    async def update_rss_source(
        self,
        rss_id: int,
        rss_name: str | None = None,
        feed_url: str | None = None,
        description: str | None = None,
        category: str | None = None,
        rss_areas: list[str] | None = None,
        fetch_interval_minutes: int | None = None,
        is_active: bool | None = None,
    ) -> RSSSource:
        """
        Update RSS source with validation.

        Args:
            rss_id: RSS source ID
            rss_name: New name (optional)
            feed_url: New feed URL (optional)
            description: New description (optional)
            category: New category (optional)
            rss_areas: New areas (optional)
            fetch_interval_minutes: New fetch interval (optional)
            is_active: New active status (optional)

        Returns:
            Updated RSSSource

        Raises:
            ValueError: RSS source not found or invalid data
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        # Update fields with validation
        if rss_name is not None:
            rss_source.rss_name = rss_name

        if feed_url is not None:
            if not feed_url.startswith(("http://", "https://")):
                raise ValueError("Only http:// and https:// URLs are allowed")
            if not validators.url(feed_url):
                raise ValueError(f"Invalid URL: {feed_url}")
            rss_source.feed_url = feed_url

        if description is not None:
            rss_source.description = description

        if category is not None:
            rss_source.category = category

        if rss_areas is not None:
            rss_source.rss_areas = rss_areas

        if fetch_interval_minutes is not None:
            if not (15 <= fetch_interval_minutes <= 1440):
                raise ValueError("Fetch interval must be between 15 and 1440 minutes")
            rss_source.fetch_interval_minutes = fetch_interval_minutes

        if is_active is not None:
            rss_source.is_active = is_active

        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info("rss_source_updated", rss_id=rss_id)
        return rss_source

    async def delete_rss_source(self, rss_id: int) -> None:
        """
        Soft delete RSS source (set is_active=false).

        Args:
            rss_id: RSS source ID

        Raises:
            ValueError: RSS source not found
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        rss_source.is_active = False
        await self.session.commit()

        logger.info("rss_source_deleted", rss_id=rss_id)

    async def list_rss_sources(
        self, page: int = 1, page_size: int = 20, is_active: bool | None = None
    ) -> dict[str, Any]:
        """
        List RSS sources with pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            is_active: Filter by active status

        Returns:
            Dictionary with items, total_count, page, page_size
        """
        # Build query
        query = select(RSSSource)

        # Filter by active status
        if is_active is not None:
            query = query.where(RSSSource.is_active == is_active)

        # Get total count
        count_query = select(func.count()).select_from(RSSSource)
        if is_active is not None:
            count_query = count_query.where(RSSSource.is_active == is_active)

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "rss_sources_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            is_active=is_active,
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
        }

    async def trigger_manual_fetch(self, rss_id: int) -> dict[str, Any]:
        """
        Trigger manual RSS fetch (creates task).

        Args:
            rss_id: RSS source ID

        Returns:
            Dictionary with task_id and message

        Raises:
            ValueError: RSS source not found or not active
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        if not rss_source.is_active:
            raise ValueError(f"RSS source {rss_id} is not active")

        # Create task using TaskQueueService
        task_service = TaskQueueService(self.session)
        task_id = await task_service.enqueue(
            task_type="rss_fetch_single",
            payload={"source_id": rss_id},
            priority=5,  # High priority for manual fetch
        )

        logger.info("manual_rss_fetch_triggered", rss_id=rss_id, task_id=task_id)

        return {
            "task_id": task_id,
            "message": f"Manual fetch scheduled for '{rss_source.rss_name}'",
        }
