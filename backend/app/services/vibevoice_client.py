"""
VibeVoice TTS API Client

Handles voice cloning and text-to-speech generation via VibeVoice home server.
Supports both legacy synchronous pattern and new async job pattern (DD-16).
"""

import asyncio
import httpx
from typing import Optional, Callable
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


class APIError(Exception):
    """VibeVoice API error"""
    pass


class TTSJobStatus:
    """TTS job status constants (DD-16)"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VibeVoiceClient:
    """
    Async HTTP client for VibeVoice TTS API

    Features:
    - Voice cloning from audio samples
    - Exponential backoff retry logic
    - Progress tracking callbacks
    - Timeout handling
    - Async job pattern support (DD-16)
    """

    def __init__(
        self,
        api_url: str,
        max_retries: int = 3,
        timeout: int = 300,  # 5 minutes default (for legacy sync endpoints)
        poll_interval: int = 5,  # Poll interval for async jobs (DD-16)
        job_timeout: int = None,  # Total timeout for async job completion (DD-16)
    ):
        """
        Initialize VibeVoice TTS client

        Args:
            api_url: Base URL for VibeVoice API
            max_retries: Maximum retry attempts for transient failures
            timeout: Request timeout in seconds (legacy sync endpoints)
            poll_interval: Polling interval for async jobs in seconds (DD-16)
            job_timeout: Maximum wait time for async job completion (DD-16)
                        If None, reads from TTS_JOB_TIMEOUT env var (default: 900s/15min)
        """
        import os

        self.api_url = api_url.rstrip("/")
        self.max_retries = max_retries
        self.timeout = timeout
        self.poll_interval = poll_interval
        # Allow env var override for job timeout (topic segments can take 8-10 minutes)
        self.job_timeout = job_timeout if job_timeout is not None else int(os.getenv("TTS_JOB_TIMEOUT", "900"))

    async def generate_audio(
        self,
        text: str,
        voice_file: str,
        language: str = "en",
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> bytes:
        """
        Generate audio from text using voice cloning

        Args:
            text: Text to convert to speech
            voice_file: Path to voice sample file for cloning
            language: Language code (ISO 639-1)
            progress_callback: Optional callback function(progress_percent)

        Returns:
            WAV audio data as bytes

        Raises:
            ValueError: If text is empty or voice file not found
            APIError: If API returns error response
            httpx.TimeoutException: If request times out
        """
        # Validation
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        # Validate voice_file path provided and check if file exists
        if not voice_file or not isinstance(voice_file, str):
            raise ValueError("Voice file not found")

        # Check if file exists (fail-fast validation before API call)
        if not Path(voice_file).exists():
            raise ValueError("Voice file not found")

        # Notify progress start
        if progress_callback:
            progress_callback(0)

        # Retry logic with exponential backoff
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    # Prepare request
                    response = await client.post(
                        f"{self.api_url}/generate",
                        json={
                            "text": text,
                            "voice_file": voice_file,
                            "language": language,
                        },
                    )

                    if response.status_code == 200:
                        # Success - notify completion
                        if progress_callback:
                            progress_callback(100)

                        # Check if response is JSON (mock server) or binary (real TTS)
                        content_type = response.headers.get("content-type", "")

                        if "application/json" in content_type:
                            # Mock server returns hex-encoded audio in JSON
                            data = response.json()
                            audio_bytes = bytes.fromhex(data["audio"])
                        else:
                            # Real TTS server returns binary WAV
                            audio_bytes = response.content

                        logger.info(
                            "tts_generation_success",
                            text_length=len(text),
                            voice_file=voice_file,
                            audio_size_bytes=len(audio_bytes),
                        )
                        return audio_bytes

                    else:
                        # API error - retry on 5xx server errors (transient failures)
                        # but fail immediately on 4xx client errors (bad requests)
                        if response.status_code >= 500:
                            # Server error - this is retriable
                            if attempt < self.max_retries - 1:
                                backoff_seconds = 2 ** attempt
                                logger.warning(
                                    "tts_server_error_retry",
                                    attempt=attempt + 1,
                                    max_retries=self.max_retries,
                                    backoff_seconds=backoff_seconds,
                                    status_code=response.status_code,
                                )
                                await asyncio.sleep(backoff_seconds)
                                continue  # Retry the request
                            else:
                                # Final attempt failed
                                try:
                                    error_data = response.json()
                                    error_detail = error_data.get("error", "Unknown error")
                                    error_msg = f"API error status {response.status_code}: {error_detail}"
                                except Exception:
                                    error_msg = f"API error status {response.status_code}"
                                logger.error(
                                    "tts_server_error_final",
                                    attempts=self.max_retries,
                                    status_code=response.status_code,
                                    error=error_msg,
                                )
                                raise APIError(error_msg)
                        else:
                            # Client error (4xx) - don't retry
                            try:
                                error_data = response.json()
                                error_detail = error_data.get("error", "Unknown error")
                                error_msg = f"API error status {response.status_code}: {error_detail}"
                            except Exception:
                                error_msg = f"API error status {response.status_code}"
                            logger.error(
                                "tts_client_error",
                                status_code=response.status_code,
                                error=error_msg,
                            )
                            raise APIError(error_msg)

            except httpx.TimeoutException as e:
                # Retry on timeout
                if attempt < self.max_retries - 1:
                    backoff_seconds = 2 ** attempt
                    logger.warning(
                        "tts_timeout_retry",
                        attempt=attempt + 1,
                        max_retries=self.max_retries,
                        backoff_seconds=backoff_seconds,
                    )
                    await asyncio.sleep(backoff_seconds)
                else:
                    logger.error("tts_timeout_final", attempts=self.max_retries)
                    raise

            except (httpx.ConnectError, OSError) as e:
                # Retry on connection errors
                if attempt < self.max_retries - 1:
                    backoff_seconds = 2 ** attempt
                    logger.warning(
                        "tts_connection_retry",
                        attempt=attempt + 1,
                        max_retries=self.max_retries,
                        backoff_seconds=backoff_seconds,
                        error=str(e),
                    )
                    await asyncio.sleep(backoff_seconds)
                else:
                    logger.error("tts_connection_final", attempts=self.max_retries, error=str(e))
                    raise

            except APIError:
                # APIError raised from 4xx client errors or final 5xx attempt - don't retry
                raise

        # Should never reach here due to raise in loop
        raise APIError("Max retries exceeded")

    async def generate_audio_multi_speaker(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> bytes:
        """
        Generate audio from multi-speaker text using voice cloning

        Args:
            text: Text with "Speaker 0:", "Speaker 1:" markers
            voice_files: List of voice sample files (ordered by speaker number)
            language: Language code (ISO 639-1)
            progress_callback: Optional callback function(progress_percent)

        Returns:
            WAV audio data as bytes

        Raises:
            ValueError: If text is empty or voice files list is empty
            APIError: If API returns error response
            httpx.TimeoutException: If request times out
        """
        # Validation
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")
        if not voice_files:
            raise ValueError("At least one voice file required")

        # Notify progress start
        if progress_callback:
            progress_callback(0)

        # Retry logic with exponential backoff
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    # Prepare request
                    response = await client.post(
                        f"{self.api_url}/generate_multi_speaker",
                        json={
                            "text": text,
                            "voice_files": voice_files,
                            "language": language,
                        },
                    )

                    if response.status_code == 200:
                        # Success - notify completion
                        if progress_callback:
                            progress_callback(100)

                        # Check if response is JSON (mock server) or binary (real TTS)
                        content_type = response.headers.get("content-type", "")

                        if "application/json" in content_type:
                            # Mock server returns hex-encoded audio in JSON
                            data = response.json()
                            audio_bytes = bytes.fromhex(data["audio"])
                        else:
                            # Real TTS server returns binary WAV
                            audio_bytes = response.content

                        logger.info(
                            "tts_multispeaker_generation_success",
                            text_length=len(text),
                            num_speakers=len(voice_files),
                            audio_size_bytes=len(audio_bytes),
                        )
                        return audio_bytes

                    else:
                        # API error - retry on 5xx server errors (transient failures)
                        # but fail immediately on 4xx client errors (bad requests)
                        if response.status_code >= 500:
                            # Server error - this is retriable
                            if attempt < self.max_retries - 1:
                                backoff_seconds = 2 ** attempt
                                logger.warning(
                                    "tts_server_error_retry",
                                    attempt=attempt + 1,
                                    max_retries=self.max_retries,
                                    backoff_seconds=backoff_seconds,
                                    status_code=response.status_code,
                                )
                                await asyncio.sleep(backoff_seconds)
                                continue  # Retry the request
                            else:
                                # Final attempt failed
                                try:
                                    error_data = response.json()
                                    error_detail = error_data.get("error", "Unknown error")
                                    error_msg = f"API error status {response.status_code}: {error_detail}"
                                except Exception:
                                    error_msg = f"API error status {response.status_code}"
                                logger.error(
                                    "tts_server_error_final",
                                    attempts=self.max_retries,
                                    status_code=response.status_code,
                                    error=error_msg,
                                )
                                raise APIError(error_msg)
                        else:
                            # Client error (4xx) - don't retry
                            try:
                                error_data = response.json()
                                error_detail = error_data.get("error", "Unknown error")
                                error_msg = f"API error status {response.status_code}: {error_detail}"
                            except Exception:
                                error_msg = f"API error status {response.status_code}"
                            logger.error(
                                "tts_client_error",
                                status_code=response.status_code,
                                error=error_msg,
                            )
                            raise APIError(error_msg)

            except httpx.TimeoutException as e:
                # Retry on timeout
                if attempt < self.max_retries - 1:
                    backoff_seconds = 2 ** attempt
                    logger.warning(
                        "tts_timeout_retry",
                        attempt=attempt + 1,
                        max_retries=self.max_retries,
                        backoff_seconds=backoff_seconds,
                    )
                    await asyncio.sleep(backoff_seconds)
                else:
                    logger.error("tts_timeout_final", attempts=self.max_retries)
                    raise

            except (httpx.ConnectError, OSError) as e:
                # Retry on connection errors
                if attempt < self.max_retries - 1:
                    backoff_seconds = 2 ** attempt
                    logger.warning(
                        "tts_connection_retry",
                        attempt=attempt + 1,
                        max_retries=self.max_retries,
                        backoff_seconds=backoff_seconds,
                        error=str(e),
                    )
                    await asyncio.sleep(backoff_seconds)
                else:
                    logger.error("tts_connection_final", attempts=self.max_retries, error=str(e))
                    raise

            except APIError:
                # APIError raised from 4xx client errors or final 5xx attempt - don't retry
                raise

        # Should never reach here due to raise in loop
        raise APIError("Max retries exceeded")

    # ============================================================================
    # Async Job Pattern Methods (DD-16)
    # ============================================================================

    async def submit_tts_job(
        self,
        segment_id: int,
        script_text: str,
        voice_files: list[str],
        num_speakers: int,
        language: str = "en",
    ) -> int:
        """
        Submit TTS job to async queue (DD-16 async pattern).

        Returns job_id immediately without blocking for generation.

        Args:
            segment_id: Episode segment ID
            script_text: Script text to synthesize
            voice_files: List of voice file names (ordered by speaker)
            num_speakers: Number of speakers (1-4)
            language: Language code (ISO 639-1)

        Returns:
            job_id: Unique job ID for polling

        Raises:
            APIError: If job submission fails
            httpx.TimeoutException: If request times out
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.api_url}/api/v1/tts/jobs",
                    json={
                        "segment_id": segment_id,
                        "script_text": script_text,
                        "voice_files": voice_files,
                        "num_speakers": num_speakers,
                        "language_code": language,
                    },
                )

                if response.status_code == 202:
                    # Job accepted
                    data = response.json()
                    job_id = data["job_id"]

                    logger.info(
                        "tts_job_submitted",
                        job_id=job_id,
                        segment_id=segment_id,
                        num_speakers=num_speakers,
                        script_length=len(script_text),
                    )

                    return job_id

                else:
                    # Job submission failed
                    try:
                        error_data = response.json()
                        error_msg = error_data.get("detail", f"HTTP {response.status_code}")
                    except Exception:
                        error_msg = f"HTTP {response.status_code}"

                    logger.error(
                        "tts_job_submission_failed",
                        segment_id=segment_id,
                        status_code=response.status_code,
                        error=error_msg,
                    )
                    raise APIError(f"Job submission failed: {error_msg}")

        except httpx.TimeoutException as e:
            logger.error("tts_job_submission_timeout", segment_id=segment_id)
            raise
        except APIError:
            raise
        except Exception as e:
            logger.error("tts_job_submission_error", segment_id=segment_id, error=str(e))
            raise APIError(f"Job submission error: {str(e)}")

    async def poll_tts_job(
        self,
        job_id: int,
    ) -> dict:
        """
        Poll TTS job status (DD-16 async pattern).

        Args:
            job_id: Job ID from submit_tts_job()

        Returns:
            Job status dictionary

        Raises:
            APIError: If job not found or API error
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.api_url}/api/v1/tts/jobs/{job_id}",
                )

                if response.status_code == 200:
                    job_data = response.json()
                    logger.debug("tts_job_polled", job_id=job_id, status=job_data["status"])
                    return job_data
                elif response.status_code == 404:
                    raise APIError(f"TTS job {job_id} not found")
                else:
                    try:
                        error_data = response.json()
                        error_msg = error_data.get("detail", f"HTTP {response.status_code}")
                    except Exception:
                        error_msg = f"HTTP {response.status_code}"
                    raise APIError(f"Job poll failed: {error_msg}")
        except httpx.TimeoutException:
            raise
        except APIError:
            raise
        except Exception as e:
            raise APIError(f"Job poll error: {str(e)}")

    async def wait_for_tts_job_completion(
        self,
        job_id: int,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> str:
        """
        Wait for TTS job to complete by polling (DD-16 async pattern).

        Args:
            job_id: Job ID from submit_tts_job()
            progress_callback: Optional callback function(progress_percent)

        Returns:
            audio_file_path: Path to generated audio file

        Raises:
            APIError: If job fails or times out
        """
        start_time = asyncio.get_event_loop().time()

        if progress_callback:
            progress_callback(0)

        while True:
            elapsed_time = asyncio.get_event_loop().time() - start_time
            if elapsed_time > self.job_timeout:
                raise APIError(f"TTS job {job_id} timed out after {self.job_timeout}s")

            job_data = await self.poll_tts_job(job_id)
            status = job_data["status"]

            if status == TTSJobStatus.COMPLETED:
                audio_file_path = job_data["audio_file_path"]
                if progress_callback:
                    progress_callback(100)
                logger.info("tts_job_completed", job_id=job_id, audio_file_path=audio_file_path)
                return audio_file_path

            elif status == TTSJobStatus.FAILED:
                error_msg = job_data.get("error_message", "Unknown error")
                raise APIError(f"TTS job {job_id} failed: {error_msg}")

            elif status in (TTSJobStatus.PENDING, TTSJobStatus.PROCESSING):
                if progress_callback:
                    progress_callback(10 if status == TTSJobStatus.PENDING else 50)
                await asyncio.sleep(self.poll_interval)

            else:
                raise APIError(f"TTS job {job_id} has unknown status: {status}")

    async def retry_tts_job(self, job_id: int) -> dict:
        """
        Retry a failed TTS job (DD-16 async pattern).

        This resets a failed job back to 'pending' status, allowing the worker
        to process it again. The job's retry_count is incremented automatically.

        Args:
            job_id: Job ID to retry

        Returns:
            dict: Updated job data with keys:
                - job_id (int): Job identifier
                - status (str): New status ('pending')
                - message (str): Success message
                - retry_count (int): Updated retry count

        Raises:
            ValueError: If job_id is invalid
            APIError: If job cannot be retried (not in 'failed' state,
                     max retries exceeded, or API error)
            httpx.TimeoutException: If request times out
            httpx.ConnectError: If connection fails

        Example:
            >>> job_id = 123
            >>> result = await client.retry_tts_job(job_id)
            >>> print(result["status"])
            "pending"
        """
        if not job_id or job_id <= 0:
            raise ValueError("Invalid job_id")

        endpoint = f"{self.base_url}/api/v1/tts/jobs/{job_id}/retry"

        logger.info("tts_job_retry_request", job_id=job_id, endpoint=endpoint)

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(endpoint)

                if response.status_code == 200:
                    data = response.json()
                    logger.info(
                        "tts_job_retry_success",
                        job_id=job_id,
                        retry_count=data.get("retry_count", 0),
                    )
                    return data

                elif response.status_code == 400:
                    # Job cannot be retried (not failed, or max retries exceeded)
                    error_data = response.json()
                    error_msg = error_data.get("detail", "Cannot retry job")
                    logger.error("tts_job_retry_invalid", job_id=job_id, error=error_msg)
                    raise APIError(f"Cannot retry job {job_id}: {error_msg}")

                elif response.status_code == 404:
                    error_msg = f"TTS job {job_id} not found"
                    logger.error("tts_job_retry_not_found", job_id=job_id)
                    raise APIError(error_msg)

                else:
                    error_msg = f"TTS API error: {response.status_code} - {response.text}"
                    logger.error(
                        "tts_job_retry_error",
                        job_id=job_id,
                        status_code=response.status_code,
                        response=response.text,
                    )
                    raise APIError(error_msg)

        except httpx.TimeoutException as e:
            logger.error("tts_job_retry_timeout", job_id=job_id, timeout=self.timeout)
            raise

        except httpx.ConnectError as e:
            logger.error("tts_job_retry_connection_error", job_id=job_id, error=str(e))
            raise
