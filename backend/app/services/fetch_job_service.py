"""
Fetch Job Service.

Handles RSS fetch job execution including parsing, content extraction,
deduplication, and metrics tracking.
"""

from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.models.rss import RSSArticle, RSSFetchJob, RSSSource
from app.services.content_extractor import ContentExtractor
from app.services.rss_parser import RSSParser

logger = get_logger(__name__)


class FetchJobService:
    """
    RSS fetch job execution service.

    Orchestrates RSS feed fetching, parsing, content extraction,
    and article storage with deduplication.
    """

    def __init__(
        self,
        session: AsyncSession,
        parser: RSSParser | None = None,
        extractor: ContentExtractor | None = None,
    ) -> None:
        """
        Initialize fetch job service.

        Args:
            session: Database session
            parser: Optional RSS parser (for testing)
            extractor: Optional content extractor (for testing)
        """
        self.session = session
        self.parser = parser or RSSParser()
        self.extractor = extractor or ContentExtractor()

    async def run_fetch_job(self, source_id: int) -> RSSFetchJob:
        """
        Execute RSS fetch job for a source.

        Args:
            source_id: RSS source ID to fetch

        Returns:
            Completed RSSFetchJob with metrics

        Raises:
            ValueError: If source not found
            Exception: If feed fetch/parse fails
        """
        logger.info("starting_fetch_job", source_id=source_id)

        # Fetch RSS source
        source = await self._get_source(source_id)
        if not source:
            raise ValueError(f"RSS source {source_id} not found")

        # Create job record
        job = RSSFetchJob(
            source_id=source_id,
            status="running",
            started_at=datetime.now(UTC),
            articles_fetched=0,
            articles_new=0,
            articles_duplicate=0,
            articles_error=0,
        )
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)

        try:
            # Fetch and parse feed
            feed_data = await self.parser.fetch_and_parse_feed(source.feed_url)

            # Process each article
            for idx, entry in enumerate(feed_data.get("entries", []), 1):
                job.articles_fetched += 1

                logger.info(
                    "processing_article",
                    source_id=source_id,
                    article_num=idx,
                    total=len(feed_data.get("entries", [])),
                    url=entry.get("url", "unknown"),
                )

                # Check if article already exists (deduplication)
                exists = await self._article_exists(source_id, entry["url"])
                if exists:
                    job.articles_duplicate += 1
                    logger.debug("duplicate_article", url=entry["url"])
                    # Commit progress after every 5 articles
                    if idx % 5 == 0:
                        await self.session.commit()
                        await self.session.refresh(job)
                        logger.info(
                            "progress_checkpoint",
                            job_id=job.job_id,
                            progress=f"{idx}/{len(feed_data.get('entries', []))}",
                        )
                    continue

                # Extract full content
                logger.info("extracting_article_content", url=entry["url"])
                content_data = await self.extractor.extract_content(entry["url"])
                if not content_data:
                    job.articles_error += 1
                    logger.warning("content_extraction_failed", url=entry["url"])
                    # Commit progress after every 5 articles
                    if idx % 5 == 0:
                        await self.session.commit()
                        await self.session.refresh(job)
                        logger.info(
                            "progress_checkpoint",
                            job_id=job.job_id,
                            progress=f"{idx}/{len(feed_data.get('entries', []))}",
                        )
                    continue

                # Create article record
                try:
                    await self._create_article(source_id, entry, content_data)
                    job.articles_new += 1
                    logger.info(
                        "article_created",
                        url=entry["url"],
                        word_count=content_data.get("word_count", 0),
                    )
                except IntegrityError:
                    # Race condition - article was created by another process
                    job.articles_duplicate += 1
                    await self.session.rollback()

                # Commit progress after every 5 articles
                if idx % 5 == 0:
                    await self.session.commit()
                    await self.session.refresh(job)
                    logger.info(
                        "progress_checkpoint",
                        job_id=job.job_id,
                        progress=f"{idx}/{len(feed_data.get('entries', []))}",
                    )

            # Update source last_fetched_date
            source.last_fetched_date = datetime.now(UTC)

            # Mark job as completed
            job.status = "completed"
            job.completed_at = datetime.now(UTC)

            await self.session.commit()
            await self.session.refresh(job)

            logger.info(
                "fetch_job_completed",
                job_id=job.job_id,
                articles_new=job.articles_new,
                articles_duplicate=job.articles_duplicate,
                articles_error=job.articles_error,
            )

            return job

        except Exception as e:
            logger.error("fetch_job_failed", error=str(e), source_id=source_id)

            # Mark job as failed
            job.status = "failed"
            job.completed_at = datetime.now(UTC)
            job.error_message = str(e)

            await self.session.commit()
            await self.session.refresh(job)

            raise

    async def _get_source(self, source_id: int) -> RSSSource | None:
        """Get RSS source by ID."""
        result = await self.session.execute(select(RSSSource).where(RSSSource.rss_id == source_id))
        return cast(RSSSource | None, result.scalar_one_or_none())

    async def _article_exists(self, source_id: int, url: str) -> bool:
        """Check if article already exists."""
        result = await self.session.execute(
            select(RSSArticle).where(RSSArticle.source_id == source_id, RSSArticle.url == url)
        )
        return result.scalar_one_or_none() is not None

    async def _create_article(self, source_id: int, entry: dict, content_data: dict) -> RSSArticle:
        """Create new article record."""
        article = RSSArticle(
            source_id=source_id,
            title=entry.get("title", ""),
            url=entry["url"],
            summary=entry.get("summary", ""),
            description=entry.get("summary", ""),
            content=content_data["content"],
            author=entry.get("author", ""),
            published_date=entry["published_date"],
            fetched_date=datetime.now(UTC),
        )

        self.session.add(article)
        await self.session.commit()
        await self.session.refresh(article)

        return article
