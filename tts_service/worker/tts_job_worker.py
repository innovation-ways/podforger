"""
TTS Job Worker Entry Point (DD-16)

Standalone worker for processing TTS jobs from the tts_jobs table.
Implements async job pattern for TTS audio generation.
"""

import asyncio
import signal
import sys
from pathlib import Path

import structlog

from tts_service.config.settings import get_settings
from tts_service.core.vibevoice_client import VibeVoiceClient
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
    TTS Job Worker - manages TTS job processing loop (DD-16).

    Coordinates VibeVoice client, database connection, and job processor.
    Handles graceful shutdown on SIGTERM/SIGINT.
    """

    def __init__(self):
        """Initialize TTS job worker."""
        self.settings = get_settings()
        self.shutdown_event = asyncio.Event()
        self.processor: TTSJobProcessor | None = None
        self.db: Database | None = None
        self.vibevoice: VibeVoiceClient | None = None

        logger.info("tts_job_worker_initialized")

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

    async def initialize(self) -> None:
        """Initialize all components."""
        # Check if Flash Attention is installed and warn if not
        self._check_flash_attention()

        logger.info(
            "initializing_components",
            models_dir=str(self.settings.MODELS_DIR),
            voices_dir=str(self.settings.VOICES_DIR),
            output_dir=str(self.settings.OUTPUT_DIR),
            database_url=self.settings.DATABASE_URL[:30] + "...",
        )

        # Initialize database
        self.db = Database(self.settings.DATABASE_URL)
        await self.db.connect()
        logger.info("database_connected")

        # Initialize VibeVoice client
        self.vibevoice = VibeVoiceClient(
            models_dir=str(self.settings.MODELS_DIR),
            voices_dir=str(self.settings.VOICES_DIR),
            inference_steps=self.settings.INFERENCE_STEPS,
        )
        await self.vibevoice.initialize()
        logger.info(
            "vibevoice_initialized",
            device=self.vibevoice.device,
            available_voices=len(self.vibevoice.available_voices),
        )

        # Initialize TTS job processor
        self.processor = TTSJobProcessor(
            vibevoice=self.vibevoice,
            db=self.db,
            output_dir=Path(self.settings.OUTPUT_DIR),
            poll_interval_seconds=self.settings.POLL_INTERVAL_SECONDS,
        )
        logger.info("tts_job_processor_initialized")

        logger.info("components_initialized_successfully")

    async def shutdown(self) -> None:
        """Gracefully shutdown all components."""
        logger.info("shutting_down")

        # Cleanup VibeVoice
        if self.vibevoice:
            await self.vibevoice.cleanup()
            logger.info("vibevoice_cleaned_up")

        # Disconnect database
        if self.db:
            await self.db.disconnect()
            logger.info("database_disconnected")

        logger.info("shutdown_complete")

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
