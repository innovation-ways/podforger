"""
Unit tests for public episodes listing endpoint (F026).

Tests the GET /api/v1/episodes/public endpoint with filtering,
pagination, and content area support.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.content_area import ContentArea


class TestListPublicEpisodes:
    """Test suite for GET /api/v1/episodes/public"""

    @pytest.mark.asyncio
    async def test_list_public_episodes_success(self):
        """
        RED: Test successful listing of public episodes.

        Given: 3 public completed episodes exist
        When: GET /api/v1/episodes/public?page=1&per_page=20
        Then: Returns 3 episodes with nested podcast and creator data, 200 OK
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange - Create mock database and user
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        user = User(
            user_id=1,
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com"
        )
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Tech Talk",
            is_active=True
        )
        # Set user relationship manually (not in constructor)
        podcast.user = user
        podcast.content_areas = []

        episodes = [
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Episode 1",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 20, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=2,
                podcast_id=1,
                episode_number=2,
                title="Episode 2",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 19, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=3,
                podcast_id=1,
                episode_number=3,
                title="Episode 3",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 18, 10, 0, 0),
                podcast=podcast
            )
        ]

        # Mock database query results
        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value = mock_result

        # Mock total count query
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 3

        # Mock users query - user.id is the attribute (maps to user_id column)
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = [user]

        # Track call order: 1=count, 2=episodes, 3=users
        call_count = [0]

        async def execute_side_effect(query):
            call_count[0] += 1
            query_str = str(query)
            # Check for users query FIRST (it may also contain 'count' in the string)
            if 'users' in query_str.lower() and 'episodes' not in query_str.lower():
                return mock_users_result
            # Count query
            elif 'count' in query_str.lower():
                return mock_count_result
            # Episodes query
            else:
                return mock_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 3
        assert response.total == 3
        assert response.page == 1
        assert response.per_page == 20
        assert response.pages == 1
        assert response.has_next is False
        assert response.has_prev is False

        # Verify episode data
        assert response.items[0].episode_id == 1
        assert response.items[0].title == "Episode 1"
        assert response.items[0].podcast.title == "Tech Talk"
        assert response.items[0].creator.full_name == "Jane Smith"

    @pytest.mark.asyncio
    async def test_list_public_episodes_pagination(self):
        """
        RED: Test pagination returns correct page of results.

        Given: 50 public episodes exist
        When: GET /api/v1/episodes/public?page=2&per_page=20
        Then: Returns episodes 21-40, has_next=True, has_prev=True
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        user = User(
            user_id=1,
            first_name="John",
            last_name="Doe",
            email="john@example.com"
        )
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Podcast",
            is_active=True
        )
        # Set user relationship manually (not in constructor)
        podcast.user = user
        podcast.content_areas = []

        # Create 20 episodes for page 2
        episodes = [
            Episode(
                episode_id=i,
                podcast_id=1,
                episode_number=i,
                title=f"Episode {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, (i % 28) + 1, 10, 0, 0),  # Valid day 1-28
                podcast=podcast
            )
            for i in range(21, 41)
        ]

        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = episodes
        mock_db.execute.return_value = mock_result

        # Mock total count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 50

        # Mock users query
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = [user]

        async def execute_side_effect(query):
            query_str = str(query)
            # Check for users query FIRST (it may also contain 'count' in the string)
            if 'users' in query_str.lower() and 'episodes' not in query_str.lower():
                return mock_users_result
            # Count query
            elif 'count' in query_str.lower():
                return mock_count_result
            # Episodes query
            else:
                return mock_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=2,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 20
        assert response.total == 50
        assert response.page == 2
        assert response.pages == 3  # 50 / 20 = 2.5, ceiling = 3
        assert response.has_next is True  # Page 3 exists
        assert response.has_prev is True  # Page 1 exists

    @pytest.mark.asyncio
    async def test_list_public_episodes_filter_by_content_area(self):
        """
        RED: Test filtering by content area slug.

        Given: 10 "technology" episodes exist
        When: GET /api/v1/episodes/public?content_area=technology
        Then: Returns only 10 technology episodes
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        user = User(
            user_id=1,
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com"
        )
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Tech Podcast",
            is_active=True
        )
        # Set user relationship manually (not in constructor)
        podcast.user = user
        content_area = ContentArea(
            content_area_id=1,
            name="Technology",
            slug="technology"
        )
        podcast.content_areas = [content_area]

        # Create 10 technology episodes
        episodes = [
            Episode(
                episode_id=i,
                podcast_id=1,
                episode_number=i,
                title=f"Tech Episode {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 20 - i, 10, 0, 0),
                podcast=podcast
            )
            for i in range(1, 11)
        ]

        # Mock content area exists check
        mock_content_area_result = MagicMock()
        mock_content_area_result.scalar_one_or_none.return_value = content_area

        # Mock episodes query
        mock_episodes_result = MagicMock()
        mock_episodes_result.unique.return_value.scalars.return_value.all.return_value = episodes

        # Mock count query
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 10

        # Mock users query
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = [user]

        # Setup execute to handle different query types
        call_count = [0]

        async def execute_side_effect(query):
            call_count[0] += 1
            query_str = str(query)

            # First call is content area check
            if call_count[0] == 1:
                return mock_content_area_result
            # Users query (may contain 'count' in string)
            elif 'users' in query_str.lower() and 'episodes' not in query_str.lower():
                return mock_users_result
            # Count query
            elif 'count' in query_str.lower():
                return mock_count_result
            # Episodes query
            else:
                return mock_episodes_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area="technology",
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 10
        assert response.total == 10
        assert all("Tech" in item.title for item in response.items)

    @pytest.mark.asyncio
    async def test_list_public_episodes_content_area_not_found(self):
        """
        RED: Test 404 when content area slug doesn't exist.

        Given: Content area "invalid-slug" does not exist
        When: GET /api/v1/episodes/public?content_area=invalid-slug
        Then: 404 Not Found with error message
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        # Mock content area not found
        mock_content_area_result = MagicMock()
        mock_content_area_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_content_area_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await list_public_episodes(
                content_area="invalid-slug",
                page=1,
                per_page=20,
                db=mock_db,
                current_user=mock_user
            )

        assert exc_info.value.status_code == 404
        assert "invalid-slug" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_list_public_episodes_empty_results(self):
        """
        RED: Test successful response when no episodes match filter.

        Given: No public episodes exist
        When: GET /api/v1/episodes/public
        Then: Returns empty list with total=0, 200 OK
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = []

        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 0

        async def execute_side_effect(query):
            query_str = str(query)
            if 'count' in query_str.lower():
                return mock_count_result
            return mock_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert len(response.items) == 0
        assert response.total == 0
        assert response.pages == 0
        assert response.has_next is False
        assert response.has_prev is False

    @pytest.mark.asyncio
    async def test_list_public_episodes_sorting_by_published_date_desc(self):
        """
        RED: Test episodes are sorted by published_date DESC (newest first).

        Given: 3 episodes with different published_dates
        When: GET /api/v1/episodes/public
        Then: Episodes returned in DESC order (newest first)
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        user = User(
            user_id=1,
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com"
        )
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Podcast",
            is_active=True
        )
        # Set user relationship manually (not in constructor)
        podcast.user = user
        podcast.content_areas = []

        # Episodes already sorted DESC (newest first)
        episodes = [
            Episode(
                episode_id=3,
                podcast_id=1,
                episode_number=3,
                title="Newest Episode",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 22, 10, 0, 0),  # Newest
                podcast=podcast
            ),
            Episode(
                episode_id=2,
                podcast_id=1,
                episode_number=2,
                title="Middle Episode",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 20, 10, 0, 0),
                podcast=podcast
            ),
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Oldest Episode",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 18, 10, 0, 0),  # Oldest
                podcast=podcast
            )
        ]

        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = episodes

        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 3

        # Mock users query
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = [user]

        async def execute_side_effect(query):
            query_str = str(query)
            # Check for users query FIRST (it may also contain 'count' in the string)
            if 'users' in query_str.lower() and 'episodes' not in query_str.lower():
                return mock_users_result
            # Count query
            elif 'count' in query_str.lower():
                return mock_count_result
            # Episodes query
            else:
                return mock_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert response.items[0].title == "Newest Episode"
        assert response.items[1].title == "Middle Episode"
        assert response.items[2].title == "Oldest Episode"

        # Verify chronological order
        assert response.items[0].published_date > response.items[1].published_date
        assert response.items[1].published_date > response.items[2].published_date

    @pytest.mark.asyncio
    async def test_list_public_episodes_cover_image_base64_conversion(self):
        """
        RED: Test cover image BYTEA is converted to Base64 data URL.

        Given: Podcast has cover_image as BYTEA
        When: GET /api/v1/episodes/public
        Then: cover_image_url is "data:image/jpeg;base64,..." format
        """
        from app.api.v1.episodes import list_public_episodes

        # Arrange
        mock_db = AsyncMock()
        mock_user = User(
            user_id=999,
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )

        user = User(
            user_id=1,
            first_name="Jane",
            last_name="Smith",
            email="jane@example.com"
        )
        cover_image_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...'  # Mock PNG bytes
        podcast = Podcast(
            podcast_id=1,
            user_id=1,
            title="Podcast",
            cover_image=cover_image_bytes,
            cover_image_content_type="image/png",
            is_active=True
        )
        # Set user relationship manually (not in constructor)
        podcast.user = user
        podcast.content_areas = []

        episodes = [
            Episode(
                episode_id=1,
                podcast_id=1,
                episode_number=1,
                title="Episode",
                status="completed",
                is_active=True,
                is_public=True,
                published_date=datetime(2025, 11, 20, 10, 0, 0),
                podcast=podcast
            )
        ]

        mock_result = MagicMock()
        mock_result.unique.return_value.scalars.return_value.all.return_value = episodes

        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1

        # Mock users query
        mock_users_result = MagicMock()
        mock_users_result.scalars.return_value.all.return_value = [user]

        async def execute_side_effect(query):
            query_str = str(query)
            # Check for users query FIRST (it may also contain 'count' in the string)
            if 'users' in query_str.lower() and 'episodes' not in query_str.lower():
                return mock_users_result
            # Count query
            elif 'count' in query_str.lower():
                return mock_count_result
            # Episodes query
            else:
                return mock_result

        mock_db.execute.side_effect = execute_side_effect

        # Act
        response = await list_public_episodes(
            content_area=None,
            page=1,
            per_page=20,
            db=mock_db,
            current_user=mock_user
        )

        # Assert
        assert response.items[0].podcast.cover_image_url.startswith("data:image/png;base64,")
        assert len(response.items[0].podcast.cover_image_url) >= 50  # Has Base64 data
