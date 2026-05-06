"""
Base Job Worker for TTS services.

Abstract base class providing common worker functionality including
database connection, heartbeat, job processing loop, and graceful shutdown.
"""

import asyncio
import signal
import socket
import uuid
import structlog
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

from tts_common.db.database import Database
from tts_common.worker.base_processor import BaseJobProcessor

logger = structlog.get_logger(__name__)


class BaseJobWorker(ABC):
    """
    Abstract base class for TTS job workers.

    Provides common functionality for worker lifecycle management including:
    - Worker ID generation
    - Database connection
    - Heartbeat loop
    - Job processing loop
    - Graceful shutdown

    Subclasses must implement:
    - `provider_name` property
    - `_create_processor` method

    Lifecycle:
        1. Initialize (connect to database)
        2. Register in tts_workers table
        3. Start heartbeat loop
        4. Start job processing loop
        5. Handle graceful shutdown

    Example:
        ```python
        class VibeVoiceWorker(BaseJobWorker):
            @property
            def provider_name(self) -> str:
                return "vibevoice"

            async def _create_processor(self) -> BaseJobProcessor:
                return VibeVoiceProcessor(self.db, Path(self.output_dir))

        worker = VibeVoiceWorker("postgresql://...", "/output")
        await worker.initialize()
        await worker.start()
        ```
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        heartbeat_interval: float = 30.0,
        poll_interval: float = 5.0,
    ) -> None:
        """
        Initialize worker.

        Args:
            database_url: PostgreSQL connection URL
            output_dir: Directory for output audio files
            heartbeat_interval: Seconds between heartbeat updates
            poll_interval: Seconds between job poll attempts
        """
        self.database_url = database_url
        self.output_dir = output_dir
        self.heartbeat_interval = heartbeat_interval
        self.poll_interval = poll_interval

        # Generate unique worker ID
        self.worker_id = f"{self.provider_name}-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.shutdown_event = asyncio.Event()

        # Initialize to None, set in initialize()
        self.db: Optional[Database] = None
        self.processor: Optional[BaseJobProcessor] = None

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Return the TTS provider name.

        Must be implemented by subclasses to return the provider name
        (e.g., 'vibevoice', 'chatterbox').

        Returns:
            Provider name string
        """
        pass

    @abstractmethod
    async def _create_processor(self) -> BaseJobProcessor:
        """
        Create the job processor for this worker.

        Must be implemented by subclasses to create and return
        the appropriate processor instance.

        Returns:
            Configured processor instance
        """
        pass

    async def initialize(self) -> None:
        """
        Initialize database connection and processor.

        Should be called before start().
        """
        logger.info("initializing_worker", worker_id=self.worker_id)

        # Database connection
        self.db = Database(self.database_url)
        await self.db.connect()

        # Register worker
        await self._register_worker()

        # Create processor (subclass provides implementation)
        self.processor = await self._create_processor()

        logger.info("worker_initialized", worker_id=self.worker_id)

    async def _register_worker(self) -> None:
        """
        Register worker in tts_workers table.

        Creates or updates the worker record with current status.

        Raises:
            RuntimeError: If database not initialized
        """
        if not self.db:
            raise RuntimeError("Database not initialized")

        await self.db.execute(
            """
            INSERT INTO tts_workers (worker_id, status, last_heartbeat, tts_provider)
            VALUES ($1, 'idle', $2, $3)
            ON CONFLICT (worker_id) DO UPDATE SET
                status = 'idle',
                last_heartbeat = $2,
                tts_provider = $3
            """,
            self.worker_id,
            datetime.now(timezone.utc),
            self.provider_name,
        )

        logger.info("worker_registered", worker_id=self.worker_id)

    async def _heartbeat_loop(self) -> None:
        """
        Send periodic heartbeats to tts_workers table.

        Updates last_heartbeat and optionally GPU memory usage.
        Runs until shutdown_event is set.
        """
        while not self.shutdown_event.is_set():
            try:
                gpu_memory_mb = 0.0
                try:
                    import torch
                    if torch.cuda.is_available():
                        gpu_memory_mb = torch.cuda.memory_allocated() / 1024 / 1024
                except ImportError:
                    pass

                if self.db:
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            last_heartbeat = $2,
                            gpu_memory_used_mb = $3
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                        datetime.now(timezone.utc),
                        gpu_memory_mb,
                    )
            except Exception as e:
                logger.warning("heartbeat_failed", error=str(e))

            # Wait for interval or shutdown
            try:
                await asyncio.wait_for(
                    self.shutdown_event.wait(),
                    timeout=self.heartbeat_interval,
                )
                # If we get here, shutdown was requested
                break
            except asyncio.TimeoutError:
                # Normal timeout, continue heartbeat loop
                pass

    async def _processing_loop(self) -> None:
        """
        Main job processing loop.

        Polls for jobs, processes them, and updates worker status.
        Runs until shutdown_event is set.
        """
        if not self.processor or not self.db:
            raise RuntimeError("Worker not initialized")

        while not self.shutdown_event.is_set():
            try:
                # Poll for job
                job = await self.processor.poll_for_job()

                if job:
                    # Update worker status
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'processing',
                            current_job_id = $2
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                        job.job_id,
                    )

                    # Process job
                    await self.processor.process_job(job)

                    # Clear current job
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'idle',
                            current_job_id = NULL,
                            jobs_completed = jobs_completed + 1
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                    )
                else:
                    # No job found, wait before polling again
                    try:
                        await asyncio.wait_for(
                            self.shutdown_event.wait(),
                            timeout=self.poll_interval,
                        )
                        # If we get here, shutdown was requested
                        break
                    except asyncio.TimeoutError:
                        # Normal timeout, continue polling
                        pass

            except Exception as e:
                logger.exception("processing_loop_error", error=str(e))
                await asyncio.sleep(5)  # Brief pause on error

    async def start(self) -> None:
        """
        Start worker loops.

        Sets up signal handlers and runs heartbeat and processing loops
        concurrently until shutdown.
        """
        # Setup signal handlers
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._handle_shutdown)

        logger.info("worker_starting", worker_id=self.worker_id)

        # Run heartbeat and processing concurrently
        await asyncio.gather(
            self._heartbeat_loop(),
            self._processing_loop(),
        )

    def _handle_shutdown(self) -> None:
        """Handle shutdown signal."""
        logger.info("shutdown_signal_received", worker_id=self.worker_id)
        self.shutdown_event.set()

    async def shutdown(self) -> None:
        """
        Graceful shutdown.

        Updates worker status and closes database connection.
        """
        logger.info("shutting_down_worker", worker_id=self.worker_id)

        # Update worker status
        if self.db:
            try:
                await self.db.execute(
                    """
                    UPDATE tts_workers SET
                        status = 'shutdown',
                        current_job_id = NULL
                    WHERE worker_id = $1
                    """,
                    self.worker_id,
                )
            except Exception as e:
                logger.warning("shutdown_status_update_failed", error=str(e))

            # Close database
            await self.db.close()

        logger.info("worker_shutdown_complete", worker_id=self.worker_id)
