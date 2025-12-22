"""
Integration tests for VibeVoice TTS Client - Direct Database Pattern (F090 Phase 3).

Tests TTS job submission and polling via database integration.
Includes tests for separated queue/processing timeouts from podforger_config.
"""

import asyncio
from datetime import datetime, timezone

import pytest
from sqlalchemy import text

from app.services.vibevoice_client import (
    DEFAULT_PROCESSING_TIMEOUT,
    DEFAULT_QUEUE_TIMEOUT,
    TTSJobStatus,
    VibeVoiceClient,
)


@pytest.fixture
def client():
    """Create client instance with short timeouts for testing."""
    return VibeVoiceClient(poll_interval=0.1, queue_timeout=10, processing_timeout=10)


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
    async def test_wait_queue_timeout_on_pending(self, db_session):
        """
        GIVEN job that stays pending (not picked up by worker)
        WHEN queue_timeout is exceeded
        THEN raises TimeoutError with queue timeout message
        """
        # Use very short queue timeout for this test
        client = VibeVoiceClient(poll_interval=0.05, queue_timeout=0.2, processing_timeout=10)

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

        with pytest.raises(TimeoutError, match="timed out waiting in queue"):
            await client.wait_for_tts_job_completion(db_session, job_id)

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_wait_processing_timeout(self, db_session):
        """
        GIVEN job that transitions to processing but doesn't complete
        WHEN processing_timeout is exceeded
        THEN raises TimeoutError with processing timeout message
        """
        # Use very short processing timeout for this test
        client = VibeVoiceClient(poll_interval=0.05, queue_timeout=60, processing_timeout=0.2)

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
            script_text="Test processing timeout",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Immediately mark job as processing (simulating worker pickup)
        await db_session.execute(
            text(
                """
                UPDATE tts_jobs
                SET status = 'processing',
                    started_at = NOW()
                WHERE job_id = :job_id
            """
            ),
            {"job_id": job_id},
        )
        await db_session.commit()

        # Wait should timeout on processing (not queue)
        with pytest.raises(TimeoutError, match="timed out during processing"):
            await client.wait_for_tts_job_completion(db_session, job_id)

        # Cleanup
        await db_session.execute(
            text("DELETE FROM tts_jobs WHERE job_id = :job_id"),
            {"job_id": job_id},
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_wait_no_queue_timeout_with_zero(self, db_session):
        """
        GIVEN queue_timeout=0 (unlimited queue wait)
        WHEN job stays pending
        THEN no TimeoutError for queue (but can still timeout on processing)
        """
        # Use zero queue timeout (unlimited) and very short processing timeout
        client = VibeVoiceClient(poll_interval=0.05, queue_timeout=0, processing_timeout=0.2)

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
            script_text="Test zero queue timeout",
            voice_files=["voice.wav"],
            num_speakers=1,
        )

        # Simulate a brief wait in pending state, then move to processing
        async def transition_to_processing():
            await asyncio.sleep(0.15)  # Stay pending briefly
            await db_session.execute(
                text(
                    """
                    UPDATE tts_jobs
                    SET status = 'processing',
                        started_at = NOW()
                    WHERE job_id = :job_id
                """
                ),
                {"job_id": job_id},
            )
            await db_session.commit()

        # Start the transition task
        transition_task = asyncio.create_task(transition_to_processing())

        # Wait should NOT timeout while pending (queue_timeout=0)
        # but WILL timeout during processing (processing_timeout=0.2)
        with pytest.raises(TimeoutError, match="timed out during processing"):
            await client.wait_for_tts_job_completion(db_session, job_id)

        await transition_task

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
        client = VibeVoiceClient(poll_interval=0.05, queue_timeout=5, processing_timeout=5)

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
        client = VibeVoiceClient(poll_interval=0.05, queue_timeout=5, processing_timeout=5)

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


class TestTimeoutConfigIntegration:
    """Integration tests for timeout configuration from podforger_config table."""

    @pytest.mark.asyncio
    async def test_get_timeout_config_from_database(self, db_session):
        """
        GIVEN timeout configs exist in podforger_config table
        WHEN _get_timeout_config is called with None timeouts
        THEN returns values from database
        """
        # First delete existing configs, then insert test values
        await db_session.execute(
            text(
                """
                DELETE FROM podforger_config
                WHERE module = 'worker'
                AND config_key IN ('tts_job_queue_timeout', 'tts_job_processing_timeout')
            """
            )
        )
        await db_session.execute(
            text(
                """
                INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
                VALUES
                    ('worker', 'tts_job_queue_timeout', '7200', 'integer', 'Test queue timeout', true, CURRENT_DATE, CURRENT_DATE),
                    ('worker', 'tts_job_processing_timeout', '1800', 'integer', 'Test processing timeout', true, CURRENT_DATE, CURRENT_DATE)
            """
            )
        )
        await db_session.commit()

        # Create client without explicit timeouts (should load from config)
        client = VibeVoiceClient(poll_interval=1)

        # Call the internal method to get config
        queue_timeout, processing_timeout = await client._get_timeout_config(db_session)

        assert queue_timeout == 7200
        assert processing_timeout == 1800

        # Cleanup - restore default values
        await db_session.execute(
            text(
                """
                UPDATE podforger_config
                SET config_value = '3600'
                WHERE module = 'worker' AND config_key = 'tts_job_queue_timeout'
            """
            )
        )
        await db_session.execute(
            text(
                """
                UPDATE podforger_config
                SET config_value = '900'
                WHERE module = 'worker' AND config_key = 'tts_job_processing_timeout'
            """
            )
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_get_timeout_config_uses_explicit_values(self, db_session):
        """
        GIVEN explicit timeout values set in constructor
        WHEN _get_timeout_config is called
        THEN returns explicit values (ignores database)
        """
        # Create client with explicit timeouts
        client = VibeVoiceClient(poll_interval=1, queue_timeout=100, processing_timeout=200)

        # Call the internal method
        queue_timeout, processing_timeout = await client._get_timeout_config(db_session)

        assert queue_timeout == 100
        assert processing_timeout == 200

    @pytest.mark.asyncio
    async def test_get_timeout_config_partial_explicit(self, db_session):
        """
        GIVEN only queue_timeout set explicitly
        WHEN _get_timeout_config is called
        THEN queue_timeout from explicit, processing_timeout from database
        """
        # First delete existing config, then insert test value
        await db_session.execute(
            text(
                """
                DELETE FROM podforger_config
                WHERE module = 'worker' AND config_key = 'tts_job_processing_timeout'
            """
            )
        )
        await db_session.execute(
            text(
                """
                INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
                VALUES ('worker', 'tts_job_processing_timeout', '999', 'integer', 'Test timeout', true, CURRENT_DATE, CURRENT_DATE)
            """
            )
        )
        await db_session.commit()

        # Create client with only queue_timeout set
        client = VibeVoiceClient(poll_interval=1, queue_timeout=500)

        # Call the internal method
        queue_timeout, processing_timeout = await client._get_timeout_config(db_session)

        # queue_timeout should be explicit value
        assert queue_timeout == 500
        # processing_timeout should be from database
        assert processing_timeout == 999

        # Cleanup
        await db_session.execute(
            text(
                """
                UPDATE podforger_config
                SET config_value = '900'
                WHERE module = 'worker' AND config_key = 'tts_job_processing_timeout'
            """
            )
        )
        await db_session.commit()

    @pytest.mark.asyncio
    async def test_get_timeout_config_uses_defaults_when_not_in_db(self, db_session):
        """
        GIVEN timeout configs do NOT exist in database
        WHEN _get_timeout_config is called
        THEN returns default values
        """
        # Remove any existing config values temporarily
        await db_session.execute(
            text(
                """
                DELETE FROM podforger_config
                WHERE module = 'worker'
                AND config_key IN ('tts_job_queue_timeout', 'tts_job_processing_timeout')
            """
            )
        )
        await db_session.commit()

        # Create client without explicit timeouts
        client = VibeVoiceClient(poll_interval=1)

        # Call the internal method
        queue_timeout, processing_timeout = await client._get_timeout_config(db_session)

        # Should use defaults
        assert queue_timeout == DEFAULT_QUEUE_TIMEOUT
        assert processing_timeout == DEFAULT_PROCESSING_TIMEOUT

        # Restore config values
        await db_session.execute(
            text(
                """
                INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
                VALUES
                    ('worker', 'tts_job_queue_timeout', '3600', 'integer', 'Max queue wait time', true, CURRENT_DATE, CURRENT_DATE),
                    ('worker', 'tts_job_processing_timeout', '900', 'integer', 'Max processing time', true, CURRENT_DATE, CURRENT_DATE)
            """
            )
        )
        await db_session.commit()
