"""
Dia 1.6B TTS Client for PodForger.

Wrapper for the Dia model with voice cloning support.
Dia supports native multi-speaker dialogue with [S1] and [S2] tags.
"""

import asyncio
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import structlog
import torch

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


class DiaClient:
    """
    Dia 1.6B TTS client with voice reference management.

    Dia uses [S1] and [S2] tags for multi-speaker dialogue.
    Voice cloning is done by providing reference audio with its transcript.

    Attributes:
        model: The Dia model instance
        voices_dir: Directory containing voice WAV files and transcripts
        voice_refs: Dict mapping voice_id to (audio_path, transcription)
        sample_rate: Output sample rate (44100 Hz for Dia)
    """

    SAMPLE_RATE = 44100  # Dia native sample rate

    def __init__(
        self,
        voices_dir: Path,
        device: str = "cuda",
        use_torch_compile: bool = False,
        max_new_tokens: int = 3072,
        guidance_scale: float = 3.0,
        temperature: float = 1.8,
        top_p: float = 0.90,
        top_k: int = 45,
        models_dir: Path | None = None,
    ):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files and optional .txt transcriptions
            device: PyTorch device ('cuda' or 'cpu')
            use_torch_compile: Enable torch.compile for speedup (longer first inference)
            max_new_tokens: Maximum tokens to generate
            guidance_scale: Conditioning strength
            temperature: Randomness/diversity (higher = more diverse)
            top_p: Nucleus sampling threshold
            top_k: Top-k sampling limit
            models_dir: Optional directory containing pre-downloaded model files
        """
        self.voices_dir = voices_dir
        self.device = device
        self.use_torch_compile = use_torch_compile
        self.max_new_tokens = max_new_tokens
        self.guidance_scale = guidance_scale
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.models_dir = models_dir

        self.model = None
        self.voice_refs: dict[str, tuple[str, str, np.ndarray | None]] = {}  # voice_id -> (path, text, audio)
        self._compiled = False

    async def initialize(self) -> dict[str, str]:
        """
        Load model and discover voice references.

        Returns:
            Dict of voice_id -> transcription (or "auto" if no transcription)
        """
        logger.info(
            "dia_client_initializing",
            device=self.device,
            use_torch_compile=self.use_torch_compile,
        )

        # Load model (blocking, run in thread)
        start = time.perf_counter()
        await asyncio.to_thread(self._load_model)
        load_time = time.perf_counter() - start
        logger.info("dia_model_loaded", load_time_seconds=round(load_time, 2))

        # Discover voice references
        voice_info = await self._discover_voices()
        logger.info(
            "dia_voices_discovered",
            voice_count=len(voice_info),
            voices=list(voice_info.keys()),
        )

        return voice_info

    def _load_model(self) -> None:
        """Load Dia model."""
        logger.info("dia_loading_model", device=self.device)

        # Enable performance optimizations for modern GPUs
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cudnn.benchmark = True

        # RTX 50-series fix for torch.compile
        if self.use_torch_compile:
            torch._inductor.config.triton.cudagraph_trees = False
            logger.info(
                "dia_rtx50_compile_fix_applied",
                cudagraph_trees_disabled=True,
            )

        logger.info(
            "dia_gpu_optimizations_enabled",
            tf32_matmul=True,
            tf32_cudnn=True,
            cudnn_benchmark=True,
            use_torch_compile=self.use_torch_compile,
        )

        # Load model from Hugging Face or local cache
        # Note: Dia uses HF_HOME environment variable for cache (set in Dockerfile)
        from dia.model import Dia

        model_name = "nari-labs/Dia-1.6B"

        # Use bfloat16 for better performance on RTX 30/40/50 series
        # bfloat16 is slightly faster and more stable than float16
        compute_dtype = "bfloat16" if self.device == "cuda" else "float32"
        logger.info("dia_compute_dtype", dtype=compute_dtype)

        # Check for local model first (manually downloaded)
        if self.models_dir and (self.models_dir / "Dia-1.6B").exists():
            model_path = str(self.models_dir / "Dia-1.6B")
            logger.info("dia_using_local_model", path=model_path)
            # Old API: device is passed to from_pretrained, not via .to()
            self.model = Dia.from_pretrained(
                model_path,
                device=self.device,
                compute_dtype=compute_dtype,
            )
        else:
            # Download via HuggingFace (cache controlled by HF_HOME env var)
            logger.info("dia_downloading_model", model_name=model_name)
            # Old API: device is passed to from_pretrained, not via .to()
            self.model = Dia.from_pretrained(
                model_name,
                device=self.device,
                compute_dtype=compute_dtype,
            )

        # Apply torch.compile if requested
        # Note: In PyTorch 2.9+, torch.compile expects a callable function, not a model
        # We compile the generate method specifically, which is where inference happens
        if self.use_torch_compile:
            logger.info("dia_compiling_model")
            # Store reference to original generate method and wrap with compile
            original_generate = self.model.generate
            self.model.generate = torch.compile(original_generate, mode="reduce-overhead")
            self._compiled = True
            logger.info("dia_model_compiled")

        # Warmup inference
        logger.info("dia_warmup_starting")
        self._warmup()
        logger.info("dia_warmup_complete")

    def _warmup(self) -> None:
        """Warmup the model with a simple generation."""
        logger.info("dia_warmup")

        warmup_text = "[S1] Hello, this is a warmup test."

        with torch.no_grad():
            try:
                # Old API: max_tokens, cfg_scale, cfg_filter_top_k
                _ = self.model.generate(
                    warmup_text,
                    max_tokens=128,
                    temperature=self.temperature,
                    top_p=self.top_p,
                    cfg_scale=self.guidance_scale,
                    cfg_filter_top_k=self.top_k,
                    use_torch_compile=self._compiled,
                )
                logger.info("dia_warmup_complete")
            except Exception as e:
                logger.warning("dia_warmup_failed", error=str(e))

    async def _discover_voices(self) -> dict[str, str]:
        """
        Discover voice files and their transcriptions.

        For each .wav file in voices_dir:
        - Look for matching .txt file with transcription
        - Pre-load reference audio for voice cloning
        """
        voice_info: dict[str, str] = {}

        voice_files = list(self.voices_dir.glob("*.wav"))
        for voice_file in voice_files:
            voice_id = voice_file.stem
            txt_file = voice_file.with_suffix(".txt")

            if txt_file.exists():
                transcription = txt_file.read_text().strip()
            else:
                transcription = ""
                logger.warning(
                    "dia_voice_no_transcription",
                    voice_id=voice_id,
                    hint="Create a .txt file with the reference audio transcription for voice cloning",
                )

            # Load reference audio
            try:
                ref_audio, sr = sf.read(str(voice_file), dtype="float32")
                if ref_audio.ndim > 1:
                    ref_audio = ref_audio.mean(axis=1)  # Convert to mono

                self.voice_refs[voice_id] = (str(voice_file), transcription, ref_audio)
                voice_info[voice_id] = transcription if transcription else "auto"
                logger.info(
                    "dia_voice_loaded",
                    voice_id=voice_id,
                    duration_seconds=len(ref_audio) / sr if sr > 0 else 0,
                    has_transcription=bool(transcription),
                )
            except Exception as e:
                logger.error(
                    "dia_voice_load_failed",
                    voice_id=voice_id,
                    error=str(e),
                )
                # Still add voice without pre-loaded audio
                self.voice_refs[voice_id] = (str(voice_file), transcription, None)
                voice_info[voice_id] = transcription if transcription else "auto"

        return voice_info

    async def generate(
        self,
        text: str,
        voice_id: str,
        speaker_tag: str = "[S1]",
        temperature: float | None = None,
        top_p: float | None = None,
    ) -> GenerationResult:
        """
        Generate audio for text using voice reference.

        Dia uses [S1] and [S2] tags for multi-speaker. For voice cloning,
        provide the reference transcript before the generation text.

        Args:
            text: Text to synthesize (should include [S1] or [S2] tags)
            voice_id: Voice identifier (stem of WAV filename)
            speaker_tag: Which speaker tag to use ([S1] or [S2])
            temperature: Optional temperature override
            top_p: Optional top-p override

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

        ref_audio_path, ref_text, ref_audio = self.voice_refs[voice_id]

        # Use provided overrides or defaults
        actual_temp = temperature if temperature is not None else self.temperature
        actual_top_p = top_p if top_p is not None else self.top_p

        logger.info(
            "dia_generating",
            voice_id=voice_id,
            text_length=len(text),
            speaker_tag=speaker_tag,
            temperature=actual_temp,
            top_p=actual_top_p,
            has_reference=ref_audio is not None,
        )

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        audio = await asyncio.to_thread(
            self._generate_sync,
            text,
            ref_audio_path,
            ref_text,
            speaker_tag,
            actual_temp,
            actual_top_p,
        )
        generation_time = time.perf_counter() - start

        # Ensure numpy array
        if hasattr(audio, "numpy"):
            audio = audio.numpy()
        elif hasattr(audio, "cpu"):
            audio = audio.cpu().numpy()

        # Ensure 1D array
        if audio.ndim > 1:
            audio = audio.squeeze()

        # Ensure float32
        if audio.dtype != np.float32:
            if np.issubdtype(audio.dtype, np.integer):
                audio = audio.astype(np.float32) / 32768.0
            else:
                audio = audio.astype(np.float32)

        duration = len(audio) / self.SAMPLE_RATE
        rtf = generation_time / duration if duration > 0 else 0

        logger.info(
            "dia_generation_complete",
            voice_id=voice_id,
            duration_seconds=round(duration, 2),
            generation_time=round(generation_time, 2),
            rtf=round(rtf, 3),
            sample_rate=self.SAMPLE_RATE,
        )

        return GenerationResult(
            audio=audio,
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
            rtf=rtf,
        )

    def _generate_sync(
        self,
        text: str,
        ref_audio_path: str,
        ref_text: str,
        speaker_tag: str,
        temperature: float,
        top_p: float,
    ) -> np.ndarray:
        """
        Synchronous generation using Dia model.

        NOTE: Voice cloning (audio_prompt) is currently disabled due to a bug in Dia
        that causes severe output truncation. Using Dia's native voices instead.

        Args:
            text: Text to synthesize
            ref_audio_path: Path to reference audio (currently unused)
            ref_text: Transcription of reference audio (currently unused)
            speaker_tag: Speaker tag to use
            temperature: Temperature for sampling
            top_p: Top-p value for nucleus sampling

        Returns:
            Audio array
        """
        # NOTE: Voice cloning disabled - causes severe output truncation
        # Without voice cloning, Dia produces correct audio lengths
        with torch.no_grad():
            output = self.model.generate(
                text,
                max_tokens=self.max_new_tokens,
                cfg_scale=self.guidance_scale,
                temperature=temperature,
                top_p=top_p,
                cfg_filter_top_k=self.top_k,
                use_torch_compile=self._compiled,
            )

        return output

    async def generate_dialogue(
        self,
        dialogue_text: str,
        voice_id: str,
        temperature: float | None = None,
        top_p: float | None = None,
    ) -> GenerationResult:
        """
        Generate audio for a full multi-speaker dialogue in one pass.

        Dia natively supports [S1] and [S2] tags, so we can generate an entire
        conversation without chunking. This is more efficient and produces
        better prosody and natural flow.

        Args:
            dialogue_text: Full dialogue with [S1]/[S2] tags already formatted
            voice_id: Voice identifier for cloning reference
            temperature: Optional temperature override
            top_p: Optional top-p override

        Returns:
            GenerationResult with audio array and metadata
        """
        if voice_id not in self.voice_refs:
            raise ValueError(
                f"Voice '{voice_id}' not found. Available: {list(self.voice_refs.keys())}"
            )

        ref_audio_path, ref_text, _ = self.voice_refs[voice_id]

        actual_temp = temperature if temperature is not None else self.temperature
        actual_top_p = top_p if top_p is not None else self.top_p

        logger.info(
            "dia_generating_dialogue",
            voice_id=voice_id,
            text_length=len(dialogue_text),
            temperature=actual_temp,
            top_p=actual_top_p,
        )

        start = time.perf_counter()
        audio = await asyncio.to_thread(
            self._generate_dialogue_sync,
            dialogue_text,
            ref_audio_path,
            ref_text,
            actual_temp,
            actual_top_p,
        )
        generation_time = time.perf_counter() - start

        # Ensure numpy array
        if hasattr(audio, "numpy"):
            audio = audio.numpy()
        elif hasattr(audio, "cpu"):
            audio = audio.cpu().numpy()

        if audio.ndim > 1:
            audio = audio.squeeze()

        if audio.dtype != np.float32:
            if np.issubdtype(audio.dtype, np.integer):
                audio = audio.astype(np.float32) / 32768.0
            else:
                audio = audio.astype(np.float32)

        duration = len(audio) / self.SAMPLE_RATE
        rtf = generation_time / duration if duration > 0 else 0

        logger.info(
            "dia_dialogue_complete",
            voice_id=voice_id,
            duration_seconds=round(duration, 2),
            generation_time=round(generation_time, 2),
            rtf=round(rtf, 3),
        )

        return GenerationResult(
            audio=audio,
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
            rtf=rtf,
        )

    def _generate_dialogue_sync(
        self,
        dialogue_text: str,
        ref_audio_path: str,
        ref_text: str,
        temperature: float,
        top_p: float,
    ) -> np.ndarray:
        """
        Synchronous dialogue generation - processes full dialogue in one model call.

        NOTE: Voice cloning (audio_prompt) is currently disabled due to a bug in Dia
        that causes severe output truncation (2s instead of expected 20s+).
        Using Dia's native multi-speaker without cloning produces correct output lengths.

        Args:
            dialogue_text: Full dialogue with [S1]/[S2] tags
            ref_audio_path: Path to reference audio (currently unused)
            ref_text: Transcription of reference audio (currently unused)
            temperature: Temperature for sampling
            top_p: Top-p value for nucleus sampling

        Returns:
            Audio array
        """
        # NOTE: Voice cloning disabled - causes severe output truncation
        # See: https://github.com/nari-labs/dia/issues/ (pending bug report)
        # Without voice cloning: 510 chars -> 16.68s (correct)
        # With voice cloning: 510 chars -> 2.09s (broken)
        with torch.no_grad():
            output = self.model.generate(
                dialogue_text,
                max_tokens=self.max_new_tokens,
                cfg_scale=self.guidance_scale,
                temperature=temperature,
                top_p=top_p,
                cfg_filter_top_k=self.top_k,
                use_torch_compile=self._compiled,
            )

        return output

    @property
    def available_voices(self) -> list[str]:
        """List of available voice IDs."""
        return list(self.voice_refs.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded."""
        return self.model is not None

    @property
    def has_voices(self) -> bool:
        """Check if any voices are available."""
        return len(self.voice_refs) > 0

    @property
    def is_compiled(self) -> bool:
        """Check if model is compiled for acceleration."""
        return self._compiled
