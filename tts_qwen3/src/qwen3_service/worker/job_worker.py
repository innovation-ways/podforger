"""
Qwen3 Job Worker.

Extends BaseJobWorker from tts_common with Qwen3-specific initialization.
"""

import asyncio
import logging
from pathlib import Path
from typing import Optional

from tts_common.worker import BaseJobWorker, BaseJobProcessor

from qwen3_service.config.settings import get_settings
from qwen3_service.core.qwen3_client import Qwen3Client
from qwen3_service.worker.job_processor import Qwen3JobProcessor

logger = logging.getLogger(__name__)


class Qwen3JobWorker(BaseJobWorker):
    """
    Qwen3-specific job worker.

    Extends BaseJobWorker with Qwen3 model initialization and cleanup.

    Lifecycle:
        1. Initialize (connect to database, load model)
        2. Register in tts_workers table with tts_provider='qwen3'
        3. Start heartbeat loop
        4. Start job processing loop (voices loaded/unloaded per-job for Base variant)
        5. Handle graceful shutdown with model cleanup

    Memory management:
        - Model loaded once at startup (~8-16GB VRAM for 1.7B models)
        - For CustomVoice: Uses preset speakers, no voice loading needed
        - For Base: Voices loaded on-demand per-job, released after completion
        - GPU memory released properly on shutdown

    Model variants:
        - 1.7B-CustomVoice: 9 premium speakers with instruction control (recommended)
        - 0.6B-CustomVoice: Lighter weight version
        - 1.7B-Base: Voice cloning from reference audio
        - 0.6B-Base: Lighter weight cloning
        - 1.7B-VoiceDesign: Create voices from text descriptions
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

        # Qwen3-specific attributes
        self.client: Optional[Qwen3Client] = None

    @property
    def provider_name(self) -> str:
        """Return provider identifier for worker registration."""
        return "qwen3"

    async def _create_processor(self) -> BaseJobProcessor:
        """
        Create Qwen3 job processor.

        Called by base class during initialization after database is connected.
        Loads the model - for CustomVoice, no voice preloading needed.

        Returns:
            Configured Qwen3JobProcessor instance
        """
        # Initialize Qwen3 client
        models_dir = self.settings.MODELS_DIR if self.settings.MODELS_DIR.exists() else None
        logger.info(
            f"Loading Qwen3 {self.settings.QWEN3_MODEL_VARIANT} model on {self.settings.GPU_DEVICE}... "
            f"(local models: {models_dir if models_dir else 'not found, will download'})"
        )

        self.client = Qwen3Client(
            voices_dir=self.settings.VOICES_DIR,
            device=self.settings.GPU_DEVICE,
            models_dir=models_dir,
            model_variant=self.settings.QWEN3_MODEL_VARIANT,
            use_flash_attention=self.settings.QWEN3_USE_FLASH_ATTENTION,
            default_speaker=self.settings.QWEN3_DEFAULT_SPEAKER,
        )

        # Initialize model (no voice preload for CustomVoice)
        await self.client.initialize()

        if "CustomVoice" in self.settings.QWEN3_MODEL_VARIANT:
            logger.info(
                f"Model loaded. Using CustomVoice with preset speakers: "
                f"{self.client.available_speakers}"
            )
        else:
            logger.info(
                f"Model loaded. Voices will be loaded on-demand per job "
                f"(available in {self.settings.VOICES_DIR})"
            )

        # Create processor with initialized client
        return Qwen3JobProcessor(
            db=self.db,  # type: ignore - db is set by base class initialize()
            client=self.client,
            output_dir=Path(self.output_dir),
            poll_interval=self.poll_interval,
        )

    async def shutdown(self) -> None:
        """
        Graceful shutdown with Qwen3 model cleanup.

        Extends base class shutdown to clean up GPU resources.
        """
        logger.info(f"Shutting down worker {self.worker_id}")

        # Cleanup Qwen3 model GPU memory
        if self.client:
            try:
                # Clear voice cache (for Base variant)
                self.client.voice_prompt_cache.clear()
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
            "model_variant": self.settings.QWEN3_MODEL_VARIANT,
            "available_speakers": self.client.available_speakers if self.client else [],
            "voices_currently_cached": len(self.client.voice_prompt_cache) if self.client else 0,
            "gpu_available": gpu_available,
            "gpu_memory_used_mb": round(gpu_memory_mb, 2),
        }


async def main() -> None:
    """Main entry point for standalone worker."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = Qwen3JobWorker()

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
