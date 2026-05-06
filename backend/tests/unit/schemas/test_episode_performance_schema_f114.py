"""
Unit tests for F114 Episode Performance schemas.

Tests verify camelCase serialization, field validation, and nested structure
for all performance-related Pydantic response schemas.
"""

from datetime import datetime, timezone

import pytest

from app.schemas.admin.episode_performance import (
    EpisodePerformanceResponse,
    SegmentTimingResponse,
    SubSegmentTimingResponse,
    TaskTimingResponse,
    TtsJobTimingResponse,
)


class TestTtsJobTimingResponse:
    """Tests for TtsJobTimingResponse schema."""

    def test_serializes_with_camel_case(self):
        """Verify TtsJobTimingResponse serializes to camelCase."""
        job = TtsJobTimingResponse(
            job_id=1,
            provider="chatterbox",
            status="completed",
            started_at=datetime(2026, 2, 3, 10, 5, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 2, 3, 10, 5, 4, tzinfo=timezone.utc),
            duration_secs=4.2,
            error_message=None,
        )
        data = job.model_dump(by_alias=True, mode="json")

        assert data["jobId"] == 1
        assert data["provider"] == "chatterbox"
        assert data["status"] == "completed"
        assert data["startedAt"] is not None
        assert data["completedAt"] is not None
        assert data["durationSecs"] == 4.2
        assert data["errorMessage"] is None

    def test_nullable_fields(self):
        """Verify nullable fields default to None."""
        job = TtsJobTimingResponse(
            job_id=2,
            provider="f5",
            status="pending",
        )
        data = job.model_dump(by_alias=True, mode="json")

        assert data["startedAt"] is None
        assert data["completedAt"] is None
        assert data["durationSecs"] is None
        assert data["errorMessage"] is None

    def test_with_error_message(self):
        """Verify error message is included for failed jobs."""
        job = TtsJobTimingResponse(
            job_id=3,
            provider="chatterbox",
            status="failed",
            error_message="TTS service timeout",
        )
        data = job.model_dump(by_alias=True, mode="json")

        assert data["status"] == "failed"
        assert data["errorMessage"] == "TTS service timeout"


class TestSubSegmentTimingResponse:
    """Tests for SubSegmentTimingResponse schema."""

    def test_serializes_with_nested_tts_jobs(self):
        """Verify SubSegmentTimingResponse serializes with nested TTS jobs."""
        sub = SubSegmentTimingResponse(
            sub_segment_id=201,
            sub_segment_order=1,
            sub_segment_type="article",
            status="audio_generated",
            audio_duration_seconds=8.2,
            tts_jobs=[
                TtsJobTimingResponse(
                    job_id=10,
                    provider="chatterbox",
                    status="completed",
                    duration_secs=3.1,
                )
            ],
        )
        data = sub.model_dump(by_alias=True, mode="json")

        assert data["subSegmentId"] == 201
        assert data["subSegmentOrder"] == 1
        assert data["subSegmentType"] == "article"
        assert data["audioDurationSeconds"] == 8.2
        assert len(data["ttsJobs"]) == 1
        assert data["ttsJobs"][0]["jobId"] == 10

    def test_empty_tts_jobs(self):
        """Verify empty tts_jobs list."""
        sub = SubSegmentTimingResponse(
            sub_segment_id=202,
            sub_segment_order=2,
            sub_segment_type="news_intro",
            status="pending",
        )
        data = sub.model_dump(by_alias=True, mode="json")

        assert data["ttsJobs"] == []


class TestSegmentTimingResponse:
    """Tests for SegmentTimingResponse schema."""

    def test_serializes_with_all_nested_structures(self):
        """Verify SegmentTimingResponse serializes with TTS jobs and sub-segments."""
        seg = SegmentTimingResponse(
            segment_id=501,
            segment_order=1,
            segment_type="intro",
            status="completed",
            script_length=450,
            audio_duration_seconds=12,
            created_at=datetime(2026, 2, 3, 10, 2, 0, tzinfo=timezone.utc),
            tts_jobs=[
                TtsJobTimingResponse(
                    job_id=5,
                    provider="chatterbox",
                    status="completed",
                    duration_secs=4.0,
                )
            ],
            sub_segments=[
                SubSegmentTimingResponse(
                    sub_segment_id=201,
                    sub_segment_order=1,
                    sub_segment_type="article",
                    status="audio_generated",
                    audio_duration_seconds=8.2,
                )
            ],
        )
        data = seg.model_dump(by_alias=True, mode="json")

        assert data["segmentId"] == 501
        assert data["segmentOrder"] == 1
        assert data["segmentType"] == "intro"
        assert data["scriptLength"] == 450
        assert data["audioDurationSeconds"] == 12
        assert data["createdAt"] is not None
        assert len(data["ttsJobs"]) == 1
        assert len(data["subSegments"]) == 1

    def test_empty_lists_default(self):
        """Verify empty lists default correctly."""
        seg = SegmentTimingResponse(
            segment_id=502,
            segment_order=2,
            segment_type="news",
            status="pending",
            created_at=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
        )
        data = seg.model_dump(by_alias=True, mode="json")

        assert data["ttsJobs"] == []
        assert data["subSegments"] == []
        assert data["scriptLength"] is None
        assert data["audioDurationSeconds"] is None


class TestTaskTimingResponse:
    """Tests for TaskTimingResponse schema."""

    def test_serializes_with_camel_case(self):
        """Verify TaskTimingResponse serializes to camelCase."""
        task = TaskTimingResponse(
            task_id=1234,
            task_type="episode_generation",
            status="completed",
            started_at=datetime(2026, 2, 3, 10, 0, 5, tzinfo=timezone.utc),
            completed_at=datetime(2026, 2, 3, 10, 12, 30, tzinfo=timezone.utc),
            duration_secs=745.0,
            progress_percent=100,
            error_message=None,
        )
        data = task.model_dump(by_alias=True, mode="json")

        assert data["taskId"] == 1234
        assert data["taskType"] == "episode_generation"
        assert data["status"] == "completed"
        assert data["startedAt"] is not None
        assert data["completedAt"] is not None
        assert data["durationSecs"] == 745.0
        assert data["progressPercent"] == 100
        assert data["errorMessage"] is None

    def test_failed_task_with_error(self):
        """Verify failed task includes error message."""
        task = TaskTimingResponse(
            task_id=1235,
            task_type="audio_generation",
            status="failed",
            progress_percent=50,
            error_message="TTS service unavailable",
        )
        data = task.model_dump(by_alias=True, mode="json")

        assert data["status"] == "failed"
        assert data["errorMessage"] == "TTS service unavailable"
        assert data["progressPercent"] == 50


class TestEpisodePerformanceResponse:
    """Tests for EpisodePerformanceResponse schema."""

    def test_full_response_serialization(self):
        """Verify full EpisodePerformanceResponse serializes correctly."""
        response = EpisodePerformanceResponse(
            episode_id=751,
            episode_number=42,
            podcast_id=13,
            podcast_title="AI Weekly Digest",
            title="Episode 42",
            status="completed",
            created_at=datetime(2026, 2, 3, 10, 0, 0, tzinfo=timezone.utc),
            completed_at=datetime(2026, 2, 3, 10, 12, 34, tzinfo=timezone.utc),
            wall_clock_secs=754.2,
            total_task_duration_secs=689.5,
            longest_task_type="audio_generation",
            longest_task_duration_secs=372.1,
            tasks=[
                TaskTimingResponse(
                    task_id=1234,
                    task_type="episode_generation",
                    status="completed",
                    duration_secs=745.0,
                    progress_percent=100,
                )
            ],
            segments=[
                SegmentTimingResponse(
                    segment_id=501,
                    segment_order=1,
                    segment_type="intro",
                    status="completed",
                    script_length=450,
                    audio_duration_seconds=12,
                    created_at=datetime(2026, 2, 3, 10, 2, 0, tzinfo=timezone.utc),
                )
            ],
        )
        data = response.model_dump(by_alias=True, mode="json")

        assert data["episodeId"] == 751
        assert data["episodeNumber"] == 42
        assert data["podcastId"] == 13
        assert data["podcastTitle"] == "AI Weekly Digest"
        assert data["title"] == "Episode 42"
        assert data["status"] == "completed"
        assert data["wallClockSecs"] == 754.2
        assert data["totalTaskDurationSecs"] == 689.5
        assert data["longestTaskType"] == "audio_generation"
        assert data["longestTaskDurationSecs"] == 372.1
        assert len(data["tasks"]) == 1
        assert len(data["segments"]) == 1

    def test_camel_case_aliases(self):
        """Verify all fields use camelCase aliases."""
        response = EpisodePerformanceResponse(
            episode_id=1,
            episode_number=1,
            podcast_id=1,
            podcast_title="Test",
            status="pending",
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            total_task_duration_secs=0,
        )
        data = response.model_dump(by_alias=True, mode="json")

        # All top-level keys should be camelCase
        expected_keys = {
            "episodeId",
            "episodeNumber",
            "podcastId",
            "podcastTitle",
            "title",
            "status",
            "createdAt",
            "completedAt",
            "wallClockSecs",
            "totalTaskDurationSecs",
            "longestTaskType",
            "longestTaskDurationSecs",
            "tasks",
            "segments",
        }
        assert set(data.keys()) == expected_keys

    def test_empty_tasks_and_segments(self):
        """Verify response with empty tasks and segments."""
        response = EpisodePerformanceResponse(
            episode_id=2,
            episode_number=1,
            podcast_id=1,
            podcast_title="Test",
            status="pending",
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            total_task_duration_secs=0,
        )
        data = response.model_dump(by_alias=True, mode="json")

        assert data["tasks"] == []
        assert data["segments"] == []
        assert data["wallClockSecs"] is None
        assert data["longestTaskType"] is None
        assert data["longestTaskDurationSecs"] is None

    def test_nullable_title(self):
        """Verify title can be None."""
        response = EpisodePerformanceResponse(
            episode_id=3,
            episode_number=1,
            podcast_id=1,
            podcast_title="Test",
            title=None,
            status="pending",
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            total_task_duration_secs=0,
        )
        data = response.model_dump(by_alias=True, mode="json")
        assert data["title"] is None
