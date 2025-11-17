"""
Unit tests for Audio Concatenator (DD-F007 Phase 1 Step 1.3)

Tests verify FFmpeg-based audio concatenation with crossfades.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock
import subprocess


class TestAudioConcatenator:
    """Tests for AudioConcatenator"""

    @pytest.mark.asyncio
    async def test_concatenate_two_segments_no_crossfade(self):
        """Should concatenate two segments without crossfade"""
        from tts_service.core.audio_concatenator import AudioConcatenator

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test audio files
            seg1 = Path(tmpdir) / "seg1.wav"
            seg2 = Path(tmpdir) / "seg2.wav"
            seg1.write_bytes(b"fake audio 1")
            seg2.write_bytes(b"fake audio 2")

            output = Path(tmpdir) / "output.mp3"

            concatenator = AudioConcatenator(output_dir=tmpdir)

            segments = [
                {"audio_file_path": str(seg1), "crossfade_duration_ms": 0},
                {"audio_file_path": str(seg2), "crossfade_duration_ms": 0},
            ]

            # Mock FFmpeg
            with patch('subprocess.run') as mock_run:
                mock_run.return_value = MagicMock(
                    returncode=0,
                    stderr="ffmpeg output"
                )

                # Mock ffprobe for duration
                with patch.object(concatenator, '_get_duration', return_value=10.5):
                    with patch('pathlib.Path.stat') as mock_stat:
                        mock_stat.return_value = MagicMock(st_size=1024000)

                        result = await concatenator.concatenate(
                            segments=segments,
                            output_path=str(output),
                            sample_rate=24000
                        )

            # Assert: FFmpeg was called
            assert mock_run.called
            args = mock_run.call_args[0][0]
            assert "ffmpeg" in args
            assert "-filter_complex" in args

            # Assert: Result contains duration and file size
            assert result["duration_seconds"] == 10.5
            assert result["file_size_bytes"] == 1024000

    @pytest.mark.asyncio
    async def test_concatenate_with_crossfades(self):
        """Should apply crossfades between segments"""
        from tts_service.core.audio_concatenator import AudioConcatenator

        with tempfile.TemporaryDirectory() as tmpdir:
            seg1 = Path(tmpdir) / "seg1.wav"
            seg2 = Path(tmpdir) / "seg2.wav"
            seg1.write_bytes(b"audio 1")
            seg2.write_bytes(b"audio 2")

            output = Path(tmpdir) / "output.mp3"

            concatenator = AudioConcatenator(output_dir=tmpdir)

            segments = [
                {"audio_file_path": str(seg1), "crossfade_duration_ms": 200},
                {"audio_file_path": str(seg2), "crossfade_duration_ms": 0},
            ]

            with patch('subprocess.run') as mock_run:
                mock_run.return_value = MagicMock(returncode=0, stderr="")

                with patch.object(concatenator, '_get_duration', return_value=8.0):
                    with patch('pathlib.Path.stat') as mock_stat:
                        mock_stat.return_value = MagicMock(st_size=800000)

                        await concatenator.concatenate(segments, str(output))

            # Assert: Filter complex includes acrossfade
            args = mock_run.call_args[0][0]
            filter_complex = None
            for i, arg in enumerate(args):
                if arg == "-filter_complex":
                    filter_complex = args[i + 1]
                    break

            assert filter_complex is not None
            assert "acrossfade" in filter_complex
            assert "d=0.2" in filter_complex  # 200ms = 0.2s

    @pytest.mark.asyncio
    async def test_concatenate_raises_on_empty_segments(self):
        """Should raise ValueError if segments list is empty"""
        from tts_service.core.audio_concatenator import AudioConcatenator

        concatenator = AudioConcatenator()

        with pytest.raises(ValueError, match="No segments"):
            await concatenator.concatenate(segments=[], output_path="/tmp/out.mp3")

    @pytest.mark.asyncio
    async def test_concatenate_raises_on_ffmpeg_failure(self):
        """Should raise ConcatenationError if FFmpeg fails"""
        from tts_service.core.audio_concatenator import (
            AudioConcatenator,
            ConcatenationError
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            seg1 = Path(tmpdir) / "seg1.wav"
            seg1.write_bytes(b"audio")

            segments = [{"audio_file_path": str(seg1), "crossfade_duration_ms": 0}]

            concatenator = AudioConcatenator()

            # Mock FFmpeg to fail
            with patch('subprocess.run') as mock_run:
                mock_run.side_effect = subprocess.CalledProcessError(
                    returncode=1,
                    cmd="ffmpeg",
                    stderr="FFmpeg error"
                )

                with pytest.raises(ConcatenationError, match="FFmpeg failed"):
                    await concatenator.concatenate(segments, "/tmp/out.mp3")

    @pytest.mark.asyncio
    async def test_concatenate_raises_on_timeout(self):
        """Should raise ConcatenationError if FFmpeg times out"""
        from tts_service.core.audio_concatenator import (
            AudioConcatenator,
            ConcatenationError
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            seg1 = Path(tmpdir) / "seg1.wav"
            seg1.write_bytes(b"audio")

            segments = [{"audio_file_path": str(seg1), "crossfade_duration_ms": 0}]

            concatenator = AudioConcatenator()

            # Mock FFmpeg to timeout
            with patch('subprocess.run') as mock_run:
                mock_run.side_effect = subprocess.TimeoutExpired(
                    cmd="ffmpeg",
                    timeout=300
                )

                with pytest.raises(ConcatenationError, match="timeout"):
                    await concatenator.concatenate(segments, "/tmp/out.mp3")

    @pytest.mark.asyncio
    async def test_get_duration_uses_ffprobe(self):
        """_get_duration should use ffprobe to extract audio duration"""
        from tts_service.core.audio_concatenator import AudioConcatenator

        concatenator = AudioConcatenator()

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(
                stdout="15.25\n",
                returncode=0
            )

            duration = await concatenator._get_duration("/tmp/test.mp3")

            assert duration == 15.25

            # Assert: ffprobe was called with correct arguments
            args = mock_run.call_args[0][0]
            assert "ffprobe" in args
            assert "-show_entries" in args
            assert "format=duration" in args
