"""
Chatterbox Turbo Job Worker.

Extends BaseJobWorker from tts_common with Chatterbox Turbo-specific initialization.
"""

import asyncio
import logging
from pathlib import Path
from typing import Optional

from tts_common.worker import BaseJobWorker, BaseJobProcessor

from chatterbox_turbo_service.config.settings import get_settings
from chatterbox_turbo_service.core.chatterbox_turbo_client import ChatterboxTurboClient
from chatterbox_turbo_service.worker.job_processor import ChatterboxTurboJobProcessor

logger = logging.getLogger(__name__)


class ChatterboxTurboJobWorker(BaseJobWorker):
    """
    Chatterbox Turbo-specific job worker.

    Extends BaseJobWorker with Chatterbox Turbo model initialization and cleanup.

    Lifecycle:
        1. Initialize (connect to database, load model, preload voices)
        2. Register in tts_workers table with tts_provider='chatterbox_turbo'
        3. Start heartbeat loop
        4. Start job processing loop
        5. Handle graceful shutdown with model cleanup

    Note: Turbo model uses single-step distilled decoder for 6x faster inference.
    """

    def __init__(self) -> None:
        """Initialize worker with settings."""
        self.settings = get_settings()

        # Initialize base class with configuration
        super().__init__(
            database_url=self.settings.DATABASE_URL,
            output_dir=str(self.settings.OUTPUT_DIR),
            poll_interval=self.settings.POLL_INTERVAL_SECONDS,
            heartbeat_interval=self.settings.HEARTBEAT_INTERVAL_SECONDS,
        )

        # Chatterbox Turbo-specific attributes
        self.client: Optional[ChatterboxTurboClient] = None

    @property
    def provider_name(self) -> str:
        """Return provider identifier for worker registration."""
        return "chatterbox_turbo"

    async def _create_processor(self) -> BaseJobProcessor:
        """
        Create Chatterbox Turbo job processor.

        Called by base class during initialization after database is connected.
        This is where we load the Chatterbox Turbo model and preload voices.

        Returns:
            Configured ChatterboxTurboJobProcessor instance
        """
        # Initialize Chatterbox Turbo client with voice caching
        # If models_dir exists and contains model files, load locally (faster, no auth)
        models_dir = self.settings.MODELS_DIR if self.settings.MODELS_DIR.exists() else None
        logger.info(
            f"Loading Chatterbox Turbo model on {self.settings.GPU_DEVICE}... "
            f"(local models: {models_dir if models_dir else 'not found, will download'})"
        )
        self.client = ChatterboxTurboClient(
            voices_dir=self.settings.VOICES_DIR,
            device=self.settings.GPU_DEVICE,
            models_dir=models_dir,
        )

        # Preload voices
        preload_times = await self.client.initialize()
        logger.info(f"Preloaded {len(preload_times)} voices: {list(preload_times.keys())}")

        # Create processor with initialized client
        return ChatterboxTurboJobProcessor(
            db=self.db,  # type: ignore - db is set by base class initialize()
            client=self.client,
            output_dir=Path(self.output_dir),
            poll_interval=self.poll_interval,
        )

    async def shutdown(self) -> None:
        """
        Graceful shutdown with Chatterbox Turbo model cleanup.

        Extends base class shutdown to clean up GPU resources.
        """
        logger.info(f"Shutting down worker {self.worker_id}")

        # Cleanup Chatterbox Turbo model GPU memory
        if self.client:
            try:
                # Clear voice cache and model references
                self.client.voice_cache.clear()
                self.client.model = None

                # Force CUDA memory cleanup
                try:
                    import torch
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                        logger.info("CUDA memory cache cleared")
                except ImportError:
                    pass
            except Exception as e:
                logger.warning(f"Error during model cleanup: {e}")

        # Call base class shutdown (updates status, closes database)
        await super().shutdown()

    @property
    def is_ready(self) -> bool:
        """Check if worker is ready to process jobs."""
        return (
            self.db is not None
            and self.client is not None
            and self.client.is_ready
            and self.processor is not None
        )

    def get_status(self) -> dict:
        """
        Get worker status for health endpoints.

        Returns:
            Dict with worker status details
        """
        gpu_memory_mb = 0.0
        gpu_available = False

        try:
            import torch
            gpu_available = torch.cuda.is_available()
            if gpu_available:
                gpu_memory_mb = torch.cuda.memory_allocated() / 1024 / 1024
        except ImportError:
            pass

        return {
            "worker_id": self.worker_id,
            "provider": self.provider_name,
            "model_loaded": self.client is not None and self.client.model is not None,
            "voices_loaded": len(self.client.voice_cache) if self.client else 0,
            "cached_voices": self.client.cached_voices if self.client else [],
            "gpu_available": gpu_available,
            "gpu_memory_used_mb": round(gpu_memory_mb, 2),
        }


async def main() -> None:
    """Main entry point for standalone worker."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = ChatterboxTurboJobWorker()

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
