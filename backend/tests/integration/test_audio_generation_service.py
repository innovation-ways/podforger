"""
Unit tests for Audio Generation Service
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.audio_generation_service import AudioGenerationService
from app.models.episode import EpisodeSegment, Episode
from app.models.caster import Caster
from app.models.podcast import Podcast


@pytest.fixture
def mock_db_session():
    """Mock database session"""
    session = AsyncMock(spec=AsyncSession)
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.get = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def mock_tts_client():
    """Mock VibeVoice TTS client"""
    client = AsyncMock()
    client.generate_audio = AsyncMock(return_value=b"test audio data")
    return client


@pytest.fixture
def mock_storage_service():
    """Mock audio storage service"""
    storage = AsyncMock()
    storage.upload_audio = AsyncMock(return_value="s3://bucket/test.wav")
    storage.get_audio_duration = AsyncMock(return_value=120)
    storage.file_exists = Mock(return_value=False)
    return storage


@pytest.fixture
def sample_segment():
    """Sample episode segment"""
    segment = Mock(spec=EpisodeSegment)
    segment.segment_id = 1
    segment.episode_id = 100
    segment.script_text = "Speaker 1: Hello everyone!"
    segment.participating_casters = [1]
    segment.status = "pending"
    segment.audio_file_path = None
    segment.audio_duration_seconds = None
    segment.error_message = None
    return segment


@pytest.fixture
def sample_caster():
    """Sample caster"""
    caster = Mock(spec=Caster)
    caster.caster_id = 1
    caster.caster_name = "Alex"
    caster.voice_filename = "/voices/alex.wav"
    caster.language_code = "en"
    return caster


class TestAudioGenerationService:
    """Unit tests for Audio Generation Service"""

    @pytest.mark.asyncio
    async def test_generate_segment_audio_success(
        self,
        mock_db_session,
        mock_tts_client,
        mock_storage_service,
        sample_segment,
        sample_caster,
    ):
        """Test successful audio generation for single segment"""
        # Setup
        service = AudioGenerationService(
            mock_db_session,
            tts_client=mock_tts_client,
            storage_service=mock_storage_service,
        )

        mock_db_session.get.side_effect = [sample_segment, sample_caster]

        # Execute
        s3_uri = await service.generate_segment_audio(segment_id=1)

        # Verify
        assert s3_uri == "s3://bucket/test.wav"
        assert sample_segment.status == "completed"
        assert sample_segment.audio_file_path == "s3://bucket/test.wav"
        assert sample_segment.audio_duration_seconds == 120
        mock_db_session.commit.assert_called()

    @pytest.mark.asyncio
    async def test_generate_segment_audio_not_found(self, mock_db_session, mock_storage_service):
        """Test error when segment not found"""
        service = AudioGenerationService(mock_db_session, storage_service=mock_storage_service)
        mock_db_session.get.return_value = None

        with pytest.raises(ValueError, match="Segment 999 not found"):
            await service.generate_segment_audio(segment_id=999)

    @pytest.mark.asyncio
    async def test_generate_segment_audio_no_script(
        self,
        mock_db_session,
        sample_segment,
        mock_storage_service,
    ):
        """Test error when segment has no script"""
        sample_segment.script_text = None
        mock_db_session.get.return_value = sample_segment

        service = AudioGenerationService(mock_db_session, storage_service=mock_storage_service)

        with pytest.raises(ValueError, match="has no script text"):
            await service.generate_segment_audio(segment_id=1)

    @pytest.mark.asyncio
    async def test_generate_segment_audio_failure_updates_status(
        self,
        mock_db_session,
        mock_tts_client,
        mock_storage_service,
        sample_segment,
        sample_caster,
    ):
        """Test segment status updated to failed on error"""
        service = AudioGenerationService(
            mock_db_session,
            tts_client=mock_tts_client,
            storage_service=mock_storage_service,
        )

        mock_db_session.get.side_effect = [sample_segment, sample_caster]
        mock_tts_client.generate_audio.side_effect = Exception("TTS failed")

        with pytest.raises(RuntimeError, match="Audio generation failed"):
            await service.generate_segment_audio(segment_id=1)

        assert sample_segment.status == "failed"
        assert "TTS failed" in sample_segment.error_message

    @pytest.mark.asyncio
    async def test_parse_multi_speaker_script(self, mock_db_session, mock_storage_service):
        """Test multi-speaker script parsing"""
        service = AudioGenerationService(mock_db_session, storage_service=mock_storage_service)

        script = """
        Speaker1: Hello and welcome!
        Speaker2: Thanks for having me.
        Speaker1: Let's get started.
        """

        caster_scripts = await service._parse_multi_speaker_script(
            script,
            participating_casters=[10, 20],
        )

        assert 10 in caster_scripts
        assert 20 in caster_scripts
        assert "Hello and welcome!" in caster_scripts[10]
        assert "Let's get started." in caster_scripts[10]
        assert "Thanks for having me." in caster_scripts[20]

    @pytest.mark.asyncio
    async def test_parse_script_single_caster(self, mock_db_session, mock_storage_service):
        """Test script parsing with single caster"""
        service = AudioGenerationService(mock_db_session, storage_service=mock_storage_service)

        script = "Welcome to the podcast. Today we discuss important topics."

        caster_scripts = await service._parse_multi_speaker_script(
            script,
            participating_casters=[5],
        )

        assert 5 in caster_scripts
        assert "Welcome to the podcast" in caster_scripts[5]

    @pytest.mark.asyncio
    async def test_generate_all_segments_success(
        self,
        mock_db_session,
        mock_tts_client,
        mock_storage_service,
    ):
        """Test generating audio for all episode segments"""
        # Create mock segments with proper attribute configuration
        segment1 = Mock(spec=EpisodeSegment)
        segment1.configure_mock(
            segment_id=1,
            episode_id=100,
            script_text="Speaker1: Hello",
            participating_casters=[1],
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            error_message=None,
        )

        segment2 = Mock(spec=EpisodeSegment)
        segment2.configure_mock(
            segment_id=2,
            episode_id=100,
            script_text="Speaker1: Goodbye",
            participating_casters=[1],
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            error_message=None,
        )

        # Mock database response
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = [segment1, segment2]
        mock_db_session.execute.return_value = mock_result

        # Mock episode
        episode = Mock(spec=Episode)
        episode.configure_mock(
            episode_id=100,
            podcast_id=1,
            episode_number=1,
            created_date="2025-01-01",
            status="generating_audio",
        )

        # Mock podcast
        podcast = Mock(spec=Podcast)
        podcast.configure_mock(podcast_id=1)

        # Mock caster
        caster = Mock(spec=Caster)
        caster.configure_mock(
            caster_id=1,
            voice_filename="/voices/test.wav",
            language_code="en",
        )

        # Setup side_effect for db.get calls in order:
        # 1. segment1 (in generate_segment_audio_async)
        # 2. caster for segment1
        # 3. episode for segment1
        # 4. podcast for segment1
        # 5. segment2 (in generate_segment_audio_async)
        # 6. caster for segment2
        # 7. episode for segment2
        # 8. podcast for segment2
        mock_db_session.get.side_effect = [
            segment1,
            caster,
            episode,
            podcast,
            segment2,
            caster,
            episode,
            podcast,
            episode,  # Final episode status update
        ]

        # Mock TTS client to return a job ID and complete
        mock_tts_client.submit_tts_job = AsyncMock(return_value="job-123")
        mock_tts_client.wait_for_tts_job_completion = AsyncMock(return_value="/output/test.wav")

        # Create service
        service = AudioGenerationService(
            mock_db_session,
            tts_client=mock_tts_client,
            storage_service=mock_storage_service,
        )

        # Execute
        s3_uris = await service.generate_all_segments(episode_id=100)

        # Verify
        assert len(s3_uris) == 2
        assert all(uri == "s3://bucket/test.wav" for uri in s3_uris)

    @pytest.mark.asyncio
    async def test_generate_all_segments_no_segments(self, mock_db_session, mock_storage_service):
        """Test episode with no segments"""
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        service = AudioGenerationService(mock_db_session, storage_service=mock_storage_service)

        s3_uris = await service.generate_all_segments(episode_id=100)

        assert s3_uris == []


# NOTE: Mutagen dependency tests are in unit tests:
# tests/unit/services/test_audio_generation_service.py::TestMutagenDependency
# tests/unit/services/test_audio_generation_service.py::TestMP3DurationExtraction
#
# This file is in collect_ignore (integration/conftest.py) due to mock issues,
# so unit tests are the appropriate location for dependency validation.
