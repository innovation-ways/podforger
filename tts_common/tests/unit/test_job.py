"""
Unit tests for TTSJob model.

Tests job creation, equality, and from_row factory method.
"""

import pytest
from typing import Any

from tts_common.models.job import TTSJob


class TestTTSJobCreation:
    """Tests for TTSJob creation."""

    def test_tts_job_creation(self) -> None:
        """Test TTSJob creation with all fields."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav", "voice2.wav"],
            num_speakers=2,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        assert job.job_id == 1
        assert job.segment_id == 100
        assert job.script_text == "Hello world"
        assert len(job.voice_files) == 2
        assert job.num_speakers == 2
        assert job.language_code == "en"
        assert job.retry_count == 0
        assert job.max_retries == 3

    def test_tts_job_single_speaker(self) -> None:
        """Test TTSJob creation with single speaker."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        assert len(job.voice_files) == 1
        assert job.num_speakers == 1


class TestTTSJobEquality:
    """Tests for TTSJob equality."""

    def test_tts_job_equality_same_data(self) -> None:
        """Test two jobs with same data are equal."""
        job1 = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        job2 = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        assert job1 == job2

    def test_tts_job_inequality_different_id(self) -> None:
        """Test jobs with different IDs are not equal."""
        job1 = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        job2 = TTSJob(
            job_id=2,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        assert job1 != job2


class TestFromRow:
    """Tests for from_row factory method."""

    def test_from_row_json_string(self, sample_job_row: dict[str, Any]) -> None:
        """Test from_row parses JSON string voice_files."""
        job = TTSJob.from_row(sample_job_row)
        assert job.job_id == 1
        assert job.segment_id == 100
        assert job.script_text == "Hello world. This is a test."
        assert job.voice_files == ["voice1.wav", "voice2.wav"]
        assert job.num_speakers == 2
        assert job.language_code == "en"
        assert job.retry_count == 0
        assert job.max_retries == 3

    def test_from_row_already_parsed(self, sample_job_row_parsed: dict[str, Any]) -> None:
        """Test from_row handles already-parsed voice_files."""
        job = TTSJob.from_row(sample_job_row_parsed)
        assert job.voice_files == ["voice1.wav", "voice2.wav"]

    def test_from_row_empty_voice_files(self) -> None:
        """Test from_row handles empty voice_files array."""
        row = {
            "job_id": 1,
            "segment_id": 100,
            "script_text": "Hello",
            "voice_files": "[]",
            "num_speakers": 0,
            "language_code": "en",
            "retry_count": 0,
            "max_retries": 3,
        }
        job = TTSJob.from_row(row)
        assert job.voice_files == []


class TestTTSJobRepr:
    """Tests for TTSJob string representation."""

    def test_tts_job_repr(self) -> None:
        """Test TTSJob has reasonable string representation."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )
        repr_str = repr(job)
        assert "TTSJob" in repr_str
        assert "job_id=1" in repr_str
