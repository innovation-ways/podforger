"""
Unit tests for Podcast model updates (DD-F004 Phase 1).

Tests new fields: is_public and user_id NOT NULL constraint.
"""
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.podcast import Podcast
from app.models.user import User


class TestPodcastModelUpdates:
    """Test suite for Podcast model DD-F004 updates"""

    @pytest.fixture
    async def test_user(self, db_session: AsyncSession):
        """Create a test user"""
        user = User(
            email="test@example.com",
            hashed_password="hashed_password",
            first_name="Test",
            last_name="User",
            is_active=True
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return user

    @pytest.mark.asyncio
    async def test_user_id_required(self, db_session: AsyncSession):
        """Should require user_id (NOT NULL constraint)"""
        podcast = Podcast(
            user_id=None,  # Should fail
            title="Test Podcast",
            language_code="en"
        )
        db_session.add(podcast)

        with pytest.raises(Exception):  # Should raise IntegrityError
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_is_public_field_exists(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should have is_public field with default False"""
        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        # is_public should exist and default to False
        assert hasattr(podcast, 'is_public')
        assert podcast.is_public is False

    @pytest.mark.asyncio
    async def test_is_public_can_be_set_true(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should be able to set is_public to True"""
        podcast = Podcast(
            user_id=test_user.user_id,
            title="Public Podcast",
            language_code="en",
            is_public=True
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        assert podcast.is_public is True

    @pytest.mark.asyncio
    async def test_query_by_is_public(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should be able to filter podcasts by is_public"""
        # Create public podcast
        podcast1 = Podcast(
            user_id=test_user.user_id,
            title="Public Podcast",
            language_code="en",
            is_public=True
        )
        # Create private podcast
        podcast2 = Podcast(
            user_id=test_user.user_id,
            title="Private Podcast",
            language_code="en",
            is_public=False
        )
        db_session.add(podcast1)
        db_session.add(podcast2)
        await db_session.commit()

        # Query public podcasts
        result = await db_session.execute(
            select(Podcast).where(Podcast.is_public == True)
        )
        public_podcasts = result.scalars().all()

        assert len(public_podcasts) >= 1
        assert all(p.is_public is True for p in public_podcasts)

    @pytest.mark.asyncio
    async def test_segment_mix_jsonb_storage(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should store segment_mix as JSONB"""
        segment_mix = {
            "totalDurationMinutes": 30,
            "segments": {
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 12},
                "intermission": {"included": True, "estimatedMinutes": 1},
                "topics": {"included": True, "targetMinutes": 14},
                "outro": {"included": True, "estimatedMinutes": 1}
            }
        }

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en",
            segment_mix=segment_mix
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        assert podcast.segment_mix is not None
        assert podcast.segment_mix["totalDurationMinutes"] == 30
        assert podcast.segment_mix["segments"]["news"]["targetMinutes"] == 12

    @pytest.mark.asyncio
    async def test_publication_schedule_jsonb_storage(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should store publication_schedule as JSONB"""
        publication_schedule = {
            "timeOfDay": "09:00",
            "dayOfWeek": 1  # Monday (ISO 8601)
        }

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en",
            episode_frequency="weekly",
            publication_schedule=publication_schedule
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        assert podcast.publication_schedule is not None
        assert podcast.publication_schedule["timeOfDay"] == "09:00"
        assert podcast.publication_schedule["dayOfWeek"] == 1

    @pytest.mark.asyncio
    async def test_cover_image_binary_storage(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should store cover image as binary data"""
        image_bytes = b"\x89PNG\r\n\x1a\n" + b"fake_image_data" * 1000

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en",
            cover_image=image_bytes,
            cover_image_content_type="image/png"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        assert podcast.cover_image is not None
        assert podcast.cover_image == image_bytes
        assert podcast.cover_image_content_type == "image/png"

    @pytest.mark.asyncio
    async def test_status_and_archived_at(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should handle status and archived_at fields"""
        podcast = Podcast(
            user_id=test_user.user_id,
            title="Test Podcast",
            language_code="en",
            status="active"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        assert podcast.status == "active"
        assert podcast.archived_at is None

    @pytest.mark.asyncio
    async def test_episode_frequency_values(
        self, db_session: AsyncSession, test_user: User
    ):
        """Should accept various episode frequency values"""
        frequencies = ["daily", "weekly", "weekly_custom", "monthly", "manual"]

        for freq in frequencies:
            podcast = Podcast(
                user_id=test_user.user_id,
                title=f"Test Podcast {freq}",
                language_code="en",
                episode_frequency=freq
            )
            db_session.add(podcast)

        await db_session.commit()

        # Verify all created
        result = await db_session.execute(
            select(Podcast).where(Podcast.user_id == test_user.user_id)
        )
        podcasts = result.scalars().all()

        assert len(podcasts) >= len(frequencies)
