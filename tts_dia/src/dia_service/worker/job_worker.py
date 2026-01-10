"""
Dia Job Worker.

Main worker process that polls for jobs and processes them using Dia 1.6B.
"""

from pathlib import Path

import structlog

from tts_common.worker.base_processor import BaseJobProcessor
from tts_common.worker.base_worker import BaseJobWorker

from dia_service.config.settings import get_settings
from dia_service.core.dia_client import DiaClient
from dia_service.worker.job_processor import DiaJobProcessor

logger = structlog.get_logger(__name__)


class DiaJobWorker(BaseJobWorker):
    """
    Dia job worker.

    Polls tts_jobs table for jobs with tts_provider='dia' and processes them.
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        voices_dir: str,
        heartbeat_interval: float = 30.0,
        poll_interval: float = 5.0,
        device: str = "cuda",
        use_torch_compile: bool = False,
        max_new_tokens: int = 3072,
        guidance_scale: float = 3.0,
        temperature: float = 1.8,
        top_p: float = 0.90,
        top_k: int = 45,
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
            use_torch_compile: Enable torch.compile for speedup
            max_new_tokens: Maximum tokens to generate
            guidance_scale: Conditioning strength
            temperature: Randomness/diversity
            top_p: Nucleus sampling threshold
            top_k: Top-k sampling limit
            target_loudness_lufs: Target loudness for output
            target_sample_rate: Target sample rate for output
            models_dir: Optional directory containing pre-downloaded model files
        """
        super().__init__(database_url, output_dir, heartbeat_interval, poll_interval)

        self.voices_dir = Path(voices_dir)
        self.models_dir = Path(models_dir) if models_dir else None
        self.device = device
        self.use_torch_compile = use_torch_compile
        self.max_new_tokens = max_new_tokens
        self.guidance_scale = guidance_scale
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.target_loudness_lufs = target_loudness_lufs
        self.target_sample_rate = target_sample_rate

        self.dia_client: DiaClient | None = None

    @property
    def provider_name(self) -> str:
        """Return provider name for job filtering."""
        return "dia"

    async def initialize(self) -> None:
        """
        Initialize database connection, Dia client, and processor.
        """
        logger.info(
            "dia_worker_initializing",
            worker_id=self.worker_id,
            device=self.device,
            voices_dir=str(self.voices_dir),
            use_torch_compile=self.use_torch_compile,
            temperature=self.temperature,
            top_p=self.top_p,
        )

        # Initialize Dia client first (loads model)
        self.dia_client = DiaClient(
            voices_dir=self.voices_dir,
            device=self.device,
            use_torch_compile=self.use_torch_compile,
            max_new_tokens=self.max_new_tokens,
            guidance_scale=self.guidance_scale,
            temperature=self.temperature,
            top_p=self.top_p,
            top_k=self.top_k,
            models_dir=self.models_dir,
        )
        voice_info = await self.dia_client.initialize()

        logger.info(
            "dia_client_ready",
            voices_loaded=len(voice_info),
            voice_ids=list(voice_info.keys()),
            compiled=self.dia_client.is_compiled,
        )

        # Call parent initialize (database, registration)
        await super().initialize()

    async def _create_processor(self) -> BaseJobProcessor:
        """Create Dia job processor."""
        if not self.dia_client:
            raise RuntimeError("Dia client not initialized")
        if not self.db:
            raise RuntimeError("Database not initialized")

        return DiaJobProcessor(
            db=self.db,
            output_dir=Path(self.output_dir),
            dia_client=self.dia_client,
            poll_interval=self.poll_interval,
            target_loudness_lufs=self.target_loudness_lufs,
            target_sample_rate=self.target_sample_rate,
        )


async def run_worker() -> None:
    """Run Dia worker with configuration from environment."""
    settings = get_settings()

    worker = DiaJobWorker(
        database_url=settings.database_url,
        output_dir=str(settings.output_dir),
        voices_dir=str(settings.voices_dir),
        heartbeat_interval=settings.heartbeat_interval_seconds,
        poll_interval=settings.poll_interval_seconds,
        device=settings.device,
        use_torch_compile=settings.use_torch_compile,
        max_new_tokens=settings.max_new_tokens,
        guidance_scale=settings.guidance_scale,
        temperature=settings.temperature,
        top_p=settings.top_p,
        top_k=settings.top_k,
        target_loudness_lufs=settings.target_loudness_lufs,
        target_sample_rate=settings.target_sample_rate,
        models_dir=str(settings.models_dir),
    )

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()
