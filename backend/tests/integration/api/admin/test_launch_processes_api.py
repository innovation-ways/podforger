"""
Integration tests for Admin Launch Processes API endpoints.

Tests cover:
- GET /api/v1/admin/launch-processes/rss-sources - List RSS sources
- GET /api/v1/admin/launch-processes/podcasts - List podcasts
- POST /api/v1/admin/launch-processes/rss-fetch - Launch RSS fetch
- POST /api/v1/admin/launch-processes/classify - Launch classification
- POST /api/v1/admin/launch-processes/generate-episode - Launch episode generation

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date
from app.models.rss import RSSSource
from app.models.podcast import Podcast
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_list_rss_sources_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/launch-processes/rss-sources")
        assert response.status_code == 401

    async def test_list_podcasts_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/launch-processes/podcasts")
        assert response.status_code == 401

    async def test_launch_rss_fetch_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.post("/api/v1/admin/launch-processes/rss-fetch", json={})
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_list_rss_sources_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/launch-processes/rss-sources")
        assert response.status_code == 403

    async def test_launch_classify_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/launch-processes/classify", json={"podcast_id": 1})
        assert response.status_code == 403


@pytest.mark.asyncio
class TestListEndpoints:
    """Tests for list endpoints."""

    async def test_list_active_rss_sources(self, client_admin: AsyncClient, session: AsyncSession):
        """Should list active RSS sources."""
        # Create test source
        factory = TestDataFactory()
        await factory.create_rss_source(
            session,
            rss_name="Tech News",
            feed_url="https://example.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.get("/api/v1/admin/launch-processes/rss-sources")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

    async def test_list_active_podcasts(self, client_admin: AsyncClient, session: AsyncSession, regular_user):
        """Should list active podcasts."""
        # Create test podcast
        factory = TestDataFactory()
        await factory.create_podcast(
            session,
            user=regular_user,
            title="Test Podcast",
            description="Test",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.get("/api/v1/admin/launch-processes/podcasts")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1


@pytest.mark.asyncio
class TestRSSFetchEndpoint:
    """Tests for RSS fetch launch endpoint."""

    async def test_launch_rss_fetch_all_sources(self, client_admin: AsyncClient, session: AsyncSession):
        """Should launch RSS fetch for all active sources."""
        # Create active source
        factory = TestDataFactory()
        await factory.create_rss_source(
            session,
            rss_name="News Feed",
            feed_url="https://example.com/feed",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.post(
            "/api/v1/admin/launch-processes/rss-fetch",
            json={"source_ids": None}
        )

        assert response.status_code == 202
        data = response.json()
        assert "message" in data
        assert "taskIds" in data
        assert "sourceCount" in data

    async def test_launch_rss_fetch_specific_sources(self, client_admin: AsyncClient, session: AsyncSession):
        """Should launch RSS fetch for specific sources."""
        # Create sources
        factory = TestDataFactory()
        sources = []
        for i in range(2):
            source = await factory.create_rss_source(
                session,
                rss_name=f"Feed {i}",
                feed_url=f"https://example.com/feed{i}",
                is_active=True
            )

            # Commit so API can see the data
            await session.commit()
            sources.append(source)

        source_ids = [s.rss_id for s in sources]
        response = await client_admin.post(
            "/api/v1/admin/launch-processes/rss-fetch",
            json={"source_ids": source_ids}
        )

        assert response.status_code == 202
        data = response.json()
        assert data["sourceCount"] == 2

    async def test_launch_rss_fetch_no_sources(self, client_admin: AsyncClient, session: AsyncSession):
        """Should return 404 when no active sources found."""
        response = await client_admin.post(
            "/api/v1/admin/launch-processes/rss-fetch",
            json={"source_ids": [999999]}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
class TestClassificationEndpoint:
    """Tests for classification launch endpoint."""

    async def test_launch_classification_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should launch classification for podcast."""
        response = await client_admin.post(
            "/api/v1/admin/launch-processes/classify",
            json={"podcastId": sample_podcast.podcast_id, "limit": 100}
        )

        assert response.status_code == 202
        data = response.json()
        assert "message" in data
        assert "taskId" in data
        assert data["podcastId"] == sample_podcast.podcast_id

    async def test_launch_classification_podcast_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent podcast."""
        response = await client_admin.post(
            "/api/v1/admin/launch-processes/classify",
            json={"podcastId": 999999, "limit": 100}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
class TestEpisodeGenerationEndpoint:
    """Tests for episode generation launch endpoint."""

    async def test_launch_episode_generation_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should launch episode generation for podcast."""
        today = date.today().isoformat()

        response = await client_admin.post(
            "/api/v1/admin/launch-processes/generate-episode",
            json={"podcastId": sample_podcast.podcast_id, "date": today}
        )

        assert response.status_code == 202
        data = response.json()
        assert "message" in data
        assert "taskId" in data
        assert data["podcastId"] == sample_podcast.podcast_id
        assert data["date"] == today

    async def test_launch_episode_generation_podcast_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent podcast."""
        today = date.today().isoformat()

        response = await client_admin.post(
            "/api/v1/admin/launch-processes/generate-episode",
            json={"podcastId": 999999, "date": today}
        )

        assert response.status_code == 404
