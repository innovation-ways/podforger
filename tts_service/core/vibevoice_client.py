"""
VibeVoice TTS Client for multi-speaker audio generation.

Handles model loading, voice management, and GPU-accelerated audio generation
using Microsoft's VibeVoice engine.
"""

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf
import structlog
import torch

logger = structlog.get_logger()

# VibeVoice imports (fail gracefully if not installed)
try:
    from vibevoice.modular.modeling_vibevoice_inference import (
        VibeVoiceForConditionalGenerationInference,
    )
    from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
    VIBEVOICE_AVAILABLE = True
except ImportError as e:
    VIBEVOICE_AVAILABLE = False
    logger.warning("vibevoice_not_installed", message=f"VibeVoice SDK not available - using fallback mode. Error: {str(e)}")


class VibeVoiceClient:
    """
    VibeVoice TTS client with GPU acceleration and multi-speaker support.

    Handles model loading, voice management, and audio generation using
    Microsoft's VibeVoice engine. Supports both 1.5B and 7B models.
    """

    def __init__(self, models_dir: str, voices_dir: str, inference_steps: int = 10):
        """
        Initialize VibeVoice client.

        Args:
            models_dir: Path to VibeVoice model directory
            voices_dir: Path to voice embeddings directory
            inference_steps: Number of inference steps (default 10)
        """
        self.models_dir = Path(models_dir)
        self.voices_dir = Path(voices_dir)
        self.inference_steps = inference_steps
        self.model = None
        self.processor = None
        self.available_voices: list[str] = []
        self.is_initialized = False
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.audio_sample_rate = 24000  # VibeVoice native sample rate

        logger.info(
            "vibevoice_client_initialized",
            models_dir=str(self.models_dir),
            voices_dir=str(self.voices_dir),
            device=self.device,
            vibevoice_available=VIBEVOICE_AVAILABLE,
        )

    async def initialize(self) -> None:
        """
        Load model and voices into memory.

        This method should be called once at startup to load the model
        into GPU memory. Subsequent generate() calls reuse the loaded model.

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

        # Scan available voice files (support both WAV and audio files)
        audio_extensions = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac")
        voice_files = [
            f for f in self.voices_dir.iterdir()
            if f.is_file() and f.suffix.lower() in audio_extensions
        ]
        self.available_voices = [f.stem for f in voice_files]

        if not self.available_voices:
            raise RuntimeError(f"No voice files found in {self.voices_dir}")

        logger.info(
            "voices_loaded",
            num_voices=len(self.available_voices),
            voices=self.available_voices[:10],  # Log first 10
        )

        # Load VibeVoice model and processor
        await asyncio.to_thread(self._load_model)

        self.is_initialized = True

        memory_gb = (
            torch.cuda.memory_allocated() / 1e9 if self.device == "cuda" else 0
        )

        logger.info(
            "vibevoice_model_loaded",
            device=self.device,
            memory_gb=memory_gb,
            available_voices=len(self.available_voices),
        )

    def _load_model(self) -> None:
        """Load VibeVoice model (synchronous, called via asyncio.to_thread)."""
        model_path = str(self.models_dir)

        logger.info("loading_model_from_path", path=model_path)

        # Load processor
        self.processor = VibeVoiceProcessor.from_pretrained(model_path)

        # Determine optimal settings based on device
        if self.device == "cuda":
            load_dtype = torch.bfloat16
            # Try to use Flash Attention 2, fall back to SDPA if not available
            try:
                import flash_attn
                attn_impl = "flash_attention_2"
                logger.info("flash_attention_available",
                           version=flash_attn.__version__,
                           implementation="flash_attention_2")
            except ImportError:
                attn_impl = "sdpa"  # PyTorch's scaled dot-product attention (slower)
                logger.warning("flash_attention_unavailable",
                              fallback="sdpa",
                              performance_impact="3-4x slower generation")
        else:
            load_dtype = torch.float32
            attn_impl = "sdpa"

        logger.info(
            "model_config",
            dtype=str(load_dtype),
            attention=attn_impl,
            device=self.device,
        )

        # Load model with fallback for flash attention
        try:
            if self.device == "cuda":
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map="cuda",
                    attn_implementation=attn_impl,
                )
            else:
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map="cpu",
                    attn_implementation=attn_impl,
                )
        except Exception as e:
            if attn_impl == "flash_attention_2":
                logger.warning(
                    "flash_attention_fallback",
                    error=str(e),
                    message="Falling back to SDPA attention",
                )
                fallback_attn = "sdpa"
                self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
                    model_path,
                    torch_dtype=load_dtype,
                    device_map=self.device if self.device in ("cuda", "cpu") else None,
                    attn_implementation=fallback_attn,
                )
                if self.device not in ("cuda", "cpu"):
                    self.model.to(self.device)
            else:
                raise

        # Configure model for inference
        self.model.eval()

        # Optimize model with torch.compile() for 30-50% speedup
        if self.device == "cuda" and hasattr(torch, 'compile'):
            try:
                self.model = torch.compile(
                    self.model,
                    mode="reduce-overhead",  # Best for inference workloads
                    # fullgraph=True removed - prevents compilation with dynamic control flow
                    # VibeVoice has variable-length audio generation, fullgraph was failing silently
                )
                logger.info("model_compiled_successfully",
                           optimization="torch.compile",
                           mode="reduce-overhead",
                           fullgraph=False)
            except Exception as e:
                logger.warning("torch_compile_failed",
                             error=str(e),
                             message="Continuing without torch.compile optimization")

        # Configure noise scheduler
        self.model.model.noise_scheduler = self.model.model.noise_scheduler.from_config(
            self.model.model.noise_scheduler.config,
            algorithm_type="sde-dpmsolver++",
            beta_schedule="squaredcos_cap_v2",
        )
        self.model.set_ddpm_inference_steps(num_steps=self.inference_steps)

        logger.info("model_loaded_successfully")

    def _read_audio(self, audio_path: str, target_sr: int = None) -> np.ndarray:
        """Read and preprocess audio file."""
        if target_sr is None:
            target_sr = self.audio_sample_rate

        try:
            wav, sr = sf.read(audio_path)
            # Convert to mono if stereo
            if len(wav.shape) > 1:
                wav = np.mean(wav, axis=1)
            # Resample if necessary
            if sr != target_sr:
                wav = librosa.resample(wav, orig_sr=sr, target_sr=target_sr)
            return wav
        except Exception as e:
            raise ValueError(f"Failed to read audio file {audio_path}: {e}")

    def _convert_to_16_bit_wav(self, data: np.ndarray) -> np.ndarray:
        """Convert audio data to 16-bit format."""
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
        output_format: str = "wav",
    ) -> tuple[str, dict[str, Any]]:
        """
        Generate audio from multi-speaker script.

        VibeVoice natively handles multi-speaker scripts with "Speaker 0:",
        "Speaker 1:" markers. No need to parse or split the script.

        Args:
            script: Multi-speaker script with "Speaker N:" markers
            voice_files: List of voice file names (without extension)
            num_speakers: Number of speakers in the script
            cfg_scale: Classifier-free guidance scale (1.0-2.0, default 1.3)
            output_dir: Directory to save generated audio
            output_format: Output format ("wav" or "mp3")

        Returns:
            Tuple of (audio_file_path, metadata_dict)
            metadata_dict contains: duration, num_speakers, sample_rate, generation_time

        Raises:
            ValueError: If script is empty or voice_files mismatch num_speakers
            FileNotFoundError: If voice files not found
            RuntimeError: If audio generation fails

        Example:
            >>> script = "Speaker 0: Hello!\\nSpeaker 1: Hi there!"
            >>> path, meta = await client.generate(
            ...     script, ["voice1", "voice2"], num_speakers=2
            ... )
            >>> print(meta["duration"])
            3.5
        """
        # Input validation
        if not script or not script.strip():
            raise ValueError("Script cannot be empty")

        if len(voice_files) != num_speakers:
            raise ValueError(
                f"Number of voice files ({len(voice_files)}) must match "
                f"num_speakers ({num_speakers})"
            )

        if not 1.0 <= cfg_scale <= 2.0:
            raise ValueError(f"cfg_scale must be between 1.0 and 2.0, got {cfg_scale}")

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
            # Strip extension if present (database stores full filename with extension)
            voice_stem = Path(voice_name).stem

            if voice_stem not in self.available_voices:
                raise ValueError(
                    f"Voice file '{voice_name}' not found in voices directory ({self.voices_dir}). "
                    f"Available voice files: {sorted(self.available_voices)}. "
                    f"Please ensure the voice file exists or update the casters table "
                    f"with a valid voice_filename from the available voices."
                )

            # Find the voice file (with extension)
            voice_path = None
            for ext in [".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac"]:
                candidate = self.voices_dir / f"{voice_stem}{ext}"
                if candidate.exists():
                    voice_path = candidate
                    break

            if voice_path is None:
                raise FileNotFoundError(f"Voice file not found for: {voice_name}")

            audio_data = self._read_audio(str(voice_path))
            voice_samples.append(audio_data)

        logger.info(
            "voices_loaded_for_generation",
            num_voices=len(voice_samples),
            voice_names=voice_files,
        )

        # Generate audio using VibeVoice (run in thread to avoid blocking)
        audio_path, metadata = await asyncio.to_thread(
            self._generate_sync, script, voice_samples, num_speakers, cfg_scale, output_dir, output_format
        )

        generation_time = time.time() - start_time
        metadata["generation_time"] = generation_time

        logger.info(
            "audio_generated",
            output_path=audio_path,
            duration=metadata["duration"],
            generation_time=generation_time,
        )

        return audio_path, metadata

    def _generate_sync(
        self,
        script: str,
        voice_samples: list[np.ndarray],
        num_speakers: int,
        cfg_scale: float,
        output_dir: str,
        output_format: str,
    ) -> tuple[str, dict[str, Any]]:
        """Synchronous generation method (called via asyncio.to_thread)."""
        # Prepare processor inputs
        processor_kwargs = {
            "text": [script],
            "padding": True,
            "return_tensors": "pt",
            "return_attention_mask": True,
            "voice_samples": [voice_samples],
        }

        inputs = self.processor(**processor_kwargs)

        # Validate processor outputs - catch None values that cause NoneType errors
        if inputs is None:
            raise ValueError("Processor returned None - script may be malformed")

        # Validate individual tensor outputs
        required_keys = ["input_ids", "attention_mask"]
        for key in required_keys:
            if key not in inputs:
                raise ValueError(f"Processor missing required output: {key}")
            if inputs[key] is None:
                raise ValueError(f"Processor returned None for {key} - check script format")

        logger.debug("processor_validation_passed",
                     input_keys=list(inputs.keys()),
                     has_none=[k for k, v in inputs.items() if v is None])

        # Move tensors to device
        target_device = self.device if self.device in ("cuda", "cpu") else "cpu"
        for k, v in inputs.items():
            if torch.is_tensor(v):
                inputs[k] = v.to(target_device)

        # Generate audio
        logger.info("running_vibevoice_generation", input_keys=list(inputs.keys()))
        generation_start = time.time()

        # Generate with parameters matching working POC
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=None,
            cfg_scale=cfg_scale,
            tokenizer=self.processor.tokenizer,
            generation_config={"do_sample": False},
            verbose=False,
            refresh_negative=True,
            is_prefill=True,  # POC uses: not disable_voice_cloning, we always want voice cloning
        )

        generation_time = time.time() - generation_start
        logger.info("generation_completed", generation_time=generation_time)

        # Extract and process audio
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

        # Convert to proper format
        if torch.is_tensor(audio_data):
            if audio_data.dtype == torch.bfloat16:
                audio_data = audio_data.float()
            audio_np = audio_data.cpu().numpy().astype(np.float32)
        else:
            audio_np = np.array(audio_data, dtype=np.float32)

        # Ensure 1D
        if len(audio_np.shape) > 1:
            audio_np = audio_np.squeeze()

        # Convert to 16-bit for file output
        audio_16bit = self._convert_to_16_bit_wav(audio_np)

        # Calculate duration
        duration = len(audio_16bit) / self.audio_sample_rate

        # Save to file
        output_path = Path(output_dir) / f"segment_{uuid.uuid4()}.{output_format}"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        sf.write(str(output_path), audio_16bit, self.audio_sample_rate)

        metadata = {
            "duration": duration,
            "num_speakers": num_speakers,
            "sample_rate": self.audio_sample_rate,
            "cfg_scale": cfg_scale,
            "script_length": len(script),
        }

        return str(output_path), metadata

    async def cleanup(self) -> None:
        """
        Unload model from GPU memory.

        Should be called when shutting down the service to free GPU resources.
        """
        if self.model is not None:
            self.model = None
            self.processor = None

            if self.device == "cuda" and torch.cuda.is_available():
                torch.cuda.empty_cache()

            logger.info("vibevoice_model_unloaded")
