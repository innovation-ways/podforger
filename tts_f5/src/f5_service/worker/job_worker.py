"""
F5-TTS Job Worker.

Main worker process that polls for jobs and processes them using F5-TTS.
"""

from pathlib import Path

import structlog

from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.worker.base_worker import BaseJobWorker

from f5_service.config.settings import get_settings
from f5_service.core.f5_client import F5Client
from f5_service.worker.job_processor import F5JobProcessor

logger = structlog.get_logger(__name__)


class F5JobWorker(BaseJobWorker):
    """
    F5-TTS job worker.

    Polls tts_jobs table for jobs with tts_provider='f5' and processes them.
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        voices_dir: str,
        heartbeat_interval: float = 30.0,
        poll_interval: float = 5.0,
        device: str = "cuda",
        nfe_step: int = 32,
        cfg_strength: float = 2.0,
        speed: float = 0.85,
        target_loudness_lufs: float = -16.0,
        models_dir: str | None = None,
    ) -> None:
        """
        Initialize worker.

        Args:
            database_url: PostgreSQL connection URL
            output_dir: Directory for output audio files
            voices_dir: Directory containing voice WAV files
            heartbeat_interval: Seconds between heartbeat updates
            poll_interval: Seconds between job poll attempts
            device: PyTorch device ('cuda' or 'cpu')
            nfe_step: F5-TTS NFE steps (16 or 32)
            cfg_strength: F5-TTS classifier-free guidance strength
            speed: Speech speed (lower = slower, 0.85 compensates for long reference audio)
            target_loudness_lufs: Target loudness for output
            models_dir: Optional directory containing pre-downloaded model files
        """
        super().__init__(database_url, output_dir, heartbeat_interval, poll_interval)

        self.voices_dir = Path(voices_dir)
        self.models_dir = Path(models_dir) if models_dir else None
        self.device = device
        self.nfe_step = nfe_step
        self.cfg_strength = cfg_strength
        self.speed = speed
        self.target_loudness_lufs = target_loudness_lufs

        self.f5_client: F5Client | None = None

    @property
    def provider_name(self) -> str:
        """Return provider name for job filtering."""
        return "f5"

    async def initialize(self) -> None:
        """
        Initialize database connection, F5 client, and processor.
        """
        logger.info(
            "f5_worker_initializing",
            worker_id=self.worker_id,
            device=self.device,
            voices_dir=str(self.voices_dir),
            nfe_step=self.nfe_step,
            cfg_strength=self.cfg_strength,
            speed=self.speed,
        )

        # Initialize F5 client first (loads model)
        self.f5_client = F5Client(
            voices_dir=self.voices_dir,
            device=self.device,
            nfe_step=self.nfe_step,
            cfg_strength=self.cfg_strength,
            speed=self.speed,
            models_dir=self.models_dir,
        )
        voice_info = await self.f5_client.initialize()

        logger.info(
            "f5_client_ready",
            voices_loaded=len(voice_info),
            voice_ids=list(voice_info.keys()),
        )

        # Call parent initialize (database, registration)
        await super().initialize()

    async def _create_processor(self) -> BaseJobProcessor:
        """Create F5 job processor."""
        if not self.f5_client:
            raise RuntimeError("F5 client not initialized")
        if not self.db:
            raise RuntimeError("Database not initialized")

        return F5JobProcessor(
            db=self.db,
            output_dir=Path(self.output_dir),
            f5_client=self.f5_client,
            poll_interval=self.poll_interval,
            target_loudness_lufs=self.target_loudness_lufs,
        )


async def run_worker() -> None:
    """Run F5-TTS worker with configuration from environment."""
    settings = get_settings()

    worker = F5JobWorker(
        database_url=settings.database_url,
        output_dir=str(settings.output_dir),
        voices_dir=str(settings.voices_dir),
        heartbeat_interval=settings.heartbeat_interval_seconds,
        poll_interval=settings.poll_interval_seconds,
        device=settings.device,
        nfe_step=settings.nfe_step,
        cfg_strength=settings.cfg_strength,
        speed=settings.speed,
        target_loudness_lufs=settings.target_loudness_lufs,
    )

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()
