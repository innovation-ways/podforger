"""
Parallel TTS Service for F111 - TTS Parallelization.

Enables parallel TTS job submission and polling using asyncio.gather()
for concurrent processing of multiple segments simultaneously.
"""

import asyncio
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import async_session_maker
from app.models.episode import EpisodeSegment
from app.models.episode_sub_segment import EpisodeSubSegment
from app.services.config_service import get_config_value
from app.services.storage_factory import create_storage_service
from app.services.vibevoice_client import VibeVoiceClient
from app.utils.audio_paths import ensure_directory_exists, get_segment_audio_path

logger = structlog.get_logger(__name__)


class TTSJobFailedError(Exception):
    """Raised when one or more TTS jobs fail."""

    def __init__(self, message: str, failed_jobs: list[dict] | None = None):
        super().__init__(message)
        self.failed_jobs = failed_jobs or []


class TTSJobTimeoutError(Exception):
    """Raised when TTS job polling times out."""

    def __init__(self, message: str, pending_jobs: list[int] | None = None):
        super().__init__(message)
        self.pending_jobs = pending_jobs or []


class ParallelTTSService:
    """
    Service for parallel TTS job processing.

    F111: Enables concurrent TTS job submission and polling using asyncio.gather()
    to process multiple segments simultaneously, significantly reducing total
    episode generation time.

    Features:
    - Parallel job submission with optional concurrency limit
    - Parallel job polling with asyncio.gather(return_exceptions=True)
    - Progress callbacks for UI feedback
    - Feature flag control for gradual rollout
    """

    def __init__(
        self,
        db_session: AsyncSession,
        tts_client: VibeVoiceClient | None = None,
        max_concurrent_jobs: int = 0,
        poll_interval: float = 2.0,
    ):
        """
        Initialize parallel TTS service.

        Args:
            db_session: Database session
            tts_client: VibeVoice TTS client (optional, will create default)
            max_concurrent_jobs: Max concurrent job submissions (0 = unlimited)
            poll_interval: Seconds between poll iterations
        """
        self.db = db_session
        self.tts_client = tts_client or VibeVoiceClient()
        self.max_concurrent_jobs = max_concurrent_jobs
        self.poll_interval = poll_interval
        self._semaphore: asyncio.Semaphore | None = None
        self.storage = create_storage_service()

    async def _get_config_value(self, key: str, default: Any = None) -> Any:
        """Get configuration value from database."""
        return await get_config_value(self.db, "parallel_tts", key, default)

    async def is_parallel_enabled(self) -> bool:
        """Check if parallel TTS processing is enabled."""
        value = await self._get_config_value("enabled", "true")
        return str(value).lower() in ("true", "1", "yes")

    async def is_sub_segment_parallel_enabled(self) -> bool:
        """Check if sub-segment parallelization is enabled for news segments."""
        value = await get_config_value(self.db, "parallel_tts", "news_sub_segments_enabled", "true")
        return str(value).lower() in ("true", "1", "yes")

    async def _get_semaphore(self) -> asyncio.Semaphore | None:
        """Get or create semaphore for concurrency limiting."""
        if self.max_concurrent_jobs <= 0:
            # Load from config if not set
            config_max = await self._get_config_value("max_concurrent_jobs", 0)
            self.max_concurrent_jobs = int(config_max)

        if self.max_concurrent_jobs > 0 and self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.max_concurrent_jobs)

        return self._semaphore

    async def _fetch_from_tts_service(
        self,
        source_path: str,
        local_path: str,
    ) -> str:
        """
        Fetch audio file from remote TTS service via HTTP.

        When TTS runs on a different server, files need to be fetched via HTTP
        from the TTS service's /api/audio/{filename} endpoint.

        Args:
            source_path: Original source path (e.g., /output/job_123.mp3)
            local_path: Local path to save the fetched file

        Returns:
            Path to the locally saved file

        Raises:
            RuntimeError: If fetch fails
        """
        if not settings.TTS_SERVICE_URL:
            raise RuntimeError(
                f"TTS_SERVICE_URL not configured but source file not found locally: {source_path}"
            )

        # Extract filename from source path
        filename = Path(source_path).name

        # Build URL to fetch the file
        url = f"{settings.TTS_SERVICE_URL.rstrip('/')}/api/audio/{filename}"

        logger.info(
            "fetching_audio_from_tts_service",
            source_path=source_path,
            url=url,
            local_path=local_path,
        )

        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.get(url)
                response.raise_for_status()

                # Ensure directory exists
                ensure_directory_exists(local_path)

                # Write to local file
                with open(local_path, "wb") as f:
                    f.write(response.content)

                logger.info(
                    "audio_fetched_from_tts_service",
                    url=url,
                    local_path=local_path,
                    size_bytes=len(response.content),
                )

                return local_path

        except httpx.HTTPStatusError as e:
            raise RuntimeError(
                f"Failed to fetch audio from TTS service: HTTP {e.response.status_code} for {url}"
            ) from e
        except httpx.RequestError as e:
            raise RuntimeError(f"Failed to connect to TTS service at {url}: {e}") from e

    async def _move_to_final_path(
        self,
        source_path: str,
        final_path: str,
    ) -> str:
        """
        Move/convert TTS job output file to the proper standardized location.

        If source file doesn't exist locally but TTS_SERVICE_URL is configured,
        fetches the file from the TTS service via HTTP first.

        If source is WAV and final is MP3, converts using ffmpeg.
        Otherwise, moves the file directly.

        If STORAGE_MODE is 's3', uploads the final file to S3 and returns S3 URI.

        Args:
            source_path: Path to TTS job output file (e.g., /output/job_123.mp3)
            final_path: Standardized path (e.g., /output/podcast_1/episode_5/..._intro_1.mp3)

        Returns:
            Final path/URI where file was stored (local path or S3 URI)

        Raises:
            FileNotFoundError: If source file doesn't exist and can't be fetched
            RuntimeError: If conversion/move fails
        """
        # Remove file:// prefix if present
        source_path = source_path.replace("file://", "")

        source = Path(source_path)

        # If source doesn't exist locally, try to fetch from TTS service
        if not source.exists():
            if settings.TTS_SERVICE_URL:
                # Fetch to a temporary local path first
                temp_path = f"/tmp/{source.name}"
                await self._fetch_from_tts_service(source_path, temp_path)
                source = Path(temp_path)
                source_path = temp_path
            else:
                raise FileNotFoundError(f"Source file not found: {source_path}")

        # For S3 mode, convert in /tmp and upload directly (don't need /output)
        is_s3_mode = settings.STORAGE_MODE.lower() == "s3"

        # Determine where to write the converted/moved file
        if is_s3_mode:
            # Use /tmp for intermediate file when uploading to S3
            temp_final = f"/tmp/{Path(final_path).name}"
            local_result_path = temp_final
        else:
            # For local mode, use the actual final path
            ensure_directory_exists(final_path)
            local_result_path = final_path

        # Check if final file already exists (from previous attempt) - only for local mode
        if not is_s3_mode and Path(final_path).exists():
            logger.info(
                "final_file_already_exists_skipping_move",
                source_path=source_path,
                final_path=final_path,
            )
            # File already exists, use it
        # Check if we need WAV to MP3 conversion
        elif source_path.lower().endswith(".wav") and final_path.lower().endswith(".mp3"):
            try:
                # -threads 2 mirrors the fix applied to audio_concatenation_service:
                # unbounded ffmpeg threading exhausts the worker's pthread/pids budget
                # under load and surfaces as "pthread_create() failed: Resource
                # temporarily unavailable", which previously took down the news-segment
                # WAV->MP3 step and left segment.audio_file_path as a raw /tmp path.
                cmd = [
                    "ffmpeg",
                    "-y",  # Overwrite output
                    "-threads",
                    "2",
                    "-i",
                    source_path,
                    "-codec:a",
                    "libmp3lame",
                    "-b:a",
                    "192k",
                    local_result_path,
                ]
                subprocess.run(cmd, capture_output=True, check=True)
                logger.info(
                    "wav_converted_to_mp3",
                    from_path=source_path,
                    to_path=local_result_path,
                )
                # Optionally remove source WAV to save space
                try:
                    source.unlink()
                except Exception:
                    pass  # Not critical if cleanup fails
            except subprocess.CalledProcessError as e:
                logger.error(
                    "wav_to_mp3_conversion_failed",
                    error=str(e),
                    stderr=e.stderr.decode() if e.stderr else None,
                )
                raise RuntimeError(f"Failed to convert WAV to MP3: {e}") from e
        else:
            # Same format or MP3 to MP3 - just move/copy
            try:
                if is_s3_mode:
                    # For S3, copy to temp location
                    import shutil

                    shutil.copy2(source_path, local_result_path)
                    source.unlink()
                else:
                    source.rename(local_result_path)
                logger.info(
                    "file_moved_successfully",
                    from_path=source_path,
                    to_path=local_result_path,
                )
            except Exception as move_error:
                # Try copy + delete as fallback (cross-filesystem move)
                import shutil

                try:
                    shutil.copy2(source_path, local_result_path)
                    source.unlink()
                    logger.info(
                        "file_copied_and_source_deleted",
                        from_path=source_path,
                        to_path=local_result_path,
                    )
                except Exception as copy_error:
                    logger.error(
                        "file_move_failed",
                        source=source_path,
                        final=local_result_path,
                        move_error=str(move_error),
                        copy_error=str(copy_error),
                    )
                    raise RuntimeError(
                        f"Failed to move file from {source_path} to {local_result_path}: {copy_error}"
                    ) from copy_error

        # Upload to S3 if storage mode is S3
        if is_s3_mode:
            # Generate object key from the intended final path (not /tmp path)
            object_key = final_path[8:] if final_path.startswith("/output/") else final_path
            object_key = object_key.lstrip("/")
            return await self._upload_to_s3_with_key(local_result_path, object_key)

        return local_result_path

    async def _upload_to_s3(self, local_path: str) -> str:
        """
        Upload local audio file to S3 storage, deriving key from local path.

        Args:
            local_path: Local file path (e.g., /output/podcast_1/episode_5/..._intro_1.mp3)

        Returns:
            S3 URI (e.g., s3://bucket/podcast_1/episode_5/..._intro_1.mp3)
        """
        # Generate object key from local path
        object_key = local_path[8:] if local_path.startswith("/output/") else local_path
        object_key = object_key.lstrip("/")
        return await self._upload_to_s3_with_key(local_path, object_key)

    async def _upload_to_s3_with_key(self, local_path: str, object_key: str) -> str:
        """
        Upload local audio file to S3 storage with explicit object key.

        Args:
            local_path: Local file path (e.g., /tmp/segment_news_1.mp3)
            object_key: S3 object key (e.g., podcast_1/episode_5/segment_news_1.mp3)

        Returns:
            S3 URI (e.g., s3://bucket/podcast_1/episode_5/segment_news_1.mp3)

        Raises:
            RuntimeError: If upload fails
        """
        try:
            # Read the local file
            with open(local_path, "rb") as f:
                audio_data = f.read()

            # Upload to S3
            s3_uri = await self.storage.upload_audio(audio_data, object_key)

            logger.info(
                "segment_audio_uploaded_to_s3",
                local_path=local_path,
                object_key=object_key,
                s3_uri=s3_uri,
                size_bytes=len(audio_data),
            )

            # Clean up local file after successful upload
            try:
                Path(local_path).unlink()
            except Exception:
                pass  # Not critical if cleanup fails

            return s3_uri

        except Exception as e:
            logger.error(
                "segment_s3_upload_failed",
                local_path=local_path,
                object_key=object_key,
                error=str(e),
            )
            raise RuntimeError(f"Failed to upload segment to S3: {e}") from e

    async def submit_all_jobs(
        self,
        segments: list[EpisodeSegment],
        voice_files: list[str] | None = None,
        language: str = "en",
        tts_provider: str = "vibevoice",
    ) -> dict[int, int]:
        """
        Submit TTS jobs for all segments in parallel.

        Uses asyncio.gather() to submit all jobs concurrently.
        Each job submission uses its own database session to avoid
        asyncpg concurrent operation errors.

        Args:
            segments: List of segments to process
            voice_files: Voice files to use (optional, will get from segment)
            language: Language code for TTS
            tts_provider: TTS provider to use

        Returns:
            Dictionary mapping segment_id -> job_id

        Raises:
            RuntimeError: If job submission fails
        """
        if not segments:
            return {}

        semaphore = await self._get_semaphore()

        # Pre-fetch voice files for all segments using main session
        # This avoids DB access during parallel operations
        segment_voice_files: dict[int, list[str]] = {}
        for segment in segments:
            if voice_files is not None:
                segment_voice_files[segment.segment_id] = voice_files
            else:
                seg_files = await self._get_voice_files_for_segment(segment)
                segment_voice_files[segment.segment_id] = seg_files

        logger.info(
            "parallel_tts_voice_files_prefetched",
            segment_count=len(segments),
            tts_provider=tts_provider,
        )

        async def submit_with_new_session(segment: EpisodeSegment) -> tuple[int, int]:
            """Submit single job with its own database session."""
            seg_voice_files = segment_voice_files[segment.segment_id]

            # Create a new session for this job submission
            async with async_session_maker() as db:
                if semaphore:
                    async with semaphore:
                        job_id = await self.tts_client.submit_tts_job(
                            db=db,
                            segment_id=segment.segment_id,
                            script_text=segment.script_text,
                            voice_files=seg_voice_files,
                            num_speakers=len(seg_voice_files),
                            language=language,
                            tts_provider=tts_provider,
                        )
                else:
                    job_id = await self.tts_client.submit_tts_job(
                        db=db,
                        segment_id=segment.segment_id,
                        script_text=segment.script_text,
                        voice_files=seg_voice_files,
                        num_speakers=len(seg_voice_files),
                        language=language,
                        tts_provider=tts_provider,
                    )

            return (segment.segment_id, job_id)

        # Submit all jobs in parallel with separate sessions
        results = await asyncio.gather(
            *[submit_with_new_session(seg) for seg in segments],
            return_exceptions=True,
        )

        # Process results
        job_map: dict[int, int] = {}
        errors: list[str] = []

        for i, result in enumerate(results):
            if isinstance(result, BaseException):
                errors.append(f"Segment {segments[i].segment_id}: {result}")
            else:
                segment_id, job_id = result
                job_map[segment_id] = job_id

        if errors:
            raise RuntimeError(f"Failed to submit {len(errors)} jobs: {'; '.join(errors)}")

        logger.info(
            "parallel_tts_jobs_submitted",
            job_count=len(job_map),
            segment_ids=list(job_map.keys()),
            tts_provider=tts_provider,
        )

        return job_map

    async def submit_sub_segment_jobs(
        self,
        sub_segments: list[EpisodeSubSegment],
        segment_id: int,
        voice_files: list[str],
        language: str = "en",
        tts_provider: str = "vibevoice",
    ) -> dict[int, int]:
        """
        Submit TTS jobs for all sub-segments in parallel.

        Each job submission uses its own database session to avoid
        asyncpg concurrent operation errors.

        Args:
            sub_segments: List of sub-segments to process
            segment_id: Parent segment ID
            voice_files: Voice files to use for TTS
            language: Language code for TTS
            tts_provider: TTS provider to use

        Returns:
            Dictionary mapping sub_segment_id -> job_id
        """
        if not sub_segments:
            return {}

        semaphore = await self._get_semaphore()

        async def submit_sub_segment_with_session(sub_seg: EpisodeSubSegment) -> tuple[int, int]:
            """Submit single sub-segment job with its own session."""
            async with async_session_maker() as db:
                if semaphore:
                    async with semaphore:
                        job_id = await self._submit_sub_segment_job(
                            db, sub_seg, segment_id, voice_files, language, tts_provider
                        )
                else:
                    job_id = await self._submit_sub_segment_job(
                        db, sub_seg, segment_id, voice_files, language, tts_provider
                    )
            return (sub_seg.sub_segment_id, job_id)

        results = await asyncio.gather(
            *[submit_sub_segment_with_session(sub_seg) for sub_seg in sub_segments],
            return_exceptions=True,
        )

        job_map: dict[int, int] = {}
        errors: list[str] = []

        for i, result in enumerate(results):
            if isinstance(result, BaseException):
                errors.append(f"SubSegment {sub_segments[i].sub_segment_id}: {result}")
            else:
                sub_segment_id, job_id = result
                job_map[sub_segment_id] = job_id

        if errors:
            raise RuntimeError(
                f"Failed to submit {len(errors)} sub-segment jobs: {'; '.join(errors)}"
            )

        return job_map

    async def _submit_sub_segment_job(
        self,
        db: AsyncSession,
        sub_segment: EpisodeSubSegment,
        segment_id: int,
        voice_files: list[str],
        language: str,
        tts_provider: str,
    ) -> int:
        """Submit a single sub-segment TTS job."""
        import json

        result = await db.execute(
            text("""
                INSERT INTO tts_jobs (
                    segment_id,
                    sub_segment_id,
                    script_text,
                    voice_files,
                    num_speakers,
                    language_code,
                    tts_provider,
                    status,
                    retry_count,
                    max_retries,
                    submitted_at,
                    created_at,
                    updated_at
                ) VALUES (
                    :segment_id,
                    :sub_segment_id,
                    :script_text,
                    :voice_files,
                    :num_speakers,
                    :language_code,
                    :tts_provider,
                    'pending',
                    0,
                    3,
                    NOW(),
                    NOW(),
                    NOW()
                )
                RETURNING job_id
            """),
            {
                "segment_id": segment_id,
                "sub_segment_id": sub_segment.sub_segment_id,
                "script_text": sub_segment.script_text,
                "voice_files": json.dumps(voice_files),
                "num_speakers": len(voice_files),
                "language_code": language,
                "tts_provider": tts_provider,
            },
        )
        job_id = result.scalar_one()
        await db.commit()
        return int(job_id)

    async def poll_jobs_until_complete(
        self,
        job_ids: list[int],
        timeout_seconds: float = 3600.0,
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> list[dict]:
        """
        Poll all TTS jobs in parallel until complete.

        Uses asyncio.gather() to poll all jobs concurrently.
        Returns when all jobs reach terminal state or timeout.

        Args:
            job_ids: List of job IDs to poll
            timeout_seconds: Maximum time to wait for all jobs
            progress_callback: Optional callback(percent, stage_message)

        Returns:
            List of job result dictionaries

        Raises:
            TTSJobFailedError: If any job fails
            TTSJobTimeoutError: If timeout reached before completion
        """
        if not job_ids:
            return []

        start_time = asyncio.get_event_loop().time()
        pending_jobs = set(job_ids)
        results: dict[int, dict] = {}

        if progress_callback:
            progress_callback(0, "Starting TTS job polling")

        while pending_jobs:
            # Check timeout
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout_seconds:
                raise TTSJobTimeoutError(
                    f"TTS jobs timed out after {int(elapsed)}s. Pending: {list(pending_jobs)}",
                    pending_jobs=list(pending_jobs),
                )

            # Poll all pending jobs in parallel
            poll_tasks = [self.tts_client.poll_tts_job(self.db, job_id) for job_id in pending_jobs]
            poll_results = await asyncio.gather(*poll_tasks, return_exceptions=True)

            # Process results
            completed_this_round: list[int] = []
            failed_jobs: list[dict] = []

            for job_id, result in zip(pending_jobs, poll_results, strict=True):
                if isinstance(result, BaseException):
                    logger.warning("poll_exception", job_id=job_id, error=str(result))
                    continue

                # Type narrowing: result is dict after BaseException check
                job_result: dict = result
                status = job_result.get("status")
                if status == "completed":
                    completed_this_round.append(job_id)
                    results[job_id] = job_result
                elif status == "failed":
                    retry_count = job_result.get("retry_count", 0)
                    max_retries = job_result.get("max_retries", 3)
                    if retry_count >= max_retries:
                        # Terminal failure
                        completed_this_round.append(job_id)
                        failed_jobs.append(job_result)
                        results[job_id] = job_result

            # Remove completed jobs from pending
            for job_id in completed_this_round:
                pending_jobs.discard(job_id)

            # Check for failures
            if failed_jobs:
                raise TTSJobFailedError(
                    f"TTS jobs failed: {[j.get('job_id') for j in failed_jobs]}",
                    failed_jobs=failed_jobs,
                )

            # Progress update
            if progress_callback:
                completed_count = len(job_ids) - len(pending_jobs)
                percent = int((completed_count / len(job_ids)) * 100)
                progress_callback(percent, f"Completed {completed_count}/{len(job_ids)} jobs")

            # Wait before next poll if jobs still pending
            if pending_jobs:
                await asyncio.sleep(self.poll_interval)

        # Return results in original order
        return [results[job_id] for job_id in job_ids if job_id in results]

    async def process_episode_parallel(
        self,
        episode_id: int,
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> list[str]:
        """
        Process all segments of an episode in parallel.

        End-to-end parallel processing with sub-segment support:
        - Regular segments: Submit TTS jobs in parallel
        - News segments: Split into sub-segments, process each in parallel,
          then concatenate audio

        Args:
            episode_id: Episode database ID
            progress_callback: Optional callback(percent, stage_message)

        Returns:
            List of audio file paths in segment order

        Raises:
            ValueError: If episode has no segments
            TTSJobFailedError: If any job fails
        """

        from app.core.config import settings
        from app.models.episode import Episode
        from app.models.podcast import Podcast

        episode = await self.db.get(Episode, episode_id)
        if not episode:
            raise ValueError(f"Episode {episode_id} not found")

        podcast = await self.db.get(Podcast, episode.podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {episode.podcast_id} not found")

        tts_provider = podcast.tts_provider or "chatterbox_turbo"
        language = podcast.language_code or "en"

        # Check if sub-segment parallelization is enabled
        sub_segment_enabled = await self.is_sub_segment_parallel_enabled()

        logger.info(
            "parallel_processing_episode",
            episode_id=episode_id,
            podcast_id=podcast.podcast_id,
            tts_provider=tts_provider,
            sub_segment_enabled=sub_segment_enabled,
        )

        # Get ALL segments for episode (not just pending - we need to maintain order)
        segments_result = await self.db.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        all_segments = list(segments_result.scalars().all())

        if not all_segments:
            logger.info("no_segments_for_parallel_processing", episode_id=episode_id)
            return []

        # Separate segments into news and non-news for processing
        news_segments = []
        regular_segments = []

        for segment in all_segments:
            if segment.status in ("pending", "failed"):
                if segment.segment_type == "news" and sub_segment_enabled:
                    news_segments.append(segment)
                else:
                    regular_segments.append(segment)

        total_to_process = len(news_segments) + len(regular_segments)

        if total_to_process == 0:
            logger.info("no_pending_segments", episode_id=episode_id)
            # Return existing audio paths in order
            return [s.audio_file_path for s in all_segments if s.audio_file_path]

        logger.info(
            "segment_processing_plan",
            episode_id=episode_id,
            total_segments=len(all_segments),
            news_segments=len(news_segments),
            regular_segments=len(regular_segments),
        )

        if progress_callback:
            progress_callback(5, f"Processing {total_to_process} segments")

        # Get audio base path for concatenated files
        audio_base_path = getattr(settings, "AUDIO_OUTPUT_PATH", "/tmp/audio")

        # Process news segments with sub-segments in parallel
        news_results: dict[int, str] = {}
        news_durations: dict[int, float] = {}
        if news_segments:
            if progress_callback:
                progress_callback(
                    10, f"Processing {len(news_segments)} news segment(s) with sub-segments"
                )

            async def process_news_segment(seg: EpisodeSegment) -> tuple[int, str, float]:
                voice_files = await self._get_voice_files_for_segment(seg)
                audio_path, duration = await self.process_news_segment_with_sub_segments(
                    segment=seg,
                    voice_files=voice_files,
                    language=language,
                    tts_provider=tts_provider,
                    audio_base_path=audio_base_path,
                )
                return (seg.segment_id, audio_path, duration)

            news_tasks = [process_news_segment(seg) for seg in news_segments]
            news_task_results = await asyncio.gather(*news_tasks, return_exceptions=True)

            for i, news_result in enumerate(news_task_results):
                if isinstance(news_result, BaseException):
                    logger.error(
                        "news_segment_processing_failed",
                        segment_id=news_segments[i].segment_id,
                        error=str(news_result),
                    )
                    raise RuntimeError(
                        f"Failed to process news segment {news_segments[i].segment_id}: {news_result}"
                    )
                segment_id, audio_path, duration = news_result
                news_results[segment_id] = audio_path
                news_durations[segment_id] = duration

            # Update news segments with audio paths and durations
            for seg in news_segments:
                if seg.segment_id in news_results:
                    audio_path = news_results[seg.segment_id]

                    # Calculate the standardized final path for this news segment
                    final_path = get_segment_audio_path(
                        podcast_id=podcast.podcast_id,
                        episode_number=episode.episode_number,
                        episode_date=episode.created_date,
                        segment_type=seg.segment_type,
                        segment_order=seg.segment_order,
                    )

                    # Move/convert the concatenated audio to the final path.
                    # Previously this silently fell back to `final_path = audio_path`
                    # on failure, leaving segment.audio_file_path pointing at a raw
                    # `/tmp/audio/segment_<id>_concatenated.wav` — which downstream
                    # audio_concatenation then tried to read through the S3 storage
                    # service and blew up with "Invalid S3 URI". Fail the segment
                    # instead so the error is visible and the episode retries/fails
                    # rather than silently corrupting the pipeline.
                    try:
                        final_path = await self._move_to_final_path(
                            source_path=audio_path,
                            final_path=final_path,
                        )
                        news_results[seg.segment_id] = final_path
                    except Exception as move_error:
                        logger.error(
                            "news_segment_file_move_failed",
                            segment_id=seg.segment_id,
                            source_path=audio_path,
                            final_path=final_path,
                            error=str(move_error),
                        )
                        await self.db.refresh(seg)
                        seg.status = "failed"
                        seg.error_message = f"Failed to finalize news segment audio: {move_error}"
                        await self.db.commit()
                        raise RuntimeError(
                            f"Failed to finalize news segment {seg.segment_id}: {move_error}"
                        ) from move_error

                    await self.db.refresh(seg)
                    seg.audio_file_path = final_path
                    duration_value = news_durations.get(seg.segment_id)
                    seg.audio_duration_seconds = (
                        int(duration_value) if duration_value is not None else None
                    )
                    seg.status = "completed"

            await self.db.commit()

        # Process regular segments with standard parallel TTS
        regular_results: dict[int, str] = {}
        if regular_segments:
            progress_base = 50 if news_segments else 10

            if progress_callback:
                progress_callback(
                    progress_base, f"Submitting {len(regular_segments)} regular TTS jobs"
                )

            # Submit all regular segment jobs
            job_map = await self.submit_all_jobs(
                regular_segments,
                language=language,
                tts_provider=tts_provider,
            )

            if progress_callback:
                progress_callback(progress_base + 5, "Polling for regular segment completion")

            # Poll until complete
            job_ids = [
                job_map[seg.segment_id] for seg in regular_segments if seg.segment_id in job_map
            ]
            results = await self.poll_jobs_until_complete(
                job_ids,
                progress_callback=lambda p, m: (
                    progress_callback(progress_base + 5 + int(p * 0.4), m)
                    if progress_callback
                    else None
                ),
            )

            # Extract audio paths and update segments
            job_id_to_result = {r["job_id"]: r for r in results}

            for segment in regular_segments:
                job_id = job_map.get(segment.segment_id)
                if job_id is not None and job_id in job_id_to_result:
                    job_result = job_id_to_result[job_id]
                    regular_audio_path = job_result.get("audio_file_path")
                    if regular_audio_path:
                        # Calculate the standardized final path for this segment
                        final_path = get_segment_audio_path(
                            podcast_id=podcast.podcast_id,
                            episode_number=episode.episode_number,
                            episode_date=episode.created_date,
                            segment_type=segment.segment_type,
                            segment_order=segment.segment_order,
                        )

                        # Move/convert the TTS job output to the final path.
                        # Same rationale as the news-segment branch above: do not
                        # silently persist a raw /output/ or /tmp/ path — downstream
                        # concat expects a valid storage URI (file:// or s3://) and
                        # will crash with "Invalid S3 URI" otherwise.
                        try:
                            final_path = await self._move_to_final_path(
                                source_path=regular_audio_path,
                                final_path=final_path,
                            )
                        except Exception as move_error:
                            logger.error(
                                "segment_file_move_failed",
                                segment_id=segment.segment_id,
                                source_path=regular_audio_path,
                                final_path=final_path,
                                error=str(move_error),
                            )
                            await self.db.refresh(segment)
                            segment.status = "failed"
                            segment.error_message = (
                                f"Failed to finalize segment audio: {move_error}"
                            )
                            await self.db.commit()
                            raise RuntimeError(
                                f"Failed to finalize segment {segment.segment_id}: {move_error}"
                            ) from move_error

                        regular_results[segment.segment_id] = final_path
                        await self.db.refresh(segment)
                        segment.audio_file_path = final_path
                        segment.audio_duration_seconds = job_result.get("audio_duration_seconds")
                        segment.status = "completed"
                        logger.info(
                            "segment_audio_updated",
                            segment_id=segment.segment_id,
                            audio_path=final_path,
                            status="completed",
                        )

            await self.db.commit()

        if progress_callback:
            progress_callback(100, "Parallel TTS processing complete")

        # Collect all audio paths in segment order
        audio_paths: list[str] = []
        for segment in all_segments:
            if segment.segment_id in news_results:
                audio_paths.append(news_results[segment.segment_id])
            elif segment.segment_id in regular_results:
                audio_paths.append(regular_results[segment.segment_id])
            elif segment.audio_file_path:
                audio_paths.append(segment.audio_file_path)

        logger.info(
            "parallel_episode_processing_complete",
            episode_id=episode_id,
            total_segments=len(all_segments),
            news_segments_processed=len(news_segments),
            regular_segments_processed=len(regular_segments),
            audio_count=len(audio_paths),
        )

        return audio_paths

    async def _get_voice_files_for_segment(self, segment: EpisodeSegment) -> list[str]:
        """Get voice files for segment's participating casters."""
        from app.models.caster import Caster

        if not segment.participating_casters:
            raise ValueError(f"Segment {segment.segment_id} has no participating casters")

        voice_files: list[str] = []
        for caster_id in segment.participating_casters:
            caster = await self.db.get(Caster, caster_id)
            if caster and caster.voice_filename:
                voice_files.append(caster.voice_filename)

        if not voice_files:
            raise ValueError(f"No voice files found for segment {segment.segment_id}")

        return voice_files

    async def process_news_segment_with_sub_segments(
        self,
        segment: EpisodeSegment,
        voice_files: list[str],
        language: str,
        tts_provider: str,
        audio_base_path: str,
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> tuple[str, float]:
        """
        Process a news segment by splitting into sub-segments for parallel TTS.

        F111: Splits news segment into sub-segments (intro, articles, transitions,
        outro), submits TTS jobs for each in parallel, then concatenates the
        resulting audio files.

        Args:
            segment: News segment to process
            voice_files: Voice files to use for TTS
            language: Language code for TTS
            tts_provider: TTS provider to use
            audio_base_path: Base path for audio files
            progress_callback: Optional callback(percent, stage_message)

        Returns:
            Path to concatenated segment audio file

        Raises:
            ValueError: If segment is not a news segment
            RuntimeError: If sub-segment processing fails
        """
        from app.services.sub_segment_service import SubSegmentService

        if segment.segment_type != "news":
            raise ValueError(
                f"process_news_segment_with_sub_segments called on non-news segment: "
                f"{segment.segment_type}"
            )

        logger.info(
            "processing_news_segment_with_sub_segments",
            segment_id=segment.segment_id,
            tts_provider=tts_provider,
        )

        if progress_callback:
            progress_callback(0, "Loading sub-segments for news segment")

        # F111: Sub-segments are now created during script generation
        # This service retrieves existing sub-segments or falls back to parsing for legacy episodes
        sub_segment_service = SubSegmentService(self.db)

        # Check if sub-segments already exist for this segment (created during script generation)
        existing_sub_segments = await sub_segment_service.get_sub_segments(segment.segment_id)

        if existing_sub_segments:
            # Use existing sub-segments (created during script generation or from a retry)
            sub_segments = existing_sub_segments
            logger.info(
                "using_existing_sub_segments",
                segment_id=segment.segment_id,
                sub_segment_count=len(sub_segments),
            )
        else:
            # Legacy fallback: Parse and create sub-segments from segment script
            # This handles episodes created before F111 sub-segment creation was added
            sub_segments = await sub_segment_service.create_news_sub_segments(segment)
            logger.info(
                "created_sub_segments_from_parsing",
                segment_id=segment.segment_id,
                sub_segment_count=len(sub_segments),
                note="Legacy fallback - consider re-generating episode scripts",
            )

        if not sub_segments:
            raise RuntimeError(f"No sub-segments created for news segment {segment.segment_id}")

        if progress_callback:
            progress_callback(10, f"Submitting {len(sub_segments)} sub-segment TTS jobs")

        # Filter to only pending sub-segments
        pending_sub_segments = [s for s in sub_segments if s.status in ("pending", "failed")]

        if not pending_sub_segments:
            # All sub-segments already completed - just concatenate
            logger.info(
                "all_sub_segments_already_completed",
                segment_id=segment.segment_id,
            )
        else:
            # Submit TTS jobs for pending sub-segments
            job_map = await self.submit_sub_segment_jobs(
                sub_segments=pending_sub_segments,
                segment_id=segment.segment_id,
                voice_files=voice_files,
                language=language,
                tts_provider=tts_provider,
            )

            if progress_callback:
                progress_callback(20, "Polling for sub-segment TTS completion")

            # Poll until all jobs complete
            job_ids = list(job_map.values())
            results = await self.poll_jobs_until_complete(
                job_ids,
                progress_callback=lambda p, m: (
                    progress_callback(20 + int(p * 0.6), m) if progress_callback else None
                ),
            )

            # Update sub-segments with audio paths
            job_id_to_result = {r["job_id"]: r for r in results}

            for sub_seg in pending_sub_segments:
                job_id = job_map.get(sub_seg.sub_segment_id)
                if job_id is not None and job_id in job_id_to_result:
                    job_result = job_id_to_result[job_id]
                    audio_path = job_result.get("audio_file_path")
                    duration = job_result.get("audio_duration_seconds")

                    if audio_path:
                        await self.db.refresh(sub_seg)
                        sub_seg.audio_file_path = audio_path
                        sub_seg.audio_duration_seconds = duration
                        sub_seg.status = "audio_generated"
                        logger.info(
                            "sub_segment_audio_updated",
                            sub_segment_id=sub_seg.sub_segment_id,
                            audio_path=audio_path,
                        )

            await self.db.commit()

        if progress_callback:
            progress_callback(85, "Concatenating sub-segment audio files")

        # Refresh sub-segments to get updated audio paths
        sub_segments = await sub_segment_service.get_sub_segments(segment.segment_id)

        # Verify all sub-segments have audio
        completed_subs = [s for s in sub_segments if s.audio_file_path]
        if len(completed_subs) != len(sub_segments):
            missing = len(sub_segments) - len(completed_subs)
            raise RuntimeError(
                f"Missing audio for {missing} sub-segments in segment {segment.segment_id}"
            )

        # Concatenate sub-segment audio files
        import os

        output_filename = f"segment_{segment.segment_id}_concatenated.wav"
        output_path = os.path.join(audio_base_path, output_filename)

        concatenated_path = await sub_segment_service.concatenate_sub_segment_audio(
            sub_segments=sub_segments,
            output_path=output_path,
        )

        # Calculate total duration
        total_duration = await sub_segment_service.get_total_duration(sub_segments)

        if progress_callback:
            progress_callback(100, "News segment sub-segment processing complete")

        logger.info(
            "news_segment_sub_segment_processing_complete",
            segment_id=segment.segment_id,
            sub_segment_count=len(sub_segments),
            concatenated_path=concatenated_path,
            total_duration=total_duration,
        )

        # Clean up individual sub-segment job files after concatenation
        cleaned_count = 0
        for sub_seg in sub_segments:
            if sub_seg.audio_file_path:
                try:
                    sub_seg_path = Path(sub_seg.audio_file_path.replace("file://", ""))
                    if sub_seg_path.exists():
                        sub_seg_path.unlink()
                        cleaned_count += 1
                except Exception as cleanup_error:
                    logger.warning(
                        "sub_segment_file_cleanup_failed",
                        sub_segment_id=sub_seg.sub_segment_id,
                        file_path=sub_seg.audio_file_path,
                        error=str(cleanup_error),
                    )

        if cleaned_count > 0:
            logger.info(
                "sub_segment_files_cleaned_up",
                segment_id=segment.segment_id,
                files_deleted=cleaned_count,
            )

        return (concatenated_path, total_duration)
