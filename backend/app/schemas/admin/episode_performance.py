"""
Pydantic schemas for Episode Generation Performance Dashboard (F114).

Response schemas for the GET /api/v1/admin/episodes/{episode_id}/performance endpoint.
All fields use camelCase aliases for frontend consumption.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TtsJobTimingResponse(BaseModel):
    """TTS job timing data."""

    job_id: int = Field(alias="jobId")
    provider: str
    status: str
    started_at: datetime | None = Field(None, alias="startedAt")
    completed_at: datetime | None = Field(None, alias="completedAt")
    duration_secs: float | None = Field(None, alias="durationSecs")
    error_message: str | None = Field(None, alias="errorMessage")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class SubSegmentTimingResponse(BaseModel):
    """Sub-segment timing data (F111)."""

    sub_segment_id: int = Field(alias="subSegmentId")
    sub_segment_order: int = Field(alias="subSegmentOrder")
    sub_segment_type: str = Field(alias="subSegmentType")
    status: str
    audio_duration_seconds: float | None = Field(None, alias="audioDurationSeconds")
    tts_jobs: list[TtsJobTimingResponse] = Field(default_factory=list, alias="ttsJobs")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class SegmentTimingResponse(BaseModel):
    """Segment timing data."""

    segment_id: int = Field(alias="segmentId")
    segment_order: int = Field(alias="segmentOrder")
    segment_type: str = Field(alias="segmentType")
    status: str
    script_length: int | None = Field(None, alias="scriptLength")
    audio_duration_seconds: float | None = Field(None, alias="audioDurationSeconds")
    created_at: datetime = Field(alias="createdAt")
    tts_jobs: list[TtsJobTimingResponse] = Field(default_factory=list, alias="ttsJobs")
    sub_segments: list[SubSegmentTimingResponse] = Field(default_factory=list, alias="subSegments")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class TaskTimingResponse(BaseModel):
    """Task pipeline timing data."""

    task_id: int = Field(alias="taskId")
    task_type: str = Field(alias="taskType")
    status: str
    started_at: datetime | None = Field(None, alias="startedAt")
    completed_at: datetime | None = Field(None, alias="completedAt")
    duration_secs: float | None = Field(None, alias="durationSecs")
    progress_percent: int = Field(alias="progressPercent")
    error_message: str | None = Field(None, alias="errorMessage")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class EpisodePerformanceResponse(BaseModel):
    """Full episode performance data."""

    episode_id: int = Field(alias="episodeId")
    episode_number: int = Field(alias="episodeNumber")
    podcast_id: int = Field(alias="podcastId")
    podcast_title: str = Field(alias="podcastTitle")
    title: str | None = None
    status: str
    created_at: datetime = Field(alias="createdAt")
    completed_at: datetime | None = Field(None, alias="completedAt")
    wall_clock_secs: float | None = Field(None, alias="wallClockSecs")
    total_task_duration_secs: float = Field(alias="totalTaskDurationSecs")
    longest_task_type: str | None = Field(None, alias="longestTaskType")
    longest_task_duration_secs: float | None = Field(None, alias="longestTaskDurationSecs")
    tasks: list[TaskTimingResponse] = Field(default_factory=list)
    segments: list[SegmentTimingResponse] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)
