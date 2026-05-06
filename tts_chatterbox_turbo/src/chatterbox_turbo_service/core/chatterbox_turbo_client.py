"""
Chatterbox Turbo TTS Client with per-job voice loading.

Wrapper for ChatterboxTurboTTS model with performance optimizations.
Uses single-step distilled decoder for 6x faster inference.

Key differences from standard Chatterbox:
- Uses ChatterboxTurboTTS instead of ChatterboxTTS
- No exaggeration/cfg_weight/temperature parameters (Turbo uses fixed settings)
- Supports paralinguistic tags: [laugh], [cough], [chuckle]
- English only

Performance optimizations:
- Per-job voice loading (only loads voices needed for current job)
- Voice unloading after job completion (releases GPU memory)
- cuDNN benchmark mode (optimizes convolution algorithms)
- TF32 matmul (20-50% faster on RTX 30/40/50 series)

Memory management:
- Voices loaded on-demand when job starts (~0.5s per voice)
- Voices unloaded after job completes (GPU memory released)
- Bounded GPU memory: only job's voices in VRAM at any time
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
    Chatterbox Turbo TTS client with per-job voice loading.

    Memory-efficient voice management:
    - Voices loaded on-demand when job processing starts
    - Only job-specific voices loaded (typically 4-5 per episode)
    - Voices unloaded after job completion to release GPU memory
    - Bounded GPU memory regardless of total voice library size

    Performance characteristics:
    - prepare_conditionals() takes ~0.5s per voice
    - Typical job with 5 voices: ~2.5s loading overhead
    - Turbo's 1-step decoder: ~2-3s generation for 10s audio
    - Unloading: ~0.1s (memory operations only)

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

    async def initialize(self) -> None:
        """
        Load model only (no voice preloading).

        Voices are loaded on-demand via load_voices() when a job starts.
        This ensures bounded GPU memory usage regardless of voice library size.
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(self._load_model)
        logger.info("Model loaded, ready for per-job voice loading")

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

    async def load_voices(self, voice_files: list[str]) -> dict[str, float]:
        """
        Load specific voices for a job.

        Called before job processing to load only the voices needed.
        Skips voices already in cache (for efficiency if same voices reused).

        Args:
            voice_files: List of voice filenames (e.g., ["alice.wav", "bob.wav"])

        Returns:
            Dict of voice_id -> load_time_seconds for newly loaded voices

        Raises:
            FileNotFoundError: If a voice file doesn't exist
        """
        load_times: dict[str, float] = {}

        # Get unique voice IDs from filenames
        voice_ids = list(set(Path(vf).stem for vf in voice_files))

        for voice_id in voice_ids:
            # Skip if already cached
            if voice_id in self.voice_cache:
                logger.debug(f"Voice '{voice_id}' already cached, skipping load")
                continue

            voice_path = self.voices_dir / f"{voice_id}.wav"
            if not voice_path.exists():
                raise FileNotFoundError(f"Voice file not found: {voice_path}")

            start = time.perf_counter()

            # Prepare conditionals (blocking, run in thread)
            await asyncio.to_thread(
                self.model.prepare_conditionals,
                str(voice_path),
            )

            # Cache the Conditionals object
            self.voice_cache[voice_id] = self.model.conds

            load_times[voice_id] = time.perf_counter() - start
            logger.info(f"Loaded voice '{voice_id}' in {load_times[voice_id]:.3f}s")

        if load_times:
            total_time = sum(load_times.values())
            logger.info(
                f"Loaded {len(load_times)} voices in {total_time:.2f}s total"
            )

        return load_times

    async def unload_voices(self, voice_ids: list[str] | None = None) -> int:
        """
        Unload voices from cache and release GPU memory.

        Called after job processing to free GPU memory for next job.

        Args:
            voice_ids: Specific voices to unload, or None to unload all

        Returns:
            Number of voices unloaded
        """
        if voice_ids is None:
            voice_ids = list(self.voice_cache.keys())

        unloaded = 0
        for voice_id in voice_ids:
            if voice_id in self.voice_cache:
                # Delete the cached Conditionals object (GPU tensors)
                del self.voice_cache[voice_id]
                unloaded += 1
                logger.debug(f"Unloaded voice '{voice_id}' from cache")

        # Release GPU memory back to the pool
        if unloaded > 0:
            torch.cuda.empty_cache()
            logger.info(f"Unloaded {unloaded} voices, GPU memory released")

        return unloaded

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
                f"Voice '{voice_id}' not loaded. Call load_voices() before generate(). "
                f"Currently loaded: {list(self.voice_cache.keys())}"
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
        """Check if model is loaded and ready for voice loading."""
        return self.model is not None
