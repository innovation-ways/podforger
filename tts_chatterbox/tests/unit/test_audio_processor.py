"""
Unit tests for AudioProcessor.

TDD: Write tests FIRST, then implement to make them pass.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from chatterbox_service.core.audio_processor import (
    AudioProcessor,
    AudioProcessorError,
    NormalizationResult,
)


class TestAudioProcessor:
    """Tests for AudioProcessor class."""

    def test_init_default_values(self):
        """Test default initialization values."""
        processor = AudioProcessor()

        assert processor.sample_rate == 24000
        assert processor.target_loudness == -16.0

    def test_init_custom_values(self):
        """Test custom initialization values."""
        processor = AudioProcessor(sample_rate=44100, target_loudness=-14.0)

        assert processor.sample_rate == 44100
        assert processor.target_loudness == -14.0

    def test_concatenate_single_segment(self, sample_audio):
        """Test concatenating a single segment."""
        processor = AudioProcessor()

        result = processor.concatenate([sample_audio])

        assert len(result) == len(sample_audio)
        np.testing.assert_array_equal(result, sample_audio)

    def test_concatenate_multiple_segments(self, multiple_audio_segments):
        """Test concatenating multiple segments."""
        processor = AudioProcessor()

        result = processor.concatenate(multiple_audio_segments)

        expected_length = sum(len(seg) for seg in multiple_audio_segments)
        assert len(result) == expected_length

    def test_concatenate_empty_raises(self):
        """Test that empty segments list raises error."""
        processor = AudioProcessor()

        with pytest.raises(AudioProcessorError, match="No segments to concatenate"):
            processor.concatenate([])

    def test_concatenate_preserves_audio_data(self, sample_audio):
        """Test that concatenation preserves audio data correctly."""
        processor = AudioProcessor()
        audio1 = np.array([1.0, 2.0, 3.0], dtype=np.float32)
        audio2 = np.array([4.0, 5.0, 6.0], dtype=np.float32)

        result = processor.concatenate([audio1, audio2])

        expected = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], dtype=np.float32)
        np.testing.assert_array_equal(result, expected)

    @pytest.mark.asyncio
    async def test_normalize_two_pass(self, temp_output_dir, sample_audio):
        """Test two-pass loudness normalization."""
        import soundfile as sf

        processor = AudioProcessor()

        # Create input file
        input_path = temp_output_dir / "input.wav"
        sf.write(str(input_path), sample_audio, 24000)

        output_path = temp_output_dir / "output.wav"

        # Mock FFmpeg subprocess
        mock_measure_result = MagicMock()
        mock_measure_result.stderr = '''
{
    "input_i": "-20.5",
    "input_tp": "-3.2",
    "input_lra": "5.1",
    "input_thresh": "-30.5",
    "target_offset": "4.5"
}
'''
        mock_normalize_result = MagicMock()
        mock_normalize_result.returncode = 0

        with patch("asyncio.to_thread") as mock_to_thread:
            # First call: measure loudness
            # Second call: apply normalization
            mock_to_thread.side_effect = [
                mock_measure_result,
                mock_normalize_result,
            ]

            # Create the expected output file
            sf.write(str(output_path), sample_audio * 1.5, 24000)

            result = await processor.normalize_two_pass(input_path, output_path)

            assert isinstance(result, NormalizationResult)
            assert result.output_path == output_path
            assert result.input_loudness_lufs == -20.5
            assert result.output_loudness_lufs == -16.0

    @pytest.mark.asyncio
    async def test_convert_to_mp3(self, temp_output_dir, sample_audio):
        """Test MP3 conversion."""
        import soundfile as sf

        processor = AudioProcessor()

        # Create input WAV file
        input_path = temp_output_dir / "input.wav"
        sf.write(str(input_path), sample_audio, 24000)

        output_path = temp_output_dir / "output.mp3"

        with patch("asyncio.to_thread") as mock_to_thread:
            mock_result = MagicMock()
            mock_result.returncode = 0
            mock_to_thread.return_value = mock_result

            # Create a fake MP3 file
            output_path.write_bytes(b"fake mp3 data")

            await processor.convert_to_mp3(input_path, output_path)

            # Verify asyncio.to_thread was called
            assert mock_to_thread.called

    def test_parse_loudnorm_output_valid(self):
        """Test parsing valid loudnorm JSON output."""
        processor = AudioProcessor()
        stderr = '''
[Parsed_loudnorm_0 @ 0x...]
{
    "input_i": "-18.5",
    "input_tp": "-2.1",
    "input_lra": "6.3",
    "input_thresh": "-28.5",
    "target_offset": "2.5"
}
'''
        result = processor._parse_loudnorm_output(stderr)

        assert result["input_i"] == "-18.5"
        assert result["input_tp"] == "-2.1"
        assert result["input_lra"] == "6.3"

    def test_parse_loudnorm_output_invalid_raises(self):
        """Test that invalid loudnorm output raises error."""
        processor = AudioProcessor()
        stderr = "No JSON here, just regular FFmpeg output"

        with pytest.raises(AudioProcessorError, match="Failed to parse loudnorm"):
            processor._parse_loudnorm_output(stderr)

    @pytest.mark.asyncio
    async def test_process_full_pipeline(self, temp_output_dir, multiple_audio_segments):
        """Test full audio processing pipeline."""
        import soundfile as sf

        processor = AudioProcessor()
        output_path = temp_output_dir / "final"

        # Mock the normalize and convert functions
        with patch.object(processor, "normalize_two_pass") as mock_normalize:
            with patch.object(processor, "convert_to_mp3") as mock_convert:
                # Setup mock returns
                normalized_path = temp_output_dir / "normalized.wav"
                concatenated = processor.concatenate(multiple_audio_segments)
                sf.write(str(normalized_path), concatenated, 24000)

                mock_normalize.return_value = NormalizationResult(
                    output_path=normalized_path,
                    input_loudness_lufs=-20.0,
                    output_loudness_lufs=-16.0,
                    true_peak_dbtp=-1.5,
                    loudness_range_lu=6.0,
                )

                # Create fake MP3 output
                mp3_path = temp_output_dir / "final.mp3"
                mp3_path.write_bytes(b"fake mp3 data for testing")

                async def fake_convert(input_path, output_path):
                    pass

                mock_convert.side_effect = fake_convert

                final_path, metadata = await processor.process(
                    audio_segments=multiple_audio_segments,
                    output_path=output_path,
                    normalize=True,
                    convert_to_mp3=True,
                )

                # Verify metadata
                assert "duration_seconds" in metadata
                assert "input_loudness_lufs" in metadata
                assert metadata["input_loudness_lufs"] == -20.0

    @pytest.mark.asyncio
    async def test_process_without_normalization(self, temp_output_dir, sample_audio):
        """Test processing without normalization."""
        processor = AudioProcessor()
        output_path = temp_output_dir / "output"

        with patch.object(processor, "convert_to_mp3") as mock_convert:
            mp3_path = temp_output_dir / "output.mp3"
            mp3_path.write_bytes(b"fake mp3")

            async def fake_convert(input_path, output_path):
                pass

            mock_convert.side_effect = fake_convert

            final_path, metadata = await processor.process(
                audio_segments=[sample_audio],
                output_path=output_path,
                normalize=False,
                convert_to_mp3=True,
            )

            # No normalization metadata when disabled
            assert "input_loudness_lufs" not in metadata

    @pytest.mark.asyncio
    async def test_process_wav_output(self, temp_output_dir, sample_audio):
        """Test processing with WAV output (no MP3 conversion)."""
        processor = AudioProcessor()
        output_path = temp_output_dir / "output"

        with patch.object(processor, "normalize_two_pass") as mock_normalize:
            # Setup normalized output
            normalized_path = output_path.with_suffix(".normalized.wav")
            import soundfile as sf

            sf.write(str(normalized_path), sample_audio, 24000)

            mock_normalize.return_value = NormalizationResult(
                output_path=normalized_path,
                input_loudness_lufs=-20.0,
                output_loudness_lufs=-16.0,
                true_peak_dbtp=-1.5,
                loudness_range_lu=6.0,
            )

            final_path, metadata = await processor.process(
                audio_segments=[sample_audio],
                output_path=output_path,
                normalize=True,
                convert_to_mp3=False,
            )

            assert metadata["format"] == "wav"

    def test_normalization_result_dataclass(self):
        """Test NormalizationResult dataclass."""
        result = NormalizationResult(
            output_path=Path("/output/test.wav"),
            input_loudness_lufs=-20.0,
            output_loudness_lufs=-16.0,
            true_peak_dbtp=-1.5,
            loudness_range_lu=6.0,
        )

        assert result.output_path == Path("/output/test.wav")
        assert result.input_loudness_lufs == -20.0
        assert result.output_loudness_lufs == -16.0
        assert result.true_peak_dbtp == -1.5
        assert result.loudness_range_lu == 6.0
