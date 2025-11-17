"""
TTS Job Worker Entry Point (DD-16)

Standalone worker for processing TTS jobs from the tts_jobs table.
Implements async job pattern for TTS audio generation.
"""

import asyncio
import signal
import sys
import uuid
import socket
import subprocess
from pathlib import Path

import structlog

from tts_service.config.settings import get_settings
from tts_service.db.database import Database
from tts_service.worker.tts_job_processor import TTSJobProcessor

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class TTSJobWorker:
    """
    TTS Job Worker - manages TTS job processing loop (DD-16 + DD-F007 Phase 3).

    Coordinates database connection and job processor.
    Provider factory creates TTS providers per-podcast configuration.
    Handles graceful shutdown on SIGTERM/SIGINT.
    """

    def __init__(self):
        """Initialize TTS job worker (DD-F007 Phase 2: with worker monitoring)."""
        self.settings = get_settings()
        self.shutdown_event = asyncio.Event()
        self.processor: TTSJobProcessor | None = None
        self.db: Database | None = None

        # Worker monitoring (DD-F007 Phase 2)
        self.worker_id = f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.heartbeat_task: asyncio.Task | None = None

        logger.info("tts_job_worker_initialized", worker_id=self.worker_id)

    def _check_flash_attention(self):
        """
        Check if Flash Attention is installed and print warning if not.

        Flash Attention provides 3-4x faster TTS generation. For production
        environments, rebuild with INSTALL_FLASH_ATTN=true in docker-compose.yml.
        """
        try:
            import flash_attn
            logger.info("flash_attention_available", version=flash_attn.__version__)
        except ImportError:
            # Print prominent warning to stdout (visible in docker logs)
            print("\n" + "="*80)
            print("⚠️  WARNING: Flash Attention is NOT installed!")
            print("="*80)
            print("TTS generation will be 3-4x SLOWER than production configuration.")
            print("")
            print("For production/test environments with 16GB+ RAM:")
            print("  1. Set INSTALL_FLASH_ATTN=true in tts_service/.env")
            print("  2. Rebuild: docker-compose build --no-cache")
            print("  3. Compilation takes 10-15 minutes")
            print("")
            print("See tts_service/FLASH_ATTN_SETUP.md for detailed instructions.")
            print("="*80 + "\n")

            logger.warning("flash_attention_disabled",
                          performance_impact="3-4x slower TTS generation",
                          solution="Set INSTALL_FLASH_ATTN=true for production")

    async def _get_gpu_total_memory(self) -> int:
        """
        Get total GPU memory in MB using nvidia-smi.

        Returns:
            Total GPU memory in MB, or 0 if query fails
        """
        try:
            cmd = ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=True)
            return int(result.stdout.strip())
        except Exception as e:
            logger.warning("gpu_total_memory_query_failed", error=str(e))
            return 0

    async def _get_gpu_used_memory(self) -> int:
        """
        Get used GPU memory in MB using nvidia-smi.

        Returns:
            Used GPU memory in MB, or 0 if query fails
        """
        try:
            cmd = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=True)
            return int(result.stdout.strip())
        except Exception as e:
            logger.warning("gpu_used_memory_query_failed", error=str(e))
            return 0

    async def _register_worker(self) -> None:
        """
        Register worker in tts_workers table (DD-F007 Phase 2).

        Creates or updates worker record with initial 'idle' status.
        """
        gpu_total_mb = await self._get_gpu_total_memory()

        await self.db.execute("""
            INSERT INTO tts_workers (
                worker_id,
                status,
                gpu_memory_total_mb,
                last_heartbeat
            ) VALUES ($1, 'idle', $2, NOW())
            ON CONFLICT (worker_id) DO UPDATE SET
                status = 'idle',
                last_heartbeat = NOW(),
                updated_at = NOW()
        """, self.worker_id, gpu_total_mb)

        logger.info(
            "worker_registered",
            worker_id=self.worker_id,
            gpu_total_mb=gpu_total_mb
        )

    async def _heartbeat_loop(self) -> None:
        """
        Send heartbeat updates every 30 seconds (DD-F007 Phase 2).

        Updates last_heartbeat and GPU memory usage in tts_workers table.
        Runs until shutdown_event is set.
        """
        while not self.shutdown_event.is_set():
            try:
                gpu_used_mb = await self._get_gpu_used_memory()

                await self.db.execute("""
                    UPDATE tts_workers
                    SET
                        last_heartbeat = NOW(),
                        gpu_memory_used_mb = $1,
                        updated_at = NOW()
                    WHERE worker_id = $2
                """, gpu_used_mb, self.worker_id)

                logger.debug(
                    "heartbeat_sent",
                    worker_id=self.worker_id,
                    gpu_memory_used_mb=gpu_used_mb
                )

                await asyncio.sleep(30)

            except asyncio.CancelledError:
                logger.info("heartbeat_loop_cancelled", worker_id=self.worker_id)
                break
            except Exception as e:
                logger.error("heartbeat_error", worker_id=self.worker_id, error=str(e))
                await asyncio.sleep(5)

    async def initialize(self) -> None:
        """Initialize all components (DD-F007 Phase 2-3: monitoring + provider factory)."""
        # Check if Flash Attention is installed and warn if not
        self._check_flash_attention()

        logger.info(
            "initializing_components",
            worker_id=self.worker_id,
            output_dir=str(self.settings.OUTPUT_DIR),
            database_url=self.settings.DATABASE_URL[:30] + "...",
        )

        # Initialize database
        self.db = Database(self.settings.DATABASE_URL)
        await self.db.connect()
        logger.info("database_connected")

        # Register worker in tts_workers table (DD-F007 Phase 2)
        await self._register_worker()

        # Start heartbeat loop (DD-F007 Phase 2)
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info("heartbeat_loop_started", worker_id=self.worker_id)

        # Initialize TTS job processor
        # Provider factory will create TTS providers per-podcast configuration
        self.processor = TTSJobProcessor(
            db=self.db,
            output_dir=Path(self.settings.OUTPUT_DIR),
            poll_interval_seconds=self.settings.POLL_INTERVAL_SECONDS,
        )
        logger.info("tts_job_processor_initialized")

        logger.info(
            "components_initialized_successfully",
            worker_id=self.worker_id,
            note="Provider factory will create TTS providers per-job based on podcast configuration"
        )

    async def shutdown(self) -> None:
        """Gracefully shutdown all components (DD-F007 Phase 2: mark worker offline)."""
        logger.info("shutting_down", worker_id=self.worker_id)

        # Stop heartbeat task
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass
            logger.info("heartbeat_stopped", worker_id=self.worker_id)

        # Mark worker as offline in database
        if self.db:
            try:
                await self.db.execute("""
                    UPDATE tts_workers
                    SET
                        status = 'offline',
                        updated_at = NOW()
                    WHERE worker_id = $1
                """, self.worker_id)
                logger.info("worker_marked_offline", worker_id=self.worker_id)
            except Exception as e:
                logger.error("failed_to_mark_worker_offline", error=str(e))

        # Disconnect database
        if self.db:
            await self.db.disconnect()
            logger.info("database_disconnected")

        logger.info("shutdown_complete", worker_id=self.worker_id)

    async def run(self) -> None:
        """
        Run TTS job processor loop.

        Processes TTS jobs until shutdown is signaled.
        """
        if self.processor is None:
            raise RuntimeError("Processor not initialized. Call initialize() first.")

        logger.info("tts_job_worker_loop_started")

        await self.processor.run(self.shutdown_event)

        logger.info("tts_job_worker_loop_stopped")

    def handle_shutdown_signal(self, signum: int) -> None:
        """Handle shutdown signals (SIGTERM, SIGINT)."""
        logger.info("shutdown_signal_received", signal=signum)
        self.shutdown_event.set()


async def main() -> None:
    """
    Main entry point for TTS job worker.

    Initializes components, starts processing loop, and handles graceful shutdown.
    """
    worker = TTSJobWorker()

    # Register signal handlers
    loop = asyncio.get_event_loop()

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(
            sig, lambda s=sig: worker.handle_shutdown_signal(s)
        )

    try:
        # Initialize components
        await worker.initialize()

        # Run worker loop
        await worker.run()

    except KeyboardInterrupt:
        logger.info("keyboard_interrupt_received")
    except Exception as e:
        logger.error("fatal_error", error=str(e), exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup
        await worker.shutdown()


if __name__ == "__main__":
    # Run main async function
    asyncio.run(main())
