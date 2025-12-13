"""
Integration tests for VibeVoice TTS Client - Direct Database Pattern (F090 Phase 3).

Tests TTS job submission and polling via database integration.
"""

import asyncio

import pytest
from sqlalchemy import text

from app.services.vibevoice_client import TTSJobStatus, VibeVoiceClient


@pytest.fixture
def client():
    """Create client instance with short timeouts for testing."""
    return VibeVoiceClient(poll_interval=0.1, job_timeout=10)


class TestSubmitTTSJobIntegration:
    """Integration tests for submit_tts_job with real database."""

    @pytest.mark.asyncio
    async def test_submit_creates_job_in_database(self, client, db_session):
        """
        GIVEN valid job parameters
        WHEN submit_tts_job is called
        THEN creates job record in tts_jobs table
        """
        # First we need a segment to reference - get or create one
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            # Skip if no segments exist in test db
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Speaker 0: Hello world",
            voice_files=["test_voice.wav"],
            num_speakers=1,
            language="en",
        )

        # Verify job was created
        assert job_id > 0

        # Check job exists in database
        result = await db_session.execute(
            text("SELECT status, tts_provider FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        row = result.first()

        assert row is not None
        assert row[0] == "pending"
        assert row[1] == "vibevoice"

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_submit_stores_voice_files_as_json(self, client, db_session):
        """
        GIVEN multiple voice files
        WHEN submit_tts_job is called
        THEN stores voice_files as JSON array
        """
        # Get a segment
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]
        voice_files = ["voice1.wav", "voice2.wav"]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Speaker 0: Hi\nSpeaker 1: Hello",
            voice_files=voice_files,
            num_speakers=2,
        )

        # Check voice_files stored correctly
        result = await db_session.execute(
            text("SELECT voice_files FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        row = result.first()

        assert row is not None
        # voice_files is stored as JSON string
        import json

        stored_voices = json.loads(row[0])
        assert stored_voices == voice_files

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_submit_validates_empty_script(self, client, db_session):
        """
        GIVEN empty script text
        WHEN submit_tts_job is called
        THEN raises ValueError before database access
        """
        with pytest.raises(ValueError, match="Script text cannot be empty"):
            await client.submit_tts_job(
                db=db_session,
                segment_id=1,
                script_text="",
                voice_files=["voice.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_submit_validates_speaker_count(self, client, db_session):
        """
        GIVEN invalid num_speakers
        WHEN submit_tts_job is called
        THEN raises ValueError before database access
        """
        with pytest.raises(ValueError, match="num_speakers must be between"):
            await client.submit_tts_job(
                db=db_session,
                segment_id=1,
                script_text="Hello",
                voice_files=["voice.wav"],
                num_speakers=5,
            )


class TestPollTTSJobIntegration:
    """Integration tests for poll_tts_job with real database."""

    @pytest.mark.asyncio
    async def test_poll_returns_job_data(self, client, db_session):
        """
        GIVEN existing job in database
        WHEN poll_tts_job is called
        THEN returns job data dictionary
        """
        # Create a test job
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test polling",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Poll the job
        job_data = await client.poll_tts_job(db_session, job_id)

        assert job_data["job_id"] == job_id
        assert job_data["segment_id"] == segment_id
        assert job_data["status"] == TTSJobStatus.PENDING

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_poll_not_found_raises(self, client, db_session):
        """
        GIVEN non-existent job_id
        WHEN poll_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="not found"):
            await client.poll_tts_job(db_session, 999999)


class TestWaitForCompletionIntegration:
    """Integration tests for wait_for_tts_job_completion with real database."""

    @pytest.mark.asyncio
    async def test_wait_timeout_on_pending(self, db_session):
        """
        GIVEN job that stays pending
        WHEN wait_for_tts_job_completion exceeds timeout
        THEN raises TimeoutError
        """
        # Use very short timeout for this test
        client = VibeVoiceClient(poll_interval=0.05, job_timeout=0.2)

        # Create a job that will stay pending
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test timeout",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        with pytest.raises(TimeoutError):
            await client.wait_for_tts_job_completion(db_session, job_id)

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_wait_returns_path_on_completion(self, db_session):
        """
        GIVEN job that completes during wait
        WHEN wait_for_tts_job_completion is called
        THEN returns audio_file_path
        """
        client = VibeVoiceClient(poll_interval=0.05, job_timeout=5)

        # Create a job
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test completion",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Simulate job completion in a background task
        async def complete_job():
            await asyncio.sleep(0.1)
            await db_session.execute(
                text(
                    """
                    UPDATE tts_jobs
                    SET status = 'completed',
                        audio_file_path = '/output/test_job.mp3',
                        audio_duration_seconds = 10.5
                    WHERE job_id = :job_id
                """
                ),
                {"job_id": job_id},
            )
            await db_session.commit()

        # Start completion task
        completion_task = asyncio.create_task(complete_job())

        # Wait for job
        audio_path = await client.wait_for_tts_job_completion(db_session, job_id)

        # Wait for completion task to finish
        await completion_task

        assert audio_path == "/output/test_job.mp3"

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_wait_raises_on_failure(self, db_session):
        """
        GIVEN job that fails
        WHEN wait_for_tts_job_completion is called
        THEN raises RuntimeError with error message
        """
        client = VibeVoiceClient(poll_interval=0.05, job_timeout=5)

        # Create a job
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test failure",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Simulate job failure
        async def fail_job():
            await asyncio.sleep(0.1)
            await db_session.execute(
                text(
                    """
                    UPDATE tts_jobs
                    SET status = 'failed',
                        error_message = 'GPU out of memory'
                    WHERE job_id = :job_id
                """
                ),
                {"job_id": job_id},
            )
            await db_session.commit()

        # Start failure task
        failure_task = asyncio.create_task(fail_job())

        # Wait for job (should raise)
        with pytest.raises(RuntimeError, match="GPU out of memory"):
            await client.wait_for_tts_job_completion(db_session, job_id)

        await failure_task

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()


class TestRetryTTSJobIntegration:
    """Integration tests for retry_tts_job with real database."""

    @pytest.mark.asyncio
    async def test_retry_resets_failed_job(self, client, db_session):
        """
        GIVEN failed job with retries remaining
        WHEN retry_tts_job is called
        THEN resets status to pending and increments retry_count
        """
        # Create and fail a job
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test retry",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Mark as failed
        await db_session.execute(
            text(
                """
                UPDATE tts_jobs
                SET status = 'failed',
                    error_message = 'Test error',
                    retry_count = 1
                WHERE job_id = :job_id
            """
            ),
            {"job_id": job_id},
        )
        await db_session.commit()

        # Retry the job
        result = await client.retry_tts_job(db_session, job_id)

        assert result["status"] == TTSJobStatus.PENDING
        assert result["retry_count"] == 2
        assert result["error_message"] is None

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_retry_max_exceeded(self, client, db_session):
        """
        GIVEN failed job with max retries reached
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        # Create and fail a job with max retries
        result = await db_session.execute(
            text("SELECT segment_id FROM episode_segments LIMIT 1")
        )
        row = result.first()

        if not row:
            pytest.skip("No segments in test database")

        segment_id = row[0]

        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=segment_id,
            script_text="Test max retries",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Mark as failed with max retries reached
        await db_session.execute(
            text(
                """
                UPDATE tts_jobs
                SET status = 'failed',
                    error_message = 'Persistent error',
                    retry_count = 3
                WHERE job_id = :job_id
            """
            ),
            {"job_id": job_id},
        )
        await db_session.commit()

        with pytest.raises(ValueError, match="max retries"):
            await client.retry_tts_job(db_session, job_id)

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()
