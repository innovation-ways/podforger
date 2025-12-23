"""
Integration tests for Podcast Management API (DD-11).

Tests complete HTTP workflows including authentication, authorization,
validation, and database operations.

Updated to use PodcastCreateRequest schema from podcast_wizard.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from tests.utils.factories import TestDataFactory

from app.models.caster_ref import CasterRef  # DD-F004 caster model used by podcast wizard
from app.models.content_area import ContentArea


def get_valid_podcast_payload(host_caster_id: int, content_area_ids: list[int]) -> dict:
    """Get a valid podcast creation payload for the wizard API."""
    # Total: content (6+6=12) + overhead (1+1=2) + transitions (3) = 17 <= 20
    return {
        "title": "Test Podcast",
        "description": "Test description for the podcast",
        "language": "en",
        "targetDurationMinutes": 20,
        "segmentMix": {
            "totalDurationMinutes": 20,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 6},
                "topics": {"included": True, "targetMinutes": 6},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        },
        "episodeFrequency": "manual",  # Use manual to avoid schedule requirement
        "hostCasterId": host_caster_id,
        "guestCasterIds": [],
        "contentAreaIds": content_area_ids
    }


@pytest_asyncio.fixture
async def test_content_area(session: AsyncSession) -> ContentArea:
    """Create a test content area."""
    content_area = ContentArea(
        name="Technology",
        slug="technology",
        description="Tech news and updates",
        is_active=True,
    )
    session.add(content_area)
    await session.commit()
    await session.refresh(content_area)
    return content_area


@pytest_asyncio.fixture
async def test_caster(session: AsyncSession, test_content_area: ContentArea) -> CasterRef:
    """Create a test caster ref (DD-F004 model used by podcast wizard)."""
    caster = CasterRef(
        caster_name="Test Host",
        caster_bio="Test podcast host",
        content_area_slug=test_content_area.slug,  # FK to content_areas.slug
        voice_filename="test_voice.wav",  # Required field
        language_code="en",
        personality_traits="Professional, friendly",
        is_active=True,
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


class TestPodcastCRUDWorkflow:
    """Test complete podcast CRUD workflow via HTTP API."""

    @pytest.mark.asyncio
    async def test_complete_podcast_lifecycle(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test creating, reading, updating, and deleting podcast via API."""
        # 1. CREATE
        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201, f"Expected 201, got {create_response.status_code}: {create_response.json()}"
        data = create_response.json()
        podcast_id = data["podcastId"]  # camelCase from wizard schema
        assert data["title"] == "Test Podcast"
        assert data["isActive"] is True

        # 2. READ
        get_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["podcastId"] == podcast_id
        assert get_data["title"] == "Test Podcast"

        # 3. UPDATE
        update_response = await client.put(
            f"/api/v1/podcasts/{podcast_id}",
            json={"title": "Updated Podcast", "targetDurationMinutes": 30},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert update_response.status_code == 200
        update_data = update_response.json()
        assert update_data["title"] == "Updated Podcast"

        # 4. DELETE
        delete_response = await client.delete(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert delete_response.status_code == 204

        # 5. VERIFY DELETED (soft delete - should exist but archived)
        verify_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert verify_response.status_code == 200
        verify_data = verify_response.json()
        assert verify_data["status"] == "archived"
        assert verify_data["isPublic"] is False

    @pytest.mark.asyncio
    async def test_list_user_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test listing podcasts for authenticated user."""

        # Create multiple podcasts
        for i in range(5):
            payload = get_valid_podcast_payload(
                host_caster_id=test_caster.caster_ref_id,
                content_area_ids=[test_content_area.content_area_id]
            )
            payload["title"] = f"Podcast {i}"
            await client.post(
                "/api/v1/podcasts",
                json=payload,
                headers={"Authorization": f"Bearer {user_token}"}
            )

        # List podcasts
        list_response = await client.get(
            "/api/v1/podcasts",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert len(list_data["items"]) == 5
        assert list_data["totalCount"] == 5  # camelCase from API response


class TestPodcastAuthorization:
    """Test authorization and access control."""

    @pytest.mark.asyncio
    async def test_unauthorized_access_requires_auth(self, client: AsyncClient):
        """Test that accessing podcasts without token returns 401."""

        response = await client.get("/api/v1/podcasts")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_cannot_access_other_user_podcast(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        other_user_podcast
    ):
        """Test that user cannot access another user's podcast."""

        response = await client.get(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_cannot_update_other_user_podcast(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        other_user_podcast
    ):
        """Test that user cannot update another user's podcast."""

        response = await client.put(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}",
            json={"title": "Hacked Title"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_cannot_delete_other_user_podcast(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        other_user_podcast
    ):
        """Test that user cannot delete another user's podcast."""

        response = await client.delete(
            f"/api/v1/podcasts/{other_user_podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_can_access_all_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        user_podcast
    ):
        """Test that admin can access any podcast via admin endpoint."""
        # Note: Regular /api/v1/podcasts/{id} enforces user ownership
        # Admins should use /api/v1/admin/podcasts/{id} to access all podcasts

        response = await client.get(
            f"/api/v1/admin/podcasts/{user_podcast.podcast_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200


class TestPodcastValidation:
    """Test input validation via API."""

    @pytest.mark.asyncio
    async def test_create_podcast_missing_title(
        self,
        client: AsyncClient,
        user_token: str,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test creating podcast without title returns 422."""

        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        del payload["title"]

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_podcast_invalid_duration(
        self,
        client: AsyncClient,
        user_token: str,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test creating podcast with invalid duration returns 422."""

        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        payload["targetDurationMinutes"] = 200  # Max is 120

        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_nonexistent_podcast_returns_404(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test getting non-existent podcast returns 404."""

        response = await client.get(
            "/api/v1/podcasts/99999",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 404


class TestPodcastCollaboration:
    """Test podcast collaboration features (owner/editor/viewer roles)."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Collaboration API endpoints not yet implemented - POST /api/v1/podcasts/{id}/users")
    async def test_add_collaborator_as_editor(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test adding user as editor collaborator."""

        # Create podcast
        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201, f"Failed to create podcast: {create_response.json()}"
        podcast_id = create_response.json()["podcastId"]  # camelCase from wizard schema

        # Create second user
        factory = TestDataFactory()
        editor_user = await factory.create_user(
            session,
            email="editor@example.com",
            first_name="Editor",
            last_name="User",
            is_active=True,
            is_verified=True
        )

        # Commit so API can see the data
        await session.commit()

        # Add editor
        add_response = await client.post(
            f"/api/v1/podcasts/{podcast_id}/users",
            json={"user_id": editor_user.user_id, "role": "editor"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert add_response.status_code == 201

        # Verify editor can access podcast
        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        editor_token = jwt_manager.create_access_token(user_id=editor_user.user_id)

        access_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {editor_token}"}
        )
        assert access_response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Collaboration API endpoints not yet implemented - DELETE /api/v1/podcasts/{id}/users/{user_id}")
    async def test_remove_collaborator(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test removing collaborator from podcast."""

        # Create podcast
        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201, f"Failed to create podcast: {create_response.json()}"
        podcast_id = create_response.json()["podcastId"]  # camelCase from wizard schema

        # Create and add editor
        factory = TestDataFactory()
        editor_user = await factory.create_user(
            session,
            email="editor@example.com",
            first_name="Editor",
            last_name="User",
            is_active=True,
            is_verified=True
        )

        # Commit so API can see the data
        await session.commit()

        await client.post(
            f"/api/v1/podcasts/{podcast_id}/users",
            json={"user_id": editor_user.user_id, "role": "editor"},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Remove editor
        remove_response = await client.delete(
            f"/api/v1/podcasts/{podcast_id}/users/{editor_user.user_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert remove_response.status_code == 204

        # Verify editor no longer has access
        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        editor_token = jwt_manager.create_access_token(user_id=editor_user.user_id)

        access_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {editor_token}"}
        )
        assert access_response.status_code == 403


class TestPodcastStatistics:
    """Test podcast statistics endpoint."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Statistics API endpoint not yet implemented - GET /api/v1/podcasts/{id}/stats")
    async def test_get_podcast_statistics(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        test_caster: CasterRef,
        test_content_area: ContentArea,
    ):
        """Test retrieving podcast statistics."""

        # Create podcast
        payload = get_valid_podcast_payload(
            host_caster_id=test_caster.caster_ref_id,
            content_area_ids=[test_content_area.content_area_id]
        )
        create_response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201, f"Failed to create podcast: {create_response.json()}"
        podcast_id = create_response.json()["podcastId"]  # camelCase from wizard schema

        # Create episodes
        from app.models.podcast import Podcast
        from sqlalchemy import select

        result = await session.execute(select(Podcast).where(Podcast.podcast_id == podcast_id))
        podcast = result.scalar_one()

        factory = TestDataFactory()
        for i in range(3):
            await factory.create_episode(
                session,
                podcast=podcast,
                title=f"Episode {i}",
                status="completed",
                audio_duration_seconds=1800  # Correct field name from Episode model
            )

            # Commit so API can see the data
            await session.commit()

        # Get statistics
        stats_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}/stats",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert stats_response.status_code == 200
        stats_data = stats_response.json()
        assert stats_data["episode_count"] == 3
        assert stats_data["total_duration_minutes"] == 90
        assert stats_data["last_episode_date"] is not None
