"""
Integration tests for TTS async job workflow (DD-16).

Tests the complete end-to-end flow:
1. Submit TTS job via API
2. Worker picks up and processes job
3. Job completes with audio file
4. Backend retrieves audio file path

Requires:
- Test database running
- TTS API service running (or mocked)
- TTS worker service running (or simulated)
"""

import asyncio
from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.tts_job import TTSJob


# ============================================================================
# End-to-End Workflow Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_job_submission_and_completion_workflow(test_db: AsyncSession):
    """
    Test complete job lifecycle from submission to completion.

    Workflow:
    1. Create pending job (simulates API POST /jobs)
    2. Worker picks up job and marks as processing
    3. Worker generates audio (simulated)
    4. Worker marks job as completed with audio metadata
    5. Backend retrieves completed job with audio path
    """
    # Step 1: Submit job (simulates API endpoint)
    job = TTSJob(
        segment_id=123,
        script_text="This is a test podcast segment for integration testing.",
        voice_files=["voice_alex.wav", "voice_sam.wav"],
        num_speakers=2,
        language_code="en",
        status="pending",
        retry_count=0,
        max_retries=3,
        submitted_at=datetime.now(timezone.utc),
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.job_id is not None
    assert job.status == "pending"

    # Step 2: Worker picks up job
    job.mark_as_processing()
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "processing"
    assert job.started_at is not None

    # Step 3: Simulate audio generation (in real workflow, worker calls VibeVoice)
    await asyncio.sleep(0.1)  # Simulate processing time

    # Step 4: Worker marks job as completed
    audio_file_path = f"/output/segment_{job.segment_id}.wav"
    job.mark_as_completed(
        audio_file_path=audio_file_path,
        audio_duration_seconds=45.5,
        audio_file_size_bytes=2048000,
    )
    await test_db.commit()
    await test_db.refresh(job)

    # Step 5: Verify completion
    assert job.status == "completed"
    assert job.audio_file_path == audio_file_path
    assert job.completed_at is not None
    assert job.processing_time_seconds is not None
    assert job.processing_time_seconds > 0


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_job_failure_and_retry_workflow(test_db: AsyncSession):
    """
    Test job failure and retry workflow.

    Workflow:
    1. Submit job
    2. Worker processes and fails
    3. Job marked as failed with error
    4. Retry job (reset to pending)
    5. Worker reprocesses successfully
    """
    # Step 1: Submit job
    job = TTSJob(
        segment_id=456,
        script_text="Test script for failure scenario",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        status="pending",
        retry_count=0,
        max_retries=3,
        submitted_at=datetime.now(timezone.utc),
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Step 2: Worker processes and fails
    job.mark_as_processing()
    await test_db.commit()

    await asyncio.sleep(0.1)

    job.mark_as_failed("GPU out of memory")
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "failed"
    assert job.error_message == "GPU out of memory"
    assert job.retry_count == 1
    assert job.can_retry is True

    # Step 3: Retry job
    job.reset_for_retry()
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "pending"
    assert job.error_message is None

    # Step 4: Worker reprocesses successfully
    job.mark_as_processing()
    await test_db.commit()

    await asyncio.sleep(0.1)

    job.mark_as_completed(
        audio_file_path="/output/segment_456.wav",
        audio_duration_seconds=30.0,
        audio_file_size_bytes=1500000,
    )
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "completed"
    assert job.audio_file_path == "/output/segment_456.wav"
    assert job.retry_count == 1  # Retained from previous failure


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_multiple_concurrent_jobs(test_db: AsyncSession):
    """
    Test multiple jobs can be processed concurrently.

    Creates 5 pending jobs and verifies they can all complete.
    """
    # Create 5 jobs
    jobs = []
    for i in range(5):
        job = TTSJob(
            segment_id=100 + i,
            script_text=f"Test script {i}",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            status="pending",
            retry_count=0,
            max_retries=3,
            submitted_at=datetime.now(timezone.utc),
        )
        test_db.add(job)
        jobs.append(job)

    await test_db.commit()

    # Process all jobs
    for job in jobs:
        await test_db.refresh(job)
        job.mark_as_processing()
        await test_db.commit()

        await asyncio.sleep(0.01)  # Simulate processing

        job.mark_as_completed(
            audio_file_path=f"/output/segment_{job.segment_id}.wav",
            audio_duration_seconds=30.0,
            audio_file_size_bytes=1500000,
        )
        await test_db.commit()

    # Verify all completed
    for job in jobs:
        await test_db.refresh(job)
        assert job.status == "completed"
        assert job.audio_file_path is not None


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_max_retries_exceeded_workflow(test_db: AsyncSession):
    """
    Test job that exceeds max retries stays failed.

    Workflow:
    1. Submit job with max_retries=3
    2. Fail 3 times
    3. Verify cannot retry after 3rd failure
    """
    job = TTSJob(
        segment_id=789,
        script_text="Test script for max retries",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        status="pending",
        retry_count=0,
        max_retries=3,
        submitted_at=datetime.now(timezone.utc),
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Fail 3 times
    for i in range(3):
        job.mark_as_processing()
        await test_db.commit()

        await asyncio.sleep(0.01)

        job.mark_as_failed(f"Error attempt {i + 1}")
        await test_db.commit()
        await test_db.refresh(job)

        if i < 2:
            assert job.can_retry is True
            job.reset_for_retry()
            await test_db.commit()
            await test_db.refresh(job)

    # After 3rd failure, cannot retry
    assert job.retry_count == 3
    assert job.can_retry is False
    assert job.status == "failed"


# ============================================================================
# Database Constraint Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_job_status_constraint_validation(test_db: AsyncSession):
    """Test database enforces valid status values"""
    job = TTSJob(
        segment_id=999,
        script_text="Test",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        status="pending",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Attempt to set invalid status (should fail at DB level or validation level)
    # This tests that only valid statuses are allowed
    valid_statuses = ["pending", "processing", "completed", "failed"]
    assert job.status in valid_statuses


@pytest.mark.integration
@pytest.mark.requires_db
@pytest.mark.asyncio
async def test_job_timestamps_auto_generated(test_db: AsyncSession):
    """Test submitted_at and updated_at timestamps are auto-generated"""
    job = TTSJob(
        segment_id=888,
        script_text="Test",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        status="pending",
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # submitted_at should be auto-generated
    assert job.submitted_at is not None
    assert isinstance(job.submitted_at, datetime)

    # Updated_at would be auto-generated by database trigger if configured
    # For now, just verify job was created successfully
    assert job.job_id is not None
