"""
Unit tests for RSS-related models.

Tests RSS sources, articles, fetch jobs, and classification.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestRSSSourceModel:
    """Test RSSSource model functionality."""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance"""
        return TestDataFactory()

    async def test_rss_source_creation(self, session, factory):
        """Test creating RSS source."""
        source = await factory.create_rss_source(
            session,
            rss_name="TechCrunch",
            feed_url="https://techcrunch.com/feed/",
            rss_areas=["technology", "startups"]
        )

        assert source.rss_id is not None
        assert source.rss_name == "TechCrunch"
        assert source.feed_url == "https://techcrunch.com/feed/"
        assert source.rss_areas == ["technology", "startups"]
        assert source.is_active is True
        assert source.fetch_interval_minutes == 60  # Default

    async def test_rss_source_custom_interval(self, session, factory):
        """Test RSS source with custom fetch interval."""
        source = await factory.create_rss_source(
            session,
            rss_name="Fast News",
            feed_url="https://fastnews.com/feed/",
            fetch_interval_minutes=15
        )

        assert source.fetch_interval_minutes == 15


@pytest.mark.asyncio
class TestRSSArticleModel:
    """Test RSSArticle model functionality."""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance"""
        return TestDataFactory()

    async def test_rss_article_creation(self, session, factory):
        """Test creating RSS article."""
        from app.models.rss import RSSArticle

        # Create source using factory
        source = await factory.create_rss_source(
            session,
            rss_name="Test Source",
            feed_url="https://test.com/feed/"
        )

        # Create article using factory
        article = await factory.create_rss_article(
            session,
            source=source,
            title="Test Article",
            url="https://test.com/article-1",
            published_date=datetime.now(timezone.utc)
        )

        assert article.article_id is not None
        assert article.title == "Test Article"
        assert article.url == "https://test.com/article-1"
        assert article.source_id == source.rss_id

    async def test_rss_article_url_unique_per_source(self, session, factory):
        """Test article URL is unique per source."""
        from app.models.rss import RSSArticle

        # Create source using factory
        source = await factory.create_rss_source(
            session,
            rss_name="Test Source",
            feed_url="https://test.com/feed/"
        )

        # Create first article using factory
        article1 = await factory.create_rss_article(
            session,
            source=source,
            title="Article 1",
            url="https://test.com/article",
            published_date=datetime.now(timezone.utc)
        )

        # Try duplicate URL (manually to test constraint)
        article2 = RSSArticle(
            source_id=source.rss_id,
            title="Article 2",
            url="https://test.com/article",  # Duplicate
            published_date=datetime.now(timezone.utc)
        )
        session.add(article2)

        with pytest.raises(IntegrityError):
            await session.commit()

    async def test_rss_article_with_content(self, session, factory):
        """Test article with full content."""
        # Create source using factory
        source = await factory.create_rss_source(
            session,
            rss_name="Test",
            feed_url="https://test.com/feed/"
        )

        # Create article with custom fields using factory
        article = await factory.create_rss_article(
            session,
            source=source,
            title="Full Article",
            url="https://test.com/full",
            published_date=datetime.now(timezone.utc),
            summary="Short summary",
            content="Full article content with 1500+ words...",
            author="John Doe"
        )

        assert article.summary == "Short summary"
        assert article.content is not None
        assert article.author == "John Doe"


@pytest.mark.asyncio
class TestRSSFetchJobModel:
    """Test RSSFetchJob model functionality."""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance"""
        return TestDataFactory()

    async def test_fetch_job_creation(self, session, factory):
        """Test creating fetch job."""
        from app.models.rss import RSSFetchJob

        # Create source using factory
        source = await factory.create_rss_source(
            session,
            rss_name="Test",
            feed_url="https://test.com/feed/"
        )

        # Create fetch job manually (factory doesn't have this yet)
        job = RSSFetchJob(
            source_id=source.rss_id,
            status="pending",
            started_at=datetime.now(timezone.utc)
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.job_id is not None
        assert job.source_id == source.rss_id
        assert job.status == "pending"
        assert job.articles_fetched == 0  # Default

    async def test_fetch_job_with_results(self, session, factory):
        """Test fetch job with result counts."""
        from app.models.rss import RSSFetchJob

        # Create source using factory
        source = await factory.create_rss_source(
            session,
            rss_name="Test",
            feed_url="https://test.com/feed/"
        )

        # Create fetch job with results
        job = RSSFetchJob(
            source_id=source.rss_id,
            status="completed",
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            articles_fetched=100,
            articles_new=20,
            articles_duplicate=75,
            articles_error=5
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        assert job.articles_fetched == 100
        assert job.articles_new == 20
        assert job.articles_duplicate == 75
        assert job.articles_error == 5
