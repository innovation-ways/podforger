"""
Chatterbox TTS Service

Wrapper around ChatterboxTTS with voice pre-caching and generation utilities.
"""
import time
import logging
import random
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass

import numpy as np
import torch

from chatterbox.tts import ChatterboxTTS, Conditionals

logger = logging.getLogger(__name__)


@dataclass
class GenerationResult:
    """Result of a single audio generation."""
    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    rtf: float  # Real-Time Factor


class ChatterboxService:
    """
    Service wrapper for ChatterboxTTS with voice caching and batch generation.
    """

    def __init__(self, voices_dir: Path, device: str = "cuda"):
        """
        Initialize the service.

        Args:
            voices_dir: Directory containing voice reference .wav files
            device: Torch device ("cuda" or "cpu")
        """
        self.voices_dir = Path(voices_dir)
        self.device = device
        self.model: Optional[ChatterboxTTS] = None
        self.voice_cache: Dict[str, Conditionals] = {}
        self._model_loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._model_loaded

    @property
    def cached_voices(self) -> List[str]:
        return list(self.voice_cache.keys())

    def load_model(self) -> None:
        """Load the ChatterboxTTS model."""
        if self._model_loaded:
            logger.info("Model already loaded")
            return

        logger.info(f"Loading ChatterboxTTS model on {self.device}...")
        start = time.perf_counter()

        self.model = ChatterboxTTS.from_pretrained(self.device)

        elapsed = time.perf_counter() - start
        logger.info(f"Model loaded in {elapsed:.2f}s")
        self._model_loaded = True

    def preload_voices(self) -> Dict[str, float]:
        """
        Pre-load all voice files from voices_dir into cache.

        Returns:
            Dict mapping filename to load time in seconds
        """
        if not self._model_loaded:
            raise RuntimeError("Model must be loaded before preloading voices")

        if not self.voices_dir.exists():
            logger.warning(f"Voices directory does not exist: {self.voices_dir}")
            return {}

        load_times = {}
        wav_files = list(self.voices_dir.glob("*.wav"))

        if not wav_files:
            logger.warning(f"No .wav files found in {self.voices_dir}")
            return {}

        logger.info(f"Pre-loading {len(wav_files)} voice(s)...")

        for wav_file in wav_files:
            start = time.perf_counter()
            try:
                self.model.prepare_conditionals(str(wav_file))
                self.voice_cache[wav_file.name] = self.model.conds
                elapsed = time.perf_counter() - start
                load_times[wav_file.name] = elapsed
                logger.info(f"  Cached '{wav_file.name}' in {elapsed:.3f}s")
            except Exception as e:
                logger.error(f"  Failed to cache '{wav_file.name}': {e}")

        total_time = sum(load_times.values())
        logger.info(f"Voice pre-loading complete: {len(load_times)} voices in {total_time:.2f}s")

        return load_times

    def get_voice(self, filename: str) -> Optional[Conditionals]:
        """Get cached voice conditionals by filename."""
        return self.voice_cache.get(filename)

    def generate(
        self,
        text: str,
        voice_file: str,
        exaggeration: float = 0.5,
        cfg_weight: float = 0.3,
        temperature: float = 0.8,
        seed: int = 0,
        min_p: float = 0.05,
        top_p: float = 1.0,
        repetition_penalty: float = 1.2,
    ) -> GenerationResult:
        """
        Generate audio for a single text segment.

        Args:
            text: Text to synthesize
            voice_file: Filename of the voice to use (must be in cache)
            exaggeration: Voice expressiveness (0.25-2.0, default 0.5)
            cfg_weight: CFG/Pace control (0.0-1.0, default 0.3)
            temperature: Sampling temperature (0.05-5.0, default 0.8)
            seed: Random seed (0 = random)
            min_p: Min-p sampling threshold (0.0-1.0, default 0.05)
            top_p: Top-p nucleus sampling (0.0-1.0, default 1.0)
            repetition_penalty: Repetition penalty (1.0-2.0, default 1.2)

        Returns:
            GenerationResult with audio data and timing info
        """
        if not self._model_loaded:
            raise RuntimeError("Model not loaded")

        # Get cached voice
        if voice_file not in self.voice_cache:
            raise ValueError(f"Voice '{voice_file}' not found in cache. Available: {self.cached_voices}")

        # Set the cached conditionals
        self.model.conds = self.voice_cache[voice_file]

        # Set seed if specified
        if seed != 0:
            self._set_seed(seed)

        # Update exaggeration if different from cached
        if exaggeration != self.model.conds.t3.emotion_adv[0, 0, 0].item():
            from chatterbox.models.t3.modules.cond_enc import T3Cond
            _cond = self.model.conds.t3
            self.model.conds.t3 = T3Cond(
                speaker_emb=_cond.speaker_emb,
                cond_prompt_speech_tokens=_cond.cond_prompt_speech_tokens,
                emotion_adv=exaggeration * torch.ones(1, 1, 1),
            ).to(device=self.device)

        # Generate
        start = time.perf_counter()

        wav = self.model.generate(
            text,
            audio_prompt_path=None,  # Using cached conditionals
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
            min_p=min_p,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
        )

        generation_time = time.perf_counter() - start

        # Convert to numpy
        audio = wav.squeeze(0).numpy()
        sample_rate = self.model.sr
        duration = len(audio) / sample_rate
        rtf = generation_time / duration if duration > 0 else 0

        return GenerationResult(
            audio=audio,
            sample_rate=sample_rate,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            rtf=rtf
        )

    def _set_seed(self, seed: int) -> None:
        """Set random seeds for reproducibility."""
        torch.manual_seed(seed)
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        random.seed(seed)
        np.random.seed(seed)


# Global service instance
_service: Optional[ChatterboxService] = None


def get_service() -> ChatterboxService:
    """Get the global service instance."""
    global _service
    if _service is None:
        raise RuntimeError("Service not initialized. Call init_service() first.")
    return _service


def init_service(voices_dir: Path, device: str = "cuda") -> ChatterboxService:
    """Initialize the global service instance."""
    global _service
    _service = ChatterboxService(voices_dir, device)
    _service.load_model()
    _service.preload_voices()
    return _service
