"""
Unit tests for Audio Processor.

Tests FFmpeg-based audio normalization, compression, and conversion.
Following TDD: Write tests FIRST, then implement to make them pass.

IMPORTANT: These are UNIT tests - NO file I/O, only mocked operations.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import subprocess

from tts_service.core.audio_processor import AudioProcessor


@pytest.mark.unit
class TestAudioProcessor:
    """Test suite for AudioProcessor"""

    def test_normalize_audio_to_target_lufs(self, mock_subprocess):
        """Should normalize audio loudness to target LUFS"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            normalized_path = processor.normalize_audio(
                input_path=input_path,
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

    def test_convert_wav_to_mp3(self, mock_subprocess):
        """Should convert WAV to MP3 format"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            mp3_path = processor.convert_to_mp3(
                input_path=input_path,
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

    def test_compress_audio_to_bitrate(self, mock_subprocess):
        """Should compress audio to specified bitrate"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.mp3"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            compressed_path = processor.convert_to_mp3(
                input_path=input_path,
                bitrate="128k"
            )

        # Assert
        assert compressed_path is not None
        args = mock_run.call_args[0][0]
        assert "128k" in args

    def test_get_audio_metadata(self):
        """Should extract audio metadata (duration, sample rate, etc.)"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.mp3"

        # Mock subprocess to return ffprobe output
        mock_result = Mock(
            returncode=0,
            stdout="Duration: 00:00:10.50, start: 0.000000, bitrate: 192 kb/s\nStream #0:0: Audio: mp3, 44100 Hz",
            stderr=""
        )

        # Act
        with patch('subprocess.run', return_value=mock_result):
            metadata = processor.get_metadata(input_path)

        # Assert
        assert "duration" in metadata
        assert "sample_rate" in metadata
        assert metadata["duration"] > 0
        assert metadata["sample_rate"] > 0

    def test_process_handles_corrupt_audio_file(self):
        """Should raise clear error for corrupt audio files"""
        # Arrange
        processor = AudioProcessor()
        corrupt_file = "/mock/corrupt.wav"

        # Mock subprocess to return error
        mock_result = Mock(
            returncode=1,
            stderr="Error: corrupt audio file",
            stdout=""
        )

        # Act & Assert
        with patch('subprocess.run', return_value=mock_result):
            with pytest.raises(subprocess.CalledProcessError):
                processor.process(corrupt_file)

    def test_process_preserves_audio_quality(self, mock_subprocess):
        """Should preserve audio quality through processing pipeline"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            processed_path = processor.process(
                input_path=input_path,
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

    def test_normalize_with_custom_target(self, mock_subprocess):
        """Should support custom normalization targets"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            normalized_path = processor.normalize_audio(
                input_path=input_path,
                target_lufs=-18.0,
                true_peak=-2.0
            )

        # Assert
        args = mock_run.call_args[0][0]
        args_str = " ".join(args)
        assert "I=-18.0" in args_str
        assert "TP=-2.0" in args_str

    def test_convert_validates_input_format(self):
        """Should validate input file format"""
        # Arrange
        processor = AudioProcessor()
        invalid_file = "/mock/test.txt"

        # Act & Assert
        with pytest.raises(ValueError, match="format"):
            processor.convert_to_mp3(invalid_file)

    def test_normalize_validates_lufs_range(self):
        """Should validate LUFS value is within acceptable range"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act & Assert
        with pytest.raises(ValueError, match="LUFS"):
            processor.normalize_audio(input_path, target_lufs=-50.0)

    def test_process_handles_missing_ffmpeg(self):
        """Should raise clear error when FFmpeg is not installed"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Mock FileNotFoundError from subprocess
        with patch('subprocess.run', side_effect=FileNotFoundError("ffmpeg not found")):
            # Act & Assert
            with pytest.raises(FileNotFoundError, match="ffmpeg"):
                processor.process(input_path)

    def test_metadata_extraction_handles_missing_fields(self):
        """Should handle audio files with missing metadata fields"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.mp3"

        # Mock minimal ffprobe output
        mock_result = Mock(
            returncode=0,
            stdout="Duration: N/A",
            stderr=""
        )

        # Act
        with patch('subprocess.run', return_value=mock_result):
            metadata = processor.get_metadata(input_path)

        # Assert
        assert metadata is not None
        # Should provide defaults for missing fields

    def test_convert_with_custom_codec_options(self, mock_subprocess):
        """Should support custom codec options"""
        # Arrange
        processor = AudioProcessor()
        input_path = "/mock/test.wav"

        # Act
        with patch('subprocess.run', return_value=mock_subprocess) as mock_run:
            output_path = processor.convert_to_mp3(
                input_path=input_path,
                bitrate="320k",
                codec_options={"-q:a": "0"}  # VBR quality
            )

        # Assert
        args = mock_run.call_args[0][0]
        assert "-q:a" in args
        assert "0" in args
