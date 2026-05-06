"""
Fish Speech Job Worker.

Main worker process that polls for jobs and processes them using Fish Speech 1.5.
"""

from pathlib import Path

import structlog

from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.worker.base_worker import BaseJobWorker

from fish_service.config.settings import get_settings
from fish_service.core.fish_client import FishClient
from fish_service.worker.job_processor import FishJobProcessor

logger = structlog.get_logger(__name__)


class FishJobWorker(BaseJobWorker):
    """
    Fish Speech job worker.

    Polls tts_jobs table for jobs with tts_provider='fish_speech' and processes them.
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        voices_dir: str,
        heartbeat_interval: float = 30.0,
        poll_interval: float = 5.0,
        device: str = "cuda",
        compile_mode: bool = False,
        precision: str = "bfloat16",
        top_p: float = 0.7,
        temperature: float = 0.7,
        repetition_penalty: float = 1.2,
        max_new_tokens: int = 2048,
        target_loudness_lufs: float = -16.0,
        target_sample_rate: int = 44100,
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
            compile_mode: Enable torch.compile for 10x speedup
            precision: Model precision (float32, float16, bfloat16) - bfloat16 for fast inference
            top_p: Top-p sampling parameter
            temperature: Temperature for sampling
            repetition_penalty: Repetition penalty
            max_new_tokens: Maximum tokens to generate
            target_loudness_lufs: Target loudness for output
            target_sample_rate: Target sample rate for output
            models_dir: Optional directory containing pre-downloaded model files
        """
        super().__init__(database_url, output_dir, heartbeat_interval, poll_interval)

        self.voices_dir = Path(voices_dir)
        self.models_dir = Path(models_dir) if models_dir else None
        self.device = device
        self.compile_mode = compile_mode
        self.precision = precision
        self.top_p = top_p
        self.temperature = temperature
        self.repetition_penalty = repetition_penalty
        self.max_new_tokens = max_new_tokens
        self.target_loudness_lufs = target_loudness_lufs
        self.target_sample_rate = target_sample_rate

        self.fish_client: FishClient | None = None

    @property
    def provider_name(self) -> str:
        """Return provider name for job filtering."""
        return "fish_speech"

    async def initialize(self) -> None:
        """
        Initialize database connection, Fish Speech client, and processor.
        """
        logger.info(
            "fish_worker_initializing",
            worker_id=self.worker_id,
            device=self.device,
            voices_dir=str(self.voices_dir),
            compile_mode=self.compile_mode,
            top_p=self.top_p,
            temperature=self.temperature,
        )

        # Initialize Fish Speech client first (loads model)
        self.fish_client = FishClient(
            voices_dir=self.voices_dir,
            device=self.device,
            compile_mode=self.compile_mode,
            precision=self.precision,
            top_p=self.top_p,
            temperature=self.temperature,
            repetition_penalty=self.repetition_penalty,
            max_new_tokens=self.max_new_tokens,
            models_dir=self.models_dir,
        )
        voice_info = await self.fish_client.initialize()

        logger.info(
            "fish_client_ready",
            voices_loaded=len(voice_info),
            voice_ids=list(voice_info.keys()),
            compiled=self.fish_client.is_compiled,
        )

        # Call parent initialize (database, registration)
        await super().initialize()

    async def _create_processor(self) -> BaseJobProcessor:
        """Create Fish Speech job processor."""
        if not self.fish_client:
            raise RuntimeError("Fish Speech client not initialized")
        if not self.db:
            raise RuntimeError("Database not initialized")

        return FishJobProcessor(
            db=self.db,
            output_dir=Path(self.output_dir),
            fish_client=self.fish_client,
            poll_interval=self.poll_interval,
            target_loudness_lufs=self.target_loudness_lufs,
            target_sample_rate=self.target_sample_rate,
        )


async def run_worker() -> None:
    """Run Fish Speech worker with configuration from environment."""
    settings = get_settings()

    worker = FishJobWorker(
        database_url=settings.database_url,
        output_dir=str(settings.output_dir),
        voices_dir=str(settings.voices_dir),
        heartbeat_interval=settings.heartbeat_interval_seconds,
        poll_interval=settings.poll_interval_seconds,
        device=settings.device,
        compile_mode=settings.compile,
        precision=settings.precision,
        top_p=settings.top_p,
        temperature=settings.temperature,
        repetition_penalty=settings.repetition_penalty,
        max_new_tokens=settings.max_new_tokens,
        target_loudness_lufs=settings.target_loudness_lufs,
        target_sample_rate=settings.target_sample_rate,
        models_dir=str(settings.models_dir),  # Always pass models_dir for downloads
    )

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()
