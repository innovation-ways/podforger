"""
TTS Service Worker - main entry point for segment processing loop.

Polls database for pending segments, processes them through the TTS pipeline,
and manages graceful shutdown.
"""

import asyncio
import signal
import sys
from typing import Optional

import structlog

from tts_service.config.settings import get_settings
from tts_service.core.audio_processor import AudioProcessor
from tts_service.core.episode_concatenator import EpisodeConcatenator
from tts_service.core.vibevoice_client import VibeVoiceClient
from tts_service.db.database import Database
from tts_service.storage.file_storage import FileStorage
from tts_service.worker.segment_processor import SegmentProcessor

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


class TTSWorker:
    """
    TTS Service Worker - manages segment processing loop.

    Coordinates all components and handles graceful shutdown.
    """

    def __init__(self):
        """Initialize TTS worker."""
        self.settings = get_settings()
        self.shutdown_event = asyncio.Event()
        self.processor: Optional[SegmentProcessor] = None
        self.db: Optional[Database] = None
        self.vibevoice: Optional[VibeVoiceClient] = None

        logger.info("tts_worker_initialized")

    async def initialize(self) -> None:
        """Initialize all components."""
        logger.info("initializing_components")

        # Initialize database
        self.db = Database(self.settings.DATABASE_URL)
        await self.db.connect()

        # Initialize VibeVoice client
        self.vibevoice = VibeVoiceClient(
            models_dir=str(self.settings.MODELS_DIR),
            voices_dir=str(self.settings.VOICES_DIR),
        )
        await self.vibevoice.initialize()

        # Initialize audio processor
        audio_processor = AudioProcessor()

        # Initialize episode concatenator
        concatenator = EpisodeConcatenator()

        # Initialize storage
        storage = FileStorage(output_dir=str(self.settings.OUTPUT_DIR))

        # Initialize segment processor
        self.processor = SegmentProcessor(
            vibevoice=self.vibevoice,
            audio_processor=audio_processor,
            concatenator=concatenator,
            storage=storage,
            db=self.db,
            max_retries=self.settings.MAX_RETRIES,
        )

        logger.info("components_initialized")

    async def shutdown(self) -> None:
        """Gracefully shutdown all components."""
        logger.info("shutting_down")

        # Cleanup VibeVoice
        if self.vibevoice:
            await self.vibevoice.cleanup()

        # Disconnect database
        if self.db:
            await self.db.disconnect()

        logger.info("shutdown_complete")

    async def run(self) -> None:
        """
        Main worker loop.

        Polls for pending segments and processes them until shutdown is signaled.
        """
        logger.info("worker_loop_started")

        while not self.shutdown_event.is_set():
            try:
                # Poll for work
                segment = await self.processor.poll_for_work()

                if segment:
                    # Process segment
                    try:
                        await self.processor.process_segment(segment)
                    except Exception as e:
                        logger.error(
                            "segment_processing_error",
                            segment_id=segment["segment_id"],
                            error=str(e),
                        )
                        # Continue to next segment
                        continue
                else:
                    # No work available, sleep
                    logger.debug("no_work_available", sleep_seconds=self.settings.POLL_INTERVAL_SECONDS)
                    await asyncio.sleep(self.settings.POLL_INTERVAL_SECONDS)

            except asyncio.CancelledError:
                logger.info("worker_loop_cancelled")
                break
            except Exception as e:
                logger.error("worker_loop_error", error=str(e))
                # Sleep before retrying to avoid tight error loop
                await asyncio.sleep(5)

        logger.info("worker_loop_stopped")

    def handle_shutdown_signal(self, signum: int) -> None:
        """Handle shutdown signals (SIGTERM, SIGINT)."""
        logger.info("shutdown_signal_received", signal=signum)
        self.shutdown_event.set()


async def main() -> None:
    """
    Main entry point for TTS service worker.

    Initializes components, starts worker loop, and handles graceful shutdown.
    """
    worker = TTSWorker()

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
