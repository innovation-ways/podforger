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
    async def sample_caster(self, session) -> Caster:
        """Create a sample caster for testing."""
        caster = Caster(
            caster_name="Test Caster",
            caster_bio="A test caster for API testing",
            role="host",
            voice_file="voices/test_caster_12345.wav",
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
    async def caster_ref_with_avatar(self, session) -> CasterRef:
        """Create a caster reference with avatar."""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Ref Caster",
            caster_bio="Reference caster",
            personality_traits=["professional"],
            expertise_areas=["tech"],
            voice_filename="ref_voice.wav",
            language_code="en",
            is_active=True,
            has_avatar=True,
            avatar=b"\x89PNG\r\n\x1a\n" + b"\x00" * 50,
            avatar_content_type="image/png",
            has_voice_sample=False,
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
        wav_data, filename = voice_file_data

        with patch("app.api.v1.casters.VoiceFileService") as mock_voice_service:
            mock_instance = MagicMock()
            mock_instance.upload_voice_file = AsyncMock(
                return_value="voices/new_caster_12345.wav"
            )
            mock_voice_service.return_value = mock_instance

            with patch("app.api.v1.casters.CasterService") as mock_caster_service:
                mock_caster = MagicMock()
                mock_caster.caster_id = 1
                mock_caster.caster_name = "New Caster"
                mock_caster.caster_bio = "Bio text"
                mock_caster.role = "host"
                mock_caster.voice_file = "voices/new_caster_12345.wav"
                mock_caster.voice_provider = None
                mock_caster.voice_filename = None
                mock_caster.voice_speed = 100
                mock_caster.voice_pitch = 100
                mock_caster.language_code = "en"
                mock_caster.personality_traits = None
                mock_caster.expertise_areas = ["tech"]
                mock_caster.is_active = True
                mock_caster.created_date = "2025-01-01T00:00:00"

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

    async def test_create_caster_invalid_personality_traits(
        self, session, admin_headers: dict, voice_file_data: tuple
    ):
        """Test caster creation fails with invalid personality_traits JSON."""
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
                    "personality_traits": "not valid json",
                },
                files={"voice_file": (filename, BytesIO(wav_data), "audio/wav")},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert "Invalid personality_traits JSON" in response.json()["detail"]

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

    async def test_get_caster_not_found(
        self, session, auth_headers: dict
    ):
        """Test getting non-existent caster returns 404."""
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

    async def test_get_caster_avatar_from_ref(
        self, session, caster_with_ref: Caster, auth_headers: dict
    ):
        """Test fallback to caster reference avatar."""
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

    async def test_get_caster_avatar_default_redirect(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test fallback to default avatar redirect."""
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

    async def test_get_caster_avatar_not_found(
        self, session, auth_headers: dict
    ):
        """Test avatar for non-existent caster returns 404."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/casters/999999/avatar",
                headers=auth_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    # =========================================================================
    # PUT /api/v1/casters/{caster_id} Tests
    # =========================================================================

    async def test_update_caster_success(
        self, session, sample_caster: Caster, admin_headers: dict
    ):
        """Test successful caster update."""
        with patch("app.api.v1.casters.VoiceFileService"):
            with patch("app.api.v1.casters.CasterService") as mock_service:
                updated_caster = MagicMock()
                updated_caster.caster_id = sample_caster.caster_id
                updated_caster.caster_name = "Updated Caster"
                updated_caster.caster_bio = "Updated bio"
                updated_caster.role = "guest"
                updated_caster.voice_file = sample_caster.voice_file
                updated_caster.voice_provider = None
                updated_caster.voice_filename = None
                updated_caster.voice_speed = 100
                updated_caster.voice_pitch = 100
                updated_caster.language_code = "en"
                updated_caster.personality_traits = None
                updated_caster.expertise_areas = []
                updated_caster.is_active = True
                updated_caster.created_date = "2025-01-01T00:00:00"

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

    async def test_update_caster_not_found(
        self, session, admin_headers: dict
    ):
        """Test updating non-existent caster returns 404."""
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

    async def test_update_caster_with_voice_file(
        self, session, sample_caster: Caster, admin_headers: dict, voice_file_data: tuple
    ):
        """Test updating caster with new voice file."""
        wav_data, filename = voice_file_data

        with patch("app.api.v1.casters.VoiceFileService"):
            with patch("app.api.v1.casters.CasterService") as mock_service:
                updated_caster = MagicMock()
                updated_caster.caster_id = sample_caster.caster_id
                updated_caster.caster_name = sample_caster.caster_name
                updated_caster.caster_bio = sample_caster.caster_bio
                updated_caster.role = sample_caster.role
                updated_caster.voice_file = "voices/updated_voice.wav"
                updated_caster.voice_provider = None
                updated_caster.voice_filename = None
                updated_caster.voice_speed = 100
                updated_caster.voice_pitch = 100
                updated_caster.language_code = "en"
                updated_caster.personality_traits = None
                updated_caster.expertise_areas = []
                updated_caster.is_active = True
                updated_caster.created_date = "2025-01-01T00:00:00"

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

    # =========================================================================
    # DELETE /api/v1/casters/{caster_id} Tests
    # =========================================================================

    async def test_delete_caster_success(
        self, session, sample_caster: Caster, admin_headers: dict
    ):
        """Test successful caster soft deletion."""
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

    async def test_delete_caster_not_found(
        self, session, admin_headers: dict
    ):
        """Test deleting non-existent caster returns 404."""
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

    async def test_delete_caster_unauthorized(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test deletion requires admin role."""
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

    # =========================================================================
    # GET /api/v1/casters Tests
    # =========================================================================

    async def test_list_casters_success(
        self, session, sample_caster: Caster, auth_headers: dict
    ):
        """Test listing casters with pagination."""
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

    async def test_list_casters_with_filters(
        self, session, auth_headers: dict
    ):
        """Test listing casters with filters."""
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

    async def test_list_casters_pagination(
        self, session, auth_headers: dict
    ):
        """Test listing casters with custom pagination."""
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

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_create_caster_with_json_personality_traits(
        self, session, admin_headers: dict, voice_file_data: tuple
    ):
        """Test creating caster with valid JSON personality traits."""
        wav_data, filename = voice_file_data
        traits = json.dumps({"friendly": True, "energetic": 0.8})

        with patch("app.api.v1.casters.VoiceFileService"):
            with patch("app.api.v1.casters.CasterService") as mock_service:
                mock_caster = MagicMock()
                mock_caster.caster_id = 1
                mock_caster.caster_name = "Traits Caster"
                mock_caster.caster_bio = "Bio"
                mock_caster.role = "host"
                mock_caster.voice_file = "voices/caster.wav"
                mock_caster.voice_provider = None
                mock_caster.voice_filename = None
                mock_caster.voice_speed = 100
                mock_caster.voice_pitch = 100
                mock_caster.language_code = "en"
                mock_caster.personality_traits = traits
                mock_caster.expertise_areas = []
                mock_caster.is_active = True
                mock_caster.created_date = "2025-01-01T00:00:00"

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

    async def test_list_casters_empty(
        self, session, auth_headers: dict
    ):
        """Test listing casters when none exist."""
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

