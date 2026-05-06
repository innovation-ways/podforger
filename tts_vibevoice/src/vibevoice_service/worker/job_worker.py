"""
Job Worker for VibeVoice TTS.

Extends BaseJobWorker from tts_common to manage VibeVoice TTS job processing.
"""

from pathlib import Path
from typing import Optional

import structlog

from tts_common import BaseJobProcessor, BaseJobWorker
from vibevoice_service.core.vibevoice_client import VibeVoiceClient
from vibevoice_service.worker.job_processor import VibeVoiceJobProcessor

logger = structlog.get_logger(__name__)


class VibeVoiceJobWorker(BaseJobWorker):
    """
    VibeVoice TTS job worker.

    Extends BaseJobWorker to manage the VibeVoice TTS job processing lifecycle.
    Handles model loading, worker registration, and job processing loops.

    Lifecycle:
        1. Initialize (connect to database, load model)
        2. Register in tts_workers table with provider='vibevoice'
        3. Start heartbeat loop
        4. Start job processing loop
        5. Handle graceful shutdown

    Attributes:
        models_dir: Path to VibeVoice model files
        voices_dir: Path to voice sample files
        inference_steps: Number of diffusion inference steps
        device: PyTorch device (cuda or cpu)
        client: VibeVoiceClient instance
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        models_dir: str,
        voices_dir: str,
        poll_interval: float = 5.0,
        heartbeat_interval: float = 30.0,
        inference_steps: int = 8,
        device: str = "cuda",
    ) -> None:
        """
        Initialize VibeVoice worker.

        Args:
            database_url: PostgreSQL connection URL
            output_dir: Directory for output audio files
            models_dir: Path to VibeVoice model files
            voices_dir: Path to voice sample files
            poll_interval: Seconds between job poll attempts
            heartbeat_interval: Seconds between heartbeat updates
            inference_steps: Number of diffusion inference steps (1-50)
            device: PyTorch device (cuda or cpu)
        """
        super().__init__(
            database_url=database_url,
            output_dir=output_dir,
            heartbeat_interval=heartbeat_interval,
            poll_interval=poll_interval,
        )

        self.models_dir = Path(models_dir)
        self.voices_dir = Path(voices_dir)
        self.inference_steps = inference_steps
        self.device = device

        self.client: Optional[VibeVoiceClient] = None

    @property
    def provider_name(self) -> str:
        """Return the TTS provider name."""
        return "vibevoice"

    async def initialize(self) -> None:
        """
        Initialize database connection, model, and processor.

        Extends parent to also load the VibeVoice model and voices.
        """
        logger.info(
            "initializing_vibevoice_worker",
            worker_id=self.worker_id,
            models_dir=str(self.models_dir),
            voices_dir=str(self.voices_dir),
            device=self.device,
        )

        # Initialize VibeVoice client first (before parent, so model is ready for processor)
        self.client = VibeVoiceClient(
            models_dir=self.models_dir,
            voices_dir=self.voices_dir,
            inference_steps=self.inference_steps,
            device=self.device,
        )

        logger.info("loading_vibevoice_model", device=self.device)
        preload_times = await self.client.initialize()

        logger.info(
            "model_loaded",
            voices_preloaded=len(preload_times),
            voice_names=list(preload_times.keys())[:10],
        )

        # Now call parent initialize (connects to DB, registers worker, creates processor)
        await super().initialize()

        logger.info("vibevoice_worker_initialized", worker_id=self.worker_id)

    async def _create_processor(self) -> BaseJobProcessor:
        """
        Create the VibeVoice job processor.

        Returns:
            Configured VibeVoiceJobProcessor instance
        """
        if self.client is None:
            raise RuntimeError("VibeVoice client not initialized")
        if self.db is None:
            raise RuntimeError("Database not initialized")

        return VibeVoiceJobProcessor(
            db=self.db,
            client=self.client,
            output_dir=Path(self.output_dir),
            poll_interval=self.poll_interval,
        )

    async def shutdown(self) -> None:
        """
        Graceful shutdown.

        Extends parent to also cleanup the VibeVoice model.
        """
        logger.info("shutting_down_vibevoice_worker", worker_id=self.worker_id)

        # Cleanup VibeVoice client (unload model from GPU)
        if self.client:
            await self.client.cleanup()

        # Call parent shutdown (updates worker status, closes DB)
        await super().shutdown()

    @property
    def is_ready(self) -> bool:
        """Check if worker is ready to process jobs."""
        return (
            self.client is not None
            and self.client.is_ready
            and self.db is not None
            and self.processor is not None
        )

    def get_status(self) -> dict:
        """
        Get worker status information.

        Returns:
            Dict with status details for health endpoints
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
            "model_loaded": self.client is not None and self.client.is_initialized,
            "voices_cached": len(self.client.cached_voices) if self.client else 0,
            "gpu_available": gpu_available,
            "gpu_memory_used_mb": round(gpu_memory_mb, 2),
            "inference_steps": self.inference_steps,
            "device": self.device,
        }
