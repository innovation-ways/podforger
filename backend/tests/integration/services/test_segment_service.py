"""
Tests for SegmentService (F058).

Tests segment audio streaming functionality.
"""

import pytest
from io import BytesIO
from PIL import Image
from tests.utils.factories import TestDataFactory


class TestF058SegmentAudioStreaming:
    """Test F058 segment audio streaming"""

    @pytest.fixture
    async def episode(self, db_session):
        """Create test episode using TestDataFactory"""
        factory = TestDataFactory()
        return await factory.create_episode(db_session)

    @pytest.fixture
    def audio_bytes(self):
        """Create fake audio bytes (using image as placeholder)"""
        img = Image.new('RGB', (100, 100), color='blue')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        return buffer.getvalue()

    @pytest.mark.asyncio
    async def test_get_segment_audio(self, db_session, episode, audio_bytes):
        """Should retrieve segment audio from file path"""
        from app.services.segment_service import SegmentService
        from app.models.episode import EpisodeSegment
        import os
        import tempfile

        # Create temp audio file
        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.mp3') as f:
            f.write(audio_bytes)
            temp_path = f.name

        try:
            # Create segment with audio file
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_order=1,
                segment_type="intro",
                script_text="Test intro",
                audio_file_path=temp_path,
                audio_duration_seconds=30
            )
            db_session.add(segment)
            await db_session.commit()
            await db_session.refresh(segment)

            service = SegmentService(db_session)

            # Get audio
            audio_data, content_type = await service.get_segment_audio(segment.segment_id)

            assert audio_data == audio_bytes
            assert content_type == "audio/mpeg"
        finally:
            # Cleanup
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_get_segment_audio_not_found(self, db_session):
        """Should raise error for non-existent segment"""
        from app.services.segment_service import SegmentService

        service = SegmentService(db_session)

        with pytest.raises(ValueError, match="Segment .* not found"):
            await service.get_segment_audio(999999)

    @pytest.mark.asyncio
    async def test_get_segment_audio_no_audio_file(self, db_session, episode):
        """Should raise error when segment has no audio file"""
        from app.services.segment_service import SegmentService
        from app.models.episode import EpisodeSegment

        # Create segment WITHOUT audio file
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_order=1,
            segment_type="intro",
            script_text="Test intro",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        db_session.add(segment)
        await db_session.commit()
        await db_session.refresh(segment)

        service = SegmentService(db_session)

        with pytest.raises(ValueError, match="No audio file"):
            await service.get_segment_audio(segment.segment_id)

    @pytest.mark.asyncio
    async def test_get_segment_audio_file_not_exists(self, db_session, episode):
        """Should raise error when audio file doesn't exist on disk"""
        from app.services.segment_service import SegmentService
        from app.models.episode import EpisodeSegment

        # Create segment with non-existent file path
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_order=1,
            segment_type="intro",
            script_text="Test intro",
            audio_file_path="/nonexistent/audio.mp3",
            audio_duration_seconds=30
        )
        db_session.add(segment)
        await db_session.commit()
        await db_session.refresh(segment)

        service = SegmentService(db_session)

        with pytest.raises(FileNotFoundError, match="Audio file not found"):
            await service.get_segment_audio(segment.segment_id)
