"""
Unit tests for TTSJob model (DD-16).

Tests cover:
- Model creation and field validation
- Status transitions and helper methods
- Retry logic and can_retry property
- Terminal state checks
"""

from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.tts_job import TTSJob


# ============================================================================
# Model Creation Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_tts_job_with_required_fields(test_db: AsyncSession):
    """Should create TTS job with only required fields"""
    job = TTSJob(
        segment_id=123,
        script_text="Test script",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.job_id is not None
    assert job.segment_id == 123
    assert job.status == "pending"  # Default status
    assert job.retry_count == 0  # Default retry count
    assert job.max_retries == 3  # Default max retries
    assert job.submitted_at is not None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_tts_job_with_all_fields(test_db: AsyncSession):
    """Should create TTS job with all fields specified"""
    now = datetime.now(timezone.utc)

    job = TTSJob(
        segment_id=456,
        script_text="Complete test script",
        voice_files=["voice_alex.wav", "voice_sam.wav"],
        num_speakers=2,
        language_code="en",
        status="processing",
        audio_file_path="/output/segment_456.wav",
        audio_duration_seconds=45.5,
        audio_file_size_bytes=2048000,
        error_message=None,
        retry_count=1,
        max_retries=5,
        submitted_at=now,
        started_at=now,
        completed_at=None,
        processing_time_seconds=None,
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.job_id is not None
    assert job.segment_id == 456
    assert job.status == "processing"
    assert job.retry_count == 1
    assert job.max_retries == 5
    assert job.voice_files == ["voice_alex.wav", "voice_sam.wav"]


# ============================================================================
# Status Transition Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_mark_as_processing(pending_tts_job: TTSJob, test_db: AsyncSession):
    """Should mark pending job as processing"""
    assert pending_tts_job.status == "pending"
    assert pending_tts_job.started_at is None

    pending_tts_job.mark_as_processing()
    await test_db.commit()
    await test_db.refresh(pending_tts_job)

    assert pending_tts_job.status == "processing"
    assert pending_tts_job.started_at is not None
    assert isinstance(pending_tts_job.started_at, datetime)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_mark_as_completed(processing_tts_job: TTSJob, test_db: AsyncSession):
    """Should mark processing job as completed with audio metadata"""
    assert processing_tts_job.status == "processing"
    assert processing_tts_job.completed_at is None

    processing_tts_job.mark_as_completed(
        audio_file_path="/output/segment_123.wav",
        audio_duration_seconds=60.0,
        audio_file_size_bytes=3000000,
    )
    await test_db.commit()
    await test_db.refresh(processing_tts_job)

    assert processing_tts_job.status == "completed"
    assert processing_tts_job.audio_file_path == "/output/segment_123.wav"
    assert processing_tts_job.audio_duration_seconds == 60.0
    assert processing_tts_job.audio_file_size_bytes == 3000000
    assert processing_tts_job.completed_at is not None
    assert processing_tts_job.processing_time_seconds is not None
    assert processing_tts_job.processing_time_seconds > 0


@pytest.mark.unit
@pytest.mark.asyncio
async def test_mark_as_failed(processing_tts_job: TTSJob, test_db: AsyncSession):
    """Should mark processing job as failed with error message"""
    assert processing_tts_job.status == "processing"
    assert processing_tts_job.error_message is None
    original_retry_count = processing_tts_job.retry_count

    processing_tts_job.mark_as_failed("GPU out of memory")
    await test_db.commit()
    await test_db.refresh(processing_tts_job)

    assert processing_tts_job.status == "failed"
    assert processing_tts_job.error_message == "GPU out of memory"
    assert processing_tts_job.completed_at is not None
    assert processing_tts_job.retry_count == original_retry_count + 1


# ============================================================================
# Retry Logic Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_can_retry_when_under_max_retries(failed_tts_job: TTSJob):
    """Should allow retry when retry_count < max_retries"""
    failed_tts_job.retry_count = 1
    failed_tts_job.max_retries = 3

    assert failed_tts_job.can_retry is True


@pytest.mark.unit
@pytest.mark.asyncio
async def test_cannot_retry_when_at_max_retries(failed_tts_job: TTSJob):
    """Should not allow retry when retry_count >= max_retries"""
    failed_tts_job.retry_count = 3
    failed_tts_job.max_retries = 3

    assert failed_tts_job.can_retry is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_cannot_retry_when_over_max_retries(failed_tts_job: TTSJob):
    """Should not allow retry when retry_count > max_retries"""
    failed_tts_job.retry_count = 5
    failed_tts_job.max_retries = 3

    assert failed_tts_job.can_retry is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_reset_for_retry(failed_tts_job: TTSJob, test_db: AsyncSession):
    """Should reset failed job for retry"""
    assert failed_tts_job.status == "failed"
    assert failed_tts_job.error_message is not None
    assert failed_tts_job.audio_file_path is None

    failed_tts_job.reset_for_retry()
    await test_db.commit()
    await test_db.refresh(failed_tts_job)

    assert failed_tts_job.status == "pending"
    assert failed_tts_job.error_message is None
    assert failed_tts_job.started_at is None
    assert failed_tts_job.completed_at is None
    assert failed_tts_job.processing_time_seconds is None
    assert failed_tts_job.audio_file_path is None
    assert failed_tts_job.audio_duration_seconds is None
    assert failed_tts_job.audio_file_size_bytes is None


# ============================================================================
# Terminal State Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_is_terminal_completed(completed_tts_job: TTSJob):
    """Completed jobs should be in terminal state"""
    assert completed_tts_job.is_terminal is True


@pytest.mark.unit
@pytest.mark.asyncio
async def test_is_terminal_failed(failed_tts_job: TTSJob):
    """Failed jobs should be in terminal state"""
    assert failed_tts_job.is_terminal is True


@pytest.mark.unit
@pytest.mark.asyncio
async def test_is_not_terminal_pending(pending_tts_job: TTSJob):
    """Pending jobs should not be in terminal state"""
    assert pending_tts_job.is_terminal is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_is_not_terminal_processing(processing_tts_job: TTSJob):
    """Processing jobs should not be in terminal state"""
    assert processing_tts_job.is_terminal is False


# ============================================================================
# Edge Cases and Validation Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_processing_time_calculation(test_db: AsyncSession):
    """Should correctly calculate processing time"""
    job = TTSJob(
        segment_id=789,
        script_text="Test",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Start processing
    job.mark_as_processing()
    await test_db.commit()
    await test_db.refresh(job)

    # Complete after some time
    job.mark_as_completed(
        audio_file_path="/output/test.wav",
        audio_duration_seconds=30.0,
        audio_file_size_bytes=1500000,
    )
    await test_db.commit()
    await test_db.refresh(job)

    assert job.processing_time_seconds is not None
    assert job.processing_time_seconds > 0
    # Should be calculated from started_at to completed_at
    expected_time = (job.completed_at - job.started_at).total_seconds()
    assert abs(job.processing_time_seconds - expected_time) < 0.1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_multiple_retries_increment_count(test_db: AsyncSession):
    """Should increment retry count on each failure"""
    job = TTSJob(
        segment_id=999,
        script_text="Test",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.retry_count == 0

    # First failure
    job.mark_as_processing()
    job.mark_as_failed("Error 1")
    await test_db.commit()
    await test_db.refresh(job)
    assert job.retry_count == 1

    # Retry and fail again
    job.reset_for_retry()
    job.mark_as_processing()
    job.mark_as_failed("Error 2")
    await test_db.commit()
    await test_db.refresh(job)
    assert job.retry_count == 2

    # Retry and fail again
    job.reset_for_retry()
    job.mark_as_processing()
    job.mark_as_failed("Error 3")
    await test_db.commit()
    await test_db.refresh(job)
    assert job.retry_count == 3

    # Can no longer retry
    assert job.can_retry is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_voice_files_array_storage(test_db: AsyncSession):
    """Should correctly store and retrieve voice_files array"""
    voice_files = ["voice_1.wav", "voice_2.wav", "voice_3.wav", "voice_4.wav"]

    job = TTSJob(
        segment_id=111,
        script_text="Multi-speaker test",
        voice_files=voice_files,
        num_speakers=4,
        language_code="en",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.voice_files == voice_files
    assert len(job.voice_files) == 4
    assert job.voice_files[0] == "voice_1.wav"
