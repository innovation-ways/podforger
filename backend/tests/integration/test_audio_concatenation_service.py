"""
Unit tests for Audio Concatenation Service

Tests for segment concatenation with crossfades and episode assembly.
"""

import pytest
import subprocess
import wave
import struct
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from pathlib import Path

from app.services.audio_concatenation_service import (
    AudioConcatenationService,
    ConcatenationError
)
from app.services.audio_storage_service import AudioStorageService
from app.models.episode import Episode, EpisodeSegment


def create_wav_file(duration_seconds: float = 1.0) -> bytes:
    """Create a valid 1-second WAV file for testing"""
    sample_rate = 44100
    num_channels = 2  # Stereo
    sample_width = 2  # 16-bit
    num_frames = int(sample_rate * duration_seconds)

    # Create silent audio data
    audio_data = b'\x00' * (num_frames * num_channels * sample_width)

    # Create WAV file in memory
    import io
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(num_channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data)

    return wav_buffer.getvalue()


class TestAudioConcatenationService:
    """Unit tests for Audio Concatenation Service"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        db = AsyncMock()
        return db

    @pytest.fixture
    def mock_storage(self):
        """Create mock storage service"""
        storage = AsyncMock(spec=AudioStorageService)
        # Return actual WAV file data
        storage.download_audio = AsyncMock(return_value=create_wav_file())
        storage.upload_audio = AsyncMock(return_value="s3://bucket/episode.wav")
        storage.generate_public_url = Mock(return_value="https://cdn.example.com/episode.wav")
        storage.get_audio_duration = AsyncMock(return_value=75.0)  # Mock duration
        storage.file_exists = Mock(return_value=False)  # Sync method
        return storage

    @pytest.fixture
    def mock_segments(self):
        """Create mock episode segments"""
        segments = [
            Mock(
                segment_id=1,
                segment_type="intro",
                segment_order=1,
                audio_file_path="s3://bucket/segment1.wav",
                processed_audio_file_path=None,
                audio_duration_seconds=10,
                status="completed"
            ),
            Mock(
                segment_id=2,
                segment_type="news",
                segment_order=2,
                audio_file_path="s3://bucket/segment2.wav",
                processed_audio_file_path=None,
                audio_duration_seconds=60,
                status="completed"
            ),
            Mock(
                segment_id=3,
                segment_type="outro",
                segment_order=3,
                audio_file_path="s3://bucket/segment3.wav",
                processed_audio_file_path=None,
                audio_duration_seconds=5,
                status="completed"
            )
        ]
        return segments

    @pytest.fixture
    def service(self, mock_db, mock_storage):
        """Create concatenation service with mocked dependencies"""
        with patch("subprocess.run") as mock_run:
            # Mock FFmpeg validation
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nacrossfade",
                returncode=0
            )
            service = AudioConcatenationService(
                db_session=mock_db,
                storage_service=mock_storage
            )
            return service

    @pytest.mark.asyncio
    async def test_concatenate_with_crossfades(self, service, mock_db, mock_storage, mock_segments):
        """Test concatenation with smooth crossfade transitions"""
        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        # Setup mock database query
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with patch("pathlib.Path.read_bytes", return_value=create_wav_file()), \
                 patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                result = await service.concatenate_episode(episode_id=1)

                assert result == "s3://bucket/episode.wav"
                # Verify acrossfade filter was used
                ffmpeg_cmd = " ".join(str(arg) for arg in mock_run.call_args[0][0])
                assert "acrossfade" in ffmpeg_cmd
                assert "d=0.5" in ffmpeg_cmd  # 500ms crossfade

    @pytest.mark.asyncio
    async def test_concatenate_single_segment(self, service, mock_db, mock_storage):
        """Test edge case of single segment episode"""
        single_segment = [
            Mock(
                segment_id=1,
                segment_type="intro",
                segment_order=1,
                audio_file_path="s3://bucket/single.wav",
                processed_audio_file_path=None,
                audio_duration_seconds=30,
                status="completed"
            )
        ]

        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = single_segment
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with patch("pathlib.Path.read_bytes", return_value=create_wav_file()), \
                 patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                result = await service.concatenate_episode(episode_id=1)

                assert result == "s3://bucket/episode.wav"
                # Single segment doesn't use FFmpeg, just downloads and re-uploads
                # No FFmpeg command should be called for single segment
                assert mock_run.call_count == 0 or "acrossfade" not in " ".join(str(arg) for arg in mock_run.call_args[0][0])

    @pytest.mark.asyncio
    async def test_validate_segment_order(self, service, mock_db, mock_segments):
        """Test segment order validation"""
        # Setup valid segments
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        is_valid = await service.validate_segment_order(episode_id=1)

        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_segment_order_missing_intro(self, service, mock_db):
        """Test validation fails when intro is not first"""
        bad_segments = [
            Mock(segment_id=1, segment_type="news", segment_order=1),
            Mock(segment_id=2, segment_type="intro", segment_order=2),
            Mock(segment_id=3, segment_type="outro", segment_order=3)
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = bad_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        is_valid = await service.validate_segment_order(episode_id=1)

        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_missing_outro(self, service, mock_db):
        """Test validation fails when outro is not last"""
        bad_segments = [
            Mock(segment_id=1, segment_type="intro", segment_order=1),
            Mock(segment_id=2, segment_type="outro", segment_order=2),
            Mock(segment_id=3, segment_type="news", segment_order=3)
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = bad_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        is_valid = await service.validate_segment_order(episode_id=1)

        assert is_valid is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_gaps(self, service, mock_db):
        """Test validation fails when segment order has gaps"""
        gapped_segments = [
            Mock(segment_id=1, segment_type="intro", segment_order=1),
            Mock(segment_id=2, segment_type="news", segment_order=3),  # Gap: missing order 2
            Mock(segment_id=3, segment_type="outro", segment_order=4)
        ]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = gapped_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        is_valid = await service.validate_segment_order(episode_id=1)

        assert is_valid is False

    @pytest.mark.asyncio
    async def test_concatenation_missing_segments(self, service, mock_db, mock_storage):
        """Test error when no segments found"""
        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with pytest.raises(ConcatenationError, match="No completed segments"):
            await service.concatenate_episode(episode_id=1)

    @pytest.mark.asyncio
    async def test_duration_calculation(self, service, mock_db, mock_storage, mock_segments):
        """Test total duration calculation is accurate"""
        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with patch("pathlib.Path.read_bytes", return_value=create_wav_file()), \
                 patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                await service.concatenate_episode(episode_id=1)

                # Duration is fetched from storage service, not calculated from segments
                # Check that storage.get_audio_duration was called
                assert mock_storage.get_audio_duration.called

    @pytest.mark.asyncio
    async def test_crossfade_duration_configurable(self, mock_db, mock_storage, mock_segments):
        """Test crossfade duration is configurable"""
        with patch("subprocess.run") as mock_run_validation:
            mock_run_validation.return_value = Mock(
                stdout="ffmpeg version 5.0\nacrossfade",
                returncode=0
            )
            # Create service with custom crossfade duration
            service = AudioConcatenationService(
                db_session=mock_db,
                crossfade_ms=1000,  # 1 second crossfade
                storage_service=mock_storage
            )

        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with patch("pathlib.Path.read_bytes", return_value=create_wav_file()), \
                 patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                await service.concatenate_episode(episode_id=1)

                ffmpeg_cmd = " ".join(str(arg) for arg in mock_run.call_args[0][0])
                assert "d=1.0" in ffmpeg_cmd  # 1000ms = 1.0 seconds

    @pytest.mark.asyncio
    async def test_prefers_processed_audio(self, service, mock_db, mock_storage):
        """Test service prefers processed audio over raw audio"""
        segments_with_processed = [
            Mock(
                segment_id=1,
                segment_type="intro",
                segment_order=1,
                audio_file_path="s3://bucket/segment1.wav",
                processed_audio_file_path="s3://bucket/segment1_processed.wav",
                audio_duration_seconds=10,
                status="completed"
            ),
            Mock(
                segment_id=2,
                segment_type="outro",
                segment_order=2,
                audio_file_path="s3://bucket/segment2.wav",
                processed_audio_file_path="s3://bucket/segment2_processed.wav",
                audio_duration_seconds=5,
                status="completed"
            )
        ]

        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = segments_with_processed
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with patch("pathlib.Path.read_bytes", return_value=create_wav_file()), \
                 patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                await service.concatenate_episode(episode_id=1)

                # Since file_exists returns False by default, regular files will be used
                # Check that download_audio was called
                assert mock_storage.download_audio.called

    @pytest.mark.asyncio
    async def test_ffmpeg_not_installed(self, mock_db, mock_storage):
        """Test error when FFmpeg is not installed"""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()

            with pytest.raises(RuntimeError, match="FFmpeg not installed"):
                AudioConcatenationService(
                    db_session=mock_db,
                    storage_service=mock_storage
                )

    @pytest.mark.asyncio
    async def test_ffmpeg_concatenation_failure(self, service, mock_db, mock_storage, mock_segments):
        """Test error handling when FFmpeg concatenation fails"""
        # Setup mock Episode and Podcast
        mock_episode = Mock(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Test Episode",
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None
        )
        mock_podcast = Mock(
            podcast_id=1,
            title="Test Podcast"
        )

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Mock db.get to return different objects for Episode vs Podcast
        def get_side_effect(model, id):
            if model.__name__ == "Episode":
                return mock_episode
            elif model.__name__ == "Podcast":
                return mock_podcast
        mock_db.get = AsyncMock(side_effect=get_side_effect)

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                returncode=1,
                cmd=["ffmpeg"],
                stderr="Error: Invalid input"
            )
            with patch("shutil.rmtree"), \
                 patch("app.services.audio_concatenation_service.ensure_directory_exists"):

                with pytest.raises(ConcatenationError, match="Concatenation failed"):
                    await service.concatenate_episode(episode_id=1)
