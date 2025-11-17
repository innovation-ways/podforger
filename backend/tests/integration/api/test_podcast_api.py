"""
Integration tests for Podcast Management API (DD-11).

Tests complete HTTP workflows including authentication, authorization,
validation, and database operations.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestPodcastCRUDWorkflow:
    """Test complete podcast CRUD workflow via HTTP API."""

    @pytest.mark.asyncio
    async def test_complete_podcast_lifecycle(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user
    ):
        """Test creating, reading, updating, and deleting podcast via API."""

        # 1. CREATE
        create_response = await client.post(
            "/api/v1/podcasts",
            json={
                "title": "Test Podcast",
                "description": "Test description",
                "language_code": "en",
                "target_duration_minutes": 20
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert create_response.status_code == 201
        data = create_response.json()
        podcast_id = data["podcast_id"]
        assert data["title"] == "Test Podcast"
        assert data["is_active"] is True

        # 2. READ
        get_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["podcast_id"] == podcast_id
        assert get_data["title"] == "Test Podcast"

        # 3. UPDATE
        update_response = await client.put(
            f"/api/v1/podcasts/{podcast_id}",
            json={"title": "Updated Podcast", "target_duration_minutes": 30},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert update_response.status_code == 200
        update_data = update_response.json()
        assert update_data["title"] == "Updated Podcast"
        assert update_data["target_duration_minutes"] == 30

        # 4. DELETE
        delete_response = await client.delete(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert delete_response.status_code == 204

        # 5. VERIFY DELETED (soft delete - should exist but inactive)
        verify_response = await client.get(
            f"/api/v1/podcasts/{podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert verify_response.status_code == 200
        verify_data = verify_response.json()
        assert verify_data["is_active"] is False

    @pytest.mark.asyncio
    async def test_list_user_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str
    ):
        """Test listing podcasts for authenticated user."""

        # Create multiple podcasts
        for i in range(5):
            await client.post(
                "/api/v1/podcasts",
                json={"title": f"Podcast {i}"},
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
        assert list_data["total_count"] == 5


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
        """Test that admin can access any podcast."""

        response = await client.get(
            f"/api/v1/podcasts/{user_podcast.podcast_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200


class TestPodcastValidation:
    """Test input validation via API."""

    @pytest.mark.asyncio
    async def test_create_podcast_missing_title(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test creating podcast without title returns 422."""

        response = await client.post(
            "/api/v1/podcasts",
            json={"description": "Missing title"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_podcast_invalid_language(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test creating podcast with invalid language code returns 422."""

        response = await client.post(
            "/api/v1/podcasts",
            json={
                "title": "Podcast",
                "language_code": "invalid"
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_podcast_invalid_duration(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test creating podcast with invalid duration returns 422."""

        response = await client.post(
            "/api/v1/podcasts",
            json={
                "title": "Podcast",
                "target_duration_minutes": 200
            },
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
    async def test_add_collaborator_as_editor(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str,
        regular_user
    ):
        """Test adding user as editor collaborator."""

        # Create podcast
        create_response = await client.post(
            "/api/v1/podcasts",
            json={"title": "Collaborative Podcast"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        podcast_id = create_response.json()["podcast_id"]

        # Create second user
        from app.models.user import User
        from app.auth.password import hash_password

        editor_user = User(
            email="editor@example.com",
            hashed_password=hash_password("EditorPass123!"),
            first_name="Editor",
            last_name="User",
            is_active=True,
            is_verified=True
        )
        session.add(editor_user)
        await session.commit()
        await session.refresh(editor_user)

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
    async def test_remove_collaborator(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str
    ):
        """Test removing collaborator from podcast."""

        # Create podcast
        create_response = await client.post(
            "/api/v1/podcasts",
            json={"title": "Podcast"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        podcast_id = create_response.json()["podcast_id"]

        # Create and add editor
        from app.models.user import User
        from app.auth.password import hash_password

        editor_user = User(
            email="editor@example.com",
            hashed_password=hash_password("EditorPass123!"),
            first_name="Editor",
            last_name="User",
            is_active=True,
            is_verified=True
        )
        session.add(editor_user)
        await session.commit()
        await session.refresh(editor_user)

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
    async def test_get_podcast_statistics(
        self,
        client: AsyncClient,
        session: AsyncSession,
        user_token: str
    ):
        """Test retrieving podcast statistics."""

        # Create podcast
        create_response = await client.post(
            "/api/v1/podcasts",
            json={"title": "Stats Podcast"},
            headers={"Authorization": f"Bearer {user_token}"}
        )
        podcast_id = create_response.json()["podcast_id"]

        # Create episodes
        from app.models.episode import Episode
        from app.models.podcast import Podcast
        from datetime import date
        from sqlalchemy import select

        result = await session.execute(select(Podcast).where(Podcast.podcast_id == podcast_id))
        podcast = result.scalar_one()

        for i in range(3):
            episode = Episode(
                podcast_id=podcast_id,
                title=f"Episode {i}",
                status="completed",
                actual_duration_seconds=1800
            )
            session.add(episode)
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
