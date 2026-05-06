"""
F5-TTS Client with voice reference caching.

Wrapper for F5-TTS model for PodForger.
Uses F5-TTS defaults for natural speech pacing.
"""

import asyncio
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class GenerationResult:
    """Result of audio generation."""

    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    voice_id: str
    rtf: float  # Real-time factor


class F5Client:
    """
    F5-TTS client with voice reference management.

    F5-TTS uses zero-shot voice cloning from reference audio.
    Unlike Chatterbox, it requires both reference audio AND transcription.

    For PodForger:
    - Voice files are stored in voices_dir as WAV files
    - Corresponding transcriptions stored as .txt files (same name)
    - If no transcription file exists, auto-transcription is used

    Attributes:
        model: F5TTS model instance
        voices_dir: Directory containing voice WAV files
        voice_refs: Dict mapping voice_id to (audio_path, transcription)
        sample_rate: Output sample rate (24000 Hz for F5-TTS)
    """

    SAMPLE_RATE = 24000  # F5-TTS native sample rate

    def __init__(
        self,
        voices_dir: Path,
        device: str = "cuda",
        nfe_step: int = 32,
        cfg_strength: float = 2.0,
        speed: float = 0.85,
        models_dir: Path | None = None,
    ):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files and optional .txt transcriptions
            device: PyTorch device ('cuda' or 'cpu')
            nfe_step: Number of flow evaluation steps (16 for faster, 32 for quality)
            cfg_strength: Classifier-free guidance strength
            speed: Speech speed (lower = slower, default 0.85 compensates for long reference audio)
            models_dir: Optional directory containing pre-downloaded model files
        """
        self.voices_dir = voices_dir
        self.device = device
        self.nfe_step = nfe_step
        self.cfg_strength = cfg_strength
        self.speed = speed
        self.models_dir = models_dir

        self.model: Any = None
        self.voice_refs: dict[str, tuple[str, str]] = {}  # voice_id -> (audio_path, transcription)

    async def initialize(self) -> dict[str, str]:
        """
        Load model and discover voice references.

        Returns:
            Dict of voice_id -> transcription (or "auto" if auto-transcribed)
        """
        logger.info("f5_client_initializing", device=self.device)

        # Load model (blocking, run in thread)
        start = time.perf_counter()
        self.model = await asyncio.to_thread(self._load_model)
        load_time = time.perf_counter() - start
        logger.info("f5_model_loaded", load_time_seconds=round(load_time, 2))

        # Discover voice references
        voice_info = await self._discover_voices()
        logger.info(
            "f5_voices_discovered",
            voice_count=len(voice_info),
            voices=list(voice_info.keys()),
        )

        return voice_info

    def _load_model(self) -> Any:
        """Load F5-TTS model from local path or HuggingFace."""
        from f5_tts.api import F5TTS

        # Check for local model file
        local_model_path = None
        if self.models_dir and self.models_dir.exists():
            # Look for model file in models directory
            # F5-TTS uses model_1250000.safetensors
            for pattern in ["*.safetensors", "F5TTS_v1_Base/*.safetensors"]:
                model_files = list(self.models_dir.glob(pattern))
                if model_files:
                    local_model_path = str(model_files[0])
                    break

        if local_model_path:
            logger.info(
                "f5_loading_local_model",
                device=self.device,
                model_path=local_model_path,
            )
            # F5TTS accepts ckpt_file parameter for custom model path
            model = F5TTS(device=self.device, ckpt_file=local_model_path)
        else:
            logger.info(
                "f5_loading_model_from_hub",
                device=self.device,
                models_dir=str(self.models_dir) if self.models_dir else None,
            )
            # Download from HuggingFace
            model = F5TTS(device=self.device)

        return model

    async def _discover_voices(self) -> dict[str, str]:
        """
        Discover voice files and their transcriptions.

        For each .wav file in voices_dir:
        - Look for matching .txt file with transcription
        - If not found, use placeholder (will auto-transcribe)
        """
        voice_info: dict[str, str] = {}

        voice_files = list(self.voices_dir.glob("*.wav"))
        for voice_file in voice_files:
            voice_id = voice_file.stem
            txt_file = voice_file.with_suffix(".txt")

            if txt_file.exists():
                transcription = txt_file.read_text().strip()
            else:
                # Use empty string - F5-TTS can auto-transcribe
                transcription = ""
                logger.warning(
                    "f5_voice_no_transcription",
                    voice_id=voice_id,
                    hint="Create a .txt file with the reference audio transcription for best results",
                )

            self.voice_refs[voice_id] = (str(voice_file), transcription)
            voice_info[voice_id] = transcription if transcription else "auto"

        return voice_info

    async def generate(
        self,
        text: str,
        voice_id: str,
        nfe_step: int | None = None,
        cfg_strength: float | None = None,
    ) -> GenerationResult:
        """
        Generate audio for text using voice reference.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier (stem of WAV filename)
            nfe_step: Optional NFE step override (16 or 32)
            cfg_strength: Optional CFG strength override

        Returns:
            GenerationResult with audio array and metadata

        Raises:
            ValueError: If voice_id not found
            RuntimeError: On generation failure
        """
        if voice_id not in self.voice_refs:
            raise ValueError(
                f"Voice '{voice_id}' not found. Available: {list(self.voice_refs.keys())}"
            )

        ref_audio, ref_text = self.voice_refs[voice_id]

        # Use provided overrides or defaults
        actual_nfe = nfe_step if nfe_step is not None else self.nfe_step
        actual_cfg = cfg_strength if cfg_strength is not None else self.cfg_strength

        logger.info(
            "f5_generating",
            voice_id=voice_id,
            text_length=len(text),
            char_count_no_spaces=len(text.replace(" ", "")),
            nfe_step=actual_nfe,
            cfg_strength=actual_cfg,
        )

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        wav, sr, _ = await asyncio.to_thread(
            self._generate_sync,
            ref_audio,
            ref_text,
            text,
            actual_nfe,
            actual_cfg,
        )
        generation_time = time.perf_counter() - start

        # Convert to numpy if tensor
        if hasattr(wav, "numpy"):
            audio = wav.numpy()
        elif hasattr(wav, "cpu"):
            audio = wav.cpu().numpy()
        else:
            audio = np.array(wav)

        # Ensure 1D array
        if audio.ndim > 1:
            audio = audio.squeeze()

        duration = len(audio) / sr
        rtf = generation_time / duration if duration > 0 else 0

        logger.info(
            "f5_generation_complete",
            voice_id=voice_id,
            duration_seconds=round(duration, 2),
            generation_time=round(generation_time, 2),
            rtf=round(rtf, 3),
            sample_rate=sr,
        )

        return GenerationResult(
            audio=audio,
            sample_rate=sr,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
            rtf=rtf,
        )

    def _generate_sync(
        self,
        ref_audio: str,
        ref_text: str,
        gen_text: str,
        nfe_step: int,
        cfg_strength: float,
    ) -> tuple[Any, int, Any]:
        """
        Synchronous generation (called in thread).

        Uses official F5-TTS defaults from utils_infer.py.
        """
        return self.model.infer(
            ref_file=ref_audio,
            ref_text=ref_text,
            gen_text=gen_text,
            nfe_step=nfe_step,
            cfg_strength=cfg_strength,
            speed=self.speed,  # Configurable (0.85 default to slow down speech)
            target_rms=0.1,  # F5-TTS default for reference audio normalization
            cross_fade_duration=0.15,  # F5-TTS default for chunk blending
            sway_sampling_coef=-1.0,  # F5-TTS default sampling coefficient
        )

    @property
    def available_voices(self) -> list[str]:
        """List of available voice IDs."""
        return list(self.voice_refs.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded (voices are optional for readiness)."""
        return self.model is not None

    @property
    def has_voices(self) -> bool:
        """Check if any voices are available."""
        return len(self.voice_refs) > 0
