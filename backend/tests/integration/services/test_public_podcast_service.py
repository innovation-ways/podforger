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

from tests.utils.factories import TestDataFactory


class TestPublicPodcastDiscovery:
    """Test public podcast discovery and listing functionality."""

    @pytest_asyncio.fixture
    async def public_podcasts(self, session: AsyncSession):
        """Create test public and private podcasts."""
        factory = TestDataFactory()

        # Create 3 public podcasts
        public = []
        for i in range(3):
            podcast = await factory.create_podcast(
                session,
                title=f"Public Podcast {i+1}",
                is_public=True
            )
            public.append(podcast)

        # Create 2 private podcasts
        private = []
        for i in range(2):
            podcast = await factory.create_podcast(
                session,
                title=f"Private Podcast {i+1}",
                is_public=False
            )
            private.append(podcast)

        return {"public": public, "private": private}

    @pytest.mark.asyncio
    async def test_get_all_public_podcasts(self, session: AsyncSession, public_podcasts):
        """Test fetching all public podcasts with basic pagination."""
        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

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
        from app.services.public_podcast_service import PublicPodcastService

        factory = TestDataFactory()
        public_podcast = await factory.create_podcast(
            session,
            title="Test Public Podcast",
            is_public=True
        )

        service = PublicPodcastService(session)

        podcast = await service.get_public_podcast_by_id(podcast_id=public_podcast.podcast_id)

        assert podcast is not None
        assert podcast["podcast_id"] == public_podcast.podcast_id
        assert podcast["is_public"] is True
        assert "title" in podcast
        assert "description" in podcast
        assert "owner_username" in podcast
        assert "episode_count" in podcast

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_not_found(self, session: AsyncSession):
        """Test fetching non-existent podcast returns None."""
        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        podcast = await service.get_public_podcast_by_id(podcast_id=99999)

        assert podcast is None

    @pytest.mark.asyncio
    async def test_get_private_podcast_by_id_returns_none(self, session: AsyncSession):
        """Test fetching a private podcast by ID returns None (not exposed publicly)."""
        from app.services.public_podcast_service import PublicPodcastService

        factory = TestDataFactory()
        private_podcast = await factory.create_podcast(
            session,
            title="Private Podcast",
            is_public=False
        )

        service = PublicPodcastService(session)

        podcast = await service.get_public_podcast_by_id(podcast_id=private_podcast.podcast_id)

        assert podcast is None  # Private podcasts should not be accessible


class TestPublicPodcastSearch:
    """Test public podcast search and filtering functionality."""

    @pytest_asyncio.fixture
    async def search_test_podcasts(self, session: AsyncSession):
        """Create test podcasts for search functionality."""
        factory = TestDataFactory()

        # Create podcasts with "Tech News" in title/description
        tech_podcasts = []
        for i in range(2):
            podcast = await factory.create_podcast(
                session,
                title=f"Tech News Daily {i+1}",
                description="Daily technology news and updates",
                is_public=True
            )
            tech_podcasts.append(podcast)

        # Create a podcast with "Tech News" in description only
        podcast = await factory.create_podcast(
            session,
            title="Innovation Weekly",
            description="All about Tech News and innovation",
            is_public=True
        )
        tech_podcasts.append(podcast)

        return tech_podcasts

    @pytest.mark.asyncio
    async def test_search_podcasts_by_title(self, session: AsyncSession, search_test_podcasts):
        """Test searching public podcasts by title keyword."""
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

    @pytest_asyncio.fixture
    async def pagination_test_podcasts(self, session: AsyncSession):
        """Create test podcasts for pagination testing."""
        factory = TestDataFactory()

        # Create 5 public podcasts for pagination testing
        podcasts = []
        for i in range(5):
            podcast = await factory.create_podcast(
                session,
                title=f"Pagination Test Podcast {i+1}",
                is_public=True
            )
            podcasts.append(podcast)

        return podcasts

    @pytest.mark.asyncio
    async def test_pagination_with_limit_and_offset(self, session: AsyncSession, pagination_test_podcasts):
        """Test pagination works correctly with limit and offset."""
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
        from app.services.public_podcast_service import PublicPodcastService

        service = PublicPodcastService(session)

        # Fetch results with large offset
        result = await service.get_public_podcasts(limit=10, offset=1000)

        assert result is not None
        assert "podcasts" in result
        # Should complete in reasonable time (handled by indexes on is_public)
        assert len(result["podcasts"]) <= 10


class TestPublicPodcastEpisodeCountRegression:
    """Regression tests for episode count calculations.

    These tests ensure that episode counts only include public episodes,
    fixing the bug where all completed episodes were counted regardless
    of their is_public status.
    """

    @pytest.mark.asyncio
    async def test_get_public_podcasts_counts_only_public_episodes(
        self, session: AsyncSession
    ):
        """Test that episode count only includes public episodes (is_public=True).

        Regression test: Previously, get_public_podcasts counted all completed
        episodes regardless of is_public status. This test verifies that only
        episodes with is_public=True are counted.
        """
        from app.services.public_podcast_service import PublicPodcastService
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        # Create a public podcast
        podcast = Podcast(
            title="Innovation Ways Podcast",
            description="Test podcast",
            is_public=True,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create 9 completed episodes: 3 public, 6 private
        for i in range(9):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                is_active=True,
                is_public=(i < 3),  # Only first 3 episodes are public
            )
            session.add(episode)
        await session.commit()

        # Get public podcasts
        service = PublicPodcastService(session)
        result = await service.get_public_podcasts()

        # Find our test podcast
        test_podcast = next(
            (p for p in result["podcasts"] if p["title"] == "Innovation Ways Podcast"),
            None
        )

        assert test_podcast is not None
        # Verify: episode_count should be 3 (only public episodes), not 9
        assert test_podcast["episode_count"] == 3

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_counts_only_public_episodes(
        self, session: AsyncSession
    ):
        """Test that get_public_podcast_by_id counts only public episodes.

        Regression test: Previously, the detail endpoint counted all completed
        episodes regardless of is_public status.
        """
        from app.services.public_podcast_service import PublicPodcastService
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        # Create a public podcast
        podcast = Podcast(
            title="Test Podcast Detail",
            description="Test podcast for detail endpoint",
            is_public=True,
            is_active=True,
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create 5 completed episodes: 2 public, 3 private
        for i in range(5):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
                status="completed",
                is_active=True,
                is_public=(i < 2),  # Only first 2 episodes are public
            )
            session.add(episode)
        await session.commit()

        # Get podcast detail
        service = PublicPodcastService(session)
        result = await service.get_public_podcast_by_id(podcast.podcast_id)

        assert result is not None
        # Verify: episode_count should be 2 (only public episodes), not 5
        assert result["episode_count"] == 2
