"""
Unit tests for Caster model updates (DD-F004 Phase 1).

Tests new fields: caster_ref_id FK, avatar, voice_filename override.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.podcast import Podcast
from app.models.user import User
from app.models.content_area import ContentArea
from tests.utils.factories import TestDataFactory


class TestCasterModelUpdates:
    """Test suite for Caster model DD-F004 updates"""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance"""
        return TestDataFactory()

    @pytest.fixture
    async def test_user(self, session: AsyncSession, factory):
        """Create a test user using factory"""
        return await factory.create_user(
            session,
            email="caster_test@example.com",
            first_name="Test",
            last_name="User"
        )

    @pytest.fixture
    async def test_podcast(self, session: AsyncSession, test_user: User, factory: TestDataFactory):
        """Create a test podcast using factory"""
        return await factory.create_podcast(
            session,
            user=test_user,
            title="Test Podcast",
            language_code="en"
        )

    @pytest.fixture
    async def test_content_area(self, session: AsyncSession):
        """Create a test content area"""
        content_area = ContentArea(
            name="Technology",
            slug="technology",
            description="Tech news",
            is_active=True
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)
        return content_area

    @pytest.fixture
    async def test_caster_ref(
        self, session: AsyncSession, test_content_area: ContentArea
    ):
        """Create a test caster reference"""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Alex Thompson",
            caster_bio="Tech journalist",
            voice_filename="alex_voice.wav",
            language_code="en"
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)
        return caster_ref

    @pytest.mark.asyncio
    async def test_caster_ref_id_foreign_key(
        self,
        session: AsyncSession,
        test_podcast: Podcast,
        test_caster_ref: CasterRef
    ):
        """Should have caster_ref_id foreign key to casters_ref table"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=test_caster_ref.caster_ref_id,  # New FK
            caster_name="Alex Thompson",
            caster_bio="Tech journalist",
            role="host",
            voice_provider="vibevoice",
            voice_filename="alex_voice.wav",
            language_code="en"
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        assert caster.caster_ref_id is not None
        assert caster.caster_ref_id == test_caster_ref.caster_ref_id

    @pytest.mark.asyncio
    async def test_caster_ref_id_can_be_null(
        self, session: AsyncSession, test_podcast: Podcast
    ):
        """Should allow caster_ref_id to be NULL (custom casters)"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=None,  # Custom caster, no reference
            caster_name="Custom Caster",
            caster_bio="Custom bio",
            role="guest",
            voice_provider="vibevoice",
            voice_filename="custom_voice.wav",
            language_code="en"
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        assert caster.caster_ref_id is None

    @pytest.mark.asyncio
    async def test_avatar_binary_storage(
        self, session: AsyncSession, test_podcast: Podcast
    ):
        """Should store avatar override as binary data"""
        avatar_bytes = b"\xFF\xD8\xFF\xE0" + b"fake_jpeg_data" * 200

        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
            language_code="en",
            avatar=avatar_bytes,
            avatar_content_type="image/jpeg"
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        assert caster.avatar is not None
        assert caster.avatar == avatar_bytes
        assert caster.avatar_content_type == "image/jpeg"

    @pytest.mark.asyncio
    async def test_voice_filename_override(
        self,
        session: AsyncSession,
        test_podcast: Podcast,
        test_caster_ref: CasterRef
    ):
        """Should allow voice_filename override"""
        # Caster references a caster_ref but overrides the voice
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=test_caster_ref.caster_ref_id,
            caster_name="Alex Thompson",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="custom_voice_override.wav",  # Override
            language_code="en"
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Voice filename should be the override, not from caster_ref
        assert caster.voice_filename == "custom_voice_override.wav"

    @pytest.mark.asyncio
    async def test_avatar_can_be_null(
        self, session: AsyncSession, test_podcast: Podcast
    ):
        """Should allow avatar to be NULL (fallback to caster_ref)"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
            language_code="en",
            avatar=None,
            avatar_content_type=None
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        assert caster.avatar is None
        assert caster.avatar_content_type is None

    @pytest.mark.asyncio
    async def test_caster_ref_relationship(
        self,
        session: AsyncSession,
        test_podcast: Podcast,
        test_caster_ref: CasterRef
    ):
        """Should have relationship to CasterRef"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=test_caster_ref.caster_ref_id,
            caster_name="Alex Thompson",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="alex.wav",
            language_code="en"
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Load relationship (if defined in model)
        result = await session.execute(
            select(Caster)
            .where(Caster.caster_id == caster.caster_id)
        )
        loaded_caster = result.scalar_one()

        assert loaded_caster.caster_ref_id == test_caster_ref.caster_ref_id

    @pytest.mark.asyncio
    async def test_invalid_caster_ref_id(
        self, session: AsyncSession, test_podcast: Podcast
    ):
        """Should reject invalid caster_ref_id (foreign key constraint)"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=99999,  # Non-existent caster_ref
            caster_name="Test",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test.wav",
            language_code="en"
        )
        session.add(caster)

        with pytest.raises(Exception):  # Should raise IntegrityError
            await session.commit()

    @pytest.mark.asyncio
    async def test_cascade_on_caster_ref_delete(
        self,
        session: AsyncSession,
        test_podcast: Podcast,
        test_caster_ref: CasterRef
    ):
        """Should set caster_ref_id to NULL when reference is deleted (ON DELETE SET NULL)"""
        caster = Caster(
            podcast_id=test_podcast.podcast_id,
            caster_ref_id=test_caster_ref.caster_ref_id,
            caster_name="Alex Thompson",
            caster_bio="Bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="alex.wav",
            language_code="en"
        )
        session.add(caster)
        await session.commit()

        caster_id = caster.caster_id

        # Delete the caster reference
        await session.delete(test_caster_ref)
        await session.commit()

        # Caster should still exist but caster_ref_id should be NULL
        result = await session.execute(
            select(Caster).where(Caster.caster_id == caster_id)
        )
        updated_caster = result.scalar_one_or_none()

        assert updated_caster is not None
        assert updated_caster.caster_ref_id is None
