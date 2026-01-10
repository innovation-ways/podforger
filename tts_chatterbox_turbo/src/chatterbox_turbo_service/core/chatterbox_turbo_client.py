"""
Chatterbox Turbo TTS Client with voice caching.

Wrapper for ChatterboxTurboTTS model with performance optimizations.
Uses single-step distilled decoder for 6x faster inference.

Key differences from standard Chatterbox:
- Uses ChatterboxTurboTTS instead of ChatterboxTTS
- No exaggeration/cfg_weight/temperature parameters (Turbo uses fixed settings)
- Supports paralinguistic tags: [laugh], [cough], [chuckle]
- English only

Performance optimizations:
- Voice conditional caching (saves ~0.5s per generation)
- cuDNN benchmark mode (optimizes convolution algorithms)
- TF32 matmul (20-50% faster on RTX 30/40/50 series)
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import numpy as np
import torch

# Enable CUDA performance optimizations (must be set before model load)
# cuDNN benchmark: finds optimal convolution algorithms for repeated same-size inputs
torch.backends.cudnn.benchmark = True
# TF32: enables TensorFloat-32 for faster matmul on Ampere/Ada/Blackwell GPUs (RTX 30/40/50)
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True

logger = logging.getLogger(__name__)


@dataclass
class GenerationResult:
    """Result of audio generation."""

    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    voice_id: str


class ChatterboxTurboClient:
    """
    Chatterbox Turbo TTS client with voice caching.

    Voice caching is critical for performance:
    - prepare_conditionals() takes ~0.5s per voice
    - Preloading at startup eliminates per-request latency
    - Turbo's 1-step decoder reduces generation from ~15s to ~2-3s for 10s audio

    PERFORMANCE NOTE: We cache the Conditionals object (not just file paths) to avoid
    re-computing voice embeddings on every generation call. This saves ~0.5s per call.

    Attributes:
        model: ChatterboxTurboTTS model instance
        voice_cache: Dict mapping voice_id to cached Conditionals object
        sample_rate: Output sample rate (24000 Hz for Chatterbox)
    """

    SAMPLE_RATE = 24000  # Chatterbox native sample rate

    def __init__(
        self,
        voices_dir: Path,
        device: str = "cuda",
        models_dir: Optional[Path] = None,
    ):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files
            device: PyTorch device ('cuda' or 'cpu')
            models_dir: Optional directory containing local model files.
                        If provided, loads from local files instead of HuggingFace.
        """
        self.voices_dir = voices_dir
        self.device = device
        self.models_dir = models_dir
        self.model: Any = None
        self.voice_cache: dict[str, Any] = {}  # voice_id -> Conditionals object

    async def initialize(self) -> dict[str, float]:
        """
        Load model and preload all voice conditionals.

        Pre-computes voice conditionals at startup to avoid the ~0.5s overhead
        of prepare_conditionals() on every generation call.

        Returns:
            Dict of voice_id -> preload_time_seconds
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(self._load_model)

        # Preload voice conditionals (critical for performance)
        preload_times = await self._preload_voices()
        return preload_times

    def _load_model(self) -> Any:
        """Load ChatterboxTurboTTS model.

        If models_dir is set, loads from local files using from_local().
        Otherwise, downloads from HuggingFace using from_pretrained().

        The from_local approach is preferred as it:
        - Doesn't require HuggingFace authentication
        - Is faster (no download check)
        - Works offline
        """
        from chatterbox.tts_turbo import ChatterboxTurboTTS

        if self.models_dir and self.models_dir.exists():
            logger.info(f"Loading Chatterbox Turbo from local models: {self.models_dir}")
            return ChatterboxTurboTTS.from_local(str(self.models_dir), self.device)
        else:
            # Fallback to HuggingFace download (requires HF_TOKEN for gated model)
            logger.info("Loading Chatterbox Turbo from HuggingFace...")
            hf_token = os.getenv("HF_TOKEN")
            if not hf_token:
                logger.warning(
                    "HF_TOKEN not set. If download fails, either set HF_TOKEN "
                    "or download models to MODELS_DIR for local loading."
                )
            return ChatterboxTurboTTS.from_pretrained(device=self.device)

    async def _preload_voices(self) -> dict[str, float]:
        """Preload all voice conditionals.

        For each voice WAV file, calls prepare_conditionals() once at startup
        and caches the resulting Conditionals object. This avoids the ~0.5s
        overhead of recomputing voice embeddings on every generation call.
        """
        preload_times: dict[str, float] = {}

        voice_files = list(self.voices_dir.glob("*.wav"))
        for voice_file in voice_files:
            voice_id = voice_file.stem
            start = time.perf_counter()

            # Prepare conditionals (blocking, run in thread)
            await asyncio.to_thread(
                self.model.prepare_conditionals,
                str(voice_file),
            )

            # Cache the Conditionals object (not just the file path)
            self.voice_cache[voice_id] = self.model.conds

            preload_times[voice_id] = time.perf_counter() - start
            logger.info(f"Preloaded voice '{voice_id}' in {preload_times[voice_id]:.3f}s")

        return preload_times

    async def generate(
        self,
        text: str,
        voice_id: str,
        language_code: str = "en",
    ) -> GenerationResult:
        """
        Generate audio for text using cached voice.

        Note: Turbo model does not support exaggeration, cfg_weight, or temperature.
        It uses optimized fixed settings for maximum speed.

        Turbo supports paralinguistic tags in text:
        - [laugh] - laughter
        - [cough] - coughing
        - [chuckle] - chuckling

        Args:
            text: Text to synthesize (can include paralinguistic tags)
            voice_id: Voice identifier (stem of WAV filename)
            language_code: ISO 639-1 language code (only 'en' supported)

        Returns:
            GenerationResult with audio array and metadata

        Raises:
            ValueError: If voice_id not in cache or language not supported
            RuntimeError: On generation failure
        """
        if voice_id not in self.voice_cache:
            raise ValueError(
                f"Voice '{voice_id}' not preloaded. Available: {list(self.voice_cache.keys())}"
            )

        if language_code != "en":
            raise ValueError(
                f"Chatterbox Turbo only supports English. Got: {language_code}"
            )

        # Set cached conditionals on model (avoids ~0.5s prepare_conditionals call)
        cached_conds = self.voice_cache[voice_id]
        self.model.conds = cached_conds

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        wav = await asyncio.to_thread(
            self._generate_sync,
            text,
        )
        generation_time = time.perf_counter() - start

        # Convert to numpy
        audio = wav.squeeze(0).cpu().numpy()
        duration = len(audio) / self.SAMPLE_RATE

        return GenerationResult(
            audio=audio,
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
        )

    def _generate_sync(
        self,
        text: str,
    ) -> Any:
        """Synchronous generation (called in thread).

        Uses pre-set model.conds (cached voice conditionals) instead of
        loading from audio_prompt_path each time.
        """
        return self.model.generate(
            text,
            audio_prompt_path=None,  # Use cached model.conds
        )

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs."""
        return list(self.voice_cache.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model and voices are loaded."""
        return self.model is not None and len(self.voice_cache) > 0
