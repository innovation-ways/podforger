"""
Unit tests for CasterRef model (DD-F004 Phase 1).

Tests caster reference templates with content area filtering.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_ref import CasterRef
from app.models.content_area import ContentArea
from tests.utils.factories import TestDataFactory


class TestCasterRefModel:
    """Test suite for CasterRef model"""

    @pytest.fixture
    async def test_content_area(self, db_session: AsyncSession):
        """Create a test content area"""
        content_area = ContentArea(
            name="Technology",
            slug="technology",
            description="Tech news and innovations",
            is_active=True
        )
        db_session.add(content_area)
        await db_session.commit()
        await db_session.refresh(content_area)
        return content_area

    @pytest.mark.asyncio
    async def test_create_caster_ref(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should create a new caster reference"""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Alex Thompson",
            caster_bio="Tech journalist with 10 years experience",
            personality_traits="Analytical, curious, enthusiastic",
            expertise_areas=["AI", "Software Engineering", "Startups"],
            voice_filename="alex_tech_voice.wav",
            language_code="en",
            is_active=True
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        assert caster_ref.caster_ref_id is not None
        assert caster_ref.content_area_slug == "technology"
        assert caster_ref.caster_name == "Alex Thompson"
        assert len(caster_ref.expertise_areas) == 3
        assert "AI" in caster_ref.expertise_areas

    @pytest.mark.asyncio
    async def test_avatar_binary_storage(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should store avatar image as binary data"""
        avatar_bytes = b"\x89PNG\r\n\x1a\n" + b"fake_png_data" * 100

        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Test Caster",
            caster_bio="Bio",
            voice_filename="test.wav",
            language_code="en",
            avatar=avatar_bytes,
            avatar_content_type="image/png"
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        assert caster_ref.avatar is not None
        assert caster_ref.avatar == avatar_bytes
        assert caster_ref.avatar_content_type == "image/png"
        assert len(caster_ref.avatar) > 100

    @pytest.mark.asyncio
    async def test_voice_sample_binary_storage(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should store voice sample as binary data"""
        voice_sample_bytes = b"fake_mp3_audio_data" * 500

        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Test Caster",
            caster_bio="Bio",
            voice_filename="test.wav",
            language_code="en",
            voice_sample=voice_sample_bytes,
            voice_sample_content_type="audio/mpeg"
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        assert caster_ref.voice_sample is not None
        assert caster_ref.voice_sample == voice_sample_bytes
        assert caster_ref.voice_sample_content_type == "audio/mpeg"

    @pytest.mark.asyncio
    async def test_unique_constraint_area_name(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should enforce unique constraint on (content_area_slug, caster_name)"""
        # Create first caster
        caster1 = CasterRef(
            content_area_slug="technology",
            caster_name="Alex Thompson",
            caster_bio="Bio 1",
            voice_filename="voice1.wav",
            language_code="en"
        )
        db_session.add(caster1)
        await db_session.commit()

        # Try to create duplicate
        caster2 = CasterRef(
            content_area_slug="technology",  # Same slug
            caster_name="Alex Thompson",  # Same name
            caster_bio="Bio 2",
            voice_filename="voice2.wav",
            language_code="en"
        )
        db_session.add(caster2)

        with pytest.raises(Exception):  # Should raise IntegrityError
            await db_session.flush()  # Use flush() to trigger constraint check

    @pytest.mark.asyncio
    async def test_foreign_key_to_content_area(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should enforce foreign key to content_areas table"""
        caster_ref = CasterRef(
            content_area_slug="nonexistent_slug",  # Invalid FK
            caster_name="Test Caster",
            caster_bio="Bio",
            voice_filename="test.wav",
            language_code="en"
        )
        db_session.add(caster_ref)

        with pytest.raises(Exception):  # Should raise IntegrityError
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_filter_by_content_area(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should filter casters by content area slug"""
        # Create casters for different areas
        caster1 = CasterRef(
            content_area_slug="technology",
            caster_name="Tech Caster",
            caster_bio="Bio",
            voice_filename="tech.wav",
            language_code="en"
        )
        db_session.add(caster1)
        await db_session.commit()

        # Query by content area
        result = await db_session.execute(
            select(CasterRef).where(
                CasterRef.content_area_slug == "technology",
                CasterRef.is_active == True
            )
        )
        casters = result.scalars().all()

        assert len(casters) >= 1
        assert all(c.content_area_slug == "technology" for c in casters)

    @pytest.mark.asyncio
    async def test_default_values(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should apply default values correctly"""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Test",
            caster_bio="Bio",
            voice_filename="test.wav"
        )
        db_session.add(caster_ref)
        await db_session.commit()
        await db_session.refresh(caster_ref)

        # Default: language_code = 'en'
        assert caster_ref.language_code == "en"
        # Default: is_active = True
        assert caster_ref.is_active is True
        # Timestamps should be set
        assert caster_ref.created_date is not None
        assert caster_ref.updated_date is not None

    @pytest.mark.asyncio
    async def test_cascade_delete_on_content_area(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should cascade delete when content area is deleted"""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Test Caster",
            caster_bio="Bio",
            voice_filename="test.wav",
            language_code="en"
        )
        db_session.add(caster_ref)
        await db_session.commit()

        caster_ref_id = caster_ref.caster_ref_id

        # Delete content area
        await db_session.delete(test_content_area)
        await db_session.commit()

        # Caster ref should also be deleted (CASCADE)
        result = await db_session.execute(
            select(CasterRef).where(CasterRef.caster_ref_id == caster_ref_id)
        )
        deleted_caster = result.scalar_one_or_none()

        assert deleted_caster is None

    @pytest.mark.asyncio
    async def test_repr_method(
        self, db_session: AsyncSession, test_content_area: ContentArea
    ):
        """Should have a readable string representation"""
        caster_ref = CasterRef(
            content_area_slug="technology",
            caster_name="Alex Thompson",
            caster_bio="Bio",
            voice_filename="alex.wav",
            language_code="en"
        )

        repr_str = repr(caster_ref)
        assert "CasterRef" in repr_str
        assert "Alex Thompson" in repr_str
        assert "technology" in repr_str
