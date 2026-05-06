"""
Unit tests for AudioProcessingService.

Tests FFmpeg-based audio processing for normalization, noise reduction, and compression.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import subprocess


class TestAudioProcessingServiceInit:
    """Tests for AudioProcessingService initialization."""

    def test_init_with_defaults(self):
        """
        GIVEN no custom parameters
        WHEN AudioProcessingService is initialized
        THEN uses default values
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            service = AudioProcessingService(storage_service=mock_storage)

            assert service.target_lufs == -16.0
            assert service.noise_floor_db == -25

    def test_init_with_custom_values(self):
        """
        GIVEN custom target_lufs and noise_floor_db
        WHEN AudioProcessingService is initialized
        THEN uses custom values
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            service = AudioProcessingService(
                storage_service=mock_storage,
                target_lufs=-14.0,
                noise_floor_db=-30,
            )

            assert service.target_lufs == -14.0
            assert service.noise_floor_db == -30

    def test_init_without_ffmpeg_raises_error(self):
        """
        GIVEN FFmpeg is not installed
        WHEN AudioProcessingService is initialized
        THEN raises RuntimeError
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            with pytest.raises(RuntimeError, match="FFmpeg not installed"):
                AudioProcessingService(storage_service=mock_storage)

    def test_init_missing_loudnorm_filter_raises_error(self):
        """
        GIVEN FFmpeg missing loudnorm filter
        WHEN AudioProcessingService is initialized
        THEN raises RuntimeError
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.side_effect = [
                MagicMock(stdout="ffmpeg version 5.0", returncode=0),
                MagicMock(stdout="afftdn acompressor astats", returncode=0),  # No loudnorm
            ]
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            with pytest.raises(RuntimeError, match="loudnorm"):
                AudioProcessingService(storage_service=mock_storage)


class TestNormalizeUri:
    """Tests for _normalize_uri method."""

    def test_normalize_uri_file_uri_unchanged(self):
        """
        GIVEN a file:// URI
        WHEN _normalize_uri is called
        THEN returns URI unchanged
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            service = AudioProcessingService(storage_service=mock_storage)

            result = service._normalize_uri("file:///output/test.wav")
            assert result == "file:///output/test.wav"

    def test_normalize_uri_s3_uri_unchanged(self):
        """
        GIVEN an s3:// URI
        WHEN _normalize_uri is called
        THEN returns URI unchanged
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = MagicMock()
            service = AudioProcessingService(storage_service=mock_storage)

            result = service._normalize_uri("s3://bucket/key")
            assert result == "s3://bucket/key"

    def test_normalize_uri_raw_path_with_local_storage(self):
        """
        GIVEN a raw path and LocalAudioStorageService
        WHEN _normalize_uri is called
        THEN returns file:// prefixed URI
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService
            from app.services.local_audio_storage_service import LocalAudioStorageService

            mock_storage = MagicMock(spec=LocalAudioStorageService)
            service = AudioProcessingService(storage_service=mock_storage)

            result = service._normalize_uri("/output/test.wav")
            assert result == "file:///output/test.wav"


class TestProcessAudio:
    """Tests for process_audio method."""

    @pytest.mark.asyncio
    async def test_process_audio_all_filters(self):
        """
        GIVEN an audio file and all filters enabled
        WHEN process_audio is called
        THEN applies all FFmpeg filters
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")
            mock_storage.upload_audio = AsyncMock(return_value="s3://bucket/processed.wav")

            service = AudioProcessingService(storage_service=mock_storage)

            # Reset mock for processing call
            mock_run.reset_mock()

            with patch("app.services.audio_processing_service.tempfile.NamedTemporaryFile"):
                with patch("app.services.audio_processing_service.tempfile.mktemp"):
                    with patch("app.services.audio_processing_service.Path") as mock_path:
                        mock_file = MagicMock()
                        mock_file.exists.return_value = True
                        mock_file.read_bytes.return_value = b"processed audio"
                        mock_file.write_bytes = MagicMock()
                        mock_file.unlink = MagicMock()
                        mock_path.return_value = mock_file

                        mock_run.return_value = MagicMock(returncode=0)

                        result = await service.process_audio(
                            "s3://bucket/input.wav",
                            normalize=True,
                            reduce_noise=True,
                            compress=True,
                        )

                        # Check FFmpeg was called
                        assert mock_run.called
                        call_args = mock_run.call_args[0][0]
                        assert "ffmpeg" in call_args

    @pytest.mark.asyncio
    async def test_process_audio_normalize_only(self):
        """
        GIVEN an audio file with only normalize enabled
        WHEN process_audio is called
        THEN applies only loudnorm filter
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")
            mock_storage.upload_audio = AsyncMock(return_value="s3://bucket/processed.wav")

            service = AudioProcessingService(storage_service=mock_storage)

            mock_run.reset_mock()

            with patch("app.services.audio_processing_service.tempfile.NamedTemporaryFile"):
                with patch("app.services.audio_processing_service.tempfile.mktemp"):
                    with patch("app.services.audio_processing_service.Path") as mock_path:
                        mock_file = MagicMock()
                        mock_file.exists.return_value = True
                        mock_file.read_bytes.return_value = b"processed audio"
                        mock_file.write_bytes = MagicMock()
                        mock_file.unlink = MagicMock()
                        mock_path.return_value = mock_file

                        mock_run.return_value = MagicMock(returncode=0)

                        await service.process_audio(
                            "s3://bucket/input.wav",
                            normalize=True,
                            reduce_noise=False,
                            compress=False,
                        )

                        call_args = mock_run.call_args[0][0]
                        af_index = call_args.index("-af")
                        filter_string = call_args[af_index + 1]
                        assert "loudnorm" in filter_string
                        assert "afftdn" not in filter_string
                        assert "acompressor" not in filter_string

    @pytest.mark.asyncio
    async def test_process_audio_ffmpeg_failure(self):
        """
        GIVEN FFmpeg fails during processing
        WHEN process_audio is called
        THEN raises RuntimeError
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")

            service = AudioProcessingService(storage_service=mock_storage)

            mock_run.reset_mock()

            with patch("app.services.audio_processing_service.tempfile.NamedTemporaryFile"):
                with patch("app.services.audio_processing_service.tempfile.mktemp"):
                    with patch("app.services.audio_processing_service.Path") as mock_path:
                        mock_file = MagicMock()
                        mock_file.exists.return_value = True
                        mock_file.write_bytes = MagicMock()
                        mock_file.unlink = MagicMock()
                        mock_path.return_value = mock_file

                        mock_run.side_effect = subprocess.CalledProcessError(
                            1, "ffmpeg", stderr="Processing error"
                        )

                        with pytest.raises(RuntimeError, match="Audio processing failed"):
                            await service.process_audio("s3://bucket/input.wav")


class TestProcessAllSegments:
    """Tests for process_all_segments method."""

    @pytest.mark.asyncio
    async def test_process_all_segments_success(self):
        """
        GIVEN multiple segment URIs
        WHEN process_all_segments is called
        THEN processes all segments and returns URIs
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")
            mock_storage.upload_audio = AsyncMock(
                side_effect=["s3://bucket/seg1_processed.wav", "s3://bucket/seg2_processed.wav"]
            )

            service = AudioProcessingService(storage_service=mock_storage)

            # Mock process_audio method
            with patch.object(
                service,
                "process_audio",
                new=AsyncMock(side_effect=["s3://out1.wav", "s3://out2.wav"]),
            ):
                result = await service.process_all_segments(
                    ["s3://bucket/seg1.wav", "s3://bucket/seg2.wav"]
                )

                assert len(result) == 2
                assert result[0] == "s3://out1.wav"
                assert result[1] == "s3://out2.wav"

    @pytest.mark.asyncio
    async def test_process_all_segments_one_fails(self):
        """
        GIVEN multiple segment URIs and one fails
        WHEN process_all_segments is called
        THEN raises exception
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()

            service = AudioProcessingService(storage_service=mock_storage)

            # Mock process_audio to fail on second call
            with patch.object(
                service,
                "process_audio",
                new=AsyncMock(side_effect=["s3://out1.wav", RuntimeError("Processing failed")]),
            ):
                with pytest.raises(RuntimeError):
                    await service.process_all_segments(
                        ["s3://bucket/seg1.wav", "s3://bucket/seg2.wav"]
                    )


class TestValidateAudioQuality:
    """Tests for validate_audio_quality method."""

    @pytest.mark.asyncio
    async def test_validate_audio_quality_success(self):
        """
        GIVEN a valid audio file
        WHEN validate_audio_quality is called
        THEN returns quality metrics
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")
            mock_storage.get_audio_duration = AsyncMock(return_value=120)

            service = AudioProcessingService(storage_service=mock_storage)

            mock_run.reset_mock()

            with patch("app.services.audio_processing_service.tempfile.NamedTemporaryFile"):
                with patch("app.services.audio_processing_service.Path") as mock_path:
                    mock_file = MagicMock()
                    mock_file.exists.return_value = True
                    mock_file.write_bytes = MagicMock()
                    mock_file.unlink = MagicMock()
                    mock_path.return_value = mock_file

                    # Mock loudnorm output
                    mock_run.side_effect = [
                        MagicMock(
                            returncode=0,
                            stderr='{"input_i": "-16.5", "input_tp": "-1.2"}',
                        ),
                        MagicMock(
                            returncode=0,
                            stderr="Peak level dB: -3.5",
                        ),
                    ]

                    result = await service.validate_audio_quality("s3://bucket/audio.wav")

                    assert "lufs" in result
                    assert "peak_db" in result
                    assert "duration_seconds" in result
                    assert result["duration_seconds"] == 120

    @pytest.mark.asyncio
    async def test_validate_audio_quality_parse_failure(self):
        """
        GIVEN FFmpeg output that can't be parsed
        WHEN validate_audio_quality is called
        THEN raises RuntimeError
        """
        with patch("app.services.audio_processing_service.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="ffmpeg version 5.0 loudnorm afftdn acompressor astats",
                returncode=0,
            )
            from app.services.audio_processing_service import AudioProcessingService

            mock_storage = AsyncMock()
            mock_storage.download_audio = AsyncMock(return_value=b"audio data")

            service = AudioProcessingService(storage_service=mock_storage)

            mock_run.reset_mock()

            with patch("app.services.audio_processing_service.tempfile.NamedTemporaryFile"):
                with patch("app.services.audio_processing_service.Path") as mock_path:
                    mock_file = MagicMock()
                    mock_file.exists.return_value = True
                    mock_file.write_bytes = MagicMock()
                    mock_file.unlink = MagicMock()
                    mock_path.return_value = mock_file

                    # Mock loudnorm output without valid JSON
                    mock_run.return_value = MagicMock(
                        returncode=0,
                        stderr="invalid output without json",
                    )

                    with pytest.raises(RuntimeError, match="Could not parse LUFS"):
                        await service.validate_audio_quality("s3://bucket/audio.wav")
