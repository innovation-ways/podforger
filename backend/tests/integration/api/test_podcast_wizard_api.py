"""
Integration tests for Podcast Creation Wizard API (DD-F004).

Tests all 13 REST API endpoints for podcast creation wizard.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_area import ContentArea
from app.models.podcast import Podcast
from app.models.caster_ref import CasterRef
from app.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def content_area(session: AsyncSession) -> ContentArea:
    """Create a test content area."""
    area = ContentArea(
        name="Technology",
        slug="technology",
        description="Tech news and updates",
        is_active=True,
        display_order=1
    )
    session.add(area)
    await session.commit()
    await session.refresh(area)
    return area


@pytest.fixture
async def caster_ref(session: AsyncSession, content_area: ContentArea) -> CasterRef:
    """Create a test caster reference."""
    caster = CasterRef(
        caster_name="Test Host",
        caster_bio="A test host bio",
        personality_traits="friendly, informative",
        expertise_areas=["technology"],
        voice_filename="test_voice.wav",
        language_code="en",
        content_area_slug=content_area.slug,
        is_active=True
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


class TestListContentAreas:
    """Tests for GET /api/v1/podcasts/content-areas endpoint."""

    async def test_list_content_areas_success(
        self,
        authenticated_client: AsyncClient,
        content_area: ContentArea
    ):
        """Test listing active content areas."""
        response = await authenticated_client.get(
            "/api/v1/podcasts/content-areas"
        )

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        assert len(data) >= 1

        # Find our test content area
        area = next(
            (a for a in data if a["name"] == "Technology"),
            None
        )
        assert area is not None
        assert area["slug"] == "technology"

    async def test_list_content_areas_requires_auth(
        self,
        async_client: AsyncClient
    ):
        """Test endpoint requires authentication."""
        response = await async_client.get(
            "/api/v1/podcasts/content-areas"
        )

        assert response.status_code == 401


class TestListCasterReferences:
    """Tests for GET /api/v1/podcasts/casters/references endpoint."""

    async def test_list_caster_references_success(
        self,
        async_client: AsyncClient,
        caster_ref: CasterRef
    ):
        """Test listing caster references (public endpoint)."""
        response = await async_client.get(
            "/api/v1/podcasts/casters/references"
        )

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        assert len(data) >= 1

    async def test_list_caster_references_filter_by_content_area(
        self,
        async_client: AsyncClient,
        caster_ref: CasterRef,
        content_area: ContentArea
    ):
        """Test filtering casters by content area slugs."""
        response = await async_client.get(
            "/api/v1/podcasts/casters/references",
            params={"contentAreaSlugs": ["technology"]}
        )

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)


class TestCreatePodcast:
    """Tests for POST /api/v1/podcasts endpoint."""

    async def test_create_podcast_success(
        self,
        authenticated_client: AsyncClient,
        content_area: ContentArea,
        caster_ref: CasterRef
    ):
        """Test creating a new podcast."""
        request_data = {
            "title": "My Test Podcast",
            "description": "A podcast about testing",
            "language": "en",
            "hostCasterId": caster_ref.caster_ref_id,
            "guestCasterIds": [],
            "contentAreaIds": [content_area.content_area_id],
            "targetDurationMinutes": 20,
            "segmentMix": {
                "totalDurationMinutes": 20,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 6},
                    "topics": {"included": True, "targetMinutes": 8},
                    "outro": {"included": True, "estimatedMinutes": 1}
                }
            },
            "episodeFrequency": "weekly",
            "publicationSchedule": {
                "timeOfDay": "10:00",
                "dayOfWeek": 1
            }
        }

        response = await authenticated_client.post(
            "/api/v1/podcasts",
            json=request_data
        )

        assert response.status_code == 201
        data = response.json()

        assert data["title"] == "My Test Podcast"
        assert data["description"] == "A podcast about testing"
        assert data["language"] == "en"
        assert data["podcastId"] is not None

    async def test_create_podcast_requires_auth(
        self,
        async_client: AsyncClient
    ):
        """Test podcast creation requires authentication."""
        response = await async_client.post(
            "/api/v1/podcasts",
            json={"title": "Test"}
        )

        assert response.status_code == 401

    async def test_create_podcast_invalid_caster(
        self,
        authenticated_client: AsyncClient,
        content_area: ContentArea
    ):
        """Test creation fails with invalid caster ID."""
        request_data = {
            "title": "Test Podcast",
            "description": "Test",
            "language": "en",
            "hostCasterId": 99999,  # Invalid
            "guestCasterIds": [],
            "contentAreaIds": [content_area.content_area_id],
            "targetDurationMinutes": 20,
            "segmentMix": {
                "totalDurationMinutes": 20,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 6},
                    "topics": {"included": True, "targetMinutes": 8},
                    "outro": {"included": True, "estimatedMinutes": 1}
                }
            },
            "episodeFrequency": "weekly",
            "publicationSchedule": {
                "timeOfDay": "10:00",
                "dayOfWeek": 1
            }
        }

        response = await authenticated_client.post(
            "/api/v1/podcasts",
            json=request_data
        )

        assert response.status_code == 404


class TestListPodcasts:
    """Tests for GET /api/v1/podcasts endpoint."""

    async def test_list_podcasts_success(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test listing user's podcasts."""
        response = await authenticated_client.get("/api/v1/podcasts")

        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert "totalCount" in data
        assert "page" in data
        assert "pageSize" in data

    async def test_list_podcasts_pagination(
        self,
        authenticated_client: AsyncClient
    ):
        """Test pagination parameters."""
        response = await authenticated_client.get(
            "/api/v1/podcasts",
            params={"page": 1, "pageSize": 5}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["page"] == 1
        assert data["pageSize"] == 5

    async def test_list_podcasts_filter_by_status(
        self,
        authenticated_client: AsyncClient
    ):
        """Test filtering by status."""
        response = await authenticated_client.get(
            "/api/v1/podcasts",
            params={"status": "active"}
        )

        assert response.status_code == 200

    async def test_list_podcasts_requires_auth(
        self,
        async_client: AsyncClient
    ):
        """Test endpoint requires authentication."""
        response = await async_client.get("/api/v1/podcasts")

        assert response.status_code == 401


class TestGetPodcast:
    """Tests for GET /api/v1/podcasts/{podcast_id} endpoint."""

    async def test_get_podcast_success(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test getting podcast details."""
        response = await authenticated_client.get(
            f"/api/v1/podcasts/{test_podcast.podcast_id}"
        )

        assert response.status_code == 200
        data = response.json()

        assert data["podcastId"] == test_podcast.podcast_id
        assert data["title"] == test_podcast.title

    async def test_get_podcast_not_found(
        self,
        authenticated_client: AsyncClient
    ):
        """Test getting non-existent podcast."""
        response = await authenticated_client.get("/api/v1/podcasts/99999")

        assert response.status_code == 404

    async def test_get_podcast_not_owner(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        other_user: User,
        factory
    ):
        """Test getting podcast owned by another user."""
        # Create podcast owned by other user
        other_podcast = await factory.create_podcast(
            session,
            user=other_user,
            title="Other User's Podcast"
        )

        # Commit so API can see the data
        await session.commit()

        response = await authenticated_client.get(
            f"/api/v1/podcasts/{other_podcast.podcast_id}"
        )

        assert response.status_code == 403


class TestUpdatePodcast:
    """Tests for PATCH /api/v1/podcasts/{podcast_id} endpoint."""

    async def test_update_podcast_title(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test updating podcast title."""
        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{test_podcast.podcast_id}",
            json={"title": "Updated Title"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["title"] == "Updated Title"

    async def test_update_podcast_description(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test updating podcast description."""
        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{test_podcast.podcast_id}",
            json={"description": "New description"}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["description"] == "New description"

    async def test_update_podcast_not_owner(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        other_user: User,
        factory
    ):
        """Test updating podcast owned by another user."""
        other_podcast = await factory.create_podcast(
            session,
            user=other_user,
            title="Other Podcast"
        )

        # Commit so API can see the data
        await session.commit()

        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{other_podcast.podcast_id}",
            json={"title": "Hacked Title"}
        )

        assert response.status_code == 403


class TestDeletePodcast:
    """Tests for DELETE /api/v1/podcasts/{podcast_id} endpoint."""

    async def test_delete_podcast_success(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        test_user: User,
        factory
    ):
        """Test soft deleting (archiving) a podcast."""
        # Create a podcast to delete
        podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Podcast To Delete"
        )

        # Commit so API can see the data
        await session.commit()

        response = await authenticated_client.delete(
            f"/api/v1/podcasts/{podcast.podcast_id}"
        )

        assert response.status_code == 204

        # Verify it's archived
        await session.refresh(podcast)
        assert podcast.status == "archived"

    async def test_delete_podcast_not_found(
        self,
        authenticated_client: AsyncClient
    ):
        """Test deleting non-existent podcast."""
        response = await authenticated_client.delete("/api/v1/podcasts/99999")

        assert response.status_code == 404

    async def test_delete_podcast_not_owner(
        self,
        authenticated_client: AsyncClient,
        session: AsyncSession,
        other_user: User,
        factory
    ):
        """Test deleting podcast owned by another user."""
        other_podcast = await factory.create_podcast(
            session,
            user=other_user,
            title="Other Podcast"
        )

        # Commit so API can see the data
        await session.commit()

        response = await authenticated_client.delete(
            f"/api/v1/podcasts/{other_podcast.podcast_id}"
        )

        assert response.status_code == 403


class TestPublishPodcast:
    """Tests for PATCH /api/v1/podcasts/{podcast_id}/publish endpoint."""

    async def test_publish_podcast_make_public(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast
    ):
        """Test making podcast public."""
        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{test_podcast.podcast_id}/publish",
            json={"isPublic": True}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["isPublic"] is True

    async def test_publish_podcast_make_private(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast,
        session: AsyncSession
    ):
        """Test making podcast private."""
        # First make it public
        test_podcast.is_public = True
        await session.commit()

        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{test_podcast.podcast_id}/publish",
            json={"isPublic": False}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["isPublic"] is False

    async def test_publish_archived_podcast_fails(
        self,
        authenticated_client: AsyncClient,
        test_podcast: Podcast,
        session: AsyncSession
    ):
        """Test cannot publish archived podcast."""
        test_podcast.status = "archived"
        await session.commit()

        response = await authenticated_client.patch(
            f"/api/v1/podcasts/{test_podcast.podcast_id}/publish",
            json={"isPublic": True}
        )

        assert response.status_code == 400


class TestCoverImageEndpoints:
    """Tests for cover image related endpoints."""

    async def test_get_placeholder_cover(
        self,
        async_client: AsyncClient
    ):
        """Test getting placeholder cover image."""
        response = await async_client.get(
            "/api/v1/podcasts/placeholder-cover"
        )

        assert response.status_code == 200
        assert "image" in response.headers.get("content-type", "")

    async def test_get_podcast_cover_default(
        self,
        async_client: AsyncClient,
        test_podcast: Podcast,
        session: AsyncSession
    ):
        """Test getting podcast cover when no custom cover."""
        # Make podcast public so unauthenticated can access
        test_podcast.is_public = True
        await session.commit()

        response = await async_client.get(
            f"/api/v1/podcasts/{test_podcast.podcast_id}/cover"
        )

        assert response.status_code == 200
        assert "image" in response.headers.get("content-type", "")

    async def test_get_podcast_cover_not_found(
        self,
        async_client: AsyncClient
    ):
        """Test getting cover for non-existent podcast."""
        response = await async_client.get("/api/v1/podcasts/99999/cover")

        assert response.status_code == 404


class TestCasterAvatarAndVoiceSample:
    """Tests for caster avatar and voice sample endpoints."""

    async def test_get_caster_avatar_not_found(
        self,
        async_client: AsyncClient
    ):
        """Test getting avatar for non-existent caster."""
        response = await async_client.get(
            "/api/v1/podcasts/casters/references/99999/avatar"
        )

        assert response.status_code == 404

    async def test_get_caster_voice_sample_not_found(
        self,
        async_client: AsyncClient
    ):
        """Test getting voice sample for non-existent caster."""
        response = await async_client.get(
            "/api/v1/podcasts/casters/references/99999/voice-sample"
        )

        assert response.status_code == 404
