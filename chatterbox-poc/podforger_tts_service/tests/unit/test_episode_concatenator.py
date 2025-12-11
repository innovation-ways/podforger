"""
Unit tests for Episode Concatenator.

Tests multi-segment assembly with crossfade and normalization.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from tts_service.core.episode_concatenator import EpisodeConcatenator
from tests.conftest import create_test_audio_file


class TestEpisodeConcatenator:
    """Test suite for EpisodeConcatenator"""

    def test_concatenate_multiple_segments_with_crossfade(self, tmp_audio_dir):
        """Should concatenate multiple segments with crossfade transitions"""
        # Arrange
        concatenator = EpisodeConcatenator()

        # Create 3 test segments
        segment1 = create_test_audio_file(tmp_audio_dir / "seg1.mp3")
        segment2 = create_test_audio_file(tmp_audio_dir / "seg2.mp3")
        segment3 = create_test_audio_file(tmp_audio_dir / "seg3.mp3")

        output_path = str(tmp_audio_dir / "final.mp3")

        segments = [
            {'audio_file_path': str(segment1), 'crossfade_duration_ms': 500},
            {'audio_file_path': str(segment2), 'crossfade_duration_ms': 500},
            {'audio_file_path': str(segment3), 'crossfade_duration_ms': 500},
        ]

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            final_path, duration = concatenator.concatenate(
                episode_id=1,
                segments=segments,
                output_path=output_path
            )

        # Assert
        assert final_path == output_path
        assert duration > 0
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "ffmpeg" in args
        assert "acrossfade" in " ".join(args)

    def test_concatenate_single_segment(self, tmp_audio_dir):
        """Should copy single segment without crossfade"""
        # Arrange
        concatenator = EpisodeConcatenator()

        segment_mp3 = create_test_audio_file(tmp_audio_dir / "segment1.mp3")
        output_path = str(tmp_audio_dir / "final.mp3")

        segments = [
            {'audio_file_path': str(segment_mp3), 'crossfade_duration_ms': 500}
        ]

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            with patch('shutil.copy2') as mock_copy:
                final_path, duration = concatenator.concatenate(
                    episode_id=1,
                    segments=segments,
                    output_path=output_path
                )

        # Assert
        assert final_path == output_path
        # Single segment should use copy, not ffmpeg crossfade
        mock_copy.assert_called_once()

    def test_concatenate_applies_final_normalization(self, tmp_audio_dir):
        """Should apply loudnorm filter after concatenation"""
        # Arrange
        concatenator = EpisodeConcatenator()

        segment1 = create_test_audio_file(tmp_audio_dir / "seg1.mp3")
        segment2 = create_test_audio_file(tmp_audio_dir / "seg2.mp3")
        output_path = str(tmp_audio_dir / "final.mp3")

        segments = [
            {'audio_file_path': str(segment1), 'crossfade_duration_ms': 500},
            {'audio_file_path': str(segment2), 'crossfade_duration_ms': 500},
        ]

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            final_path, duration = concatenator.concatenate(
                episode_id=1,
                segments=segments,
                output_path=output_path,
                normalize=True
            )

        # Assert
        args = mock_run.call_args[0][0]
        args_str = " ".join(args)
        assert "loudnorm" in args_str

    def test_concatenate_respects_segment_order(self, tmp_audio_dir):
        """Should concatenate segments in sequence_number order"""
        # Arrange
        concatenator = EpisodeConcatenator()

        # Create segments out of order
        segment_b = create_test_audio_file(tmp_audio_dir / "seg_b.mp3")
        segment_a = create_test_audio_file(tmp_audio_dir / "seg_a.mp3")
        segment_c = create_test_audio_file(tmp_audio_dir / "seg_c.mp3")

        output_path = str(tmp_audio_dir / "final.mp3")

        # Segments provided out of order, but should be sorted by sequence_number
        segments = [
            {'audio_file_path': str(segment_b), 'sequence_number': 2, 'crossfade_duration_ms': 500},
            {'audio_file_path': str(segment_a), 'sequence_number': 1, 'crossfade_duration_ms': 500},
            {'audio_file_path': str(segment_c), 'sequence_number': 3, 'crossfade_duration_ms': 500},
        ]

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            final_path, duration = concatenator.concatenate(
                episode_id=1,
                segments=segments,
                output_path=output_path
            )

        # Assert
        # Verify segments were sorted before concatenation
        args = mock_run.call_args[0][0]
        # Input files should be in correct order (a, b, c)
        input_files_str = " ".join(args)
        assert input_files_str.index("seg_a") < input_files_str.index("seg_b")
        assert input_files_str.index("seg_b") < input_files_str.index("seg_c")

    def test_concatenate_handles_missing_file(self, tmp_audio_dir):
        """Should raise clear error if segment file is missing"""
        # Arrange
        concatenator = EpisodeConcatenator()

        segments = [
            {'audio_file_path': '/nonexistent/file.mp3', 'crossfade_duration_ms': 500}
        ]

        # Act & Assert
        with pytest.raises(FileNotFoundError, match="Segment file not found"):
            concatenator.concatenate(
                episode_id=1,
                segments=segments,
                output_path=str(tmp_audio_dir / "final.mp3")
            )

    def test_concatenate_with_custom_crossfade_duration(self, tmp_audio_dir):
        """Should support different crossfade durations per segment"""
        # Arrange
        concatenator = EpisodeConcatenator()

        segment1 = create_test_audio_file(tmp_audio_dir / "seg1.mp3")
        segment2 = create_test_audio_file(tmp_audio_dir / "seg2.mp3")
        segment3 = create_test_audio_file(tmp_audio_dir / "seg3.mp3")

        output_path = str(tmp_audio_dir / "final.mp3")

        segments = [
            {'audio_file_path': str(segment1), 'crossfade_duration_ms': 300},  # 0.3s
            {'audio_file_path': str(segment2), 'crossfade_duration_ms': 700},  # 0.7s
            {'audio_file_path': str(segment3), 'crossfade_duration_ms': 500},  # 0.5s
        ]

        # Act
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            final_path, duration = concatenator.concatenate(
                episode_id=1,
                segments=segments,
                output_path=output_path
            )

        # Assert
        args = mock_run.call_args[0][0]
        # Crossfade durations should be in filter (converted to seconds)
        args_str = " ".join(args)
        # Verify crossfade parameters are present
        assert "d=0.3" in args_str or "d=0.7" in args_str or "d=0.5" in args_str
