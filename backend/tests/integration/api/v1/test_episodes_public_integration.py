"""
Integration tests for F026 Public Library Browsing Page.

Tests complete HTTP workflows for:
- GET /api/v1/episodes/public (all registered users)
- Content area filtering
- Pagination
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.content_area import ContentArea, PodcastContentArea


@pytest.fixture
async def test_user(session: AsyncSession) -> User:
    """Create a test user."""
    user = User(
        email="testuser@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=False,
        first_name="Test",
        last_name="User"
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.fixture
async def creator_user(session: AsyncSession) -> User:
    """Create a content creator user."""
    user = User(
        email="creator@example.com",
        hashed_password="hashed",
        is_active=True,
        is_verified=True,
        is_superuser=False,
        first_name="John",
        last_name="Doe"
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.fixture
async def technology_content_area(session: AsyncSession) -> ContentArea:
    """Create Technology content area."""
    content_area = ContentArea(
        name="Technology",
        slug="technology",
        description="Tech content"
    )
    session.add(content_area)
    await session.commit()
    await session.refresh(content_area)
    return content_area


@pytest.fixture
async def business_content_area(session: AsyncSession) -> ContentArea:
    """Create Business content area."""
    content_area = ContentArea(
        name="Business",
        slug="business",
        description="Business content"
    )
    session.add(content_area)
    await session.commit()
    await session.refresh(content_area)
    return content_area


class TestPublicEpisodesIntegration:
    """Integration tests for public episodes endpoint with real database"""

    @pytest.mark.asyncio
    async def test_list_public_episodes_full_workflow(
        self,
        client: AsyncClient,
        session: AsyncSession,
        test_user: User,
        creator_user: User,
        technology_content_area: ContentArea,
        auth_headers: dict
    ):
        """
        GREEN: Full public library workflow with real database.

        1. Create user and podcast with content areas
        2. Create 3 completed public episodes
        3. Fetch public episodes
        4. Verify pagination and nested data
        """
        # Create podcast
        podcast = Podcast(
            user_id=creator_user.user_id,
            title="Tech Podcast",
            description="Technology discussions",
            is_active=True,
            language_code="en",
            target_duration_minutes=20
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Link podcast to content area
        pca = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=technology_content_area.content_area_id
        )
        session.add(pca)
        await session.commit()

        # Create 3 completed public episodes
        # Episode 3 should be newest (Nov 20), Episode 1 oldest (Nov 18)
        # so that DESC ordering returns Episode 3 first
        for i in range(1, 4):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i,
                title=f"Episode {i}",
                description=f"Description for episode {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_at=datetime.utcnow(),
                audio_file_path=f"https://storage.podforger.com/{i}.mp3",
                audio_duration_seconds=1800,
                published_date=datetime(2025, 11, 17 + i, 10, 0, 0)  # i=1→Nov 18, i=2→Nov 19, i=3→Nov 20
            )
            session.add(episode)

        await session.commit()

        # Fetch public episodes
        response = await client.get(
            "/api/v1/episodes/public",
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 200
        data = response.json()

        assert data["total"] == 3
        assert len(data["items"]) == 3
        assert data["page"] == 1
        assert data["pages"] == 1
        assert data["hasNext"] is False
        assert data["hasPrev"] is False

        # Verify first episode (newest first - Episode 3)
        first_episode = data["items"][0]
        assert first_episode["title"] == "Episode 3"  # Sorted DESC by published_date
        assert first_episode["podcast"]["title"] == "Tech Podcast"
        assert first_episode["creator"]["fullName"] == "John Doe"
        assert first_episode["creator"]["firstName"] == "John"
        assert first_episode["creator"]["lastName"] == "Doe"
        assert len(first_episode["podcast"]["contentAreas"]) == 1
        assert first_episode["podcast"]["contentAreas"][0]["slug"] == "technology"

    @pytest.mark.asyncio
    async def test_list_public_episodes_content_area_filtering(
        self,
        client: AsyncClient,
        session: AsyncSession,
        test_user: User,
        creator_user: User,
        technology_content_area: ContentArea,
        business_content_area: ContentArea,
        auth_headers: dict
    ):
        """
        GREEN: Verify content area filtering with real database.

        1. Create 2 podcasts with different content areas
        2. Create episodes for each podcast
        3. Filter by content area
        4. Verify only matching episodes returned
        """
        # Create tech podcast
        tech_podcast = Podcast(
            user_id=creator_user.user_id,
            title="Tech Podcast",
            description="Technology discussions",
            is_active=True,
            language_code="en",
            target_duration_minutes=20
        )
        session.add(tech_podcast)
        await session.commit()
        await session.refresh(tech_podcast)

        # Link tech podcast to technology content area
        pca_tech = PodcastContentArea(
            podcast_id=tech_podcast.podcast_id,
            content_area_id=technology_content_area.content_area_id
        )
        session.add(pca_tech)

        # Create business podcast
        business_podcast = Podcast(
            user_id=creator_user.user_id,
            title="Business Podcast",
            description="Business discussions",
            is_active=True,
            language_code="en",
            target_duration_minutes=20
        )
        session.add(business_podcast)
        await session.commit()
        await session.refresh(business_podcast)

        # Link business podcast to business content area
        pca_business = PodcastContentArea(
            podcast_id=business_podcast.podcast_id,
            content_area_id=business_content_area.content_area_id
        )
        session.add(pca_business)
        await session.commit()

        # Create 2 tech episodes
        for i in range(1, 3):
            episode = Episode(
                podcast_id=tech_podcast.podcast_id,
                episode_number=i,
                title=f"Tech Episode {i}",
                description=f"Tech content {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_at=datetime.utcnow(),
                published_date=datetime(2025, 11, 20 - i, 10, 0, 0)
            )
            session.add(episode)

        # Create 2 business episodes
        for i in range(1, 3):
            episode = Episode(
                podcast_id=business_podcast.podcast_id,
                episode_number=i,
                title=f"Business Episode {i}",
                description=f"Business content {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_at=datetime.utcnow(),
                published_date=datetime(2025, 11, 20 - i, 10, 0, 0)
            )
            session.add(episode)

        await session.commit()

        # Fetch all public episodes (should return 4)
        response_all = await client.get(
            "/api/v1/episodes/public",
            headers=auth_headers
        )
        assert response_all.status_code == 200
        assert response_all.json()["total"] == 4

        # Fetch only technology episodes (should return 2)
        response_tech = await client.get(
            "/api/v1/episodes/public?content_area=technology",
            headers=auth_headers
        )
        assert response_tech.status_code == 200
        data_tech = response_tech.json()
        assert data_tech["total"] == 2
        assert len(data_tech["items"]) == 2
        assert all("Tech" in item["title"] for item in data_tech["items"])

        # Fetch only business episodes (should return 2)
        response_business = await client.get(
            "/api/v1/episodes/public?content_area=business",
            headers=auth_headers
        )
        assert response_business.status_code == 200
        data_business = response_business.json()
        assert data_business["total"] == 2
        assert len(data_business["items"]) == 2
        assert all("Business" in item["title"] for item in data_business["items"])

    @pytest.mark.asyncio
    async def test_list_public_episodes_authentication_required(
        self,
        client: AsyncClient
    ):
        """
        GREEN: Verify authentication is required.

        When: Request without auth token
        Then: 401 Unauthorized
        """
        response = await client.get("/api/v1/episodes/public")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_list_public_episodes_content_area_not_found(
        self,
        client: AsyncClient,
        test_user: User,
        auth_headers: dict
    ):
        """
        GREEN: Verify 404 for invalid content area slug.

        When: Request with non-existent content area
        Then: 404 Not Found
        """
        response = await client.get(
            "/api/v1/episodes/public?content_area=invalid-slug",
            headers=auth_headers
        )
        assert response.status_code == 404
        assert "invalid-slug" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_list_public_episodes_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession,
        test_user: User,
        creator_user: User,
        technology_content_area: ContentArea,
        auth_headers: dict
    ):
        """
        GREEN: Verify pagination works correctly.

        1. Create 25 public episodes
        2. Request page 1 (20 episodes)
        3. Verify hasNext=True, hasPrev=False
        4. Request page 2 (5 episodes)
        5. Verify hasNext=False, hasPrev=True
        """
        # Create podcast
        podcast = Podcast(
            user_id=creator_user.user_id,
            title="Podcast",
            description="Test",
            is_active=True,
            language_code="en",
            target_duration_minutes=20
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create 25 public episodes
        for i in range(1, 26):
            episode = Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i,
                title=f"Episode {i}",
                status="completed",
                is_active=True,
                is_public=True,
                published_at=datetime.utcnow(),
                published_date=datetime(2025, 11, 1, 10, 0, 0)  # Same date for simplicity
            )
            session.add(episode)

        await session.commit()

        # Request page 1
        response_page1 = await client.get(
            "/api/v1/episodes/public?page=1&per_page=20",
            headers=auth_headers
        )
        assert response_page1.status_code == 200
        data_page1 = response_page1.json()
        assert data_page1["total"] == 25
        assert len(data_page1["items"]) == 20
        assert data_page1["page"] == 1
        assert data_page1["pages"] == 2
        assert data_page1["hasNext"] is True
        assert data_page1["hasPrev"] is False

        # Request page 2
        response_page2 = await client.get(
            "/api/v1/episodes/public?page=2&per_page=20",
            headers=auth_headers
        )
        assert response_page2.status_code == 200
        data_page2 = response_page2.json()
        assert data_page2["total"] == 25
        assert len(data_page2["items"]) == 5
        assert data_page2["page"] == 2
        assert data_page2["pages"] == 2
        assert data_page2["hasNext"] is False
        assert data_page2["hasPrev"] is True
