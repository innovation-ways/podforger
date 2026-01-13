"""
Chatterbox TTS Client with per-job voice loading.

Wrapper for ChatterboxTTS model with performance optimizations.

Performance optimizations:
- Per-job voice loading (only loads voices needed for current job)
- Voice unloading after job completion (releases GPU memory)

Memory management:
- Voices loaded on-demand when job starts (~0.5s per voice)
- Voices unloaded after job completes (GPU memory released)
- Bounded GPU memory: only job's voices in VRAM at any time
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch

logger = logging.getLogger(__name__)


@dataclass
class GenerationResult:
    """Result of audio generation."""

    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    voice_id: str


class ChatterboxClient:
    """
    Chatterbox TTS client with per-job voice loading.

    Memory-efficient voice management:
    - Voices loaded on-demand when job processing starts
    - Only job-specific voices loaded (typically 4-5 per episode)
    - Voices unloaded after job completion to release GPU memory
    - Bounded GPU memory regardless of total voice library size

    Performance characteristics:
    - prepare_conditionals() takes ~0.5s per voice
    - Typical job with 5 voices: ~2.5s loading overhead
    - Standard Chatterbox: ~8-15s generation for 10s audio
    - Unloading: ~0.1s (memory operations only)

    Attributes:
        model: ChatterboxTTS model instance
        voice_cache: Dict mapping voice_id to cached Conditionals
        sample_rate: Output sample rate (24000 Hz for Chatterbox)
    """

    SAMPLE_RATE = 24000  # Chatterbox native sample rate

    def __init__(self, voices_dir: Path, device: str = "cuda"):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files
            device: PyTorch device ('cuda' or 'cpu')
        """
        self.voices_dir = voices_dir
        self.device = device
        self.model: Any = None
        self.voice_cache: dict[str, Any] = {}  # voice_id -> Conditionals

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
        """Load ChatterboxTTS model."""
        from chatterbox.tts import ChatterboxTTS

        return ChatterboxTTS.from_pretrained(torch.device(self.device))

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
        exaggeration: float = 0.5,
        cfg_weight: float = 0.3,
        temperature: float = 0.8,
    ) -> GenerationResult:
        """
        Generate audio for text using cached voice.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier (stem of WAV filename)
            language_code: ISO 639-1 language code
            exaggeration: Voice expressiveness (0.25-2.0)
            cfg_weight: Classifier-free guidance (0.0-1.0)
            temperature: Sampling temperature (0.05-5.0)

        Returns:
            GenerationResult with audio array and metadata

        Raises:
            ValueError: If voice_id not in cache
            RuntimeError: On generation failure
        """
        if voice_id not in self.voice_cache:
            raise ValueError(
                f"Voice '{voice_id}' not loaded. Call load_voices() before generate(). "
                f"Currently loaded: {list(self.voice_cache.keys())}"
            )

        # Set cached conditionals
        self.model.conds = self.voice_cache[voice_id]

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        wav = await asyncio.to_thread(
            self._generate_sync,
            text,
            exaggeration,
            cfg_weight,
            temperature,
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
        exaggeration: float,
        cfg_weight: float,
        temperature: float,
    ) -> Any:
        """Synchronous generation (called in thread)."""
        return self.model.generate(
            text,
            audio_prompt_path=None,  # Using cached conditionals
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
        )

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs."""
        return list(self.voice_cache.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded and ready for voice loading."""
        return self.model is not None
