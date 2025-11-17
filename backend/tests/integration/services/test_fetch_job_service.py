"""
Fetch Job Service Unit Tests.

Tests for RSS fetch job execution including:
- Job creation and tracking
- Article deduplication
- Full content extraction integration
- Metrics collection
- Error handling
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy import select


class TestFetchJobService:
    """Test suite for FetchJobService."""

    @pytest.fixture
    async def rss_source(self, session):
        """Create test RSS source."""
        from app.models.rss import RSSSource

        source = RSSSource(
            rss_name="TechCrunch",
            feed_url="https://techcrunch.com/feed/",
            fetch_interval_minutes=60,
            is_active=True
        )
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    @pytest.mark.asyncio
    async def test_run_fetch_job_success(self, session, rss_source):
        """Test successful fetch job execution."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSFetchJob, RSSArticle

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": "AI News",
                    "url": "https://techcrunch.com/ai-news",
                    "summary": "AI development news",
                    "published_date": datetime.now(),
                    "author": "John Doe"
                }
            ]
        }
        service.parser = mock_parser

        # Mock content extractor
        mock_extractor = AsyncMock()
        mock_extractor.extract_content.return_value = {
            "content": "Full article content here" * 100,  # Long content
            "title": "AI News",
            "word_count": 500,
            "extraction_method": "playwright"
        }
        service.extractor = mock_extractor

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 1
        assert job.articles_new == 1
        assert job.articles_duplicate == 0
        assert job.articles_error == 0
        assert job.completed_at is not None

        # Verify article was created
        result = await session.execute(
            select(RSSArticle).where(RSSArticle.source_id == rss_source.rss_id)
        )
        articles = result.scalars().all()
        assert len(articles) == 1
        assert articles[0].title == "AI News"
        assert articles[0].content is not None
        assert len(articles[0].content) > 200

    @pytest.mark.asyncio
    async def test_run_fetch_job_deduplication(self, session, rss_source):
        """Test article deduplication prevents duplicates."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSArticle

        # Arrange - Create existing article
        existing_article = RSSArticle(
            source_id=rss_source.rss_id,
            title="Existing Article",
            url="https://techcrunch.com/existing",
            summary="Summary",
            content="Content",
            published_date=datetime.now()
        )
        session.add(existing_article)
        await session.commit()

        service = FetchJobService(session)

        # Mock RSS parser - returns same article
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": "Existing Article",
                    "url": "https://techcrunch.com/existing",
                    "summary": "Summary",
                    "published_date": datetime.now(),
                    "author": "John Doe"
                }
            ]
        }
        service.parser = mock_parser

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 1
        assert job.articles_new == 0
        assert job.articles_duplicate == 1
        assert job.articles_error == 0

        # Verify no new article was created
        result = await session.execute(
            select(RSSArticle).where(RSSArticle.source_id == rss_source.rss_id)
        )
        articles = result.scalars().all()
        assert len(articles) == 1  # Still only one article

    @pytest.mark.asyncio
    async def test_run_fetch_job_multiple_articles(self, session, rss_source):
        """Test fetching multiple articles in one job."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSArticle

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser with 3 articles
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": f"Article {i}",
                    "url": f"https://techcrunch.com/article-{i}",
                    "summary": f"Summary {i}",
                    "published_date": datetime.now(),
                    "author": "Author"
                }
                for i in range(3)
            ]
        }
        service.parser = mock_parser

        # Mock content extractor
        mock_extractor = AsyncMock()
        mock_extractor.extract_content.return_value = {
            "content": "Full content" * 100,
            "title": "Article",
            "word_count": 300,
            "extraction_method": "playwright"
        }
        service.extractor = mock_extractor

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.articles_fetched == 3
        assert job.articles_new == 3
        assert job.articles_duplicate == 0

        # Verify all articles created
        result = await session.execute(
            select(RSSArticle).where(RSSArticle.source_id == rss_source.rss_id)
        )
        articles = result.scalars().all()
        assert len(articles) == 3

    @pytest.mark.asyncio
    async def test_run_fetch_job_content_extraction_failure(self, session, rss_source):
        """Test handling of content extraction failures."""
        from app.services.fetch_job_service import FetchJobService

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": "Article 1",
                    "url": "https://techcrunch.com/article-1",
                    "summary": "Summary 1",
                    "published_date": datetime.now(),
                    "author": "Author"
                }
            ]
        }
        service.parser = mock_parser

        # Mock content extractor - returns None (extraction failed)
        mock_extractor = AsyncMock()
        mock_extractor.extract_content.return_value = None
        service.extractor = mock_extractor

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.status == "completed"
        assert job.articles_fetched == 1
        assert job.articles_new == 0
        assert job.articles_error == 1  # Marked as error

    @pytest.mark.asyncio
    async def test_run_fetch_job_feed_parsing_failure(self, session, rss_source):
        """Test handling of feed parsing failures."""
        from app.services.fetch_job_service import FetchJobService

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser - throws exception
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.side_effect = Exception("Feed parse error")
        service.parser = mock_parser

        # Act & Assert
        with pytest.raises(Exception):
            await service.run_fetch_job(rss_source.rss_id)

        # Verify job was marked as failed
        from app.models.rss import RSSFetchJob
        result = await session.execute(
            select(RSSFetchJob).where(RSSFetchJob.source_id == rss_source.rss_id)
        )
        jobs = result.scalars().all()
        assert len(jobs) == 1
        assert jobs[0].status == "failed"
        assert jobs[0].error_message is not None
        assert "Feed parse error" in jobs[0].error_message

    @pytest.mark.asyncio
    async def test_run_fetch_job_updates_source_last_fetched(self, session, rss_source):
        """Test that successful fetch updates source last_fetched_date."""
        from app.services.fetch_job_service import FetchJobService

        # Arrange
        service = FetchJobService(session)
        original_last_fetched = rss_source.last_fetched_date

        # Mock RSS parser
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": []
        }
        service.parser = mock_parser

        # Act
        await service.run_fetch_job(rss_source.rss_id)

        # Assert
        await session.refresh(rss_source)
        assert rss_source.last_fetched_date is not None
        assert rss_source.last_fetched_date != original_last_fetched

    @pytest.mark.asyncio
    async def test_run_fetch_job_mixed_new_and_duplicate(self, session, rss_source):
        """Test job with mix of new and duplicate articles."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSArticle

        # Arrange - Create one existing article
        existing_article = RSSArticle(
            source_id=rss_source.rss_id,
            title="Existing Article",
            url="https://techcrunch.com/existing",
            summary="Summary",
            content="Content",
            published_date=datetime.now()
        )
        session.add(existing_article)
        await session.commit()

        service = FetchJobService(session)

        # Mock RSS parser - 2 new + 1 existing
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": "New Article 1",
                    "url": "https://techcrunch.com/new-1",
                    "summary": "Summary",
                    "published_date": datetime.now(),
                    "author": "Author"
                },
                {
                    "title": "Existing Article",
                    "url": "https://techcrunch.com/existing",
                    "summary": "Summary",
                    "published_date": datetime.now(),
                    "author": "Author"
                },
                {
                    "title": "New Article 2",
                    "url": "https://techcrunch.com/new-2",
                    "summary": "Summary",
                    "published_date": datetime.now(),
                    "author": "Author"
                }
            ]
        }
        service.parser = mock_parser

        # Mock content extractor
        mock_extractor = AsyncMock()
        mock_extractor.extract_content.return_value = {
            "content": "Full content" * 100,
            "title": "Article",
            "word_count": 300,
            "extraction_method": "playwright"
        }
        service.extractor = mock_extractor

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.articles_fetched == 3
        assert job.articles_new == 2
        assert job.articles_duplicate == 1
        assert job.articles_error == 0

        # Verify total articles
        result = await session.execute(
            select(RSSArticle).where(RSSArticle.source_id == rss_source.rss_id)
        )
        articles = result.scalars().all()
        assert len(articles) == 3  # 1 existing + 2 new

    @pytest.mark.asyncio
    async def test_run_fetch_job_invalid_source_id(self, session):
        """Test handling of invalid source ID."""
        from app.services.fetch_job_service import FetchJobService

        # Arrange
        service = FetchJobService(session)
        invalid_source_id = 99999

        # Act & Assert
        with pytest.raises(ValueError) as exc_info:
            await service.run_fetch_job(invalid_source_id)

        assert "not found" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_run_fetch_job_creates_job_record(self, session, rss_source):
        """Test that fetch job record is created."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSFetchJob

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": []
        }
        service.parser = mock_parser

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert isinstance(job, RSSFetchJob)
        assert job.job_id is not None
        assert job.source_id == rss_source.rss_id
        assert job.started_at is not None
        assert job.completed_at is not None

    @pytest.mark.asyncio
    async def test_run_fetch_job_article_author_optional(self, session, rss_source):
        """Test article creation when author field is missing."""
        from app.services.fetch_job_service import FetchJobService
        from app.models.rss import RSSArticle

        # Arrange
        service = FetchJobService(session)

        # Mock RSS parser - no author field
        mock_parser = AsyncMock()
        mock_parser.fetch_and_parse_feed.return_value = {
            "title": "TechCrunch",
            "entries": [
                {
                    "title": "Article",
                    "url": "https://techcrunch.com/article",
                    "summary": "Summary",
                    "published_date": datetime.now()
                    # No author field
                }
            ]
        }
        service.parser = mock_parser

        # Mock content extractor
        mock_extractor = AsyncMock()
        mock_extractor.extract_content.return_value = {
            "content": "Full content" * 100,
            "title": "Article",
            "word_count": 300,
            "extraction_method": "playwright"
        }
        service.extractor = mock_extractor

        # Act
        job = await service.run_fetch_job(rss_source.rss_id)

        # Assert
        assert job.articles_new == 1

        # Verify article was created without author
        result = await session.execute(
            select(RSSArticle).where(RSSArticle.source_id == rss_source.rss_id)
        )
        article = result.scalar_one()
        assert article.author is None or article.author == ""
