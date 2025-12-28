"""
Unit tests for Audio Processing Service

Tests for FFmpeg-based audio normalization, noise reduction, and compression.
"""

import pytest
import subprocess
import wave
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from pathlib import Path

from app.services.audio_processing_service import AudioProcessingService
from app.services.audio_storage_service import AudioStorageService


def create_wav_file(duration_seconds: float = 1.0) -> bytes:
    """Create a valid 1-second WAV file for testing"""
    sample_rate = 44100
    num_channels = 2  # Stereo
    sample_width = 2  # 16-bit
    num_frames = int(sample_rate * duration_seconds)

    # Create silent audio data
    audio_data = b"\x00" * (num_frames * num_channels * sample_width)

    # Create WAV file in memory
    import io

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(num_channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data)

    return wav_buffer.getvalue()


class TestAudioProcessingService:
    """Unit tests for Audio Processing Service"""

    @pytest.fixture
    def mock_storage(self):
        """Create mock storage service"""
        storage = AsyncMock(spec=AudioStorageService)
        storage.download_audio = AsyncMock(return_value=create_wav_file())
        storage.upload_audio = AsyncMock(return_value="s3://bucket/processed.wav")
        storage.get_audio_duration = AsyncMock(return_value=120)
        return storage

    @pytest.fixture
    def service(self, mock_storage):
        """Create audio processing service with mocked dependencies"""
        with patch("subprocess.run") as mock_run:
            # Mock FFmpeg validation
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nloudnorm\nafftdn\nacompressor\nastats", returncode=0
            )
            service = AudioProcessingService(storage_service=mock_storage)
            return service

    @pytest.mark.asyncio
    async def test_normalize_audio(self, service, mock_storage):
        """Test loudness normalization to -16 LUFS"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                result = await service.process_audio(
                    input_s3_uri="s3://bucket/input.wav",
                    normalize=True,
                    reduce_noise=False,
                    compress=False,
                )

                assert result == "s3://bucket/processed.wav"
                # Verify loudnorm filter was used
                ffmpeg_cmd = mock_run.call_args[0][0]
                assert "loudnorm" in " ".join(ffmpeg_cmd)
                assert "I=-16.0" in " ".join(ffmpeg_cmd)

    @pytest.mark.asyncio
    async def test_reduce_noise(self, service, mock_storage):
        """Test noise reduction filter application"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                result = await service.process_audio(
                    input_s3_uri="s3://bucket/input.wav",
                    normalize=False,
                    reduce_noise=True,
                    compress=False,
                )

                assert result == "s3://bucket/processed.wav"
                # Verify afftdn filter was used
                ffmpeg_cmd = mock_run.call_args[0][0]
                assert "afftdn" in " ".join(ffmpeg_cmd)
                assert "nf=-25" in " ".join(ffmpeg_cmd)

    @pytest.mark.asyncio
    async def test_compress_audio(self, service, mock_storage):
        """Test dynamic range compression"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                result = await service.process_audio(
                    input_s3_uri="s3://bucket/input.wav",
                    normalize=False,
                    reduce_noise=False,
                    compress=True,
                )

                assert result == "s3://bucket/processed.wav"
                # Verify acompressor filter was used
                ffmpeg_cmd = mock_run.call_args[0][0]
                assert "acompressor" in " ".join(ffmpeg_cmd)

    @pytest.mark.asyncio
    async def test_process_all_filters_combined(self, service, mock_storage):
        """Test all filters combined in correct order"""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                result = await service.process_audio(
                    input_s3_uri="s3://bucket/input.wav",
                    normalize=True,
                    reduce_noise=True,
                    compress=True,
                )

                assert result == "s3://bucket/processed.wav"
                # Verify all filters are present
                ffmpeg_cmd = " ".join(mock_run.call_args[0][0])
                assert "afftdn" in ffmpeg_cmd
                assert "loudnorm" in ffmpeg_cmd
                assert "acompressor" in ffmpeg_cmd

    @pytest.mark.asyncio
    async def test_process_all_segments(self, service, mock_storage):
        """Test batch processing of multiple segments"""
        s3_uris = [
            "s3://bucket/segment1.wav",
            "s3://bucket/segment2.wav",
            "s3://bucket/segment3.wav",
        ]

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                results = await service.process_all_segments(s3_uris)

                assert len(results) == 3
                assert all(uri.startswith("s3://") for uri in results)
                # Verify each segment was processed
                assert mock_storage.download_audio.call_count == 3
                assert mock_storage.upload_audio.call_count == 3

    @pytest.mark.asyncio
    async def test_validate_audio_quality(self, service, mock_storage):
        """Test LUFS and peak level measurement"""
        with patch("subprocess.run") as mock_run:
            # Mock loudnorm output with JSON
            loudnorm_output = Mock(
                returncode=0, stderr='{"input_i": "-18.5", "input_tp": "-2.1", "input_lra": "8.3"}'
            )
            # Mock astats output with peak level
            astats_output = Mock(returncode=0, stderr="Peak level dB: -3.2")
            mock_run.side_effect = [loudnorm_output, astats_output]

            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                metrics = await service.validate_audio_quality("s3://bucket/audio.wav")

                assert metrics["lufs"] == -18.5
                assert metrics["peak_db"] == -3.2
                assert metrics["duration_seconds"] == 120

    @pytest.mark.asyncio
    async def test_ffmpeg_not_installed(self, mock_storage):
        """Test error when FFmpeg is not installed"""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()

            with pytest.raises(RuntimeError, match="FFmpeg not installed"):
                AudioProcessingService(storage_service=mock_storage)

    @pytest.mark.asyncio
    async def test_ffmpeg_missing_filters(self, mock_storage):
        """Test error when FFmpeg is missing required filters"""
        with patch("subprocess.run") as mock_run:
            # FFmpeg version check succeeds
            # Filter check returns output without required filters
            mock_run.side_effect = [
                Mock(stdout="ffmpeg version 5.0", returncode=0),
                Mock(stdout="aformat\nvolume\n", returncode=0),  # Missing loudnorm, afftdn, etc.
            ]

            with pytest.raises(RuntimeError, match="missing required filters"):
                AudioProcessingService(storage_service=mock_storage)

    @pytest.mark.asyncio
    async def test_process_audio_ffmpeg_failure(self, service, mock_storage):
        """Test error handling when FFmpeg subprocess fails"""
        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                returncode=1, cmd=["ffmpeg"], stderr="Error: Invalid codec"
            )
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                with pytest.raises(RuntimeError, match="Audio processing failed"):
                    await service.process_audio("s3://bucket/input.wav")

    @pytest.mark.asyncio
    async def test_process_audio_cleanup_on_error(self, service, mock_storage):
        """Test temporary files are cleaned up on error"""
        temp_files_unlinked = []

        def mock_unlink(self):
            temp_files_unlinked.append(str(self))

        with patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                returncode=1, cmd=["ffmpeg"], stderr="Error"
            )
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink", mock_unlink),
            ):
                with pytest.raises(RuntimeError):
                    await service.process_audio("s3://bucket/input.wav")

                # Verify temp files were cleaned up
                assert len(temp_files_unlinked) >= 1

    @pytest.mark.asyncio
    async def test_validate_audio_quality_parsing_error(self, service, mock_storage):
        """Test error handling when FFmpeg output cannot be parsed"""
        with patch("subprocess.run") as mock_run:
            # Return invalid JSON
            mock_run.return_value = Mock(returncode=0, stderr="Invalid output without JSON")
            with (
                patch("pathlib.Path.read_bytes", return_value=create_wav_file()),
                patch("pathlib.Path.unlink"),
            ):
                with pytest.raises(RuntimeError, match="Audio quality validation failed"):
                    await service.validate_audio_quality("s3://bucket/audio.wav")
