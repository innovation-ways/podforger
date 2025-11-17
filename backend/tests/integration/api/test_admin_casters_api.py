"""
Integration tests for Admin Casters API (React-Admin CRUD).

Tests complete admin workflows for caster management including:
- List with pagination, sorting, and filtering
- Get single caster
- Create caster
- Update caster (all fields)
- Delete caster
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.caster import Caster


class TestAdminCastersListEndpoint:
    """Test admin casters listing with pagination and filtering."""

    @pytest.mark.asyncio
    async def test_list_casters_default_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test listing casters with default pagination."""
        # Create test casters
        for i in range(5):
            caster = Caster(
                podcast_id=sample_podcast.podcast_id,
                caster_name=f"Caster {i}",
                caster_bio=f"Bio {i}",
                role="host" if i % 2 == 0 else "guest",
                voice_provider="VibeVoice",
                voice_filename=f"voice_{i}.wav",
                voice_speed=100,
                voice_pitch=100,
                language_code="en",
                is_active=True
            )
            session.add(caster)
        await session.commit()

        # List casters
        response = await client.get(
            "/api/v1/admin/casters",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] == 5
        assert len(data["items"]) == 5

    @pytest.mark.asyncio
    async def test_list_casters_filter_by_is_active(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test filtering casters by is_active status."""
        # Create active and inactive casters
        for i in range(3):
            caster = Caster(
                podcast_id=sample_podcast.podcast_id,
                caster_name=f"Caster {i}",
                caster_bio=f"Bio {i}",
                role="host",
                voice_provider="VibeVoice",
                voice_filename=f"voice_{i}.wav",
                voice_speed=100,
                voice_pitch=100,
                language_code="en",
                is_active=i < 2  # Only first 2 are active
            )
            session.add(caster)
        await session.commit()

        # List only active casters
        response = await client.get(
            "/api/v1/admin/casters?is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert all(item["is_active"] is True for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_casters_requires_admin(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test that non-admin users cannot access admin endpoint."""
        response = await client.get(
            "/api/v1/admin/casters",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403


class TestAdminCastersGetEndpoint:
    """Test admin get single caster endpoint."""

    @pytest.mark.asyncio
    async def test_get_caster_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test retrieving single caster by ID."""
        # Create test caster
        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="voice_test.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Get caster
        response = await client.get(
            f"/api/v1/admin/casters/{caster.caster_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["caster_id"] == caster.caster_id
        assert data["caster_name"] == "Test Caster"
        assert data["is_active"] is True

    @pytest.mark.asyncio
    async def test_get_caster_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test getting non-existent caster returns 404."""
        response = await client.get(
            "/api/v1/admin/casters/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestAdminCastersCreateEndpoint:
    """Test admin caster creation endpoint."""

    @pytest.mark.asyncio
    async def test_create_caster_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test creating new caster."""
        create_data = {
            "podcast_id": sample_podcast.podcast_id,
            "caster_name": "New Caster",
            "caster_bio": "New caster bio",
            "role": "host",
            "voice_provider": "VibeVoice",
            "voice_filename": "voice_new.wav",
            "voice_speed": 110,
            "voice_pitch": 95,
            "language_code": "en",
            "is_active": True,
            "personality_traits": "Enthusiastic and knowledgeable",
            "expertise_areas": ["technology", "AI"]
        }

        response = await client.post(
            "/api/v1/admin/casters",
            json=create_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["caster_name"] == "New Caster"
        assert data["voice_speed"] == 110
        assert data["voice_pitch"] == 95
        assert data["is_active"] is True


class TestAdminCastersUpdateEndpoint:
    """Test admin caster update endpoint - THIS IS THE CRITICAL TEST."""

    @pytest.mark.asyncio
    async def test_update_caster_is_active_field(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test updating caster is_active field - REPRODUCES USER'S ISSUE."""
        # Create test caster with is_active=True
        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="voice_test.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True  # Start as active
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        original_id = caster.caster_id
        assert caster.is_active is True  # Verify initial state

        # Update is_active to False
        response = await client.put(
            f"/api/v1/admin/casters/{original_id}",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] is False  # Response should show updated value

        # Verify in database
        await session.refresh(caster)
        assert caster.is_active is False  # Database should be updated

    @pytest.mark.asyncio
    async def test_update_caster_voice_pitch_field(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test updating caster voice_pitch field - REPRODUCES USER'S ISSUE."""
        # Create test caster
        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="voice_test.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        original_id = caster.caster_id
        assert caster.voice_pitch == 100  # Verify initial state

        # Update voice_pitch
        response = await client.put(
            f"/api/v1/admin/casters/{original_id}",
            json={"voice_pitch": 85},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["voice_pitch"] == 85  # Response should show updated value

        # Verify in database
        await session.refresh(caster)
        assert caster.voice_pitch == 85  # Database should be updated

    @pytest.mark.asyncio
    async def test_update_caster_all_fields(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test updating all caster fields at once."""
        # Create test caster
        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Original Name",
            caster_bio="Original bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="original.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True,
            personality_traits="Original traits",
            expertise_areas=["tech"]
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        original_id = caster.caster_id

        # Update all fields
        update_data = {
            "caster_name": "Updated Name",
            "caster_bio": "Updated bio",
            "role": "guest",
            "voice_provider": "ElevenLabs",
            "voice_filename": "updated.wav",
            "voice_speed": 110,
            "voice_pitch": 90,
            "language_code": "es",
            "is_active": False,
            "personality_traits": "Updated traits",
            "expertise_areas": ["AI", "ML"]
        }

        response = await client.put(
            f"/api/v1/admin/casters/{original_id}",
            json=update_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all fields in response
        assert data["caster_name"] == "Updated Name"
        assert data["caster_bio"] == "Updated bio"
        assert data["role"] == "guest"
        assert data["voice_provider"] == "ElevenLabs"
        assert data["voice_filename"] == "updated.wav"
        assert data["voice_speed"] == 110
        assert data["voice_pitch"] == 90
        assert data["language_code"] == "es"
        assert data["is_active"] is False
        assert data["expertise_areas"] == ["AI", "ML"]

        # Verify in database
        await session.refresh(caster)
        assert caster.caster_name == "Updated Name"
        assert caster.is_active is False
        assert caster.voice_pitch == 90
        assert caster.voice_speed == 110

    @pytest.mark.asyncio
    async def test_update_caster_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test updating non-existent caster returns 404."""
        response = await client.put(
            "/api/v1/admin/casters/999999",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestAdminCastersDeleteEndpoint:
    """Test admin caster deletion endpoint."""

    @pytest.mark.asyncio
    async def test_delete_caster_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
        sample_podcast
    ):
        """Test deleting caster."""
        # Create test caster
        caster = Caster(
            podcast_id=sample_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test bio",
            role="host",
            voice_provider="VibeVoice",
            voice_filename="voice_test.wav",
            voice_speed=100,
            voice_pitch=100,
            language_code="en",
            is_active=True
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        caster_id = caster.caster_id

        # Delete caster
        response = await client.delete(
            f"/api/v1/admin/casters/{caster_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 204

        # Verify caster is deleted (hard delete)
        from sqlalchemy import select
        result = await session.execute(
            select(Caster).where(Caster.caster_id == caster_id)
        )
        deleted_caster = result.scalar_one_or_none()
        assert deleted_caster is None

    @pytest.mark.asyncio
    async def test_delete_caster_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test deleting non-existent caster returns 404."""
        response = await client.delete(
            "/api/v1/admin/casters/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404
