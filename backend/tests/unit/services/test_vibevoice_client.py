"""
Unit tests for VibeVoiceClient - Direct Database Pattern (F090 Phase 3).

Tests TTS job submission via direct database insertion.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestVibeVoiceClientInit:
    """Tests for VibeVoiceClient initialization."""

    def test_init_with_defaults(self):
        """
        GIVEN no optional parameters
        WHEN VibeVoiceClient is initialized
        THEN uses default values
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient()

        assert client.poll_interval == 5
        assert client.job_timeout == 900

    def test_init_with_custom_values(self):
        """
        GIVEN custom parameters
        WHEN VibeVoiceClient is initialized
        THEN uses custom values
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            poll_interval=10,
            job_timeout=1800,
        )

        assert client.poll_interval == 10
        assert client.job_timeout == 1800


class TestSubmitTTSJob:
    """Tests for submit_tts_job method (direct DB insertion)."""

    @pytest.fixture
    def client(self):
        """Create client instance."""
        from app.services.vibevoice_client import VibeVoiceClient

        return VibeVoiceClient(poll_interval=1, job_timeout=10)

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_submit_empty_script_raises(self, client, mock_db):
        """
        GIVEN empty script text
        WHEN submit_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="Script text cannot be empty"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="",
                voice_files=["voice.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_submit_whitespace_only_script_raises(self, client, mock_db):
        """
        GIVEN whitespace-only script text
        WHEN submit_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="Script text cannot be empty"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="   \n\t  ",
                voice_files=["voice.wav"],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_submit_empty_voice_files_raises(self, client, mock_db):
        """
        GIVEN empty voice_files list
        WHEN submit_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="At least one voice file required"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="Hello world",
                voice_files=[],
                num_speakers=1,
            )

    @pytest.mark.asyncio
    async def test_submit_zero_speakers_raises(self, client, mock_db):
        """
        GIVEN num_speakers=0
        WHEN submit_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="num_speakers must be between 1 and 4"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="Hello",
                voice_files=["voice.wav"],
                num_speakers=0,
            )

    @pytest.mark.asyncio
    async def test_submit_too_many_speakers_raises(self, client, mock_db):
        """
        GIVEN num_speakers > 4
        WHEN submit_tts_job is called
        THEN raises ValueError
        """
        with pytest.raises(ValueError, match="num_speakers must be between 1 and 4"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="Hello",
                voice_files=["voice.wav"],
                num_speakers=5,
            )

    @pytest.mark.asyncio
    async def test_submit_inserts_to_database(self, client, mock_db):
        """
        GIVEN valid parameters
        WHEN submit_tts_job is called
        THEN inserts job into database and returns job_id
        """
        # Setup mock
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 123
        mock_db.execute.return_value = mock_result

        # Execute
        job_id = await client.submit_tts_job(
            db=mock_db,
            segment_id=1,
            script_text="Speaker 0: Hello",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

        # Verify
        assert job_id == 123
        mock_db.execute.assert_called_once()
        mock_db.commit.assert_called_once()

        # Verify SQL contains INSERT INTO tts_jobs
        call_args = mock_db.execute.call_args
        sql_text = str(call_args[0][0])
        assert "INSERT INTO tts_jobs" in sql_text

    @pytest.mark.asyncio
    async def test_submit_uses_vibevoice_provider(self, client, mock_db):
        """
        GIVEN valid parameters
        WHEN submit_tts_job is called
        THEN sets tts_provider to 'vibevoice'
        """
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 456
        mock_db.execute.return_value = mock_result

        await client.submit_tts_job(
            db=mock_db,
            segment_id=1,
            script_text="Speaker 0: Hello",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

        # Verify parameters passed include vibevoice (in bind parameters dict)
        call_args = mock_db.execute.call_args
        # The second argument (index 1) contains the bind parameters dictionary
        bind_params = call_args[0][1]
        assert bind_params.get("tts_provider") == "vibevoice"

    @pytest.mark.asyncio
    async def test_submit_multi_speaker_job(self, client, mock_db):
        """
        GIVEN multi-speaker parameters
        WHEN submit_tts_job is called
        THEN creates job with correct num_speakers
        """
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 789
        mock_db.execute.return_value = mock_result

        job_id = await client.submit_tts_job(
            db=mock_db,
            segment_id=100,
            script_text="Speaker 0: Hello\nSpeaker 1: Hi there!",
            voice_files=["voice1.wav", "voice2.wav"],
            num_speakers=2,
            language="en",
        )

        assert job_id == 789
        mock_db.execute.assert_called_once()


class TestPollTTSJob:
    """Tests for poll_tts_job method (direct DB query)."""

    @pytest.fixture
    def client(self):
        """Create client instance."""
        from app.services.vibevoice_client import VibeVoiceClient

        return VibeVoiceClient(poll_interval=1, job_timeout=10)

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_poll_returns_job_data(self, client, mock_db):
        """
        GIVEN existing job
        WHEN poll_tts_job is called
        THEN returns job data dict
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "pending",
            "audio_file_path": None,
            "audio_duration_seconds": None,
            "audio_file_size_bytes": None,
            "error_message": None,
            "error_details": None,
            "retry_count": 0,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }
        mock_db.execute.return_value = mock_result

        job_data = await client.poll_tts_job(mock_db, 123)

        assert job_data["job_id"] == 123
        assert job_data["status"] == "pending"
        assert job_data["segment_id"] == 1

    @pytest.mark.asyncio
    async def test_poll_not_found_raises(self, client, mock_db):
        """
        GIVEN non-existent job_id
        WHEN poll_tts_job is called
        THEN raises ValueError
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = None
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="not found"):
            await client.poll_tts_job(mock_db, 999)

    @pytest.mark.asyncio
    async def test_poll_returns_completed_job(self, client, mock_db):
        """
        GIVEN completed job
        WHEN poll_tts_job is called
        THEN returns job with audio_file_path
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "completed",
            "audio_file_path": "/output/job_123.mp3",
            "audio_duration_seconds": 30.5,
            "audio_file_size_bytes": 500000,
            "error_message": None,
            "error_details": None,
            "retry_count": 0,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }
        mock_db.execute.return_value = mock_result

        job_data = await client.poll_tts_job(mock_db, 123)

        assert job_data["status"] == "completed"
        assert job_data["audio_file_path"] == "/output/job_123.mp3"
        assert job_data["audio_duration_seconds"] == 30.5


class TestWaitForTTSJobCompletion:
    """Tests for wait_for_tts_job_completion method."""

    @pytest.fixture
    def client(self):
        """Create client instance with short timeouts."""
        from app.services.vibevoice_client import VibeVoiceClient

        return VibeVoiceClient(poll_interval=0.1, job_timeout=1)

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_wait_completed_returns_path(self, client, mock_db):
        """
        GIVEN job completes immediately
        WHEN wait_for_tts_job_completion is called
        THEN returns audio_file_path
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "completed",
            "audio_file_path": "/output/job_123.mp3",
            "audio_duration_seconds": 10.5,
            "error_message": None,
        }
        mock_db.execute.return_value = mock_result

        path = await client.wait_for_tts_job_completion(mock_db, 123)

        assert path == "/output/job_123.mp3"

    @pytest.mark.asyncio
    async def test_wait_failed_raises(self, client, mock_db):
        """
        GIVEN failed job
        WHEN wait_for_tts_job_completion is called
        THEN raises RuntimeError with error message
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "failed",
            "audio_file_path": None,
            "error_message": "GPU OOM",
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(RuntimeError, match="failed: GPU OOM"):
            await client.wait_for_tts_job_completion(mock_db, 123)

    @pytest.mark.asyncio
    async def test_wait_timeout_raises(self, mock_db):
        """
        GIVEN job stays in processing state
        WHEN wait exceeds timeout
        THEN raises TimeoutError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        # Very short timeout for test
        client = VibeVoiceClient(poll_interval=0.05, job_timeout=0.1)

        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "processing",
            "audio_file_path": None,
            "error_message": None,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(TimeoutError):
            await client.wait_for_tts_job_completion(mock_db, 123)

    @pytest.mark.asyncio
    async def test_wait_polls_until_complete(self, mock_db):
        """
        GIVEN job transitions from pending to completed
        WHEN wait_for_tts_job_completion is called
        THEN polls multiple times until complete
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(poll_interval=0.01, job_timeout=5)

        call_count = 0

        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            mock_result = MagicMock()
            if call_count < 3:
                mock_result.mappings.return_value.first.return_value = {
                    "job_id": 123,
                    "status": "pending" if call_count == 1 else "processing",
                    "audio_file_path": None,
                    "error_message": None,
                }
            else:
                mock_result.mappings.return_value.first.return_value = {
                    "job_id": 123,
                    "status": "completed",
                    "audio_file_path": "/output/job_123.mp3",
                    "audio_duration_seconds": 10.0,
                    "error_message": None,
                }
            return mock_result

        mock_db.execute.side_effect = side_effect

        path = await client.wait_for_tts_job_completion(mock_db, 123)

        assert path == "/output/job_123.mp3"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_wait_with_progress_callback(self, mock_db):
        """
        GIVEN progress callback
        WHEN wait_for_tts_job_completion is called
        THEN callback receives progress updates
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(poll_interval=0.01, job_timeout=5)

        progress_values = []

        def callback(progress):
            progress_values.append(progress)

        call_count = 0

        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            mock_result = MagicMock()
            if call_count < 3:
                mock_result.mappings.return_value.first.return_value = {
                    "job_id": 123,
                    "status": "pending" if call_count == 1 else "processing",
                    "audio_file_path": None,
                    "error_message": None,
                }
            else:
                mock_result.mappings.return_value.first.return_value = {
                    "job_id": 123,
                    "status": "completed",
                    "audio_file_path": "/output/job_123.mp3",
                    "audio_duration_seconds": 10.0,
                    "error_message": None,
                }
            return mock_result

        mock_db.execute.side_effect = side_effect

        await client.wait_for_tts_job_completion(mock_db, 123, progress_callback=callback)

        assert 0 in progress_values
        assert 100 in progress_values

    @pytest.mark.asyncio
    async def test_wait_unknown_status_raises(self, mock_db):
        """
        GIVEN job with unknown status
        WHEN wait_for_tts_job_completion is called
        THEN raises RuntimeError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(poll_interval=0.01, job_timeout=5)

        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "unknown_status",
            "audio_file_path": None,
            "error_message": None,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(RuntimeError, match="unknown status"):
            await client.wait_for_tts_job_completion(mock_db, 123)


class TestRetryTTSJob:
    """Tests for retry_tts_job method."""

    @pytest.fixture
    def client(self):
        """Create client instance."""
        from app.services.vibevoice_client import VibeVoiceClient

        return VibeVoiceClient(poll_interval=1, job_timeout=10)

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_retry_resets_status(self, client, mock_db):
        """
        GIVEN failed job with retries remaining
        WHEN retry_tts_job is called
        THEN resets status to pending
        """
        # First call returns failed job
        mock_result_failed = MagicMock()
        mock_result_failed.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "failed",
            "audio_file_path": None,
            "audio_duration_seconds": None,
            "audio_file_size_bytes": None,
            "error_message": "Test error",
            "error_details": None,
            "retry_count": 1,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }

        # Second call (after UPDATE) returns pending job
        mock_result_pending = MagicMock()
        mock_result_pending.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "pending",
            "audio_file_path": None,
            "audio_duration_seconds": None,
            "audio_file_size_bytes": None,
            "error_message": None,
            "error_details": None,
            "retry_count": 2,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }

        mock_db.execute.side_effect = [mock_result_failed, None, mock_result_pending]

        result = await client.retry_tts_job(mock_db, 123)

        assert mock_db.commit.called
        assert result["status"] == "pending"
        assert result["retry_count"] == 2

    @pytest.mark.asyncio
    async def test_retry_not_failed_raises(self, client, mock_db):
        """
        GIVEN job that is not in failed state
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "completed",
            "audio_file_path": "/output/job_123.mp3",
            "audio_duration_seconds": None,
            "audio_file_size_bytes": None,
            "error_message": None,
            "error_details": None,
            "retry_count": 0,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="Cannot retry"):
            await client.retry_tts_job(mock_db, 123)

    @pytest.mark.asyncio
    async def test_retry_max_exceeded_raises(self, client, mock_db):
        """
        GIVEN failed job with max retries reached
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "segment_id": 1,
            "status": "failed",
            "audio_file_path": None,
            "audio_duration_seconds": None,
            "audio_file_size_bytes": None,
            "error_message": "Persistent error",
            "error_details": None,
            "retry_count": 3,
            "max_retries": 3,
            "submitted_at": None,
            "started_at": None,
            "completed_at": None,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="max retries"):
            await client.retry_tts_job(mock_db, 123)

    @pytest.mark.asyncio
    async def test_retry_job_not_found(self, client, mock_db):
        """
        GIVEN non-existent job_id
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = None
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="not found"):
            await client.retry_tts_job(mock_db, 999)


class TestTTSJobStatus:
    """Tests for TTSJobStatus constants."""

    def test_tts_job_status_values(self):
        """
        GIVEN TTSJobStatus class
        WHEN accessing constants
        THEN returns expected values
        """
        from app.services.vibevoice_client import TTSJobStatus

        assert TTSJobStatus.PENDING == "pending"
        assert TTSJobStatus.PROCESSING == "processing"
        assert TTSJobStatus.COMPLETED == "completed"
        assert TTSJobStatus.FAILED == "failed"
