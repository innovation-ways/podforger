"""
Chatterbox TTS Client with voice caching.

Wrapper for ChatterboxTTS model with performance optimizations.
"""

import asyncio
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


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
    Chatterbox TTS client with voice caching.

    Voice caching is critical for performance:
    - prepare_conditionals() takes ~0.5s per voice
    - Preloading at startup eliminates per-request latency
    - Reduces generation time from ~15s to ~8s for 10s audio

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

    async def initialize(self) -> dict[str, float]:
        """
        Load model and preload all voice conditionals.

        Returns:
            Dict of voice_id -> preload_time_seconds
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(self._load_model)

        # Preload voices
        preload_times = await self._preload_voices()
        return preload_times

    def _load_model(self) -> Any:
        """Load ChatterboxTTS model."""
        import torch
        from chatterbox.tts import ChatterboxTTS

        return ChatterboxTTS.from_pretrained(torch.device(self.device))

    async def _preload_voices(self) -> dict[str, float]:
        """Preload all voice conditionals."""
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

            # Cache the conditionals
            self.voice_cache[voice_id] = self.model.conds
            preload_times[voice_id] = time.perf_counter() - start

        return preload_times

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
                f"Voice '{voice_id}' not preloaded. Available: {list(self.voice_cache.keys())}"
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
        """Check if model and voices are loaded."""
        return self.model is not None and len(self.voice_cache) > 0
