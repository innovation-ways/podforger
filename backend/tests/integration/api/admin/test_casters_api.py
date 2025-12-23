"""
Integration tests for Admin Casters API endpoints.

Tests cover:
- GET /api/v1/admin/casters - List casters
- GET /api/v1/admin/casters/{id} - Get caster
- POST /api/v1/admin/casters - Create caster
- PUT /api/v1/admin/casters/{id} - Update caster
- DELETE /api/v1/admin/casters/{id} - Delete caster

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.caster import Caster
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_list_casters_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/casters")
        assert response.status_code == 401

    async def test_get_caster_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/casters/1")
        assert response.status_code == 401

    async def test_create_caster_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.post("/api/v1/admin/casters", json={})
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_list_casters_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/casters")
        assert response.status_code == 403

    async def test_create_caster_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.post("/api/v1/admin/casters", json={})
        assert response.status_code == 403

    async def test_delete_caster_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.delete("/api/v1/admin/casters/1")
        assert response.status_code == 403


@pytest.mark.asyncio
class TestSecurityValidation:
    """Security validation tests - SQL injection, XSS."""

    async def test_sql_injection_in_search(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts in search parameter."""
        malicious = "'; DROP TABLE casters; --"
        response = await client_admin.get(
            "/api/v1/admin/casters",
            params={"q": malicious}
        )
        assert response.status_code == 200  # Should handle safely

    async def test_xss_prevention_in_caster_name(self, client_admin: AsyncClient, sample_podcast):
        """Should sanitize XSS attempts in caster name."""
        xss = "<script>alert('xss')</script>"
        response = await client_admin.post(
            "/api/v1/admin/casters",
            json={
                "podcast_id": sample_podcast.podcast_id,
                "caster_name": xss,
                "caster_bio": "Test bio",
                "role": "host",
                "voice_provider": "VibeVoice",
                "voice_filename": "test.wav",
                "language_code": "en"
            }
        )

        # Should either reject (422) or sanitize
        if response.status_code == 201:
            data = response.json()
            assert "<script>" not in data.get("caster_name", "")


@pytest.mark.asyncio
class TestCastersListEndpoint:
    """Tests for casters list endpoint."""

    async def test_list_casters_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should list casters with pagination."""
        # Create test casters
        factory = TestDataFactory()
        for i in range(3):
            await factory.create_caster(
                session,
                podcast=sample_podcast,
                caster_name=f"Caster {i}",
                caster_bio=f"Bio {i}",
                role="host" if i % 2 == 0 else "guest",
                voice_provider="VibeVoice",
                voice_filename=f"voice_{i}.wav",
                language_code="en",
                is_active=True
            )

            # Commit so API can see the data
            await session.commit()

        response = await client_admin.get("/api/v1/admin/casters")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    async def test_list_casters_pagination(self, client_admin: AsyncClient):
        """Should paginate casters correctly."""
        response = await client_admin.get(
            "/api/v1/admin/casters",
            params={"page": 1, "limit": 5}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 5

    async def test_list_casters_filter_by_role(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should filter casters by role."""
        # Create casters with different roles
        factory = TestDataFactory()
        for role in ["host", "guest"]:
            await factory.create_caster(
                session,
                podcast=sample_podcast,
                caster_name=f"{role.title()} Caster",
                caster_bio="Bio",
                role=role,
                voice_provider="VibeVoice",
                voice_filename="test.wav",
                language_code="en",
                is_active=True
            )

            # Commit so API can see the data
            await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/casters",
            params={"role": "host"}
        )

        assert response.status_code == 200


@pytest.mark.asyncio
class TestCastersGetEndpoint:
    """Tests for get caster endpoint."""

    async def test_get_caster_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should get caster by ID."""
        factory = TestDataFactory()
        caster = await factory.create_caster(
            session,
            podcast=sample_podcast,
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="test.wav",
            language_code="en",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.get(f"/api/v1/admin/casters/{caster.caster_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["casterId"] == caster.caster_id
        assert data["casterName"] == "Test Caster"

    async def test_get_caster_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent caster."""
        response = await client_admin.get("/api/v1/admin/casters/999999")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestCastersCreateEndpoint:
    """Tests for create caster endpoint."""

    async def test_create_caster_success(self, client_admin: AsyncClient, sample_podcast):
        """Should create caster."""
        response = await client_admin.post(
            "/api/v1/admin/casters",
            json={
                "podcast_id": sample_podcast.podcast_id,
                "caster_name": "New Caster",
                "caster_bio": "New caster bio",
                "role": "host",
                "voice_provider": "VibeVoice",
                "voice_filename": "new_voice.wav",
                "language_code": "en",
                "is_active": True
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["casterName"] == "New Caster"
        assert "casterId" in data

    async def test_create_caster_validation_error(self, client_admin: AsyncClient):
        """Should return 422 for invalid data."""
        response = await client_admin.post(
            "/api/v1/admin/casters",
            json={
                "caster_name": "Incomplete"
                # Missing required fields
            }
        )

        assert response.status_code == 422


@pytest.mark.asyncio
class TestCastersUpdateEndpoint:
    """Tests for update caster endpoint."""

    async def test_update_caster_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should update caster."""
        factory = TestDataFactory()
        caster = await factory.create_caster(
            session,
            podcast=sample_podcast,
            caster_name="Original Name",
            caster_bio="Original bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="original.wav",
            language_code="en",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.put(
            f"/api/v1/admin/casters/{caster.caster_id}",
            json={
                "caster_name": "Updated Name",
                "caster_bio": "Updated bio"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["casterName"] == "Updated Name"

    async def test_update_caster_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent caster."""
        response = await client_admin.put(
            "/api/v1/admin/casters/999999",
            json={"caster_name": "Test"}
        )

        assert response.status_code == 404


@pytest.mark.asyncio
class TestCastersDeleteEndpoint:
    """Tests for delete caster endpoint."""

    async def test_delete_caster_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should delete caster."""
        factory = TestDataFactory()
        caster = await factory.create_caster(
            session,
            podcast=sample_podcast,
            caster_name="To Delete",
            caster_bio="Bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="delete.wav",
            language_code="en",
            is_active=True
        )

        # Commit so API can see the data
        await session.commit()

        response = await client_admin.delete(f"/api/v1/admin/casters/{caster.caster_id}")

        assert response.status_code == 204

    async def test_delete_caster_not_found(self, client_admin: AsyncClient):
        """Should return 404 for non-existent caster."""
        response = await client_admin.delete("/api/v1/admin/casters/999999")
        assert response.status_code == 404
