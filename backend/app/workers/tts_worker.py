"""
TTS Worker with Priority Queue and Monitoring (DD-F007 Phase 2)

Implements:
- Priority-based job polling (priority 1-10, lower = higher priority)
- Worker registration and heartbeat mechanism
- Auto-retry logic for validation failures
- Provider factory integration
- GPU metrics tracking
"""

import asyncio
import os
import signal
import sys
from datetime import datetime

import structlog
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.tts_job import TTSJob
from app.models.tts_worker import TTSWorker as TTSWorkerModel
from app.services.tts_providers import TTSProvider, TTSProviderError, TTSProviderFactory

logger = structlog.get_logger(__name__)


class TTSWorker:
    """
    TTS Worker with Priority Queue and Monitoring

    Features (DD-F007 Phase 2):
    - Priority-based job polling (1=highest, 10=lowest)
    - Worker registration in tts_workers table
    - Heartbeat mechanism (every 30s)
    - Auto-retry on validation failures with exponential backoff
    - Exponential backoff: 1s, 2s, 4s, 8s, ... up to max_retry_delay
    - GPU metrics tracking
    - Provider factory integration (Phase 3)

    Example:
        worker = TTSWorker(
            worker_id="tts-worker-1",
            poll_interval=2.0,
            heartbeat_interval=30.0,
            max_retry_delay=300.0
        )
        await worker.start()
    """

    def __init__(
        self,
        worker_id: str,
        poll_interval: float = 2.0,
        heartbeat_interval: float = 30.0,
        max_validation_attempts: int = 3,
        max_retry_delay: float = 300.0,
        database_url: str | None = None,
    ):
        """
        Initialize TTS worker

        Args:
            worker_id: Unique worker identifier (e.g., "tts-worker-1")
            poll_interval: Seconds between job polls (default: 2.0)
            heartbeat_interval: Seconds between heartbeats (default: 30.0)
            max_validation_attempts: Max retries for validation failures (default: 3)
            max_retry_delay: Maximum retry delay in seconds (default: 300.0)
            database_url: Database URL (uses settings if not provided)
        """
        self.worker_id = worker_id
        self.poll_interval = poll_interval
        self.heartbeat_interval = heartbeat_interval
        self.max_validation_attempts = max_validation_attempts
        self.max_retry_delay = max_retry_delay
        self.should_stop = False
        self.current_job_id: int | None = None

        # Database setup
        db_url = database_url or settings.DATABASE_URL
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

        # Background tasks
        self.heartbeat_task: asyncio.Task | None = None

        logger.info(
            "tts_worker_initialized",
            worker_id=worker_id,
            poll_interval=poll_interval,
            heartbeat_interval=heartbeat_interval,
        )

    async def start(self) -> None:
        """
        Start the TTS worker

        Main entry point for worker execution.
        Sets up signal handlers, registers worker, and starts polling.
        """
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

        logger.info("tts_worker_starting", worker_id=self.worker_id)

        try:
            # Register worker in database
            await self._register_worker()

            # Start heartbeat background task
            self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())

            # Start job processing loop
            await self._run_worker_loop()

        except Exception as e:
            logger.error(
                "tts_worker_fatal_error",
                worker_id=self.worker_id,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise
        finally:
            await self.shutdown()

    async def _register_worker(self) -> None:
        """
        Register worker in tts_workers table

        Creates or updates worker record with initial status.
        """
        async with self.async_session() as session:
            try:
                # Check if worker already exists
                result = await session.execute(
                    select(TTSWorkerModel).where(TTSWorkerModel.worker_id == self.worker_id)
                )
                worker = result.scalar_one_or_none()

                now = datetime.utcnow()

                if worker:
                    # Update existing worker
                    worker.status = "idle"
                    worker.last_heartbeat = now
                    worker.updated_at = now
                else:
                    # Create new worker
                    worker = TTSWorkerModel(
                        worker_id=self.worker_id,
                        status="idle",
                        last_heartbeat=now,
                        gpu_memory_used_mb=0,
                        gpu_memory_total_mb=0,
                        jobs_completed=0,
                        jobs_failed=0,
                        registered_at=now,
                        updated_at=now,
                    )
                    session.add(worker)

                await session.commit()

                logger.info(
                    "tts_worker_registered",
                    worker_id=self.worker_id,
                    is_new=worker is None,
                )

            except Exception as e:
                logger.error(
                    "tts_worker_registration_failed",
                    worker_id=self.worker_id,
                    error=str(e),
                )
                await session.rollback()
                raise

    async def _heartbeat_loop(self) -> None:
        """
        Send periodic heartbeats to update worker status

        Updates last_heartbeat timestamp and GPU metrics every heartbeat_interval.
        """
        logger.info(
            "tts_worker_heartbeat_started",
            worker_id=self.worker_id,
            interval=self.heartbeat_interval,
        )

        while not self.should_stop:
            try:
                await asyncio.sleep(self.heartbeat_interval)

                async with self.async_session() as session:
                    # Get GPU metrics (if available)
                    gpu_metrics = self._get_gpu_metrics()

                    # Update worker heartbeat and metrics
                    stmt = (
                        update(TTSWorkerModel)
                        .where(TTSWorkerModel.worker_id == self.worker_id)
                        .values(
                            last_heartbeat=datetime.utcnow(),
                            current_job_id=self.current_job_id,
                            gpu_memory_used_mb=gpu_metrics.get("used_mb"),
                            gpu_memory_total_mb=gpu_metrics.get("total_mb"),
                            updated_at=datetime.utcnow(),
                        )
                    )
                    await session.execute(stmt)
                    await session.commit()

                    logger.debug(
                        "tts_worker_heartbeat_sent",
                        worker_id=self.worker_id,
                        current_job=self.current_job_id,
                        gpu_used_mb=gpu_metrics.get("used_mb"),
                    )

            except Exception as e:
                logger.error(
                    "tts_worker_heartbeat_error",
                    worker_id=self.worker_id,
                    error=str(e),
                )

        logger.info("tts_worker_heartbeat_stopped", worker_id=self.worker_id)

    async def _run_worker_loop(self) -> None:
        """
        Main worker polling loop

        Continuously polls for pending jobs using priority queue.
        """
        logger.info("tts_worker_loop_started", worker_id=self.worker_id)

        while not self.should_stop:
            try:
                async with self.async_session() as session:
                    # Poll for next job (priority-based)
                    job = await self._poll_for_job(session)

                    if job:
                        # Process the job
                        await self._process_job(job, session)
                    else:
                        # No jobs available, wait before next poll
                        await asyncio.sleep(self.poll_interval)

            except Exception as e:
                logger.error(
                    "tts_worker_loop_error",
                    worker_id=self.worker_id,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                await asyncio.sleep(self.poll_interval)

        logger.info("tts_worker_loop_stopped", worker_id=self.worker_id)

    async def _poll_for_job(self, session: AsyncSession) -> TTSJob | None:
        """
        Poll for next pending job using priority queue

        Implements DD-F007 Phase 2 priority queue:
        - ORDER BY priority ASC (1=highest, 10=lowest)
        - Then ORDER BY submitted_at ASC (FIFO within priority)
        - Uses FOR UPDATE SKIP LOCKED for concurrency

        Args:
            session: Database session

        Returns:
            TTSJob if found, None otherwise
        """
        try:
            # Priority queue query
            stmt = (
                select(TTSJob)
                .where(TTSJob.status == "pending")
                .order_by(
                    TTSJob.priority.asc(),  # Lower priority value = higher priority
                    TTSJob.submitted_at.asc(),  # FIFO within same priority
                )
                .limit(1)
                .with_for_update(skip_locked=True)  # Concurrent worker support
            )

            result = await session.execute(stmt)
            job: TTSJob | None = result.scalar_one_or_none()

            if job:
                logger.info(
                    "tts_job_polled",
                    job_id=job.job_id,
                    segment_id=job.segment_id,
                    priority=job.priority,
                    submitted_at=job.submitted_at.isoformat(),
                )

            return job

        except Exception as e:
            logger.error(
                "tts_job_poll_error",
                worker_id=self.worker_id,
                error=str(e),
            )
            return None

    async def _process_job(self, job: TTSJob, session: AsyncSession) -> None:
        """
        Process a single TTS job

        Implements:
        1. Mark job as processing
        2. Assign to worker
        3. Generate audio using provider factory
        4. Validate audio
        5. Auto-retry on validation failure
        6. Mark as completed or failed

        Args:
            job: TTS job to process
            session: Database session
        """
        job_id = job.job_id
        self.current_job_id = job_id

        try:
            # Mark as processing
            job.mark_as_processing()
            job.worker_id = self.worker_id
            await session.commit()

            logger.info(
                "tts_job_processing_started",
                job_id=job_id,
                segment_id=job.segment_id,
                worker_id=self.worker_id,
                priority=job.priority,
            )

            # Get TTS provider from segment's podcast
            provider = await self._get_provider_for_job(job, session)

            # Generate audio
            result = await provider.generate_audio(
                text=job.script_text,
                voice_files=job.voice_files,
                language=job.language_code,
                num_speakers=job.num_speakers,
            )

            # Validate audio
            is_valid = await provider.validate_audio(
                audio_data=result.audio_data,
                expected_duration_seconds=result.duration_seconds,
            )

            if not is_valid:
                # Validation failed - check if retry allowed
                job.validation_attempts = getattr(job, "validation_attempts", 0) + 1

                if job.validation_attempts < self.max_validation_attempts:
                    # Calculate exponential backoff delay
                    retry_delay = self.calculate_retry_delay(job.validation_attempts - 1)

                    # Retry allowed
                    logger.warning(
                        "tts_job_validation_failed_retry",
                        job_id=job_id,
                        validation_attempt=job.validation_attempts,
                        max_attempts=self.max_validation_attempts,
                        retry_delay_seconds=retry_delay,
                    )

                    # Wait before retrying (exponential backoff)
                    await asyncio.sleep(retry_delay)

                    job.reset_for_retry()
                    await session.commit()
                    return
                else:
                    # Max retries exceeded
                    error_msg = f"Audio validation failed after {job.validation_attempts} attempts"
                    logger.error(
                        "tts_job_validation_failed_final",
                        job_id=job_id,
                        validation_attempts=job.validation_attempts,
                    )
                    job.mark_as_failed(error_msg, {"reason": "validation_failure"})
                    await session.commit()
                    return

            # Save audio to storage
            # TODO: Integrate with storage service (DD-F007 Phase 1)
            audio_file_path = f"audio/segments/{job.segment_id}.wav"

            # Mark as completed
            job.mark_as_completed(
                audio_file_path=audio_file_path,
                audio_duration_seconds=result.duration_seconds,
                audio_file_size_bytes=result.file_size_bytes,
            )

            # Update worker stats
            await self._update_worker_stats(session, completed=True)

            await session.commit()

            logger.info(
                "tts_job_completed",
                job_id=job_id,
                segment_id=job.segment_id,
                duration_seconds=result.duration_seconds,
                file_size_mb=round(result.file_size_bytes / 1024 / 1024, 2),
                processing_time=job.processing_time_seconds,
            )

        except TTSProviderError as e:
            # TTS provider error
            logger.error(
                "tts_job_provider_error",
                job_id=job_id,
                error=str(e),
            )
            job.mark_as_failed(
                error_message=f"TTS provider error: {str(e)}",
                error_details={"error_type": "provider_error"},
            )
            await self._update_worker_stats(session, completed=False)
            await session.commit()

        except Exception as e:
            # Unexpected error
            logger.error(
                "tts_job_unexpected_error",
                job_id=job_id,
                error=str(e),
                error_type=type(e).__name__,
            )
            job.mark_as_failed(
                error_message=f"Unexpected error: {str(e)}",
                error_details={"error_type": type(e).__name__},
            )
            await self._update_worker_stats(session, completed=False)
            await session.commit()

        finally:
            self.current_job_id = None

    async def _get_provider_for_job(
        self,
        job: TTSJob,
        session: AsyncSession,
    ) -> TTSProvider:
        """
        Get TTS provider for job based on podcast configuration

        Args:
            job: TTS job
            session: Database session

        Returns:
            Configured TTS provider instance
        """
        # Get segment and podcast
        # Note: In real implementation, we'd eagerly load these relationships
        # For now, assume vibevoice as default
        # TODO: Load podcast from segment relationship and use provider factory

        # Create VibeVoice provider (default)
        provider = TTSProviderFactory.create_provider(
            "vibevoice",
            {
                "api_url": settings.AUDIO_API_URL,
                "model_version": "7b",
            },
        )

        return provider

    async def _update_worker_stats(
        self,
        session: AsyncSession,
        completed: bool,
    ) -> None:
        """
        Update worker statistics after job completion

        Args:
            session: Database session
            completed: True if job completed, False if failed
        """
        if completed:
            stmt = (
                update(TTSWorkerModel)
                .where(TTSWorkerModel.worker_id == self.worker_id)
                .values(
                    jobs_completed=TTSWorkerModel.jobs_completed + 1,
                    updated_at=datetime.utcnow(),
                )
            )
        else:
            stmt = (
                update(TTSWorkerModel)
                .where(TTSWorkerModel.worker_id == self.worker_id)
                .values(
                    jobs_failed=TTSWorkerModel.jobs_failed + 1,
                    updated_at=datetime.utcnow(),
                )
            )

        await session.execute(stmt)

    def _get_gpu_metrics(self) -> dict:
        """
        Get GPU memory usage metrics

        Returns:
            Dictionary with gpu_used_mb and gpu_total_mb
            Returns zeros if GPU not available or nvidia-smi not found
        """
        try:
            # Try to get GPU metrics using nvidia-smi
            # This is a placeholder - real implementation would use pynvml
            # TODO: Install pynvml and implement proper GPU monitoring
            return {
                "used_mb": 0,
                "total_mb": 0,
            }
        except Exception:
            return {
                "used_mb": 0,
                "total_mb": 0,
            }

    def calculate_retry_delay(self, retry_count: int) -> float:
        """
        Calculate exponential backoff delay for retries

        Implements exponential backoff: delay = min(2^retry_count, max_retry_delay)

        This prevents retry storms by increasing delay between attempts:
        - Attempt 0: 1 second (2^0)
        - Attempt 1: 2 seconds (2^1)
        - Attempt 2: 4 seconds (2^2)
        - Attempt 3: 8 seconds (2^3)
        - ...up to max_retry_delay

        Args:
            retry_count: Number of retry attempts (0-indexed)

        Returns:
            Delay in seconds (capped at max_retry_delay)

        Example:
            >>> worker = TTSWorker("worker-1")
            >>> worker.calculate_retry_delay(0)
            1.0
            >>> worker.calculate_retry_delay(2)
            4.0
            >>> worker.calculate_retry_delay(10)
            300.0  # Capped at max_retry_delay
        """
        delay: float = float(2**retry_count)
        return min(delay, self.max_retry_delay)

    def _signal_handler(self, signum: int, frame: object) -> None:
        """
        Handle shutdown signals

        Args:
            signum: Signal number
            frame: Current stack frame
        """
        signal_name = signal.Signals(signum).name
        logger.warning(
            "tts_worker_shutdown_signal_received",
            worker_id=self.worker_id,
            signal=signal_name,
        )
        self.should_stop = True

    async def shutdown(self) -> None:
        """
        Graceful shutdown of worker

        Updates worker status to 'shutdown' and stops heartbeat.
        """
        logger.info(
            "tts_worker_shutting_down",
            worker_id=self.worker_id,
            current_job=self.current_job_id,
        )

        # Stop heartbeat task
        if self.heartbeat_task and not self.heartbeat_task.done():
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass

        # Update worker status to shutdown
        try:
            async with self.async_session() as session:
                stmt = (
                    update(TTSWorkerModel)
                    .where(TTSWorkerModel.worker_id == self.worker_id)
                    .values(
                        status="shutdown",
                        current_job_id=None,
                        updated_at=datetime.utcnow(),
                    )
                )
                await session.execute(stmt)
                await session.commit()
        except Exception as e:
            logger.error(
                "tts_worker_shutdown_update_failed",
                worker_id=self.worker_id,
                error=str(e),
            )

        # Close database connections
        await self.engine.dispose()

        logger.info("tts_worker_shutdown_complete", worker_id=self.worker_id)


async def main() -> None:
    """
    Main entry point for TTS worker process

    Example:
        python -m app.workers.tts_worker
    """
    worker_id = os.getenv("WORKER_ID", f"tts-worker-{os.getpid()}")
    worker = TTSWorker(worker_id=worker_id)

    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("tts_worker_interrupted")
    except Exception as e:
        logger.error("tts_worker_failed", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
