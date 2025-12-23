"""
Integration tests for Public Podcast Discovery API (DD-17 Phase 2).

Tests complete HTTP workflows for public podcast discovery without authentication.
These endpoints are publicly accessible for browsing podcasts.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime


class TestPublicPodcastDiscovery:
    """Test public podcast listing and discovery via HTTP API."""

    @pytest.mark.asyncio
    async def test_get_public_podcasts_list(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test fetching list of public podcasts without authentication."""

        # No authentication required for public podcasts
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert isinstance(data["items"], list)

    @pytest.mark.asyncio
    async def test_public_podcasts_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test pagination parameters for public podcast listing."""

        # Test with limit and offset
        response = await client.get(
            "/api/v1/podcasts/public",
            params={"limit": 5, "offset": 0}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 5
        assert data["limit"] == 5
        assert data["offset"] == 0

        # Test second page
        response2 = await client.get(
            "/api/v1/podcasts/public",
            params={"limit": 5, "offset": 5}
        )

        assert response2.status_code == 200
        data2 = response2.json()

        # Verify no overlap between pages
        page1_ids = {p["podcastId"] for p in data["items"]}
        page2_ids = {p["podcastId"] for p in data2["items"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory
    ):
        """Test fetching a single public podcast by ID."""

        # Create a public podcast for testing
        await factory.create_podcast(session, is_public=True)

        # Commit so API can see the data
        await session.commit()

        # First, get list to find a valid podcast ID
        list_response = await client.get("/api/v1/podcasts/public")
        assert list_response.status_code == 200
        podcasts = list_response.json()["items"]
        assert len(podcasts) > 0

        podcast_id = podcasts[0]["podcastId"]

        # Get single podcast
        response = await client.get(f"/api/v1/podcasts/public/{podcast_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["podcastId"] == podcast_id
        assert data["isPublic"] is True
        assert "title" in data
        assert "description" in data
        # Schema uses serialization_alias for camelCase output
        assert "ownerUsername" in data
        assert "episodeCount" in data
        assert "languageCode" in data

    @pytest.mark.asyncio
    async def test_get_nonexistent_public_podcast_returns_404(
        self,
        client: AsyncClient
    ):
        """Test requesting non-existent public podcast returns 404."""

        response = await client.get("/api/v1/podcasts/public/99999")

        assert response.status_code == 404
        error_data = response.json()
        assert "detail" in error_data

    @pytest.mark.asyncio
    async def test_private_podcast_not_in_public_list(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test that private podcasts are not exposed in public API."""

        # Get public podcasts
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200
        data = response.json()

        # Verify all returned podcasts are public
        for podcast in data["items"]:
            assert podcast["isPublic"] is True

    @pytest.mark.asyncio
    async def test_get_private_podcast_by_id_returns_404(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test that accessing private podcast via public API returns 404."""

        # Assume podcast ID 99 exists but is private (is_public = False)
        # This would be set up via fixtures
        response = await client.get("/api/v1/podcasts/public/99")

        assert response.status_code == 404


class TestPublicPodcastSearch:
    """Test search and filtering for public podcasts."""

    @pytest.mark.asyncio
    async def test_search_podcasts_by_title(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test searching public podcasts by title keyword."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"search": "Tech News"}
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["items"], list)

        # Verify results match search query
        for podcast in data["items"]:
            title_lower = podcast["title"].lower()
            desc_lower = (podcast.get("description") or "").lower()
            search_term = "tech news"
            assert search_term in title_lower or search_term in desc_lower

    @pytest.mark.asyncio
    async def test_filter_podcasts_by_language(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test filtering public podcasts by language code."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"language": "en"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all results have correct language
        for podcast in data["items"]:
            assert podcast["languageCode"] == "en"

    @pytest.mark.asyncio
    async def test_filter_podcasts_by_topic(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test filtering public podcasts by topic keyword."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"topic": "technology"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all results contain topic in keywords
        for podcast in data["items"]:
            topic_keywords_lower = [kw.lower() for kw in podcast["topicKeywords"]]
            assert "technology" in topic_keywords_lower

    @pytest.mark.asyncio
    async def test_combined_search_and_filter(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test combining search query with language and topic filters."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={
                "search": "news",
                "language": "en",
                "topic": "technology"
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Verify results match all criteria
        for podcast in data["items"]:
            # Language filter
            assert podcast["languageCode"] == "en"

            # Topic filter
            topic_keywords_lower = [kw.lower() for kw in podcast["topicKeywords"]]
            assert "technology" in topic_keywords_lower

            # Search term
            title_lower = podcast["title"].lower()
            desc_lower = (podcast.get("description") or "").lower()
            assert "news" in title_lower or "news" in desc_lower


class TestPublicPodcastOrdering:
    """Test ordering and sorting of public podcast results."""

    @pytest.mark.asyncio
    async def test_order_by_creation_date_desc(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test ordering public podcasts by creation date (newest first)."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"order_by": "created_at", "order_direction": "desc"}
        )

        assert response.status_code == 200
        data = response.json()
        podcasts = data["items"]

        # Verify descending order
        for i in range(len(podcasts) - 1):
            current_date = datetime.fromisoformat(podcasts[i]["createdAt"].replace("Z", "+00:00"))
            next_date = datetime.fromisoformat(podcasts[i + 1]["createdAt"].replace("Z", "+00:00"))
            assert current_date >= next_date

    @pytest.mark.asyncio
    async def test_order_by_title_asc(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test ordering public podcasts alphabetically by title."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"order_by": "title", "order_direction": "asc"}
        )

        assert response.status_code == 200
        data = response.json()
        podcasts = data["items"]

        # Verify ascending alphabetical order
        for i in range(len(podcasts) - 1):
            assert podcasts[i]["title"].lower() <= podcasts[i + 1]["title"].lower()

    @pytest.mark.asyncio
    async def test_invalid_order_by_parameter(
        self,
        client: AsyncClient
    ):
        """Test that invalid order_by parameter returns 422."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"order_by": "invalid_field"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_order_direction_parameter(
        self,
        client: AsyncClient
    ):
        """Test that invalid order_direction parameter returns 422."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"order_direction": "sideways"}
        )

        assert response.status_code == 422


class TestPublicPodcastValidation:
    """Test input validation for public podcast API."""

    @pytest.mark.asyncio
    async def test_invalid_limit_parameter(
        self,
        client: AsyncClient
    ):
        """Test that limit exceeding maximum returns 422."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"limit": 1000}  # Assuming max is 100
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_negative_offset_parameter(
        self,
        client: AsyncClient
    ):
        """Test that negative offset returns 422."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"offset": -1}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_language_code(
        self,
        client: AsyncClient
    ):
        """Test that invalid language code returns 422."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"language": "invalid"}
        )

        assert response.status_code == 422


class TestPublicPodcastPerformance:
    """Test performance and edge cases for public podcast API."""

    @pytest.mark.asyncio
    async def test_empty_search_results(
        self,
        client: AsyncClient
    ):
        """Test handling when no podcasts match search criteria."""

        response = await client.get(
            "/api/v1/podcasts/public",
            params={"search": "nonexistent_unique_search_term_xyz"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_large_offset_pagination(
        self,
        client: AsyncClient
    ):
        """Test pagination with large offset values."""

        # Test with offset beyond available results
        response = await client.get(
            "/api/v1/podcasts/public",
            params={"limit": 10, "offset": 10000}
        )

        assert response.status_code == 200
        data = response.json()
        # Should return empty results gracefully
        assert isinstance(data["items"], list)
        assert len(data["items"]) == 0

    @pytest.mark.asyncio
    async def test_no_public_podcasts_scenario(
        self,
        client: AsyncClient,
        session: AsyncSession
    ):
        """Test handling when no public podcasts exist in database."""

        # Assuming test database has no public podcasts
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0
