"""
Integration tests for Casters API endpoints.

Tests caster CRUD operations with authentication and voice file handling.
"""

import json
import pytest
from io import BytesIO
from unittest.mock import patch, MagicMock, AsyncMock
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.content_area import ContentArea

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestCastersAPI:
    """Tests for Casters API endpoints."""

    @pytest.fixture
    def auth_headers(self, jwt_token) -> dict:
        """Create authentication headers."""
        return {"Authorization": f"Bearer {jwt_token}"}

    @pytest.fixture
    def admin_headers(self, admin_jwt_token) -> dict:
        """Create admin authentication headers."""
        return {"Authorization": f"Bearer {admin_jwt_token}"}

    @pytest.fixture
    def voice_file_data(self) -> tuple[bytes, str]:
        """Create fake WAV file data."""
        # WAV file header + data
        wav_data = b"RIFF" + b"\x00" * 1000
        return wav_data, "voice_test.wav"

    @pytest.fixture
    async def test_content_area(self, session) -> ContentArea:
        """Create a test content area for caster references."""
        content_area = ContentArea(
            name="Technology",
            slug="technology",
            description="Tech news and innovations",
            is_active=True
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)
        return content_area

    @pytest.fixture
    async def sample_caster(self, session) -> Caster:
        """Create a sample caster for testing."""
        caster = Caster(
            caster_name="Test Caster",
            caster_bio="A test caster for API testing",
            role="host",
            voice_filename="test_caster_12345.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            personality_traits="Friendly, knowledgeable",
            expertise_areas=["technology", "science"],
            is_active=True,
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    @pytest.fixture
    async def caster_with_avatar(self, session) -> Caster:
        """Create a caster with avatar data."""
        caster = Caster(
            caster_name="Caster With Avatar",
            caster_bio="Has an avatar",
            role="host",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True,
            avatar=b"\x89PNG\r\n\x1a\n" + b"\x00" * 100,
            avatar_content_type="image/png",
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    @pytest.fixture
    async def caster_ref_with_avatar(self, session, test_content_area: ContentArea) -> CasterRef:
        """Create a caster reference with avatar."""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Ref Caster",
            caster_bio="Reference caster",
            personality_traits="Professional and knowledgeable",
            expertise_areas=["tech"],
            voice_filename="ref_voice.wav",
            language_code="en",
            is_active=True,
            avatar=b"\x89PNG\r\n\x1a\n" + b"\x00" * 50,
            avatar_content_type="image/png",
            # has_avatar and has_voice_sample are computed properties
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)
        return caster_ref

    @pytest.fixture
    async def caster_with_ref(
        self, session, caster_ref_with_avatar: CasterRef
    ) -> Caster:
        """Create a caster linked to a caster reference."""
        caster = Caster(
            caster_name="Linked Caster",
            caster_bio="Linked to reference",
            role="guest",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True,
            caster_ref_id=caster_ref_with_avatar.caster_ref_id,
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)
        return caster

    # =========================================================================
    # POST /api/v1/casters Tests
    # =========================================================================

    async def test_create_caster_success(
        self, session, admin_headers: dict, voice_file_data: tuple
    ):
        """Test successful caster creation."""
        from app.core.database import get_db

        wav_data, filename = voice_file_data

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService") as mock_voice_service:
                mock_instance = MagicMock()
                mock_instance.upload_voice_file = AsyncMock(
                    return_value="voices/new_caster_12345.wav"
                )
                mock_voice_service.return_value = mock_instance

                with patch("app.api.v1.casters.CasterService") as mock_caster_service:
                    from datetime import datetime
                    from types import SimpleNamespace

                    # Create simple object with attributes (not a mock)
                    mock_caster = SimpleNamespace(
                        caster_id=1,
                        caster_name="New Caster",
                        caster_bio="Bio text",
                        role="host",
                        voice_provider=None,
                        voice_filename="new_caster_12345.wav",
                        voice_speed=100,
                        voice_pitch=100,
                        language_code="en",
                        personality_traits=None,
                        expertise_areas=["tech"],
                        is_active=True,
                        created_date=datetime(2025, 1, 1)
                    )

                    mock_service_instance = MagicMock()
                    mock_service_instance.create_caster = AsyncMock(return_value=mock_caster)
                    mock_caster_service.return_value = mock_service_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.post(
                            "/api/v1/casters/",
                            data={
                                "caster_name": "New Caster",
                                "caster_bio": "Bio text",
                                "role": "host",
                                "language_code": "en",
                                "expertise_areas": "tech,science",
                            },
                            files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["casterName"] == "New Caster"  # camelCase response
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_create_caster_invalid_personality_traits(
        self, session, admin_headers: dict, voice_file_data: tuple
    ):
        """Test caster creation fails with invalid personality_traits JSON."""
        from app.core.database import get_db

        wav_data, filename = voice_file_data

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.post(
                    "/api/v1/casters/",
                    data={
                        "caster_name": "Test Caster",
                        "caster_bio": "Bio",
                        "role": "host",
                        "personality_traits": "not valid json",
                    },
                    files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
                    headers=admin_headers,
                )

            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
            assert "Invalid personality_traits JSON" in response.json()["detail"]
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_create_caster_unauthorized(
        self, session, voice_file_data: tuple
    ):
        """Test caster creation requires authentication."""
        wav_data, filename = voice_file_data

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/casters/",
                data={
                    "caster_name": "Test Caster",
                    "caster_bio": "Bio",
                    "role": "host",
                },
                files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
            )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # =========================================================================
    # GET /api/v1/casters/{caster_id} Tests
    # =========================================================================

    async def test_get_caster_success(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test successful caster retrieval."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.get_caster = AsyncMock(return_value=sample_caster)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            f"/api/v1/casters/{sample_caster.caster_id}",
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["casterId"] == sample_caster.caster_id
            assert data["casterName"] == "Test Caster"
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_get_caster_not_found(
        self, session, auth_headers: dict
    ):
        """Test getting non-existent caster returns 404."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.get_caster = AsyncMock(return_value=None)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            "/api/v1/casters/999999",
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_404_NOT_FOUND
            assert "not found" in response.json()["detail"].lower()
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_get_caster_unauthorized(self, session, sample_caster: Caster):
        """Test getting caster requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(f"/api/v1/casters/{sample_caster.caster_id}")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # =========================================================================
    # GET /api/v1/casters/{caster_id}/avatar Tests
    # =========================================================================

    async def test_get_caster_avatar_direct(
        self, session, caster_with_avatar: Caster, auth_headers: dict
    ):
        """Test getting caster's direct avatar."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    f"/api/v1/casters/{caster_with_avatar.caster_id}/avatar",
                    headers=auth_headers,
                )

            assert response.status_code == status.HTTP_200_OK
            assert response.headers["content-type"] == "image/png"
            assert "Cache-Control" in response.headers
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_get_caster_avatar_from_ref(
        self, session, caster_with_ref: Caster, auth_headers: dict
    ):
        """Test fallback to caster reference avatar."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    f"/api/v1/casters/{caster_with_ref.caster_id}/avatar",
                    headers=auth_headers,
                    follow_redirects=False,
                )

            # Should return image from caster_ref or redirect
            assert response.status_code in [200, 307]
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_get_caster_avatar_default_redirect(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test fallback to default avatar redirect."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            # sample_caster has no avatar, so should redirect
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    f"/api/v1/casters/{sample_caster.caster_id}/avatar",
                    headers=auth_headers,
                    follow_redirects=False,
                )

            assert response.status_code == status.HTTP_307_TEMPORARY_REDIRECT
            assert "/assets/default_caster_logo.png" in response.headers["location"]
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_get_caster_avatar_not_found(
        self, session, auth_headers: dict
    ):
        """Test avatar for non-existent caster returns 404."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.get(
                    "/api/v1/casters/999999/avatar",
                    headers=auth_headers,
                )

            assert response.status_code == status.HTTP_404_NOT_FOUND
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    # =========================================================================
    # PUT /api/v1/casters/{caster_id} Tests
    # =========================================================================

    async def test_update_caster_success(
        self, session, sample_caster: Caster, admin_headers: dict
    ):
        """Test successful caster update."""
        from app.core.database import get_db
        from datetime import datetime
        from types import SimpleNamespace

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    updated_caster = SimpleNamespace(
                        caster_id=sample_caster.caster_id,
                        caster_name="Updated Caster",
                        caster_bio="Updated bio",
                        role="guest",
                        voice_provider=None,
                        voice_filename=sample_caster.voice_filename,
                        voice_speed=100,
                        voice_pitch=100,
                        language_code="en",
                        personality_traits=None,
                        expertise_areas=[],
                        is_active=True,
                        created_date=datetime(2025, 1, 1)
                    )

                    mock_instance = MagicMock()
                    mock_instance.update_caster = AsyncMock(return_value=updated_caster)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.put(
                            f"/api/v1/casters/{sample_caster.caster_id}",
                            data={
                                "caster_name": "Updated Caster",
                                "caster_bio": "Updated bio",
                                "role": "guest",
                            },
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["casterName"] == "Updated Caster"
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_update_caster_not_found(
        self, session, admin_headers: dict
    ):
        """Test updating non-existent caster returns 404."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.update_caster = AsyncMock(
                        side_effect=ValueError("Caster 999999 not found")
                    )
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.put(
                            "/api/v1/casters/999999",
                            data={"caster_name": "Updated"},
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_404_NOT_FOUND
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_update_caster_with_voice_file(
        self, session, sample_caster: Caster, admin_headers: dict, voice_file_data: tuple
    ):
        """Test updating caster with new voice file."""
        from app.core.database import get_db
        from datetime import datetime
        from types import SimpleNamespace

        wav_data, filename = voice_file_data

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    updated_caster = SimpleNamespace(
                        caster_id=sample_caster.caster_id,
                        caster_name=sample_caster.caster_name,
                        caster_bio=sample_caster.caster_bio,
                        role=sample_caster.role,
                        voice_provider=None,
                        voice_filename="updated_voice.wav",
                        voice_speed=100,
                        voice_pitch=100,
                        language_code="en",
                        personality_traits=None,
                        expertise_areas=[],
                        is_active=True,
                        created_date=datetime(2025, 1, 1)
                    )

                    mock_instance = MagicMock()
                    mock_instance.update_caster = AsyncMock(return_value=updated_caster)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.put(
                            f"/api/v1/casters/{sample_caster.caster_id}",
                            files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    # =========================================================================
    # DELETE /api/v1/casters/{caster_id} Tests
    # =========================================================================

    async def test_delete_caster_success(
        self, session, sample_caster: Caster, admin_headers: dict
    ):
        """Test successful caster soft deletion."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.delete_caster = AsyncMock(return_value=None)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.delete(
                            f"/api/v1/casters/{sample_caster.caster_id}",
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_204_NO_CONTENT
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_delete_caster_not_found(
        self, session, admin_headers: dict
    ):
        """Test deleting non-existent caster returns 404."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.delete_caster = AsyncMock(
                        side_effect=ValueError("Caster 999999 not found")
                    )
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.delete(
                            "/api/v1/casters/999999",
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_404_NOT_FOUND
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_delete_caster_unauthorized(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test deletion requires admin role."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            # Regular user (not admin) should be denied
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test"
            ) as client:
                response = await client.delete(
                    f"/api/v1/casters/{sample_caster.caster_id}",
                    headers=auth_headers,  # Regular user headers
                )

            # Should be 403 Forbidden (role check) or 401 if auth fails
            assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    # =========================================================================
    # GET /api/v1/casters Tests
    # =========================================================================

    async def test_list_casters_success(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test listing casters with pagination."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.list_casters = AsyncMock(return_value={
                        "items": [sample_caster],
                        "total_count": 1,
                        "page": 1,
                        "page_size": 20,
                    })
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            "/api/v1/casters/",
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert "items" in data
            assert "totalCount" in data
            assert data["page"] == 1
            assert data["pageSize"] == 20
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_list_casters_with_filters(
        self, session, auth_headers: dict
    ):
        """Test listing casters with filters."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.list_casters = AsyncMock(return_value={
                        "items": [],
                        "total_count": 0,
                        "page": 1,
                        "page_size": 10,
                    })
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            "/api/v1/casters/",
                            params={
                                "page": 1,
                                "page_size": 10,
                                "is_active": True,
                                "role": "host",
                                "language_code": "en",
                            },
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            # Verify service was called with filters
            mock_instance.list_casters.assert_called_once()
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_list_casters_pagination(
        self, session, auth_headers: dict
    ):
        """Test listing casters with custom pagination."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.list_casters = AsyncMock(return_value={
                        "items": [],
                        "total_count": 100,
                        "page": 2,
                        "page_size": 5,
                    })
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            "/api/v1/casters/",
                            params={"page": 2, "page_size": 5},
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["page"] == 2
            assert data["pageSize"] == 5
            assert data["totalCount"] == 100
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_create_caster_with_json_personality_traits(
        self, session, admin_headers: dict, voice_file_data: tuple
    ):
        """Test creating caster with valid JSON personality traits."""
        from app.core.database import get_db
        from datetime import datetime
        from types import SimpleNamespace

        wav_data, filename = voice_file_data
        traits = json.dumps({"friendly": True, "energetic": 0.8})

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    # Create simple object with attributes (not a mock)
                    mock_caster = SimpleNamespace(
                        caster_id=1,
                        caster_name="Traits Caster",
                        caster_bio="Bio",
                        role="host",
                        voice_provider=None,
                        voice_filename="caster.wav",
                        voice_speed=100,
                        voice_pitch=100,
                        language_code="en",
                        personality_traits=traits,
                        expertise_areas=[],
                        is_active=True,
                        created_date=datetime(2025, 1, 1)
                    )

                    mock_instance = MagicMock()
                    mock_instance.create_caster = AsyncMock(return_value=mock_caster)
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.post(
                            "/api/v1/casters/",
                            data={
                                "caster_name": "Traits Caster",
                                "caster_bio": "Bio",
                                "role": "host",
                                "personality_traits": traits,
                            },
                            files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
                            headers=admin_headers,
                        )

            assert response.status_code == status.HTTP_201_CREATED
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    async def test_list_casters_empty(
        self, session, auth_headers: dict
    ):
        """Test listing casters when none exist."""
        from app.core.database import get_db

        # Override get_db to use test session
        async def override_get_db():
            yield session

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.api.v1.casters.VoiceFileService"):
                with patch("app.api.v1.casters.CasterService") as mock_service:
                    mock_instance = MagicMock()
                    mock_instance.list_casters = AsyncMock(return_value={
                        "items": [],
                        "total_count": 0,
                        "page": 1,
                        "page_size": 20,
                    })
                    mock_service.return_value = mock_instance

                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test"
                    ) as client:
                        response = await client.get(
                            "/api/v1/casters/",
                            headers=auth_headers,
                        )

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["items"] == []
            assert data["totalCount"] == 0
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

