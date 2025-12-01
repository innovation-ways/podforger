"""
Unit tests for VibeVoiceClient.

Tests TTS API client for voice cloning and text-to-speech generation.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import asyncio


class TestVibeVoiceClientInit:
    """Tests for VibeVoiceClient initialization."""

    def test_init_with_defaults(self):
        """
        GIVEN API URL
        WHEN VibeVoiceClient is initialized without optional params
        THEN uses default values
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        assert client.api_url == "http://localhost:5000"
        assert client.max_retries == 3
        assert client.timeout == 300
        assert client.poll_interval == 5

    def test_init_with_custom_values(self):
        """
        GIVEN API URL and custom parameters
        WHEN VibeVoiceClient is initialized
        THEN uses custom values
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(
            api_url="http://tts.example.com/",
            max_retries=5,
            timeout=600,
            poll_interval=10,
            job_timeout=1800,
        )

        assert client.api_url == "http://tts.example.com"  # Trailing slash stripped
        assert client.max_retries == 5
        assert client.timeout == 600
        assert client.poll_interval == 10
        assert client.job_timeout == 1800

    def test_init_strips_trailing_slash(self):
        """
        GIVEN API URL with trailing slash
        WHEN VibeVoiceClient is initialized
        THEN trailing slash is stripped
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000/")

        assert client.api_url == "http://localhost:5000"


class TestGenerateAudio:
    """Tests for generate_audio method."""

    @pytest.mark.asyncio
    async def test_generate_audio_empty_text(self):
        """
        GIVEN empty text
        WHEN generate_audio is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Text cannot be empty"):
            await client.generate_audio("", "voice.wav")

    @pytest.mark.asyncio
    async def test_generate_audio_whitespace_only_text(self):
        """
        GIVEN whitespace-only text
        WHEN generate_audio is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Text cannot be empty"):
            await client.generate_audio("   \n\t  ", "voice.wav")

    @pytest.mark.asyncio
    async def test_generate_audio_invalid_voice_file(self):
        """
        GIVEN invalid voice file path
        WHEN generate_audio is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Voice file not found"):
            await client.generate_audio("Hello world", "")

    @pytest.mark.asyncio
    async def test_generate_audio_voice_file_not_exists(self):
        """
        GIVEN voice file that doesn't exist
        WHEN generate_audio is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Voice file not found"):
            await client.generate_audio("Hello world", "/nonexistent/voice.wav")

    @pytest.mark.asyncio
    async def test_generate_audio_success_binary_response(self, tmp_path):
        """
        GIVEN valid text and voice file
        WHEN generate_audio is called and API returns binary
        THEN returns audio bytes
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        # Create temporary voice file
        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice sample")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "audio/wav"}
            mock_response.content = b"generated audio"
            mock_client.post = AsyncMock(return_value=mock_response)

            result = await client.generate_audio("Hello world", str(voice_file))

            assert result == b"generated audio"

    @pytest.mark.asyncio
    async def test_generate_audio_success_json_response(self, tmp_path):
        """
        GIVEN valid text and voice file
        WHEN generate_audio is called and API returns JSON (mock server)
        THEN decodes and returns audio bytes
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice sample")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "application/json"}
            mock_response.json.return_value = {"audio": "68656c6c6f"}  # "hello" in hex
            mock_client.post = AsyncMock(return_value=mock_response)

            result = await client.generate_audio("Hello world", str(voice_file))

            assert result == b"hello"

    @pytest.mark.asyncio
    async def test_generate_audio_4xx_error_no_retry(self, tmp_path):
        """
        GIVEN API returns 4xx client error
        WHEN generate_audio is called
        THEN raises APIError without retry
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=3)

        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice sample")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.json.return_value = {"error": "Bad request"}
            mock_client.post = AsyncMock(return_value=mock_response)

            with pytest.raises(APIError, match="400"):
                await client.generate_audio("Hello", str(voice_file))

            # Should only be called once (no retries for 4xx)
            assert mock_client.post.call_count == 1

    @pytest.mark.asyncio
    async def test_generate_audio_5xx_error_retries(self, tmp_path):
        """
        GIVEN API returns 5xx server error
        WHEN generate_audio is called
        THEN retries with backoff
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=2)

        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice sample")

        with patch("httpx.AsyncClient") as mock_client_class:
            with patch("asyncio.sleep", new=AsyncMock()):
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client

                mock_response = MagicMock()
                mock_response.status_code = 500
                mock_response.json.return_value = {"error": "Server error"}
                mock_client.post = AsyncMock(return_value=mock_response)

                with pytest.raises(APIError, match="500"):
                    await client.generate_audio("Hello", str(voice_file))

                # Should be called max_retries times
                assert mock_client.post.call_count == 2

    @pytest.mark.asyncio
    async def test_generate_audio_progress_callback(self, tmp_path):
        """
        GIVEN progress callback
        WHEN generate_audio is called
        THEN callback is invoked with progress
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        voice_file = tmp_path / "voice.wav"
        voice_file.write_bytes(b"fake voice sample")

        progress_values = []

        def callback(progress):
            progress_values.append(progress)

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "audio/wav"}
            mock_response.content = b"audio"
            mock_client.post = AsyncMock(return_value=mock_response)

            await client.generate_audio("Hello", str(voice_file), progress_callback=callback)

            assert 0 in progress_values
            assert 100 in progress_values


class TestGenerateAudioMultiSpeaker:
    """Tests for generate_audio_multi_speaker method."""

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_empty_text(self):
        """
        GIVEN empty text
        WHEN generate_audio_multi_speaker is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Text cannot be empty"):
            await client.generate_audio_multi_speaker("", ["voice1.wav", "voice2.wav"])

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_empty_voice_files(self):
        """
        GIVEN empty voice files list
        WHEN generate_audio_multi_speaker is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="At least one voice file"):
            await client.generate_audio_multi_speaker("Speaker 0: Hello", [])


class TestGenerateAudioMultiSpeakerSuccess:
    """Tests for generate_audio_multi_speaker success and retry scenarios."""

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_success(self):
        """
        GIVEN valid text and voice files
        WHEN generate_audio_multi_speaker is called
        THEN returns audio bytes
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "audio/wav"}
            mock_response.content = b"multi-speaker audio"
            mock_client.post = AsyncMock(return_value=mock_response)

            result = await client.generate_audio_multi_speaker(
                "Speaker1: Hello\nSpeaker2: Hi",
                ["voice1.wav", "voice2.wav"],
            )

            assert result == b"multi-speaker audio"

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_json_response(self):
        """
        GIVEN API returns JSON (mock server)
        WHEN generate_audio_multi_speaker is called
        THEN decodes hex-encoded audio
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "application/json"}
            mock_response.json.return_value = {"audio": "68656c6c6f"}  # "hello" in hex
            mock_client.post = AsyncMock(return_value=mock_response)

            result = await client.generate_audio_multi_speaker(
                "Hello",
                ["voice1.wav"],
            )

            assert result == b"hello"

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_5xx_retries(self):
        """
        GIVEN API returns 5xx error
        WHEN generate_audio_multi_speaker is called
        THEN retries with backoff
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=2)

        with patch("httpx.AsyncClient") as mock_client_class:
            with patch("asyncio.sleep", new=AsyncMock()):
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client

                mock_response = MagicMock()
                mock_response.status_code = 500
                mock_response.json.return_value = {"error": "Server error"}
                mock_client.post = AsyncMock(return_value=mock_response)

                with pytest.raises(APIError, match="500"):
                    await client.generate_audio_multi_speaker(
                        "Hello",
                        ["voice1.wav"],
                    )

                assert mock_client.post.call_count == 2

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_4xx_no_retry(self):
        """
        GIVEN API returns 4xx client error
        WHEN generate_audio_multi_speaker is called
        THEN raises APIError without retry
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=3)

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.json.return_value = {"error": "Bad request"}
            mock_client.post = AsyncMock(return_value=mock_response)

            with pytest.raises(APIError, match="400"):
                await client.generate_audio_multi_speaker(
                    "Hello",
                    ["voice1.wav"],
                )

            assert mock_client.post.call_count == 1

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_timeout_retries(self):
        """
        GIVEN API request times out
        WHEN generate_audio_multi_speaker is called
        THEN retries with backoff
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=2)

        with patch("httpx.AsyncClient") as mock_client_class:
            with patch("asyncio.sleep", new=AsyncMock()):
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                mock_client.post = AsyncMock(
                    side_effect=httpx.TimeoutException("Timeout")
                )

                with pytest.raises(httpx.TimeoutException):
                    await client.generate_audio_multi_speaker(
                        "Hello",
                        ["voice1.wav"],
                    )

                assert mock_client.post.call_count == 2

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_connection_error_retries(self):
        """
        GIVEN connection error occurs
        WHEN generate_audio_multi_speaker is called
        THEN retries with backoff
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=2)

        with patch("httpx.AsyncClient") as mock_client_class:
            with patch("asyncio.sleep", new=AsyncMock()):
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                mock_client.post = AsyncMock(
                    side_effect=httpx.ConnectError("Connection refused")
                )

                with pytest.raises(httpx.ConnectError):
                    await client.generate_audio_multi_speaker(
                        "Hello",
                        ["voice1.wav"],
                    )

                assert mock_client.post.call_count == 2

    @pytest.mark.asyncio
    async def test_generate_audio_multi_speaker_progress_callback(self):
        """
        GIVEN progress callback
        WHEN generate_audio_multi_speaker is called
        THEN callback is invoked with 0 and 100
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        progress_values = []

        def callback(progress):
            progress_values.append(progress)

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"content-type": "audio/wav"}
            mock_response.content = b"audio"
            mock_client.post = AsyncMock(return_value=mock_response)

            await client.generate_audio_multi_speaker(
                "Hello",
                ["voice1.wav"],
                progress_callback=callback,
            )

            assert 0 in progress_values
            assert 100 in progress_values


class TestSubmitTTSJob:
    """Tests for submit_tts_job method (DD-16 async pattern)."""

    @pytest.mark.asyncio
    async def test_submit_tts_job_success(self):
        """
        GIVEN valid job parameters
        WHEN submit_tts_job is called
        THEN returns job_id
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_response.json.return_value = {"job_id": 123}
            mock_client.post = AsyncMock(return_value=mock_response)

            result = await client.submit_tts_job(
                segment_id=1,
                script_text="Hello world",
                voice_files=["voice1.wav"],
                num_speakers=1,
            )

            assert result == 123

    @pytest.mark.asyncio
    async def test_submit_tts_job_failure(self):
        """
        GIVEN API rejects job submission
        WHEN submit_tts_job is called
        THEN raises APIError
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.json.return_value = {"detail": "Invalid parameters"}
            mock_client.post = AsyncMock(return_value=mock_response)

            with pytest.raises(APIError, match="Job submission failed"):
                await client.submit_tts_job(
                    segment_id=1,
                    script_text="Hello",
                    voice_files=["voice.wav"],
                    num_speakers=1,
                )


class TestPollTTSJob:
    """Tests for poll_tts_job method (DD-16 async pattern)."""

    @pytest.mark.asyncio
    async def test_poll_tts_job_success(self):
        """
        GIVEN valid job_id
        WHEN poll_tts_job is called
        THEN returns job status dict
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "job_id": 123,
                "status": "processing",
            }
            mock_client.get = AsyncMock(return_value=mock_response)

            result = await client.poll_tts_job(123)

            assert result["job_id"] == 123
            assert result["status"] == "processing"

    @pytest.mark.asyncio
    async def test_poll_tts_job_not_found(self):
        """
        GIVEN non-existent job_id
        WHEN poll_tts_job is called
        THEN raises APIError
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client

            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_client.get = AsyncMock(return_value=mock_response)

            with pytest.raises(APIError, match="not found"):
                await client.poll_tts_job(999)


class TestWaitForTTSJobCompletion:
    """Tests for wait_for_tts_job_completion method (DD-16 async pattern)."""

    @pytest.mark.asyncio
    async def test_wait_for_tts_job_completion_success(self):
        """
        GIVEN job completes successfully
        WHEN wait_for_tts_job_completion is called
        THEN returns audio file path
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000", poll_interval=0.1)

        with patch.object(
            client,
            "poll_tts_job",
            new=AsyncMock(
                return_value={
                    "status": "completed",
                    "audio_file_path": "/output/audio.wav",
                }
            ),
        ):
            result = await client.wait_for_tts_job_completion(123)

            assert result == "/output/audio.wav"

    @pytest.mark.asyncio
    async def test_wait_for_tts_job_completion_failure(self):
        """
        GIVEN job fails
        WHEN wait_for_tts_job_completion is called
        THEN raises APIError with error message
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(api_url="http://localhost:5000", poll_interval=0.1)

        with patch.object(
            client,
            "poll_tts_job",
            new=AsyncMock(
                return_value={
                    "status": "failed",
                    "error_message": "TTS generation failed",
                }
            ),
        ):
            with pytest.raises(APIError, match="TTS generation failed"):
                await client.wait_for_tts_job_completion(123)

    @pytest.mark.asyncio
    async def test_wait_for_tts_job_completion_timeout(self):
        """
        GIVEN job doesn't complete in time
        WHEN wait_for_tts_job_completion is called
        THEN raises APIError with timeout message
        """
        from app.services.vibevoice_client import VibeVoiceClient, APIError

        client = VibeVoiceClient(
            api_url="http://localhost:5000",
            poll_interval=0.1,
            job_timeout=0.2,
        )

        with patch.object(
            client,
            "poll_tts_job",
            new=AsyncMock(
                return_value={
                    "status": "processing",
                }
            ),
        ):
            with pytest.raises(APIError, match="timed out"):
                await client.wait_for_tts_job_completion(123)

    @pytest.mark.asyncio
    async def test_wait_for_tts_job_completion_polls_until_done(self):
        """
        GIVEN job transitions from pending to completed
        WHEN wait_for_tts_job_completion is called
        THEN polls until completion
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000", poll_interval=0.1)

        call_count = 0

        async def mock_poll(job_id):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return {"status": "pending"}
            return {"status": "completed", "audio_file_path": "/output/audio.wav"}

        with patch.object(client, "poll_tts_job", side_effect=mock_poll):
            result = await client.wait_for_tts_job_completion(123)

            assert result == "/output/audio.wav"
            assert call_count == 3


class TestRetryTTSJob:
    """Tests for retry_tts_job method (DD-16 async pattern)."""

    @pytest.mark.asyncio
    async def test_retry_tts_job_invalid_job_id(self):
        """
        GIVEN invalid job_id
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        client = VibeVoiceClient(api_url="http://localhost:5000")

        with pytest.raises(ValueError, match="Invalid job_id"):
            await client.retry_tts_job(0)

    @pytest.mark.asyncio
    async def test_retry_tts_job_negative_job_id(self):
        """
        GIVEN negative job_id
        WHEN retry_tts_job is called
        THEN raises ValueError
        """
        from app.services.vibevoice_client import VibeVoiceClient

        with pytest.raises(ValueError, match="Invalid job_id"):
            client = VibeVoiceClient(api_url="http://localhost:5000")
            await client.retry_tts_job(-1)


class TestAPIError:
    """Tests for APIError exception."""

    def test_api_error_message(self):
        """
        GIVEN an APIError
        WHEN raised with message
        THEN message is accessible
        """
        from app.services.vibevoice_client import APIError

        error = APIError("Test error message")
        assert str(error) == "Test error message"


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
