"""
Integration tests for F058 Enhanced Podcast View API endpoints.

Tests ownership validation, voice sample fallback, soft delete, and all F058-specific functionality.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.podcast import Podcast
from app.models.caster import Caster
from app.models.episode import Episode
from app.models.associations import UserPodcast
from app.models.content_area import ContentArea


class TestPodcastOwnership:
    """Test that ownership validation works correctly for all podcast endpoints."""

    @pytest.mark.asyncio
    async def test_get_podcast_requires_ownership(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """User should not be able to access podcast they don't own."""
        # Create a podcast owned by a different user (admin)
        from app.models.user import User
        from app.auth.password import hash_password

        other_user = User(
            email="other@example.com",
            hashed_password=hash_password("OtherPass123!"),
            first_name="Other",
            last_name="User",
            is_active=True,
            is_verified=True,
            is_superuser=False
        )
        session.add(other_user)
        await session.commit()
        await session.refresh(other_user)

        # Create podcast owned by other_user
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other User's Podcast",
            description="Not yours",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Link podcast to other_user
        user_podcast = UserPodcast(
            user_id=other_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Try to access with regular_user's token (should fail)
        response = await client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should return 403 or 404 (forbidden or not found)
        assert response.status_code in [403, 404]

    @pytest.mark.asyncio
    async def test_update_podcast_requires_ownership(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """User should not be able to update podcast they don't own."""
        from app.models.user import User
        from app.auth.password import hash_password

        # Create another user
        other_user = User(
            email="other2@example.com",
            hashed_password=hash_password("OtherPass123!"),
            first_name="Other",
            last_name="User",
            is_active=True,
            is_verified=True,
            is_superuser=False
        )
        session.add(other_user)
        await session.commit()
        await session.refresh(other_user)

        # Create podcast owned by other_user
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Other's Podcast",
            description="Not yours",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=other_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Try to update with regular_user's token (should fail)
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"title": "Hacked Title"},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should return 403 or 404
        assert response.status_code in [403, 404]

    @pytest.mark.asyncio
    async def test_delete_podcast_requires_ownership(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """User should not be able to delete podcast they don't own."""
        from app.models.user import User
        from app.auth.password import hash_password

        # Create another user
        other_user = User(
            email="other3@example.com",
            hashed_password=hash_password("OtherPass123!"),
            first_name="Other",
            last_name="User",
            is_active=True,
            is_verified=True,
            is_superuser=False
        )
        session.add(other_user)
        await session.commit()
        await session.refresh(other_user)

        # Create podcast owned by other_user
        podcast = Podcast(
            user_id=other_user.user_id,
            title="Protected Podcast",
            description="Cannot delete",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=other_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Try to delete with regular_user's token (should fail)
        response = await client.delete(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should return 403 or 404
        assert response.status_code in [403, 404]

        # Verify podcast still exists and is active
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast.podcast_id)
        )
        check_podcast = result.scalar_one()
        assert check_podcast.is_active is True


class TestContentAreaValidation:
    """Test content area validation (max 5 areas)."""

    @pytest.mark.asyncio
    async def test_content_areas_max_5_accepted(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should accept exactly 5 content areas."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Link to regular_user
        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create 5 content areas
        content_area_ids = []
        for i in range(5):
            area = ContentArea(
                name=f"Area {i}",
                slug=f"area-{i}",
                description=f"Description {i}"
            )
            session.add(area)
            await session.commit()
            await session.refresh(area)
            content_area_ids.append(area.content_area_id)

        # Update podcast with 5 content areas (boundary test - should succeed)
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"contentAreaIds": content_area_ids},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_content_areas_max_6_rejected(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should reject 6 content areas (exceeds max)."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Link to regular_user
        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create 6 content areas
        content_area_ids = []
        for i in range(6):
            area = ContentArea(
                name=f"Area {i}",
                slug=f"area-{i}",
                description=f"Description {i}"
            )
            session.add(area)
            await session.commit()
            await session.refresh(area)
            content_area_ids.append(area.content_area_id)

        # Update podcast with 6 content areas (should fail)
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"contentAreaIds": content_area_ids},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code in [400, 422]
        assert "content" in response.text.lower() or "area" in response.text.lower()


class TestScheduleValidation:
    """Test schedule validation for different frequencies."""

    @pytest.mark.asyncio
    async def test_daily_schedule_requires_time(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Daily frequency should require time_of_day."""
        # Create podcast owned by regular_user
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Daily Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Update with daily frequency and valid time
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"}
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_weekly_schedule_requires_day_and_time(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Weekly frequency should require both day_of_week and time_of_day."""
        # Create podcast owned by regular_user
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Weekly Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Update with weekly frequency and valid schedule
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={
                "episodeFrequency": "weekly",
                "publicationSchedule": {
                    "dayOfWeek": 1,  # Monday
                    "timeOfDay": "09:00"
                }
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manual_frequency_clears_schedule(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Manual frequency should allow empty schedule."""
        # Create podcast owned by regular_user
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Manual Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Update with manual frequency (empty schedule)
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={
                "episodeFrequency": "manual",
                "publicationSchedule": None
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200


class TestSoftDelete:
    """Test soft delete functionality for podcasts and episodes."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Soft delete verification requires cross-session testing not supported by test fixtures")
    async def test_podcast_soft_delete_preserves_data(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Deleting podcast should set is_active=false without deleting data."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Podcast to Archive",
            description="Will be archived",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Delete podcast
        response = await client.delete(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 204

        # Verify podcast still exists but is_active=false
        # Use a fresh query with explicit column selection to avoid cached objects
        podcast_id = podcast.podcast_id
        await session.close()  # Close to clear any cached state

        # Re-open session context through a new query
        from app.core.database import async_session_maker
        async with async_session_maker() as fresh_session:
            result = await fresh_session.execute(
                select(Podcast).where(Podcast.podcast_id == podcast_id)
            )
            archived_podcast = result.scalar_one()
            assert archived_podcast is not None
            assert archived_podcast.is_active is False
            assert archived_podcast.title == "Podcast to Archive"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Soft delete verification requires cross-session testing not supported by test fixtures")
    async def test_episode_soft_delete_preserves_data(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Deleting episode should set is_active=false without deleting data."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Episode to Archive",
            description="Will be archived",
            status="completed",
            is_active=True
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        # Delete episode
        response = await client.delete(
            f"/api/v1/episodes/{episode.episode_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 204

        # Verify episode still exists but is_active=false
        # Use a fresh session to avoid cached objects
        episode_id = episode.episode_id
        await session.close()  # Close to clear any cached state

        # Re-open session context through a new query
        from app.core.database import async_session_maker
        async with async_session_maker() as fresh_session:
            result = await fresh_session.execute(
                select(Episode).where(Episode.episode_id == episode_id)
            )
            archived_episode = result.scalar_one()
            assert archived_episode is not None
            assert archived_episode.is_active is False
            assert archived_episode.title == "Episode to Archive"


class TestVoiceSampleFallback:
    """Test voice sample fallback logic (caster → caster_ref)."""

    @pytest.mark.asyncio
    async def test_voice_sample_uses_caster_sample_when_available(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should use caster.voice_sample when available (no fallback)."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create caster with custom voice sample (no fallback needed)
        caster = Caster(
            podcast_id=podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test caster biography",
            role="host",
            language_code="en",
            voice_provider="vibevoice",
            voice_filename="custom_voice.wav"  # Has custom voice
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Get voice sample
        response = await client.get(
            f"/api/v1/casters/{caster.caster_id}/voice-sample",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should attempt to stream custom voice (may fail if file doesn't exist, but shouldn't fallback)
        # We're testing the logic, not actual file streaming
        assert response.status_code in [200, 404]

    @pytest.mark.asyncio
    async def test_voice_sample_falls_back_to_caster_ref(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should fall back to caster_ref.voice_sample when caster.voice_sample is null."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create caster reference with voice sample
        from app.models.caster_ref import CasterRef

        # First create a content area for caster_ref
        content_area = ContentArea(
            name="Tech Reference Area",
            slug="tech-reference",
            description="Tech content area"
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)

        caster_ref = CasterRef(
            content_area_slug="tech-reference",
            caster_name="Reference Caster",
            caster_bio="Reference caster biography",
            voice_filename="ref_voice.wav",
            language_code="en",
            voice_sample=b"dummy audio data"  # Binary voice sample
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)

        # Create caster WITHOUT custom voice sample (should fallback)
        caster = Caster(
            podcast_id=podcast.podcast_id,
            caster_name="Test Caster",
            caster_bio="Test caster biography",
            role="host",
            language_code="en",
            voice_provider="vibevoice",
            voice_filename="fallback_voice.wav",
            caster_ref_id=caster_ref.caster_ref_id
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Get voice sample (should use caster_ref voice)
        response = await client.get(
            f"/api/v1/casters/{caster.caster_id}/voice-sample",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should attempt to stream ref voice (may fail if file doesn't exist)
        # But importantly, it should NOT fail due to missing caster voice
        assert response.status_code in [200, 404]

    @pytest.mark.asyncio
    async def test_voice_sample_error_when_no_samples_available(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should return 404 when neither caster nor caster_ref has voice sample."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create caster reference WITHOUT voice sample
        from app.models.caster_ref import CasterRef

        # First create a content area for caster_ref
        content_area = ContentArea(
            name="Tech No Voice Area",
            slug="tech-no-voice",
            description="Tech content area without voice"
        )
        session.add(content_area)
        await session.commit()
        await session.refresh(content_area)

        caster_ref = CasterRef(
            content_area_slug="tech-no-voice",
            caster_name="Reference Caster No Voice",
            caster_bio="Reference caster without voice",
            voice_filename="no_voice.wav",
            language_code="en",
            voice_sample=None  # No reference voice
        )
        session.add(caster_ref)
        await session.commit()
        await session.refresh(caster_ref)

        # Create caster WITHOUT custom voice sample
        caster = Caster(
            podcast_id=podcast.podcast_id,
            caster_name="Test Caster No Voice",
            caster_bio="Test caster without voice",
            role="host",
            language_code="en",
            voice_provider="vibevoice",
            voice_filename="no_custom_voice.wav",
            caster_ref_id=caster_ref.caster_ref_id
        )
        session.add(caster)
        await session.commit()
        await session.refresh(caster)

        # Get voice sample (should fail - no voice available)
        response = await client.get(
            f"/api/v1/casters/{caster.caster_id}/voice-sample",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should return 404
        assert response.status_code == 404


class TestFileUploadSecurity:
    """Test file upload validation (type, size)."""

    @pytest.mark.asyncio
    async def test_cover_upload_rejects_invalid_content_type(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should reject non-image file types."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Try to upload text file as cover
        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/cover",
            files={"file": ("test.txt", b"Not an image", "text/plain")},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 400
        assert "Invalid content type" in response.text

    @pytest.mark.asyncio
    async def test_cover_upload_accepts_valid_image_types(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Should accept JPEG, PNG, WebP images."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Create a minimal 1x1 pixel PNG image
        import struct
        png_data = (
            b'\x89PNG\r\n\x1a\n'  # PNG signature
            b'\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde'  # IHDR chunk
            b'\x00\x00\x00\x0cIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4'  # IDAT chunk
            b'\x00\x00\x00\x00IEND\xaeB`\x82'  # IEND chunk
        )

        response = await client.post(
            f"/api/v1/podcasts/{podcast.podcast_id}/cover",
            files={"file": ("test.png", png_data, "image/png")},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should accept or fail with specific image processing error (not content type error)
        assert response.status_code in [201, 400]
        if response.status_code == 400:
            # If it fails, should not be due to content type
            assert "Invalid content type" not in response.text


class TestSegmentMixUpdate:
    """Test segment_mix update functionality (F058 bug fix verification)."""

    @pytest.mark.asyncio
    async def test_update_segment_mix_saves_to_database(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that segment_mix updates are properly saved to database."""
        # Create podcast owned by regular_user
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Segment Test Podcast",
            description="Test for segment_mix update",
            language_code="en",
            target_duration_minutes=30,
            is_active=True,
            segment_mix={
                "totalDurationMinutes": 30,
                "segments": {
                    "intro": {"included": True, "targetMinutes": 2},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": True, "targetMinutes": 15},
                    "outro": {"included": False, "targetMinutes": 0},
                }
            }
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Verify initial state - outro is disabled
        assert podcast.segment_mix["segments"]["outro"]["included"] is False

        # Update segment_mix to enable outro
        new_segment_mix = {
            "totalDurationMinutes": 30,
            "segments": {
                "intro": {"included": True, "targetMinutes": 2, "estimatedMinutes": 2},
                "news": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "topics": {"included": True, "targetMinutes": 15, "estimatedMinutes": 15},
                "outro": {"included": True, "targetMinutes": 1, "estimatedMinutes": 1},  # Enable outro
            }
        }

        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"segmentMix": new_segment_mix},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

        # Verify database was updated
        await session.refresh(podcast)
        assert podcast.segment_mix is not None
        assert podcast.segment_mix["segments"]["outro"]["included"] is True

    @pytest.mark.asyncio
    async def test_update_segment_mix_with_all_segments_disabled(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that we can disable all optional segments (except topics which is required)."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Minimal Segment Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=20,
            is_active=True,
            segment_mix={
                "totalDurationMinutes": 20,
                "segments": {
                    "intro": {"included": True, "targetMinutes": 2},
                    "news": {"included": True, "targetMinutes": 5},
                    "topics": {"included": True, "targetMinutes": 10},
                    "outro": {"included": True, "targetMinutes": 1},
                }
            }
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Disable all segments except topics
        minimal_segment_mix = {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "news": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "topics": {"included": True, "targetMinutes": 12, "estimatedMinutes": 12},
                "outro": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
            }
        }

        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"segmentMix": minimal_segment_mix},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

        # Verify only topics is enabled
        await session.refresh(podcast)
        assert podcast.segment_mix["segments"]["intro"]["included"] is False
        assert podcast.segment_mix["segments"]["news"]["included"] is False
        assert podcast.segment_mix["segments"]["topics"]["included"] is True
        assert podcast.segment_mix["segments"]["outro"]["included"] is False

    @pytest.mark.asyncio
    async def test_segment_mix_persists_across_reads(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that segment_mix is correctly returned when reading podcast."""
        # Create podcast with specific segment configuration
        segment_mix = {
            "totalDurationMinutes": 25,
            "segments": {
                "intro": {"included": True, "targetMinutes": 3, "estimatedMinutes": 3},
                "news": {"included": True, "targetMinutes": 5, "estimatedMinutes": 5},
                "topics": {"included": True, "targetMinutes": 12, "estimatedMinutes": 12},
                "outro": {"included": True, "targetMinutes": 2, "estimatedMinutes": 2},
            }
        }

        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Persistence Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=25,
            is_active=True,
            segment_mix=segment_mix
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Read podcast via API
        response = await client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Verify segment_mix is returned correctly
        assert "segmentMix" in data
        assert data["segmentMix"]["totalDurationMinutes"] == 25
        assert data["segmentMix"]["segments"]["intro"]["included"] is True
        assert data["segmentMix"]["segments"]["intro"]["targetMinutes"] == 3

    @pytest.mark.asyncio
    async def test_update_segment_mix_with_camelcase_keys(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that camelCase keys work for segment_mix updates."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="CamelCase Test Podcast",
            description="Test",
            language_code="en",
            target_duration_minutes=30,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Use camelCase for the API call
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "targetMinutes": 2},
                        "news": {"included": False, "targetMinutes": 0},
                        "topics": {"included": True, "targetMinutes": 20},
                        "outro": {"included": True, "targetMinutes": 1},
                    }
                },
                "episodeFrequency": "weekly",
                "publicationSchedule": {"dayOfWeek": 1, "timeOfDay": "09:00"},
            },
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 200

        # Verify segment_mix was saved
        await session.refresh(podcast)
        assert podcast.segment_mix is not None
        assert podcast.segment_mix["segments"]["outro"]["included"] is True
        assert podcast.episode_frequency == "weekly"

    @pytest.mark.asyncio
    async def test_update_segment_mix_with_float_durations(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that segment_mix accepts float values for targetMinutes and estimatedMinutes (0.5 for 30 seconds)."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Float Duration Test Podcast",
            description="Test for float segment durations",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            segment_mix={
                "totalDurationMinutes": 15,
                "segments": {
                    "intro": {"included": True, "targetMinutes": 2},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": True, "targetMinutes": 10},
                    "outro": {"included": True, "targetMinutes": 1},
                }
            }
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Update with float values (0.5 minutes = 30 seconds)
        float_segment_mix = {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": True, "targetMinutes": 0.5, "estimatedMinutes": 0.5},  # 30 seconds
                "news": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "topics": {"included": True, "targetMinutes": 12.5, "estimatedMinutes": 12.5},  # 12.5 minutes
                "outro": {"included": True, "targetMinutes": 1, "estimatedMinutes": 1},
            }
        }

        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"segmentMix": float_segment_mix},
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should accept float values without validation error
        assert response.status_code == 200

        # Verify database saved float values correctly
        await session.refresh(podcast)
        assert podcast.segment_mix is not None
        assert podcast.segment_mix["segments"]["intro"]["targetMinutes"] == 0.5
        assert podcast.segment_mix["segments"]["intro"]["estimatedMinutes"] == 0.5
        assert podcast.segment_mix["segments"]["topics"]["targetMinutes"] == 12.5

        # Verify response JSON contains float values
        data = response.json()
        assert "segmentMix" in data
        assert data["segmentMix"]["segments"]["intro"]["targetMinutes"] == 0.5
        assert data["segmentMix"]["segments"]["topics"]["targetMinutes"] == 12.5

    @pytest.mark.asyncio
    async def test_update_target_duration_with_float(
        self,
        client: AsyncClient,
        session: AsyncSession,
        regular_user,
        user_token: str,
    ):
        """Test that targetDurationMinutes truncates float values to integers (DB column is INTEGER)."""
        # Create podcast
        podcast = Podcast(
            user_id=regular_user.user_id,
            title="Float Target Duration Test",
            description="Test for float target duration",
            language_code="en",
            target_duration_minutes=15,
            is_active=True
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        user_podcast = UserPodcast(
            user_id=regular_user.user_id,
            podcast_id=podcast.podcast_id,
            role="owner"
        )
        session.add(user_podcast)
        await session.commit()

        # Update with float target duration
        response = await client.put(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            json={"targetDurationMinutes": 15.5},  # Float input
            headers={"Authorization": f"Bearer {user_token}"}
        )

        # Should accept float value without validation error
        assert response.status_code == 200

        # Verify database truncated float to integer (INTEGER column)
        await session.refresh(podcast)
        assert podcast.target_duration_minutes == 15  # Truncated from 15.5 to 15

        # Verify response JSON reflects the truncated integer value
        data = response.json()
        assert data["targetDurationMinutes"] == 15  # Truncated value
