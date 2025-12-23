"""
Integration tests for Landing Page Podcasts API (F091).

Tests complete HTTP workflows for the landing page podcast endpoint
with real database operations.
"""

import pytest
import pytest_asyncio
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestLandingPagePodcastsIntegration:
    """Integration tests for landing page podcast retrieval."""

    @pytest.mark.asyncio
    async def test_get_landing_page_podcasts_empty(
        self,
        client: AsyncClient,
        session: AsyncSession,
    ):
        """Returns empty list when no eligible podcasts exist."""
        response = await client.get("/api/v1/podcasts/public/landing-page")

        assert response.status_code == 200
        data = response.json()
        assert data["podcasts"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_landing_page_podcasts_with_eligible_podcast(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Returns eligible podcasts correctly."""
        # Create user and podcast
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()
        podcast = await factory.create_podcast(
            session,
            user=user,
            title="Featured Tech Podcast",
            description="Daily tech news",
            is_public=True,
            landing_page_eligible=True,
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

        # Find our podcast in results
        podcasts = data["podcasts"]
        podcast_ids = [p["podcastId"] for p in podcasts]
        assert podcast.podcast_id in podcast_ids

        # Verify podcast data
        result_podcast = next(
            p for p in podcasts if p["podcastId"] == podcast.podcast_id
        )
        assert result_podcast["title"] == "Featured Tech Podcast"
        assert result_podcast["description"] == "Daily tech news"

    @pytest.mark.asyncio
    async def test_excludes_ineligible_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Excludes podcasts with landing_page_eligible=False."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()

        # Create eligible podcast
        eligible_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Eligible Podcast",
            is_public=True,
            landing_page_eligible=True,
        )

        # Commit so API can see the data
        await session.commit()

        # Create ineligible podcast (landing_page_eligible=False by default)
        ineligible_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Not For Landing Page",
            is_public=True,
            landing_page_eligible=False,
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()
        podcast_ids = [p["podcastId"] for p in data["podcasts"]]

        assert eligible_podcast.podcast_id in podcast_ids
        assert ineligible_podcast.podcast_id not in podcast_ids

    @pytest.mark.asyncio
    async def test_excludes_private_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Excludes private podcasts even if landing_page_eligible=True."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()

        # Create public eligible podcast
        public_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Public Podcast",
            is_public=True,
            landing_page_eligible=True,
        )

        # Commit so API can see the data
        await session.commit()

        # Create private but landing-eligible podcast
        private_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Private Podcast",
            is_public=False,
            landing_page_eligible=True,
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()
        podcast_ids = [p["podcastId"] for p in data["podcasts"]]

        assert public_podcast.podcast_id in podcast_ids
        assert private_podcast.podcast_id not in podcast_ids

    @pytest.mark.asyncio
    async def test_excludes_archived_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Excludes archived/deleted podcasts."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()

        # Create active eligible podcast
        active_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Active Podcast",
            is_public=True,
            landing_page_eligible=True,
            status="active",
        )

        # Commit so API can see the data
        await session.commit()

        # Create deleted eligible podcast
        deleted_podcast = await factory.create_podcast(
            session,
            user=user,
            title="Deleted Podcast",
            is_public=True,
            landing_page_eligible=True,
            status="deleted",
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()
        podcast_ids = [p["podcastId"] for p in data["podcasts"]]

        assert active_podcast.podcast_id in podcast_ids
        assert deleted_podcast.podcast_id not in podcast_ids

    @pytest.mark.asyncio
    async def test_no_authentication_required(
        self,
        client: AsyncClient,
        session: AsyncSession,
    ):
        """Endpoint is accessible without authentication."""
        # Act - no auth headers provided
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert - should succeed without auth
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_subscriber_count_included(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Subscriber count is included in response."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()
        podcast = await factory.create_podcast(
            session,
            user=user,
            title="Popular Podcast",
            is_public=True,
            landing_page_eligible=True,
            subscriber_count=150,
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()

        result_podcast = next(
            (p for p in data["podcasts"] if p["podcastId"] == podcast.podcast_id),
            None
        )
        assert result_podcast is not None
        assert result_podcast["subscriberCount"] == 150

    @pytest.mark.asyncio
    async def test_total_play_count_included(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Total play count is included in response."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()
        podcast = await factory.create_podcast(
            session,
            user=user,
            title="Popular Podcast",
            is_public=True,
            landing_page_eligible=True,
            total_play_count=5000,
        )

        # Commit so API can see the data
        await session.commit()

        # Act
        response = await client.get("/api/v1/podcasts/public/landing-page")

        # Assert
        assert response.status_code == 200
        data = response.json()

        result_podcast = next(
            (p for p in data["podcasts"] if p["podcastId"] == podcast.podcast_id),
            None
        )
        assert result_podcast is not None
        assert result_podcast["totalPlayCount"] == 5000

    @pytest.mark.asyncio
    async def test_response_structure(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Response includes all required fields per schema."""
        user = await factory.create_user(session)

        # Commit so API can see the data
        await session.commit()
        await factory.create_podcast(
            session,
            user=user,
            title="Test Podcast",
            description="Test description",
            is_public=True,
            landing_page_eligible=True,
        )

        # Commit so API can see the data
        await session.commit()

        response = await client.get("/api/v1/podcasts/public/landing-page")

        assert response.status_code == 200
        data = response.json()

        # Verify top-level response structure
        assert "podcasts" in data
        assert "total" in data

        # Verify podcast fields (camelCase in response)
        podcast = data["podcasts"][0]
        assert "podcastId" in podcast
        assert "title" in podcast
        assert "description" in podcast
        assert "coverImageUrl" in podcast
        assert "subscriberCount" in podcast
        assert "totalPlayCount" in podcast
        assert "latestEpisode" in podcast
