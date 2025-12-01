"""
Unit tests for AudioConcatenationService.

Tests audio concatenation with FFmpeg crossfade transitions.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path


class TestAudioConcatenationServiceInit:
    """Tests for AudioConcatenationService initialization."""

    def test_init_with_default_crossfade(self):
        """
        GIVEN a valid database session
        WHEN AudioConcatenationService is initialized without crossfade_ms
        THEN default crossfade of 500ms is used
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            # Mock FFmpeg version check
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            assert service.crossfade_ms == 500

    def test_init_with_custom_crossfade(self):
        """
        GIVEN a valid database session
        WHEN AudioConcatenationService is initialized with custom crossfade_ms
        THEN custom crossfade is used
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                crossfade_ms=1000,
                storage_service=mock_storage,
            )

            assert service.crossfade_ms == 1000

    def test_init_without_ffmpeg_raises_error(self):
        """
        GIVEN FFmpeg is not installed
        WHEN AudioConcatenationService is initialized
        THEN raises RuntimeError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()

            with pytest.raises(RuntimeError, match="FFmpeg not installed"):
                AudioConcatenationService(
                    db_session=mock_session,
                    storage_service=mock_storage,
                )

    def test_init_without_acrossfade_filter_raises_error(self):
        """
        GIVEN FFmpeg is installed but missing acrossfade filter
        WHEN AudioConcatenationService is initialized
        THEN raises RuntimeError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            # First call: version check succeeds
            # Second call: filters check - no acrossfade
            mock_run.side_effect = [
                MagicMock(stdout="ffmpeg version 5.0", returncode=0),
                MagicMock(stdout="some_other_filter", returncode=0),
            ]
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()

            with pytest.raises(RuntimeError, match="acrossfade"):
                AudioConcatenationService(
                    db_session=mock_session,
                    storage_service=mock_storage,
                )


class TestNormalizeUri:
    """Tests for _normalize_uri method."""

    def test_normalize_uri_file_uri_unchanged(self):
        """
        GIVEN a file:// URI
        WHEN _normalize_uri is called
        THEN returns URI unchanged
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()
            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = service._normalize_uri("file:///output/test.wav")
            assert result == "file:///output/test.wav"

    def test_normalize_uri_s3_uri_unchanged(self):
        """
        GIVEN an s3:// URI
        WHEN _normalize_uri is called
        THEN returns URI unchanged
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()
            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = service._normalize_uri("s3://bucket/key")
            assert result == "s3://bucket/key"

    def test_normalize_uri_raw_path_with_local_storage(self):
        """
        GIVEN a raw path and LocalAudioStorageService
        WHEN _normalize_uri is called
        THEN returns file:// prefixed URI
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService
            from app.services.local_audio_storage_service import LocalAudioStorageService

            mock_session = AsyncMock()
            mock_storage = MagicMock(spec=LocalAudioStorageService)
            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = service._normalize_uri("/output/test.wav")
            assert result == "file:///output/test.wav"


class TestConcatenateEpisode:
    """Tests for concatenate_episode method."""

    @pytest.mark.asyncio
    async def test_concatenate_episode_not_found_raises_error(self):
        """
        GIVEN a non-existent episode ID
        WHEN concatenate_episode is called
        THEN raises ConcatenationError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import (
                AudioConcatenationService,
                ConcatenationError,
            )

            mock_session = AsyncMock()
            mock_session.get = AsyncMock(return_value=None)
            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            with pytest.raises(ConcatenationError, match="Episode .* not found"):
                await service.concatenate_episode(999)

    @pytest.mark.asyncio
    async def test_concatenate_episode_podcast_not_found_raises_error(self):
        """
        GIVEN an episode with non-existent podcast
        WHEN concatenate_episode is called
        THEN raises ConcatenationError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import (
                AudioConcatenationService,
                ConcatenationError,
            )

            mock_session = AsyncMock()
            mock_episode = MagicMock(podcast_id=1)
            mock_session.get = AsyncMock(side_effect=[mock_episode, None])
            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            with pytest.raises(ConcatenationError, match="Podcast .* not found"):
                await service.concatenate_episode(1)

    @pytest.mark.asyncio
    async def test_concatenate_episode_no_completed_segments_raises_error(self):
        """
        GIVEN an episode with no completed segments
        WHEN concatenate_episode is called
        THEN raises ConcatenationError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import (
                AudioConcatenationService,
                ConcatenationError,
            )

            mock_session = AsyncMock()
            mock_episode = MagicMock(podcast_id=1)
            mock_podcast = MagicMock()

            mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

            # Empty result for segments query
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            with pytest.raises(ConcatenationError, match="No completed segments"):
                await service.concatenate_episode(1)

    @pytest.mark.asyncio
    async def test_concatenate_episode_segment_missing_audio_raises_error(self):
        """
        GIVEN an episode with segment missing audio file path
        WHEN concatenate_episode is called
        THEN raises ConcatenationError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import (
                AudioConcatenationService,
                ConcatenationError,
            )

            mock_session = AsyncMock()
            mock_episode = MagicMock(podcast_id=1)
            mock_podcast = MagicMock()

            mock_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

            # Segment without audio_file_path
            mock_segment = MagicMock(segment_id=1, audio_file_path=None)
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = [mock_segment]
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            with pytest.raises(ConcatenationError, match="has no audio file"):
                await service.concatenate_episode(1)


class TestConcatenateWithCrossfades:
    """Tests for _concatenate_with_crossfades method."""

    @pytest.mark.asyncio
    async def test_concatenate_empty_list_raises_error(self):
        """
        GIVEN an empty list of audio URIs
        WHEN _concatenate_with_crossfades is called
        THEN raises ValueError
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            with pytest.raises(ValueError, match="No audio files"):
                await service._concatenate_with_crossfades([])

    @pytest.mark.asyncio
    async def test_concatenate_single_file_returns_downloaded(self):
        """
        GIVEN a single audio URI
        WHEN _concatenate_with_crossfades is called
        THEN returns downloaded audio without processing
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = AsyncMock()
            expected_audio = b"audio content"
            mock_storage.download_audio = AsyncMock(return_value=expected_audio)

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service._concatenate_with_crossfades(
                ["s3://bucket/segment1.wav"]
            )

            assert result == expected_audio
            mock_storage.download_audio.assert_called_once_with("s3://bucket/segment1.wav")

    @pytest.mark.asyncio
    async def test_concatenate_multiple_files_calls_ffmpeg(self, tmp_path):
        """
        GIVEN multiple audio URIs
        WHEN _concatenate_with_crossfades is called
        THEN FFmpeg is invoked with acrossfade filter
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio content")

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            # Reset mock_run to track the concatenation call
            mock_run.reset_mock()

            # Create real temp directory for this test
            temp_dir = tmp_path / "concat_test"
            temp_dir.mkdir()

            # Create expected output file
            output_file = temp_dir / "final.mp3"
            output_file.write_bytes(b"merged audio")

            # Mock FFmpeg to succeed and create output file
            def run_ffmpeg_mock(*args, **kwargs):
                # Create output file when FFmpeg is "called"
                return MagicMock(returncode=0)

            mock_run.return_value = MagicMock(returncode=0)

            with patch("app.services.audio_concatenation_service.tempfile.mkdtemp", return_value=str(temp_dir)):
                result = await service._concatenate_with_crossfades(
                    ["s3://bucket/segment1.wav", "s3://bucket/segment2.wav"]
                )

                # Verify FFmpeg was called
                assert mock_run.called
                call_args = mock_run.call_args[0][0]
                assert "ffmpeg" in call_args
                assert "-filter_complex" in call_args
                assert "acrossfade" in str(call_args)


class TestValidateSegmentOrder:
    """Tests for validate_segment_order method."""

    @pytest.mark.asyncio
    async def test_validate_segment_order_empty_segments(self):
        """
        GIVEN an episode with no segments
        WHEN validate_segment_order is called
        THEN returns False
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service.validate_segment_order(1)
            assert result is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_gaps_in_order(self):
        """
        GIVEN segments with gaps in ordering (1, 3, 4)
        WHEN validate_segment_order is called
        THEN returns False
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()

            mock_segments = [
                MagicMock(segment_order=1, segment_type="intro"),
                MagicMock(segment_order=3, segment_type="news"),
                MagicMock(segment_order=4, segment_type="outro"),
            ]
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = mock_segments
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service.validate_segment_order(1)
            assert result is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_first_not_intro(self):
        """
        GIVEN segments where first is not intro
        WHEN validate_segment_order is called
        THEN returns False
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()

            mock_segments = [
                MagicMock(segment_order=1, segment_type="news"),
                MagicMock(segment_order=2, segment_type="outro"),
            ]
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = mock_segments
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service.validate_segment_order(1)
            assert result is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_last_not_outro(self):
        """
        GIVEN segments where last is not outro
        WHEN validate_segment_order is called
        THEN returns False
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()

            mock_segments = [
                MagicMock(segment_order=1, segment_type="intro"),
                MagicMock(segment_order=2, segment_type="news"),
            ]
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = mock_segments
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service.validate_segment_order(1)
            assert result is False

    @pytest.mark.asyncio
    async def test_validate_segment_order_valid(self):
        """
        GIVEN properly ordered segments starting with intro and ending with outro
        WHEN validate_segment_order is called
        THEN returns True
        """
        with patch("app.services.audio_concatenation_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 acrossfade",
                returncode=0,
            )
            from app.services.audio_concatenation_service import AudioConcatenationService

            mock_session = AsyncMock()

            mock_segments = [
                MagicMock(segment_order=1, segment_type="intro"),
                MagicMock(segment_order=2, segment_type="news"),
                MagicMock(segment_order=3, segment_type="main_transition"),
                MagicMock(segment_order=4, segment_type="outro"),
            ]
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = mock_segments
            mock_session.execute = AsyncMock(return_value=mock_result)

            mock_storage = MagicMock()

            service = AudioConcatenationService(
                db_session=mock_session,
                storage_service=mock_storage,
            )

            result = await service.validate_segment_order(1)
            assert result is True


class TestConcatenationError:
    """Tests for ConcatenationError exception."""

    def test_concatenation_error_message(self):
        """
        GIVEN a ConcatenationError
        WHEN raised with message
        THEN message is accessible
        """
        from app.services.audio_concatenation_service import ConcatenationError

        error = ConcatenationError("Test error message")
        assert str(error) == "Test error message"
