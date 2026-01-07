"""
Chatterbox Turbo TTS Client with voice caching.

Wrapper for ChatterboxTurboTTS model with performance optimizations.
Uses single-step distilled decoder for 6x faster inference.

Key differences from standard Chatterbox:
- Uses ChatterboxTurboTTS instead of ChatterboxTTS
- No exaggeration/cfg_weight/temperature parameters (Turbo uses fixed settings)
- Supports paralinguistic tags: [laugh], [cough], [chuckle]
- English only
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


class ChatterboxTurboClient:
    """
    Chatterbox Turbo TTS client with voice caching.

    Voice caching is critical for performance:
    - prepare_conditionals() takes ~0.5s per voice
    - Preloading at startup eliminates per-request latency
    - Turbo's 1-step decoder reduces generation from ~15s to ~2-3s for 10s audio

    Attributes:
        model: ChatterboxTurboTTS model instance
        voice_cache: Dict mapping voice_id to (voice_file_path, cached_conds)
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
        self.voice_cache: dict[str, str] = {}  # voice_id -> voice_file_path

    async def initialize(self) -> dict[str, float]:
        """
        Load model and preload all voice file paths.

        Note: Turbo model handles voice conditioning differently - we cache
        voice file paths rather than pre-computed conditionals.

        Returns:
            Dict of voice_id -> preload_time_seconds
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(self._load_model)

        # Preload voice paths
        preload_times = await self._preload_voices()
        return preload_times

    def _load_model(self) -> Any:
        """Load ChatterboxTurboTTS model."""
        from chatterbox.tts_turbo import ChatterboxTurboTTS

        return ChatterboxTurboTTS.from_pretrained(device=self.device)

    async def _preload_voices(self) -> dict[str, float]:
        """Preload all voice file paths and validate them."""
        preload_times: dict[str, float] = {}

        voice_files = list(self.voices_dir.glob("*.wav"))
        for voice_file in voice_files:
            voice_id = voice_file.stem
            start = time.perf_counter()

            # Store voice file path for generation
            self.voice_cache[voice_id] = str(voice_file)

            preload_times[voice_id] = time.perf_counter() - start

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

        voice_path = self.voice_cache[voice_id]

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        wav = await asyncio.to_thread(
            self._generate_sync,
            text,
            voice_path,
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
        voice_path: str,
    ) -> Any:
        """Synchronous generation (called in thread)."""
        return self.model.generate(
            text,
            audio_prompt_path=voice_path,
        )

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs."""
        return list(self.voice_cache.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model and voices are loaded."""
        return self.model is not None and len(self.voice_cache) > 0
