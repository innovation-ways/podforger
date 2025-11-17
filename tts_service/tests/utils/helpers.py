"""
Test helper functions for TTS tests.

Provides utility functions for test assertions and validations.
"""

from pathlib import Path
from typing import Dict, Any


def assert_audio_file_valid(file_path: str, min_size_bytes: int = 44):
    """
    Assert that an audio file exists and has valid structure.

    Args:
        file_path: Path to audio file
        min_size_bytes: Minimum expected file size

    Raises:
        AssertionError: If file is invalid
    """
    path = Path(file_path)
    assert path.exists(), f"Audio file does not exist: {file_path}"
    assert path.stat().st_size >= min_size_bytes, f"Audio file too small: {path.stat().st_size} bytes"
    assert path.suffix in ['.wav', '.mp3', '.ogg'], f"Invalid audio format: {path.suffix}"


def assert_wav_header_valid(file_path: str):
    """
    Assert that a WAV file has valid header structure.

    Args:
        file_path: Path to WAV file

    Raises:
        AssertionError: If WAV header is invalid
    """
    path = Path(file_path)
    assert path.exists(), f"WAV file does not exist: {file_path}"

    with open(path, 'rb') as f:
        # Read RIFF header
        riff = f.read(4)
        assert riff == b'RIFF', f"Invalid RIFF header: {riff}"

        # Read file size
        file_size = int.from_bytes(f.read(4), 'little')
        assert file_size > 0, "Invalid file size in header"

        # Read WAVE identifier
        wave = f.read(4)
        assert wave == b'WAVE', f"Invalid WAVE identifier: {wave}"


def assert_metadata_complete(metadata: Dict[str, Any]):
    """
    Assert that audio metadata contains all required fields.

    Args:
        metadata: Audio metadata dictionary

    Raises:
        AssertionError: If metadata is incomplete
    """
    required_fields = ['duration', 'sample_rate']
    for field in required_fields:
        assert field in metadata, f"Missing metadata field: {field}"
        assert metadata[field] is not None, f"Metadata field is None: {field}"


def assert_segment_data_valid(segment: Dict[str, Any]):
    """
    Assert that segment data contains all required fields.

    Args:
        segment: Segment data dictionary

    Raises:
        AssertionError: If segment data is invalid
    """
    required_fields = [
        'id', 'episode_id', 'segment_type', 'script_content',
        'sequence_number', 'status', 'participating_casters'
    ]
    for field in required_fields:
        assert field in segment, f"Missing segment field: {field}"
        assert segment[field] is not None, f"Segment field is None: {field}"


def count_speakers_in_script(script: str) -> int:
    """
    Count the number of unique speakers in a script.

    Args:
        script: Multi-speaker script text

    Returns:
        Number of unique speakers
    """
    speakers = set()
    for line in script.split('\n'):
        line = line.strip()
        if line.startswith('Speaker '):
            speaker_id = line.split(':')[0].replace('Speaker ', '')
            speakers.add(speaker_id)
    return len(speakers)


def extract_script_lines(script: str) -> list:
    """
    Extract individual script lines with speaker assignments.

    Args:
        script: Multi-speaker script text

    Returns:
        List of (speaker_id, text) tuples
    """
    lines = []
    for line in script.split('\n'):
        line = line.strip()
        if line and ':' in line:
            speaker_part, text = line.split(':', 1)
            if speaker_part.startswith('Speaker '):
                speaker_id = speaker_part.replace('Speaker ', '')
                lines.append((speaker_id, text.strip()))
    return lines


def calculate_expected_duration(script: str, words_per_minute: int = 150) -> float:
    """
    Calculate expected audio duration based on script length.

    Args:
        script: Script text
        words_per_minute: Average speaking rate

    Returns:
        Expected duration in seconds
    """
    # Remove speaker labels
    text = ' '.join([line.split(':', 1)[1] if ':' in line else line for line in script.split('\n')])
    word_count = len(text.split())
    duration_minutes = word_count / words_per_minute
    return duration_minutes * 60


def validate_sequence_numbers(segments: list) -> bool:
    """
    Validate that segment sequence numbers are consecutive.

    Args:
        segments: List of segment dictionaries

    Returns:
        True if sequence is valid
    """
    sorted_segments = sorted(segments, key=lambda s: s['sequence_number'])
    expected = 1
    for segment in sorted_segments:
        if segment['sequence_number'] != expected:
            return False
        expected += 1
    return True


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds as human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string (e.g., "1m 30s")
    """
    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)
    if minutes > 0:
        return f"{minutes}m {remaining_seconds}s"
    return f"{remaining_seconds}s"
