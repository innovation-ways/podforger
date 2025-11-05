"""
Unit tests for Audio Processor.

Tests FFmpeg-based audio normalization, compression, and conversion.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch
import subprocess

from tts_service.core.audio_processor import AudioProcessor
from tests.conftest import create_test_audio_file


class TestAudioProcessor:
    """Test suite for AudioProcessor"""

    def test_normalize_audio_to_target_lufs(self, tmp_audio_dir):
        """Should normalize audio loudness to target LUFS"""
        # Arrange
        processor = AudioProcessor()
        test_wav = create_test_audio_file(tmp_audio_dir / "test.wav")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            normalized_path = processor.normalize_audio(
                input_path=str(test_wav),
                target_lufs=-16.0
            )

        # Assert
        assert normalized_path is not None
        assert "_normalized" in normalized_path
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "ffmpeg" in args
        assert "loudnorm" in " ".join(args)
        assert "I=-16.0" in " ".join(args)

    def test_convert_wav_to_mp3(self, tmp_audio_dir):
        """Should convert WAV to MP3 format"""
        # Arrange
        processor = AudioProcessor()
        test_wav = create_test_audio_file(tmp_audio_dir / "test.wav")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            mp3_path = processor.convert_to_mp3(
                input_path=str(test_wav),
                bitrate="192k"
            )

        # Assert
        assert mp3_path is not None
        assert mp3_path.endswith(".mp3")
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "ffmpeg" in args
        assert "libmp3lame" in args
        assert "192k" in args

    def test_compress_audio_to_bitrate(self, tmp_audio_dir):
        """Should compress audio to specified bitrate"""
        # Arrange
        processor = AudioProcessor()
        test_mp3 = create_test_audio_file(tmp_audio_dir / "test.mp3")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            compressed_path = processor.convert_to_mp3(
                input_path=str(test_mp3),
                bitrate="128k"
            )

        # Assert
        assert compressed_path is not None
        args = mock_run.call_args[0][0]
        assert "128k" in args

    def test_get_audio_metadata(self, tmp_audio_dir):
        """Should extract audio metadata (duration, sample rate, etc.)"""
        # Arrange
        processor = AudioProcessor()
        test_audio = create_test_audio_file(tmp_audio_dir / "test.mp3")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout="Duration: 00:00:10.50, start: 0.000000, bitrate: 192 kb/s\nStream #0:0: Audio: mp3, 44100 Hz",
                stderr=""
            )
            metadata = processor.get_metadata(str(test_audio))

        # Assert
        assert "duration" in metadata
        assert "sample_rate" in metadata
        assert metadata["duration"] > 0
        assert metadata["sample_rate"] > 0

    def test_process_handles_corrupt_audio_file(self, tmp_audio_dir):
        """Should raise clear error for corrupt audio files"""
        # Arrange
        processor = AudioProcessor()
        corrupt_file = tmp_audio_dir / "corrupt.wav"
        corrupt_file.write_text("not an audio file")

        # Act & Assert
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=1,
                stderr="Error: corrupt audio file",
                stdout=""
            )
            with pytest.raises(subprocess.CalledProcessError):
                processor.process(str(corrupt_file))

    def test_process_preserves_audio_quality(self, tmp_audio_dir):
        """Should preserve audio quality through processing pipeline"""
        # Arrange
        processor = AudioProcessor()
        test_wav = create_test_audio_file(tmp_audio_dir / "test.wav")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            processed_path = processor.process(
                input_path=str(test_wav),
                normalize=True,
                target_loudness=-16.0,
                bitrate="192k"
            )

        # Assert
        assert processed_path is not None
        assert processed_path.endswith(".mp3")
        # Verify high bitrate was used
        args_str = " ".join(str(arg) for call in mock_run.call_args_list for arg in call[0][0])
        assert "192k" in args_str

    def test_normalize_with_custom_target(self, tmp_audio_dir):
        """Should support custom normalization targets"""
        # Arrange
        processor = AudioProcessor()
        test_wav = create_test_audio_file(tmp_audio_dir / "test.wav")

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            normalized_path = processor.normalize_audio(
                input_path=str(test_wav),
                target_lufs=-18.0,
                true_peak=-2.0
            )

        # Assert
        args = mock_run.call_args[0][0]
        args_str = " ".join(args)
        assert "I=-18.0" in args_str
        assert "TP=-2.0" in args_str
