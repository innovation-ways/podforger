"""
Job Worker for Chatterbox TTS.

Main worker entry point with heartbeat and graceful shutdown.
"""

import asyncio
import logging
import signal
import socket
import uuid
from datetime import datetime, timezone

from chatterbox_service.config.settings import get_settings
from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.db.database import Database
from chatterbox_service.worker.job_processor import JobProcessor

logger = logging.getLogger(__name__)


class JobWorker:
    """
    Chatterbox TTS Job Worker.

    Lifecycle:
    1. Initialize (load model, preload voices)
    2. Register in tts_workers table
    3. Start heartbeat loop
    4. Start job processing loop
    5. Handle graceful shutdown
    """

    def __init__(self) -> None:
        """Initialize worker."""
        self.settings = get_settings()
        self.worker_id = f"chatterbox-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.shutdown_event = asyncio.Event()

        self.db: Database | None = None
        self.client: ChatterboxClient | None = None
        self.processor: JobProcessor | None = None

    async def initialize(self) -> None:
        """Initialize database, model, and processor."""
        logger.info(f"Initializing worker {self.worker_id}")

        # Database connection
        self.db = Database(self.settings.DATABASE_URL)
        await self.db.connect()

        # Initialize Chatterbox client with voice caching
        logger.info(f"Loading model on {self.settings.GPU_DEVICE}...")
        self.client = ChatterboxClient(
            voices_dir=self.settings.VOICES_DIR,
            device=self.settings.GPU_DEVICE,
        )
        preload_times = await self.client.initialize()
        logger.info(f"Preloaded {len(preload_times)} voices: {list(preload_times.keys())}")

        # Register worker
        await self._register_worker()

        # Initialize processor
        self.processor = JobProcessor(
            db=self.db,
            client=self.client,
            output_dir=self.settings.OUTPUT_DIR,
            poll_interval=self.settings.POLL_INTERVAL_SECONDS,
        )

        logger.info(f"Worker {self.worker_id} initialized")

    async def _register_worker(self) -> None:
        """Register worker in tts_workers table."""
        if not self.db:
            raise RuntimeError("Database not initialized")

        await self.db.execute(
            """
            INSERT INTO tts_workers (worker_id, status, last_heartbeat, tts_provider)
            VALUES ($1, 'idle', $2, 'chatterbox')
            ON CONFLICT (worker_id) DO UPDATE SET
                status = 'idle',
                last_heartbeat = $2,
                tts_provider = 'chatterbox'
            """,
            self.worker_id,
            datetime.now(timezone.utc),
        )

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats."""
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
                logger.warning(f"Heartbeat failed: {e}")

            await asyncio.sleep(self.settings.HEARTBEAT_INTERVAL_SECONDS)

    async def _processing_loop(self) -> None:
        """Main job processing loop."""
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
                    await asyncio.sleep(self.processor.poll_interval)

            except Exception as e:
                logger.exception("Error in processing loop")
                await asyncio.sleep(5)  # Brief pause on error

    async def start(self) -> None:
        """Start worker loops."""
        # Setup signal handlers
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._handle_shutdown)

        logger.info(f"Worker {self.worker_id} starting...")

        # Run heartbeat and processing concurrently
        await asyncio.gather(
            self._heartbeat_loop(),
            self._processing_loop(),
        )

    def _handle_shutdown(self) -> None:
        """Handle shutdown signal."""
        logger.info("Shutdown signal received")
        self.shutdown_event.set()

    async def shutdown(self) -> None:
        """Graceful shutdown."""
        logger.info(f"Shutting down worker {self.worker_id}")

        # Update worker status
        if self.db:
            await self.db.execute(
                """
                UPDATE tts_workers SET
                    status = 'shutdown',
                    current_job_id = NULL
                WHERE worker_id = $1
                """,
                self.worker_id,
            )

            # Close database
            await self.db.close()

        logger.info("Worker shutdown complete")


async def main() -> None:
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = JobWorker()

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
