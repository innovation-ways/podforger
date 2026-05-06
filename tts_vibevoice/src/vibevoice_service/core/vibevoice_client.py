"""
VibeVoice TTS Client for multi-speaker audio generation.

Handles model loading, voice management, and GPU-accelerated audio generation
using Microsoft's VibeVoice engine.
"""

import asyncio
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import librosa
import numpy as np
import soundfile as sf
import structlog

logger = structlog.get_logger(__name__)

# VibeVoice imports (fail gracefully if not installed)
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("torch_not_installed", message="PyTorch not available")

try:
    from vibevoice.modular.modeling_vibevoice_inference import (
        VibeVoiceForConditionalGenerationInference,
    )
    from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

    VIBEVOICE_AVAILABLE = True
except ImportError as e:
    VIBEVOICE_AVAILABLE = False
    logger.warning(
        "vibevoice_not_installed",
        message=f"VibeVoice SDK not available - using fallback mode. Error: {str(e)}",
    )


@dataclass
class GenerationResult:
    """Result of audio generation."""

    audio_path: str
    duration_seconds: float
    generation_time_seconds: float
    sample_rate: int
    num_speakers: int


class VibeVoiceClient:
    """
    VibeVoice TTS client with GPU acceleration and multi-speaker support.

    Handles model loading, voice management, and audio generation using
    Microsoft's VibeVoice engine. Supports both 1.5B and 7B models.

    Attributes:
        models_dir: Path to model files
        voices_dir: Path to voice samples
        inference_steps: Number of diffusion steps (higher = better quality)
        device: PyTorch device (cuda or cpu)
        is_initialized: Whether the model has been loaded
        available_voices: List of available voice file stems
    """

    SAMPLE_RATE = 24000  # VibeVoice native sample rate

    def __init__(
        self,
        models_dir: Path,
        voices_dir: Path,
        inference_steps: int = 8,
        device: str = "cuda",
    ) -> None:
        """
        Initialize VibeVoice client.

        Args:
            models_dir: Path to VibeVoice model directory
            voices_dir: Path to voice embeddings directory
            inference_steps: Number of inference steps (1-50, default 8)
            device: PyTorch device (cuda or cpu)
        """
        self.models_dir = Path(models_dir)
        self.voices_dir = Path(voices_dir)
        self.inference_steps = inference_steps
        self.device = device

        self.model: Any = None
        self.processor: Any = None
        self.available_voices: list[str] = []
        self.is_initialized = False
        self.voice_cache: dict[str, np.ndarray] = {}

        logger.info(
            "vibevoice_client_initialized",
            models_dir=str(self.models_dir),
            voices_dir=str(self.voices_dir),
            inference_steps=self.inference_steps,
            device=self.device,
            vibevoice_available=VIBEVOICE_AVAILABLE,
        )

    async def initialize(self) -> dict[str, float]:
        """
        Load model and preload voice samples.

        Returns:
            Dict of voice_name -> preload_time_seconds

        Raises:
            FileNotFoundError: If model or voices directory doesn't exist
            RuntimeError: If VibeVoice SDK not available
        """
        if not self.models_dir.exists():
            raise FileNotFoundError(f"Models directory not found: {self.models_dir}")

        if not self.voices_dir.exists():
            raise FileNotFoundError(f"Voices directory not found: {self.voices_dir}")

        if not VIBEVOICE_AVAILABLE:
            raise RuntimeError(
                "VibeVoice SDK is not installed. Please install it before using this client."
            )

        logger.info("loading_vibevoice_model", models_dir=str(self.models_dir))

        # Scan available voice files
        audio_extensions = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac")
        voice_files = [
            f
            for f in self.voices_dir.iterdir()
            if f.is_file() and f.suffix.lower() in audio_extensions
        ]
        self.available_voices = [f.stem for f in voice_files]

        if not self.available_voices:
            raise RuntimeError(f"No voice files found in {self.voices_dir}")

        logger.info(
            "voices_discovered",
            num_voices=len(self.available_voices),
            voices=self.available_voices[:10],
        )

        # Load model in thread pool to avoid blocking
        await asyncio.to_thread(self._load_model)

        # Preload voices
        preload_times = await self._preload_voices()

        self.is_initialized = True

        if TORCH_AVAILABLE and torch.cuda.is_available():
            memory_gb = torch.cuda.memory_allocated() / 1e9
        else:
            memory_gb = 0.0

        logger.info(
            "vibevoice_model_loaded",
            device=self.device,
            memory_gb=round(memory_gb, 2),
            available_voices=len(self.available_voices),
            preloaded_voices=len(self.voice_cache),
        )

        return preload_times

    def _load_model(self) -> None:
        """Load VibeVoice model (synchronous, called via asyncio.to_thread)."""
        import torch

        model_path = str(self.models_dir)
        logger.info("loading_model_from_path", path=model_path)

        # Load processor
        self.processor = VibeVoiceProcessor.from_pretrained(model_path)

        # Determine optimal settings based on device
        if self.device == "cuda" and torch.cuda.is_available():
            load_dtype = torch.bfloat16
            # Try Flash Attention 2, fall back to SDPA
            try:
                import flash_attn

                attn_impl = "flash_attention_2"
                logger.info(
                    "flash_attention_available",
                    version=flash_attn.__version__,
                    implementation="flash_attention_2",
                )
            except ImportError:
                attn_impl = "sdpa"
                logger.warning(
                    "flash_attention_unavailable",
                    fallback="sdpa",
                    performance_impact="3-4x slower generation",
                )
        else:
            load_dtype = torch.float32
            attn_impl = "sdpa"
            self.device = "cpu"

        logger.info(
            "model_config",
            dtype=str(load_dtype),
            attention=attn_impl,
            device=self.device,
        )

        # Load model with fallback for flash attention
        try:
            device_map = self.device if self.device in ("cuda", "cpu") else None
            self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                model_path,
                torch_dtype=load_dtype,
                device_map=device_map,
                attn_implementation=attn_impl,
            )
        except Exception as e:
            if attn_impl == "flash_attention_2":
                logger.warning(
                    "flash_attention_fallback",
                    error=str(e),
                    message="Falling back to SDPA attention",
                )
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map=self.device if self.device in ("cuda", "cpu") else None,
                    attn_implementation="sdpa",
                )
            else:
                raise

        # Configure model for inference
        self.model.eval()

        # Optimize with torch.compile for 30-50% speedup
        if self.device == "cuda" and hasattr(torch, "compile"):
            try:
                self.model = torch.compile(self.model, mode="reduce-overhead")
                logger.info(
                    "model_compiled_successfully",
                    optimization="torch.compile",
                    mode="reduce-overhead",
                )
            except Exception as e:
                logger.warning(
                    "torch_compile_failed",
                    error=str(e),
                    message="Continuing without torch.compile optimization",
                )

        # Configure noise scheduler
        self.model.model.noise_scheduler = self.model.model.noise_scheduler.from_config(
            self.model.model.noise_scheduler.config,
            algorithm_type="sde-dpmsolver++",
            beta_schedule="squaredcos_cap_v2",
        )
        self.model.set_ddpm_inference_steps(num_steps=self.inference_steps)

        logger.info("model_loaded_successfully")

    async def _preload_voices(self) -> dict[str, float]:
        """Preload voice audio samples into cache."""
        preload_times: dict[str, float] = {}

        for voice_name in self.available_voices:
            start = time.perf_counter()

            voice_path = self._find_voice_file(voice_name)
            if voice_path:
                audio_data = await asyncio.to_thread(
                    self._read_audio, str(voice_path)
                )
                self.voice_cache[voice_name] = audio_data
                preload_times[voice_name] = time.perf_counter() - start

        logger.info(
            "voices_preloaded",
            count=len(self.voice_cache),
            voice_names=list(self.voice_cache.keys())[:10],
        )

        return preload_times

    def _find_voice_file(self, voice_name: str) -> Optional[Path]:
        """Find voice file by stem name."""
        for ext in [".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac"]:
            candidate = self.voices_dir / f"{voice_name}{ext}"
            if candidate.exists():
                return candidate
        return None

    def _read_audio(self, audio_path: str, target_sr: int = None) -> np.ndarray:
        """Read and preprocess audio file."""
        if target_sr is None:
            target_sr = self.SAMPLE_RATE

        try:
            wav, sr = sf.read(audio_path)
            # Convert to mono if stereo
            if len(wav.shape) > 1:
                wav = np.mean(wav, axis=1)
            # Resample if necessary
            if sr != target_sr:
                wav = librosa.resample(wav, orig_sr=sr, target_sr=target_sr)
            return wav.astype(np.float32)
        except Exception as e:
            raise ValueError(f"Failed to read audio file {audio_path}: {e}")

    def _convert_to_16_bit_wav(self, data: np.ndarray) -> np.ndarray:
        """Convert audio data to 16-bit format."""
        # Handle torch tensor if torch is available
        if TORCH_AVAILABLE:
            import torch

            if torch.is_tensor(data):
                data = data.detach().cpu().numpy()

        data = np.array(data)

        # Normalize to [-1, 1] range
        if np.max(np.abs(data)) > 1.0:
            data = data / np.max(np.abs(data))

        # Convert to 16-bit
        data = (data * 32767).astype(np.int16)
        return data

    async def generate(
        self,
        script: str,
        voice_files: list[str],
        num_speakers: int,
        cfg_scale: float = 1.3,
        output_dir: str = "/tmp",
    ) -> GenerationResult:
        """
        Generate audio from multi-speaker script.

        VibeVoice natively handles multi-speaker scripts with "Speaker 0:",
        "Speaker 1:" markers. No need to parse or split the script.

        Args:
            script: Multi-speaker script with "Speaker N:" markers
            voice_files: List of voice file names (with or without extension)
            num_speakers: Number of speakers in the script
            cfg_scale: Classifier-free guidance scale (1.0-2.0, default 1.3)
            output_dir: Directory to save generated audio

        Returns:
            GenerationResult with audio path and metadata

        Raises:
            ValueError: If script is empty or voice files mismatch
            FileNotFoundError: If voice files not found
            RuntimeError: If audio generation fails
        """
        # Input validation
        if not script or not script.strip():
            raise ValueError("Script cannot be empty")

        if len(voice_files) != num_speakers:
            raise ValueError(
                f"Number of voice files ({len(voice_files)}) must match "
                f"num_speakers ({num_speakers})"
            )

        logger.info(
            "generating_audio",
            num_speakers=num_speakers,
            script_length=len(script),
            voices=voice_files,
            cfg_scale=cfg_scale,
        )

        start_time = time.time()

        # Load voice samples
        voice_samples = []
        for voice_name in voice_files:
            # Strip extension if present
            voice_stem = Path(voice_name).stem

            if voice_stem not in self.available_voices:
                raise ValueError(
                    f"Voice file '{voice_name}' not found. "
                    f"Available: {sorted(self.available_voices)}"
                )

            # Use cached voice or load
            if voice_stem in self.voice_cache:
                voice_samples.append(self.voice_cache[voice_stem])
            else:
                voice_path = self._find_voice_file(voice_stem)
                if voice_path is None:
                    raise FileNotFoundError(f"Voice file not found for: {voice_name}")
                audio_data = self._read_audio(str(voice_path))
                voice_samples.append(audio_data)

        # Generate audio in thread pool
        audio_path, duration = await asyncio.to_thread(
            self._generate_sync,
            script,
            voice_samples,
            num_speakers,
            cfg_scale,
            output_dir,
        )

        generation_time = time.time() - start_time

        logger.info(
            "audio_generated",
            output_path=audio_path,
            duration=duration,
            generation_time=generation_time,
        )

        return GenerationResult(
            audio_path=audio_path,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            sample_rate=self.SAMPLE_RATE,
            num_speakers=num_speakers,
        )

    def _generate_sync(
        self,
        script: str,
        voice_samples: list[np.ndarray],
        num_speakers: int,
        cfg_scale: float,
        output_dir: str,
    ) -> tuple[str, float]:
        """Synchronous generation method (called via asyncio.to_thread)."""
        import torch

        # Prepare processor inputs
        processor_kwargs = {
            "text": [script],
            "padding": True,
            "return_tensors": "pt",
            "return_attention_mask": True,
            "voice_samples": [voice_samples],
        }

        inputs = self.processor(**processor_kwargs)

        # Validate processor outputs
        if inputs is None:
            raise ValueError("Processor returned None - script may be malformed")

        required_keys = ["input_ids", "attention_mask"]
        for key in required_keys:
            if key not in inputs:
                raise ValueError(f"Processor missing required output: {key}")
            if inputs[key] is None:
                raise ValueError(f"Processor returned None for {key}")

        # Move tensors to device
        target_device = self.device if self.device in ("cuda", "cpu") else "cpu"
        for k, v in inputs.items():
            if torch.is_tensor(v):
                inputs[k] = v.to(target_device)

        # Generate audio
        logger.debug("running_vibevoice_generation", input_keys=list(inputs.keys()))

        outputs = self.model.generate(
            **inputs,
            max_new_tokens=None,
            cfg_scale=cfg_scale,
            tokenizer=self.processor.tokenizer,
            generation_config={"do_sample": False},
            verbose=False,
            refresh_negative=True,
            is_prefill=True,
        )

        # Extract audio
        if (
            hasattr(outputs, "speech_outputs")
            and outputs.speech_outputs
            and outputs.speech_outputs[0] is not None
        ):
            audio_data = outputs.speech_outputs[0]
        elif hasattr(outputs, "audio_values") and outputs.audio_values is not None:
            audio_data = outputs.audio_values[0]
        else:
            raise RuntimeError("No audio generated by model")

        # Convert to numpy
        if torch.is_tensor(audio_data):
            if audio_data.dtype == torch.bfloat16:
                audio_data = audio_data.float()
            audio_np = audio_data.cpu().numpy().astype(np.float32)
        else:
            audio_np = np.array(audio_data, dtype=np.float32)

        # Ensure 1D
        if len(audio_np.shape) > 1:
            audio_np = audio_np.squeeze()

        # Convert to 16-bit
        audio_16bit = self._convert_to_16_bit_wav(audio_np)

        # Calculate duration
        duration = len(audio_16bit) / self.SAMPLE_RATE

        # Save to file
        output_path = Path(output_dir) / f"segment_{uuid.uuid4()}.wav"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(output_path), audio_16bit, self.SAMPLE_RATE)

        return str(output_path), duration

    async def cleanup(self) -> None:
        """
        Unload model from GPU memory.

        Should be called when shutting down to free GPU resources.
        """
        if self.model is not None:
            self.model = None
            self.processor = None
            self.voice_cache.clear()

            if TORCH_AVAILABLE and torch.cuda.is_available():
                torch.cuda.empty_cache()

            logger.info("vibevoice_model_unloaded")

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs."""
        return list(self.voice_cache.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model and voices are loaded."""
        return self.is_initialized and self.model is not None and len(self.voice_cache) > 0
