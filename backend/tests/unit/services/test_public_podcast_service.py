"""
Unit tests for PublicPodcastService (DD-17 Phase 3).

Following strict TDD principles with comprehensive mocking.
Tests cover public podcast discovery, search, filtering, and pagination
without requiring database connections.

Coverage target: 80%+ with all edge cases and error conditions tested.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, Mock
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.public_podcast_service import PublicPodcastService


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def mock_session():
    """Provide mocked async database session."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock()
    return session


@pytest.fixture
def podcast_factory():
    """Factory for creating mock podcast objects."""

    def _create_podcast(**kwargs):
        """Create mock podcast with default values."""
        podcast = MagicMock()
        podcast.podcast_id = kwargs.get("podcast_id", 1)
        podcast.title = kwargs.get("title", "Test Podcast")
        podcast.description = kwargs.get("description", "Test Description")
        podcast.language_code = kwargs.get("language_code", "en")
        podcast.topic_focus = kwargs.get("topic_focus", "technology, AI")
        podcast.target_duration_minutes = kwargs.get("target_duration_minutes", 15)
        podcast.created_date = kwargs.get(
            "created_date", datetime(2025, 1, 1, tzinfo=timezone.utc)
        )
        podcast.is_public = kwargs.get("is_public", True)
        return podcast

    return _create_podcast


# ============================================================================
# Test get_public_podcasts - Basic Functionality
# ============================================================================


class TestGetPublicPodcastsBasic:
    """Test basic functionality of get_public_podcasts method."""

    @pytest.mark.asyncio
    async def test_get_public_podcasts_returns_correct_structure(
        self, mock_session, podcast_factory
    ):
        """Should return dict with 'podcasts' list and 'total' count."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 3

        # Mock podcasts query
        podcast1 = podcast_factory(podcast_id=1, title="Tech News")
        podcast2 = podcast_factory(podcast_id=2, title="Science Daily")
        podcast3 = podcast_factory(podcast_id=3, title="AI Weekly")

        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [
            podcast1,
            podcast2,
            podcast3,
        ]

        # Mock episode count queries (3 podcasts = 3 episode count queries)
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        # Mock session.execute to return different results based on call order
        mock_session.execute.side_effect = [
            count_result,  # First call: count query
            podcasts_result,  # Second call: podcasts query
            episode_count_result,  # Third call: episode count for podcast 1
            episode_count_result,  # Fourth call: episode count for podcast 2
            episode_count_result,  # Fifth call: episode count for podcast 3
        ]

        # Act
        result = await service.get_public_podcasts(limit=10, offset=0)

        # Assert
        assert isinstance(result, dict)
        assert "podcasts" in result
        assert "total" in result
        assert isinstance(result["podcasts"], list)
        assert isinstance(result["total"], int)
        assert result["total"] == 3
        assert len(result["podcasts"]) == 3

    @pytest.mark.asyncio
    async def test_get_public_podcasts_enriches_with_episode_count(
        self, mock_session, podcast_factory
    ):
        """Should include episode_count for each podcast."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast query
        podcast = podcast_factory(podcast_id=1)
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count query
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 10

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        assert result["podcasts"][0]["episode_count"] == 10

    @pytest.mark.asyncio
    async def test_get_public_podcasts_parses_topic_keywords(
        self, mock_session, podcast_factory
    ):
        """Should parse topic_focus into topic_keywords array."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast with topic_focus
        podcast = podcast_factory(
            podcast_id=1, topic_focus="technology, AI, software engineering"
        )
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        topic_keywords = result["podcasts"][0]["topic_keywords"]
        assert isinstance(topic_keywords, list)
        assert len(topic_keywords) == 3
        assert "technology" in topic_keywords
        assert "AI" in topic_keywords
        assert "software engineering" in topic_keywords

    @pytest.mark.asyncio
    async def test_get_public_podcasts_handles_empty_topic_focus(
        self, mock_session, podcast_factory
    ):
        """Should handle podcasts with no topic_focus gracefully."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast with None topic_focus
        podcast = podcast_factory(podcast_id=1, topic_focus=None)
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 0

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        assert result["podcasts"][0]["topic_keywords"] == []

    @pytest.mark.asyncio
    async def test_get_public_podcasts_returns_empty_when_no_podcasts(
        self, mock_session
    ):
        """Should return empty list and zero count when no public podcasts exist."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 0

        # Mock empty podcasts query
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [count_result, podcasts_result]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        assert result["podcasts"] == []
        assert result["total"] == 0

    @pytest.mark.asyncio
    async def test_get_public_podcasts_counts_only_public_episodes(
        self, mock_session, podcast_factory
    ):
        """Episode count should only include public episodes (is_public=True).

        Regression test: Previously, the episode count included all completed episodes
        regardless of is_public status. Now it should only count episodes where
        status='completed' AND is_public=True.
        """
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast query
        podcast = podcast_factory(podcast_id=9, title="Innovation Ways Podcast")
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count query - should return 3 (only public episodes)
        # In production, out of 9 completed episodes, only 3 are public
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 3  # Only public episodes

        # Mock last episode date query
        last_episode_result = MagicMock()
        last_episode_result.scalar_one_or_none.return_value = None

        # Mock owner query
        owner_result = MagicMock()
        owner_result.first.return_value = None

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            last_episode_result,
            owner_result,
        ]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        assert result["podcasts"][0]["episode_count"] == 3
        # Verify 5 DB calls: count, podcasts list, episode count, last_episode, owner
        assert mock_session.execute.call_count == 5


# ============================================================================
# Test get_public_podcasts - Filtering
# ============================================================================


class TestGetPublicPodcastsFiltering:
    """Test filtering functionality of get_public_podcasts."""

    @pytest.mark.asyncio
    async def test_get_public_podcasts_filters_by_search_term(
        self, mock_session, podcast_factory
    ):
        """Should filter podcasts by search term in title or description."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast matching search term
        podcast = podcast_factory(podcast_id=1, title="Tech News Daily")
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(search="Tech")

        # Assert
        assert result["total"] == 1
        assert len(result["podcasts"]) == 1
        # Verify session.execute was called (query was built with search filter)
        assert mock_session.execute.call_count == 3

    @pytest.mark.asyncio
    async def test_get_public_podcasts_filters_by_language(
        self, mock_session, podcast_factory
    ):
        """Should filter podcasts by language code."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 2

        # Mock podcasts with specified language
        podcast1 = podcast_factory(podcast_id=1, language_code="es")
        podcast2 = podcast_factory(podcast_id=2, language_code="es")
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast1, podcast2]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 3

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(language="es")

        # Assert
        assert result["total"] == 2
        assert all(p["language_code"] == "es" for p in result["podcasts"])

    @pytest.mark.asyncio
    async def test_get_public_podcasts_filters_by_topic(
        self, mock_session, podcast_factory
    ):
        """Should filter podcasts by topic keyword."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast with matching topic
        podcast = podcast_factory(
            podcast_id=1, topic_focus="technology, AI, machine learning"
        )
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(topic="AI")

        # Assert
        assert result["total"] == 1
        assert mock_session.execute.call_count == 3

    @pytest.mark.asyncio
    async def test_get_public_podcasts_combines_multiple_filters(
        self, mock_session, podcast_factory
    ):
        """Should apply multiple filters simultaneously."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast matching all filters
        podcast = podcast_factory(
            podcast_id=1,
            title="Tech News",
            language_code="en",
            topic_focus="technology",
        )
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(
            search="Tech", language="en", topic="technology"
        )

        # Assert
        assert result["total"] == 1
        assert result["podcasts"][0]["language_code"] == "en"


# ============================================================================
# Test get_public_podcasts - Pagination and Ordering
# ============================================================================


class TestGetPublicPodcastsPagination:
    """Test pagination and ordering of get_public_podcasts."""

    @pytest.mark.asyncio
    async def test_get_public_podcasts_applies_limit(self, mock_session, podcast_factory):
        """Should limit results to specified number."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 10

        # Mock limited podcasts (limit=2)
        podcast1 = podcast_factory(podcast_id=1)
        podcast2 = podcast_factory(podcast_id=2)
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast1, podcast2]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(limit=2)

        # Assert
        assert len(result["podcasts"]) == 2
        assert result["total"] == 10  # Total is higher than returned

    @pytest.mark.asyncio
    async def test_get_public_podcasts_applies_offset(self, mock_session, podcast_factory):
        """Should skip results based on offset."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 10

        # Mock podcasts starting from offset
        podcast3 = podcast_factory(podcast_id=3)
        podcast4 = podcast_factory(podcast_id=4)
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast3, podcast4]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(limit=2, offset=2)

        # Assert
        assert len(result["podcasts"]) == 2
        # Note: We can't verify exact IDs with mocks, but we verify the call was made
        assert mock_session.execute.call_count == 4

    @pytest.mark.asyncio
    async def test_get_public_podcasts_orders_by_created_date_desc(
        self, mock_session, podcast_factory
    ):
        """Should order by created_date descending by default."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 3

        # Mock podcasts ordered by created_date desc
        podcast1 = podcast_factory(
            podcast_id=1, created_date=datetime(2025, 1, 3, tzinfo=timezone.utc)
        )
        podcast2 = podcast_factory(
            podcast_id=2, created_date=datetime(2025, 1, 2, tzinfo=timezone.utc)
        )
        podcast3 = podcast_factory(
            podcast_id=3, created_date=datetime(2025, 1, 1, tzinfo=timezone.utc)
        )
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [
            podcast1,
            podcast2,
            podcast3,
        ]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(
            order_by="created_at", order_direction="desc"
        )

        # Assert
        podcasts = result["podcasts"]
        assert len(podcasts) == 3
        # Verify descending order
        assert podcasts[0]["created_at"] >= podcasts[1]["created_at"]
        assert podcasts[1]["created_at"] >= podcasts[2]["created_at"]

    @pytest.mark.asyncio
    async def test_get_public_podcasts_orders_by_title_asc(
        self, mock_session, podcast_factory
    ):
        """Should order by title ascending when specified."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 3

        # Mock podcasts ordered by title asc
        podcast1 = podcast_factory(podcast_id=1, title="AI Weekly")
        podcast2 = podcast_factory(podcast_id=2, title="Business News")
        podcast3 = podcast_factory(podcast_id=3, title="Climate Today")
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [
            podcast1,
            podcast2,
            podcast3,
        ]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(order_by="title", order_direction="asc")

        # Assert
        podcasts = result["podcasts"]
        assert len(podcasts) == 3
        # Verify ascending order
        assert podcasts[0]["title"] <= podcasts[1]["title"]
        assert podcasts[1]["title"] <= podcasts[2]["title"]


# ============================================================================
# Test get_public_podcast_by_id
# ============================================================================


class TestGetPublicPodcastById:
    """Test get_public_podcast_by_id method."""

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_returns_podcast_details(
        self, mock_session, podcast_factory
    ):
        """Should return detailed podcast information for valid public podcast."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock podcast query
        podcast = podcast_factory(
            podcast_id=1,
            title="Tech News",
            description="Daily tech updates",
            language_code="en",
            target_duration_minutes=20,
            topic_focus="technology, AI",
        )
        podcast_result = MagicMock()
        podcast_result.scalar_one_or_none.return_value = podcast

        # Mock owner query
        owner_result = MagicMock()
        owner_result.scalar_one_or_none.return_value = "owner@example.com"

        # Mock episode count query
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 15

        # Mock last episode date query
        last_episode_result = MagicMock()
        last_episode_result.scalar_one_or_none.return_value = datetime(
            2025, 11, 14, tzinfo=timezone.utc
        )

        mock_session.execute.side_effect = [
            podcast_result,
            owner_result,
            episode_count_result,
            last_episode_result,
        ]

        # Act
        result = await service.get_public_podcast_by_id(podcast_id=1)

        # Assert
        assert result is not None
        assert result["podcast_id"] == 1
        assert result["title"] == "Tech News"
        assert result["description"] == "Daily tech updates"
        assert result["language_code"] == "en"
        assert result["target_duration_minutes"] == 20
        assert result["topic_focus"] == "technology, AI"
        assert result["topic_keywords"] == ["technology", "AI"]
        assert result["episode_count"] == 15
        assert result["is_public"] is True
        assert "created_at" in result
        assert "last_episode_date" in result

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_returns_none_when_not_found(
        self, mock_session
    ):
        """Should return None when podcast does not exist."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock podcast query - not found
        podcast_result = MagicMock()
        podcast_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [podcast_result]

        # Act
        result = await service.get_public_podcast_by_id(podcast_id=99999)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_returns_none_when_private(
        self, mock_session, podcast_factory
    ):
        """Should return None when podcast exists but is private."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock podcast query - returns None for private podcast
        # (the query filters by is_public=True, so private podcasts won't be returned)
        podcast_result = MagicMock()
        podcast_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [podcast_result]

        # Act
        result = await service.get_public_podcast_by_id(podcast_id=1)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_handles_no_episodes(
        self, mock_session, podcast_factory
    ):
        """Should handle podcasts with no completed episodes."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock podcast query
        podcast = podcast_factory(podcast_id=1)
        podcast_result = MagicMock()
        podcast_result.scalar_one_or_none.return_value = podcast

        # Mock owner query
        owner_result = MagicMock()
        owner_result.scalar_one_or_none.return_value = "owner@example.com"

        # Mock episode count query - zero episodes
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 0

        # Mock last episode date query - None
        last_episode_result = MagicMock()
        last_episode_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [
            podcast_result,
            owner_result,
            episode_count_result,
            last_episode_result,
        ]

        # Act
        result = await service.get_public_podcast_by_id(podcast_id=1)

        # Assert
        assert result is not None
        assert result["episode_count"] == 0
        assert result["last_episode_date"] is None

    @pytest.mark.asyncio
    async def test_get_public_podcast_by_id_handles_empty_topic_focus(
        self, mock_session, podcast_factory
    ):
        """Should handle podcasts with no topic_focus gracefully."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock podcast query with None topic_focus
        podcast = podcast_factory(podcast_id=1, topic_focus=None)
        podcast_result = MagicMock()
        podcast_result.scalar_one_or_none.return_value = podcast

        # Mock owner query
        owner_result = MagicMock()
        owner_result.scalar_one_or_none.return_value = "owner@example.com"

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        # Mock last episode date
        last_episode_result = MagicMock()
        last_episode_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [
            podcast_result,
            owner_result,
            episode_count_result,
            last_episode_result,
        ]

        # Act
        result = await service.get_public_podcast_by_id(podcast_id=1)

        # Assert
        assert result is not None
        assert result["topic_keywords"] == []
        assert result["topic_focus"] is None


# ============================================================================
# Test search_public_podcasts
# ============================================================================


class TestSearchPublicPodcasts:
    """Test search_public_podcasts method."""

    @pytest.mark.asyncio
    async def test_search_public_podcasts_calls_get_public_podcasts(
        self, mock_session, podcast_factory
    ):
        """Should delegate to get_public_podcasts with correct parameters."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 2

        # Mock podcasts query
        podcast1 = podcast_factory(podcast_id=1, title="Tech News")
        podcast2 = podcast_factory(podcast_id=2, title="Tech Weekly")
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast1, podcast2]

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.search_public_podcasts(
            search_query="Tech",
            language="en",
            topic="technology",
            limit=10,
            offset=0,
            order_by="created_at",
            order_direction="desc",
        )

        # Assert
        assert result is not None
        assert "podcasts" in result
        assert "total" in result
        assert result["total"] == 2

    @pytest.mark.asyncio
    async def test_search_public_podcasts_with_minimal_parameters(
        self, mock_session, podcast_factory
    ):
        """Should work with minimal parameters (defaults)."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 5

        # Mock podcasts query
        podcasts = [podcast_factory(podcast_id=i) for i in range(1, 6)]
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = podcasts

        # Mock episode counts (5 podcasts)
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 3

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
        ] + [episode_count_result] * 5

        # Act
        result = await service.search_public_podcasts()

        # Assert
        assert result is not None
        assert len(result["podcasts"]) == 5
        assert result["total"] == 5

    @pytest.mark.asyncio
    async def test_search_public_podcasts_returns_empty_on_no_match(
        self, mock_session
    ):
        """Should return empty results when no podcasts match search criteria."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query - zero results
        count_result = MagicMock()
        count_result.scalar_one.return_value = 0

        # Mock podcasts query - empty
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [count_result, podcasts_result]

        # Act
        result = await service.search_public_podcasts(
            search_query="NonExistentPodcast"
        )

        # Assert
        assert result["podcasts"] == []
        assert result["total"] == 0


# ============================================================================
# Edge Cases and Error Handling
# ============================================================================


class TestEdgeCasesAndErrorHandling:
    """Test edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_service_initializes_with_session(self, mock_session):
        """Should initialize service with database session."""
        # Act
        service = PublicPodcastService(mock_session)

        # Assert
        assert service.session == mock_session

    @pytest.mark.asyncio
    async def test_get_public_podcasts_with_zero_limit(self, mock_session):
        """Should handle limit=0 gracefully."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 10

        # Mock empty results due to limit=0
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [count_result, podcasts_result]

        # Act
        result = await service.get_public_podcasts(limit=0)

        # Assert
        assert result["podcasts"] == []
        assert result["total"] == 10

    @pytest.mark.asyncio
    async def test_get_public_podcasts_with_large_offset(self, mock_session):
        """Should handle large offset values gracefully."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 10

        # Mock empty results due to large offset
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [count_result, podcasts_result]

        # Act
        result = await service.get_public_podcasts(limit=10, offset=1000)

        # Assert
        assert result["podcasts"] == []
        assert result["total"] == 10

    @pytest.mark.asyncio
    async def test_get_public_podcasts_with_invalid_order_by_defaults_to_created_date(
        self, mock_session, podcast_factory
    ):
        """Should default to created_date ordering for invalid order_by values."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast
        podcast = podcast_factory(podcast_id=1)
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(order_by="invalid_field")

        # Assert
        assert result is not None
        assert len(result["podcasts"]) == 1

    @pytest.mark.asyncio
    async def test_get_public_podcasts_with_empty_search_string(
        self, mock_session, podcast_factory
    ):
        """Should handle empty search string gracefully."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 3

        # Mock podcasts
        podcasts = [podcast_factory(podcast_id=i) for i in range(1, 4)]
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = podcasts

        # Mock episode counts
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
            episode_count_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts(search="")

        # Assert
        # Empty string should still apply filter (though it may match everything)
        assert result is not None
        assert result["total"] == 3

    @pytest.mark.asyncio
    async def test_topic_keywords_parsing_with_whitespace(
        self, mock_session, podcast_factory
    ):
        """Should trim whitespace from topic keywords."""
        # Arrange
        service = PublicPodcastService(mock_session)

        # Mock count query
        count_result = MagicMock()
        count_result.scalar_one.return_value = 1

        # Mock podcast with whitespace in topic_focus
        podcast = podcast_factory(
            podcast_id=1, topic_focus="  technology  ,  AI  ,  science  "
        )
        podcasts_result = MagicMock()
        podcasts_result.scalars.return_value.all.return_value = [podcast]

        # Mock episode count
        episode_count_result = MagicMock()
        episode_count_result.scalar_one.return_value = 5

        mock_session.execute.side_effect = [
            count_result,
            podcasts_result,
            episode_count_result,
        ]

        # Act
        result = await service.get_public_podcasts()

        # Assert
        topic_keywords = result["podcasts"][0]["topic_keywords"]
        assert "technology" in topic_keywords
        assert "AI" in topic_keywords
        assert "science" in topic_keywords
        # Verify no leading/trailing whitespace
        for keyword in topic_keywords:
            assert keyword == keyword.strip()
