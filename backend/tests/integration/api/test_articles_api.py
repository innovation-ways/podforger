"""
Integration tests for Articles API.

Tests article-related endpoints including unclassified article count.
"""

from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rss import RSSSource, RSSArticle
from app.models.associations import PodcastRSSSource
from app.models.classification import RSSArticleClassification
from app.models.podcast import Podcast
from app.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest_asyncio.fixture
async def rss_source(session: AsyncSession) -> RSSSource:
    """Create a test RSS source."""
    source = RSSSource(
        rss_name="Test RSS Source",
        feed_url="https://example.com/feed.xml",
        is_active=True
    )
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


@pytest_asyncio.fixture
async def podcast_with_rss(
    session: AsyncSession,
    test_user: User,
    rss_source: RSSSource,
    factory
) -> Podcast:
    """Create a podcast with associated RSS source."""
    podcast = await factory.create_podcast(
        session,
        user=test_user,
        title="Test Podcast with RSS"
    )

    # Associate RSS source with podcast
    podcast_rss = PodcastRSSSource(
        podcast_id=podcast.podcast_id,
        rss_id=rss_source.rss_id
    )
    session.add(podcast_rss)
    await session.commit()

    return podcast


@pytest_asyncio.fixture
async def articles(
    session: AsyncSession,
    rss_source: RSSSource
) -> list[RSSArticle]:
    """Create test articles."""
    articles = []
    base_date = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

    for i in range(5):
        article = RSSArticle(
            source_id=rss_source.rss_id,
            title=f"Test Article {i}",
            url=f"https://example.com/article-{i}",
            description=f"Description for article {i}",
            content=f"Full content for article {i}",
            published_date=base_date
        )
        session.add(article)
        articles.append(article)

    await session.commit()
    for article in articles:
        await session.refresh(article)

    return articles


class TestGetUnclassifiedCount:
    """Tests for GET /api/v1/articles/unclassified/count endpoint."""

    async def test_get_unclassified_count_all_unclassified(
        self,
        authenticated_client: AsyncClient,
        podcast_with_rss: Podcast,
        articles: list[RSSArticle]
    ):
        """Test getting count when all articles are unclassified."""
        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 200
        data = response.json()

        assert "count" in data
        assert data["count"] == 5

    async def test_get_unclassified_count_some_classified(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        podcast_with_rss: Podcast,
        articles: list[RSSArticle]
    ):
        """Test count when some articles are classified."""
        # Classify 2 articles
        for article in articles[:2]:
            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast_with_rss.podcast_id,
                status="completed",
                confidence_score=80,
                is_relevant=True
            )
            session.add(classification)

        await session.commit()

        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["count"] == 3  # 5 - 2 classified

    async def test_get_unclassified_count_all_classified(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        podcast_with_rss: Podcast,
        articles: list[RSSArticle]
    ):
        """Test count when all articles are classified."""
        # Classify all articles
        for article in articles:
            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast_with_rss.podcast_id,
                status="completed",
                confidence_score=50,
                is_relevant=False
            )
            session.add(classification)

        await session.commit()

        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["count"] == 0

    async def test_get_unclassified_count_no_articles(
        self,
        authenticated_client: AsyncClient,
        podcast_with_rss: Podcast
    ):
        """Test count when no articles exist."""
        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["count"] == 0

    async def test_get_unclassified_count_no_rss_source(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test count when podcast has no RSS sources."""
        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": test_podcast.podcast_id}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["count"] == 0

    async def test_get_unclassified_count_requires_auth(
        self,
        async_client: AsyncClient,
        podcast_with_rss: Podcast
    ):
        """Test endpoint requires authentication."""
        response = await async_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 401

    async def test_get_unclassified_count_requires_podcast_id(
        self,
        authenticated_client: AsyncClient
    ):
        """Test endpoint requires podcastId parameter."""
        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count"
        )

        assert response.status_code == 422  # Validation error

    async def test_get_unclassified_count_uses_alias(
        self,
        authenticated_client: AsyncClient,
        podcast_with_rss: Podcast,
        articles: list[RSSArticle]
    ):
        """Test that podcastId alias works."""
        # Test with camelCase alias
        response = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast_with_rss.podcast_id}
        )

        assert response.status_code == 200
        assert response.json()["count"] == 5


class TestArticlesAPIPerPodcast:
    """Tests for article counts being podcast-specific."""

    async def test_classification_per_podcast(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        test_user: User,
        rss_source: RSSSource,
        articles: list[RSSArticle],
        factory
    ):
        """Test that classifications are per-podcast."""
        # Create two podcasts with same RSS source
        podcast1 = await factory.create_podcast(
            session,
            user=test_user,
            title="Podcast 1"
        )
        podcast2 = await factory.create_podcast(
            session,
            user=test_user,
            title="Podcast 2"
        )

        # Associate RSS source with both podcasts
        session.add(PodcastRSSSource(
            podcast_id=podcast1.podcast_id,
            rss_id=rss_source.rss_id
        ))
        session.add(PodcastRSSSource(
            podcast_id=podcast2.podcast_id,
            rss_id=rss_source.rss_id
        ))
        await session.commit()

        # Classify articles for podcast1 only
        for article in articles[:3]:
            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast1.podcast_id,
                status="completed",
                confidence_score=90,
                is_relevant=True
            )
            session.add(classification)

        await session.commit()

        # Check podcast1 (3 classified, 2 unclassified)
        response1 = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast1.podcast_id}
        )
        assert response1.json()["count"] == 2

        # Check podcast2 (0 classified, 5 unclassified)
        response2 = await authenticated_client.get(
            "/api/v1/articles/unclassified/count",
            params={"podcastId": podcast2.podcast_id}
        )
        assert response2.json()["count"] == 5
