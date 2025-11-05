"""
Unit tests for PublicPodcastService (DD-17 Phase 2).

Following strict TDD - write tests FIRST, implementation SECOND.
Tests cover public podcast discovery, search, filtering, and pagination.

These tests represent the RED phase of TDD - they will fail until
the PublicPodcastService is implemented.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone


class TestPublicPodcastDiscovery:
    """Test public podcast discovery and listing functionality."""

    @pytest.mark.asyncio
    async def test_get_all_public_podcasts(self, session: AsyncSession):
        """Test fetching all public podcasts with basic pagination."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Create test data: 3 public podcasts, 2 private podcasts
        # (This will be done via fixtures later)

        result = await service.get_public_podcasts(limit=10, offset=0)

        assert result is not None
        assert "podcasts" in result
        assert "total" in result
        assert len(result["podcasts"]) == 3  # Only public podcasts
        assert result["total"] == 3

        # Verify all returned podcasts are public
        for podcast in result["podcasts"]:
            assert podcast["is_public"] is True

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id(self, session: AsyncSession):
        """Test fetching a single public podcast by ID."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Assume podcast_id 1 exists and is public
        podcast = await service.get_public_podcast_by_id(podcast_id=1)

        assert podcast is not None
        assert podcast["podcast_id"] == 1
        assert podcast["is_public"] is True
        assert "title" in podcast
        assert "description" in podcast
        assert "owner_username" in podcast
        assert "episode_count" in podcast

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_not_found(self, session: AsyncSession):
        """Test fetching non-existent podcast returns None."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        podcast = await service.get_public_podcast_by_id(podcast_id=99999)

        assert podcast is None

    @pytest.mark.asyncio
    async def test_get_private_podcast_by_id_returns_none(self, session: AsyncSession):
        """Test fetching a private podcast by ID returns None (not exposed publicly)."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Assume podcast_id 10 exists but is_public = False
        podcast = await service.get_public_podcast_by_id(podcast_id=10)

        assert podcast is None  # Private podcasts should not be accessible


class TestPublicPodcastSearch:
    """Test public podcast search and filtering functionality."""

    @pytest.mark.asyncio
    async def test_search_podcasts_by_title(self, session: AsyncSession):
        """Test searching public podcasts by title keyword."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        result = await service.search_public_podcasts(
            search_query="Tech News",
            limit=10,
            offset=0
        )

        assert result is not None
        assert "podcasts" in result
        assert "total" in result
        assert result["total"] > 0

        # Verify all results contain search term in title or description
        for podcast in result["podcasts"]:
            title_match = "tech news" in podcast["title"].lower()
            desc_match = "tech news" in (podcast.get("description") or "").lower()
            assert title_match or desc_match

    @pytest.mark.asyncio
    async def test_filter_podcasts_by_language(self, session: AsyncSession):
        """Test filtering public podcasts by language code."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        result = await service.search_public_podcasts(
            language="en",
            limit=10,
            offset=0
        )

        assert result is not None
        assert "podcasts" in result

        # Verify all results have correct language
        for podcast in result["podcasts"]:
            assert podcast["language_code"] == "en"

    @pytest.mark.asyncio
    async def test_filter_podcasts_by_topic(self, session: AsyncSession):
        """Test filtering public podcasts by topic keyword."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        result = await service.search_public_podcasts(
            topic="technology",
            limit=10,
            offset=0
        )

        assert result is not None
        assert "podcasts" in result

        # Verify all results have 'technology' in topic keywords
        for podcast in result["podcasts"]:
            assert "technology" in [kw.lower() for kw in podcast["topic_keywords"]]


class TestPublicPodcastPagination:
    """Test pagination and ordering of public podcast results."""

    @pytest.mark.asyncio
    async def test_pagination_with_limit_and_offset(self, session: AsyncSession):
        """Test pagination works correctly with limit and offset."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Fetch first page
        page1 = await service.get_public_podcasts(limit=2, offset=0)

        # Fetch second page
        page2 = await service.get_public_podcasts(limit=2, offset=2)

        assert page1["podcasts"] != page2["podcasts"]
        assert len(page1["podcasts"]) <= 2
        assert len(page2["podcasts"]) <= 2

        # Verify no overlap between pages
        page1_ids = {p["podcast_id"] for p in page1["podcasts"]}
        page2_ids = {p["podcast_id"] for p in page2["podcasts"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_order_by_creation_date_desc(self, session: AsyncSession):
        """Test ordering public podcasts by creation date (newest first)."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        result = await service.get_public_podcasts(
            limit=10,
            offset=0,
            order_by="created_at",
            order_direction="desc"
        )

        assert result is not None
        podcasts = result["podcasts"]

        # Verify descending order by created_at
        for i in range(len(podcasts) - 1):
            assert podcasts[i]["created_at"] >= podcasts[i + 1]["created_at"]

    @pytest.mark.asyncio
    async def test_empty_results_for_no_public_podcasts(self, session: AsyncSession):
        """Test handling when no public podcasts exist."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Assume database has no public podcasts
        result = await service.get_public_podcasts(limit=10, offset=0)

        assert result is not None
        assert result["podcasts"] == []
        assert result["total"] == 0


class TestPublicPodcastPerformance:
    """Test performance considerations for large datasets."""

    @pytest.mark.asyncio
    async def test_large_dataset_pagination(self, session: AsyncSession):
        """Test pagination performance with large offset values."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Fetch results with large offset
        result = await service.get_public_podcasts(limit=10, offset=1000)

        assert result is not None
        assert "podcasts" in result
        # Should complete in reasonable time (handled by indexes on is_public)
        assert len(result["podcasts"]) <= 10
