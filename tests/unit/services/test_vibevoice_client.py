"""
Unit tests for VibeVoiceClient async job methods (DD-16).

Tests cover:
- submit_tts_job() - Job submission
- poll_tts_job() - Status polling
- wait_for_tts_job_completion() - Polling loop
- retry_tts_job() - Job retry

Uses mocked HTTP responses for true unit testing.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from backend.app.services.vibevoice_client import VibeVoiceClient, APIError, TTSJobStatus


# ============================================================================
# submit_tts_job() Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_submit_tts_job_success():
    """Should submit TTS job and return job_id"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 202
    mock_response.json.return_value = {
        "job_id": 456,
        "status": "pending",
        "message": "Job created successfully",
    }

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        job_id = await client.submit_tts_job(
            segment_id=123,
            script_text="Test script",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language="en",
        )

    # Assert
    assert job_id == 456
    mock_client.post.assert_called_once()


@pytest.mark.unit
@pytest.mark.asyncio
async def test_submit_tts_job_validates_script_text():
    """Should raise ValueError for empty script_text"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    # Act & Assert
    with pytest.raises(ValueError, match="Script text cannot be empty"):
        await client.submit_tts_job(
            segment_id=123,
            script_text="",  # Empty
            voice_files=["voice1.wav"],
            num_speakers=1,
            language="en",
        )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_submit_tts_job_validates_voice_files():
    """Should raise ValueError for empty voice_files"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    # Act & Assert
    with pytest.raises(ValueError, match="At least one voice file required"):
        await client.submit_tts_job(
            segment_id=123,
            script_text="Test",
            voice_files=[],  # Empty
            num_speakers=1,
            language="en",
        )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_submit_tts_job_handles_400_error():
    """Should raise APIError for 400 Bad Request"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {"detail": "Invalid num_speakers"}

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="Invalid num_speakers"):
            await client.submit_tts_job(
                segment_id=123,
                script_text="Test",
                voice_files=["voice1.wav"],
                num_speakers=5,  # Invalid
                language="en",
            )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_submit_tts_job_handles_timeout():
    """Should raise TimeoutException on timeout"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000", timeout=5.0)

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.side_effect = httpx.TimeoutException("Request timed out")
        mock_client_class.return_value = mock_client

        with pytest.raises(httpx.TimeoutException):
            await client.submit_tts_job(
                segment_id=123,
                script_text="Test",
                voice_files=["voice1.wav"],
                num_speakers=1,
                language="en",
            )


# ============================================================================
# poll_tts_job() Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_poll_tts_job_pending():
    """Should poll and return pending job status"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "segment_id": 123,
        "status": "pending",
        "audio_file_path": None,
        "retry_count": 0,
        "max_retries": 3,
        "submitted_at": "2025-10-30T14:30:00Z",
    }

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        job_data = await client.poll_tts_job(job_id=456)

    # Assert
    assert job_data["job_id"] == 456
    assert job_data["status"] == "pending"
    assert job_data["audio_file_path"] is None


@pytest.mark.unit
@pytest.mark.asyncio
async def test_poll_tts_job_completed():
    """Should poll and return completed job with audio path"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "segment_id": 123,
        "status": "completed",
        "audio_file_path": "/output/segment_123.wav",
        "audio_duration_seconds": 45.5,
        "audio_file_size_bytes": 2048000,
        "retry_count": 0,
        "max_retries": 3,
        "submitted_at": "2025-10-30T14:30:00Z",
        "completed_at": "2025-10-30T14:31:20Z",
        "processing_time_seconds": 75.5,
    }

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        job_data = await client.poll_tts_job(job_id=456)

    # Assert
    assert job_data["status"] == "completed"
    assert job_data["audio_file_path"] == "/output/segment_123.wav"
    assert job_data["processing_time_seconds"] == 75.5


@pytest.mark.unit
@pytest.mark.asyncio
async def test_poll_tts_job_not_found():
    """Should raise APIError for 404 Not Found"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.text = "Job not found"

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="not found"):
            await client.poll_tts_job(job_id=999)


# ============================================================================
# wait_for_tts_job_completion() Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_wait_for_completion_immediate_success():
    """Should return immediately if job is already completed"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000", poll_interval=1)

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "status": "completed",
        "audio_file_path": "/output/segment_123.wav",
    }

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        audio_path = await client.wait_for_tts_job_completion(job_id=456)

    # Assert
    assert audio_path == "/output/segment_123.wav"
    mock_client.get.assert_called_once()  # Only one poll, already completed


@pytest.mark.unit
@pytest.mark.asyncio
async def test_wait_for_completion_pending_then_completed():
    """Should poll multiple times until job completes"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000", poll_interval=0.1)

    # First poll: pending, second poll: processing, third poll: completed
    mock_responses = [
        MagicMock(
            status_code=200,
            json=lambda: {"job_id": 456, "status": "pending", "audio_file_path": None},
        ),
        MagicMock(
            status_code=200,
            json=lambda: {"job_id": 456, "status": "processing", "audio_file_path": None},
        ),
        MagicMock(
            status_code=200,
            json=lambda: {
                "job_id": 456,
                "status": "completed",
                "audio_file_path": "/output/segment_123.wav",
            },
        ),
    ]

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.side_effect = mock_responses
        mock_client_class.return_value = mock_client

        audio_path = await client.wait_for_tts_job_completion(job_id=456)

    # Assert
    assert audio_path == "/output/segment_123.wav"
    assert mock_client.get.call_count == 3  # Three polls


@pytest.mark.unit
@pytest.mark.asyncio
async def test_wait_for_completion_fails():
    """Should raise APIError if job fails"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000", poll_interval=0.1)

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "status": "failed",
        "error_message": "GPU out of memory",
    }

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="GPU out of memory"):
            await client.wait_for_tts_job_completion(job_id=456)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_wait_for_completion_timeout():
    """Should raise APIError if job times out"""
    # Arrange
    client = VibeVoiceClient(
        base_url="http://localhost:5000",
        poll_interval=0.1,
        job_timeout=0.5,  # Short timeout
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "status": "processing",  # Never completes
        "audio_file_path": None,
    }

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="timed out"):
            await client.wait_for_tts_job_completion(job_id=456)


# ============================================================================
# retry_tts_job() Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_tts_job_success():
    """Should retry failed job successfully"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "job_id": 456,
        "status": "pending",
        "message": "Job reset for retry",
        "retry_count": 1,
    }

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = await client.retry_tts_job(job_id=456)

    # Assert
    assert result["job_id"] == 456
    assert result["status"] == "pending"
    assert result["retry_count"] == 1


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_tts_job_validates_job_id():
    """Should raise ValueError for invalid job_id"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    # Act & Assert
    with pytest.raises(ValueError, match="Invalid job_id"):
        await client.retry_tts_job(job_id=0)

    with pytest.raises(ValueError, match="Invalid job_id"):
        await client.retry_tts_job(job_id=-1)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_tts_job_max_retries_exceeded():
    """Should raise APIError when max retries exceeded"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {"detail": "Max retries exceeded"}

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="Max retries exceeded"):
            await client.retry_tts_job(job_id=456)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_tts_job_not_failed():
    """Should raise APIError when job is not in failed status"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {"detail": "Job is not in failed status"}

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="not in failed status"):
            await client.retry_tts_job(job_id=456)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_tts_job_not_found():
    """Should raise APIError for 404 Not Found"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000")

    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.text = "Job not found"

    # Act & Assert
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.post.return_value = mock_response
        mock_client_class.return_value = mock_client

        with pytest.raises(APIError, match="not found"):
            await client.retry_tts_job(job_id=999)


# ============================================================================
# Progress Callback Tests
# ============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
async def test_wait_for_completion_with_progress_callback():
    """Should call progress callback during polling"""
    # Arrange
    client = VibeVoiceClient(base_url="http://localhost:5000", poll_interval=0.1)

    progress_values = []

    def progress_callback(progress: int):
        progress_values.append(progress)

    mock_responses = [
        MagicMock(
            status_code=200,
            json=lambda: {"job_id": 456, "status": "pending", "audio_file_path": None},
        ),
        MagicMock(
            status_code=200,
            json=lambda: {"job_id": 456, "status": "processing", "audio_file_path": None},
        ),
        MagicMock(
            status_code=200,
            json=lambda: {
                "job_id": 456,
                "status": "completed",
                "audio_file_path": "/output/segment_123.wav",
            },
        ),
    ]

    # Act
    with patch("httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value = mock_client
        mock_client.get.side_effect = mock_responses
        mock_client_class.return_value = mock_client

        await client.wait_for_tts_job_completion(job_id=456, progress_callback=progress_callback)

    # Assert
    assert len(progress_values) > 0
    assert progress_values[0] == 0  # Initial progress
    assert progress_values[-1] == 100  # Final progress
