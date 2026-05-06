"""
Fish Speech 1.5 Client with voice reference caching.

Wrapper for Fish Speech model for PodForger.
Supports both standard and accelerated (torch.compile) modes.

Uses Fish Speech's lower-level API to avoid torchaudio compatibility issues.
"""

import asyncio
import io
import queue
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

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


class FishClient:
    """
    Fish Speech 1.5 client with voice reference management.

    Fish Speech uses zero-shot voice cloning from reference audio.
    Voice files are stored as WAV files with optional transcription TXT files.

    Attributes:
        llm_queue: Thread-safe queue for LLM inference
        decoder_model: VQGAN decoder for semantic-to-audio
        voices_dir: Directory containing voice WAV files
        voice_refs: Dict mapping voice_id to (audio_path, transcription, tokens)
        sample_rate: Output sample rate (44100 Hz for Fish Speech)
    """

    SAMPLE_RATE = 44100  # Fish Speech native sample rate

    def __init__(
        self,
        voices_dir: Path,
        device: str = "cuda",
        compile_mode: bool = False,
        top_p: float = 0.7,
        temperature: float = 0.7,
        repetition_penalty: float = 1.2,
        max_new_tokens: int = 2048,
        models_dir: Path | None = None,
        precision: str = "bfloat16",
    ):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files and optional .txt transcriptions
            device: PyTorch device ('cuda' or 'cpu')
            compile_mode: Enable torch.compile for 2x speedup (longer first inference)
            top_p: Top-p sampling parameter
            temperature: Temperature for sampling
            repetition_penalty: Repetition penalty
            max_new_tokens: Maximum tokens to generate
            models_dir: Optional directory containing pre-downloaded model files
            precision: Model precision (float32, float16, bfloat16)
        """
        self.voices_dir = voices_dir
        self.device = device
        self.compile_mode = compile_mode
        self.top_p = top_p
        self.temperature = temperature
        self.repetition_penalty = repetition_penalty
        self.max_new_tokens = max_new_tokens
        self.models_dir = models_dir
        self.precision = precision

        self.llm_queue: Any = None
        self.decoder_model: Any = None
        self.voice_refs: dict[str, tuple[str, str, torch.Tensor | None]] = {}  # voice_id -> (path, text, tokens)
        self._compiled = compile_mode

    async def initialize(self) -> dict[str, str]:
        """
        Load model and discover voice references.

        Returns:
            Dict of voice_id -> transcription (or "auto" if no transcription)
        """
        logger.info(
            "fish_client_initializing",
            device=self.device,
            compile_mode=self.compile_mode,
            precision=self.precision,
        )

        # Load models (blocking, run in thread)
        start = time.perf_counter()
        await asyncio.to_thread(self._load_models)
        load_time = time.perf_counter() - start
        logger.info("fish_models_loaded", load_time_seconds=round(load_time, 2))

        # Discover voice references and pre-encode them
        voice_info = await self._discover_voices()
        logger.info(
            "fish_voices_discovered",
            voice_count=len(voice_info),
            voices=list(voice_info.keys()),
        )

        return voice_info

    def _load_models(self) -> None:
        """Load Fish Speech models using lower-level API."""
        logger.info("fish_loading_models", device=self.device)

        # Enable performance optimizations for Ada Lovelace (RTX 40/50 series)
        # TF32 provides significant speedup with minimal precision loss
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        # Enable cuDNN autotuner to find optimal algorithms
        torch.backends.cudnn.benchmark = True

        # RTX 50-series (Blackwell/sm_120) fix for torch.compile
        # Disable CUDA graph tree optimization which conflicts with sm_120 architecture
        # See: https://github.com/fishaudio/fish-speech/issues/919
        if self.compile_mode:
            torch._inductor.config.triton.cudagraph_trees = False
            logger.info(
                "fish_rtx50_compile_fix_applied",
                cudagraph_trees_disabled=True,
            )

        logger.info(
            "fish_gpu_optimizations_enabled",
            tf32_matmul=True,
            tf32_cudnn=True,
            cudnn_benchmark=True,
            compile_mode=self.compile_mode,
        )

        # Model path - either local or download from HuggingFace
        model_repo = "fishaudio/fish-speech-1.5"

        # Check for local model first
        if self.models_dir and (self.models_dir / "fish-speech-1.5").exists():
            model_path = str(self.models_dir / "fish-speech-1.5")
            logger.info("fish_using_local_model", path=model_path)
        else:
            # Download model from HuggingFace to cache
            model_path = self._download_model(model_repo)
            logger.info("fish_using_downloaded_model", path=model_path)

        # Determine decoder checkpoint path
        decoder_path = self._get_decoder_path(model_path)

        # Get precision dtype - bfloat16 for fast GPU inference
        precision_map = {
            "float32": torch.float32,
            "float16": torch.float16,
            "bfloat16": torch.bfloat16,
        }
        precision_dtype = precision_map.get(self.precision, torch.bfloat16)
        logger.info(
            "fish_precision_selected",
            precision_str=self.precision,
            precision_dtype=str(precision_dtype),
        )

        # Launch LLM queue (thread-safe queue for generation)
        from tools.llama.generate import launch_thread_safe_queue
        self.llm_queue = launch_thread_safe_queue(
            checkpoint_path=model_path,
            device=self.device,
            precision=precision_dtype,
            compile=self.compile_mode,
        )
        logger.info("fish_llm_queue_launched")

        # Load decoder model
        from tools.vqgan.inference import load_model as load_decoder
        self.decoder_model = load_decoder(
            config_name="firefly_gan_vq",
            checkpoint_path=decoder_path,
            device=self.device,
        )
        logger.info("fish_decoder_loaded")

        # Warmup inference
        logger.info("fish_warmup_starting")
        self._warmup()
        logger.info("fish_warmup_complete")

    def _download_model(self, repo_id: str) -> str:
        """Download model files from HuggingFace and return local path."""
        from huggingface_hub import snapshot_download

        logger.info("fish_downloading_model", repo_id=repo_id, models_dir=str(self.models_dir))

        # Download to models_dir if specified, otherwise use HuggingFace cache
        local_dir = None
        if self.models_dir:
            local_dir = str(self.models_dir / "fish-speech-1.5")
            logger.info("fish_downloading_to_local_dir", local_dir=local_dir)

        # Download entire model repository
        local_path = snapshot_download(
            repo_id=repo_id,
            local_dir=local_dir,
            allow_patterns=[
                "*.json",
                "*.pth",
                "*.tiktoken",
                "*.safetensors",
            ],
        )

        logger.info("fish_model_downloaded", local_path=local_path)
        return local_path

    def _get_decoder_path(self, model_path: str) -> str:
        """Get path to decoder checkpoint."""
        decoder_filename = "firefly-gan-vq-fsq-8x1024-21hz-generator.pth"
        decoder_path_local = Path(model_path) / decoder_filename

        if decoder_path_local.exists():
            return str(decoder_path_local)

        # Download from HuggingFace to models_dir if specified
        from huggingface_hub import hf_hub_download

        local_dir = None
        if self.models_dir:
            local_dir = str(self.models_dir / "fish-speech-1.5")

        return hf_hub_download(
            repo_id="fishaudio/fish-speech-1.5",
            filename=decoder_filename,
            local_dir=local_dir,
        )

    def _warmup(self) -> None:
        """Warmup the LLM and decoder with a simple generation."""
        from tools.llama.generate import GenerateRequest

        logger.info("fish_warmup_llm")

        # Create response queue
        response_queue: queue.Queue = queue.Queue()

        # Create warmup request using GenerateRequest dataclass
        # Note: device is required by generate_long() and unpacked from **kwargs
        warmup_dict = {
            "device": self.device,
            "text": "Hello",
            "prompt_text": None,
            "prompt_tokens": None,
            "max_new_tokens": 64,
            "top_p": self.top_p,
            "temperature": self.temperature,
            "repetition_penalty": self.repetition_penalty,
            "num_samples": 1,
            "iterative_prompt": False,
            "chunk_length": 200,
            "compile": self._compiled,
        }
        warmup_request = GenerateRequest(request=warmup_dict, response_queue=response_queue)
        self.llm_queue.put(warmup_request)

        # Wait for result (with timeout)
        try:
            result = response_queue.get(timeout=120)  # 2 minute timeout for first warmup
            logger.info("fish_warmup_llm_complete", result_type=type(result).__name__)
        except queue.Empty:
            logger.warning("fish_warmup_llm_timeout")

    def _encode_reference_audio(self, audio_path: str) -> torch.Tensor:
        """
        Encode reference audio to semantic tokens using VQGAN encoder.

        Args:
            audio_path: Path to reference WAV file

        Returns:
            Tensor of semantic token indices
        """
        from scipy import signal

        # Load audio using soundfile (no torchcodec dependency)
        audio_data, sr = sf.read(audio_path, dtype='float32')

        # Ensure mono (soundfile returns (samples,) or (samples, channels))
        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1)

        # Resample if needed (decoder expects specific sample rate)
        if hasattr(self.decoder_model, 'spec_transform'):
            target_sr = self.decoder_model.spec_transform.sample_rate
            if sr != target_sr:
                # Resample using scipy
                num_samples = int(len(audio_data) * target_sr / sr)
                audio_data = signal.resample(audio_data, num_samples)
                sr = target_sr

        # Convert to torch tensor with shape (1, samples)
        audio = torch.from_numpy(audio_data).float().unsqueeze(0)

        # Move to device
        audio = audio.to(self.device)
        if audio.ndim == 2:
            audio = audio.unsqueeze(0)  # Add batch dimension -> (1, 1, samples)

        # Encode to semantic tokens
        with torch.no_grad():
            audio_lengths = torch.tensor([audio.shape[-1]], device=self.device)
            indices = self.decoder_model.encode(audio, audio_lengths)[0][0]

        return indices

    async def _discover_voices(self) -> dict[str, str]:
        """
        Discover voice files and their transcriptions.

        For each .wav file in voices_dir:
        - Look for matching .txt file with transcription
        - Pre-encode reference audio to semantic tokens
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
                    "fish_voice_no_transcription",
                    voice_id=voice_id,
                    hint="Create a .txt file with the reference audio transcription for best results",
                )

            # Pre-encode reference audio to semantic tokens
            try:
                ref_tokens = await asyncio.to_thread(
                    self._encode_reference_audio, str(voice_file)
                )
                self.voice_refs[voice_id] = (str(voice_file), transcription, ref_tokens)
                voice_info[voice_id] = transcription if transcription else "auto"
                logger.info(
                    "fish_voice_encoded",
                    voice_id=voice_id,
                    token_shape=list(ref_tokens.shape) if ref_tokens is not None else None,
                )
            except Exception as e:
                logger.error(
                    "fish_voice_encode_failed",
                    voice_id=voice_id,
                    error=str(e),
                )
                # Still add voice but without pre-encoded tokens
                self.voice_refs[voice_id] = (str(voice_file), transcription, None)
                voice_info[voice_id] = transcription if transcription else "auto"

        return voice_info

    async def generate(
        self,
        text: str,
        voice_id: str,
        top_p: float | None = None,
        temperature: float | None = None,
    ) -> GenerationResult:
        """
        Generate audio for text using voice reference.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier (stem of WAV filename)
            top_p: Optional top-p override
            temperature: Optional temperature override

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

        ref_audio_path, ref_text, ref_tokens = self.voice_refs[voice_id]

        # Use provided overrides or defaults
        actual_top_p = top_p if top_p is not None else self.top_p
        actual_temp = temperature if temperature is not None else self.temperature

        logger.info(
            "fish_generating",
            voice_id=voice_id,
            text_length=len(text),
            char_count_no_spaces=len(text.replace(" ", "")),
            top_p=actual_top_p,
            temperature=actual_temp,
            compiled=self._compiled,
        )

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        audio, sr = await asyncio.to_thread(
            self._generate_sync,
            ref_audio_path,
            ref_text,
            ref_tokens,
            text,
            actual_top_p,
            actual_temp,
        )
        generation_time = time.perf_counter() - start

        # Ensure numpy array
        if hasattr(audio, "numpy"):
            audio = audio.numpy()
        elif hasattr(audio, "cpu"):
            audio = audio.cpu().numpy()
        else:
            audio = np.array(audio)

        # Ensure 1D array
        if audio.ndim > 1:
            audio = audio.squeeze()

        # Ensure float32
        if audio.dtype != np.float32:
            if np.issubdtype(audio.dtype, np.integer):
                audio = audio.astype(np.float32) / 32768.0
            else:
                audio = audio.astype(np.float32)

        duration = len(audio) / sr
        rtf = generation_time / duration if duration > 0 else 0

        logger.info(
            "fish_generation_complete",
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
        ref_audio_path: str,
        ref_text: str,
        ref_tokens: torch.Tensor | None,
        gen_text: str,
        top_p: float,
        temperature: float,
    ) -> tuple[np.ndarray, int]:
        """
        Synchronous generation using LLM queue and decoder.

        Pipeline:
        1. Send request to LLM queue for semantic token generation
        2. Decode semantic tokens to audio using VQGAN

        Args:
            ref_audio_path: Path to reference audio file
            ref_text: Transcription of reference audio
            ref_tokens: Pre-encoded reference tokens (optional)
            gen_text: Text to synthesize
            top_p: Top-p sampling value
            temperature: Temperature for sampling

        Returns:
            Tuple of (audio_array, sample_rate)
        """
        from tools.llama.generate import GenerateRequest

        # Re-encode reference if not pre-encoded
        if ref_tokens is None:
            ref_tokens = self._encode_reference_audio(ref_audio_path)

        # Create response queue for this request
        response_queue: queue.Queue = queue.Queue()

        # Build request dict for LLM
        # Note: device is required by generate_long() and unpacked from **kwargs
        request_dict = {
            "device": self.device,
            "text": gen_text,
            "prompt_text": ref_text if ref_text else None,
            "prompt_tokens": ref_tokens if ref_tokens is not None else None,  # Keep as tensor
            "max_new_tokens": self.max_new_tokens,
            "top_p": top_p,
            "temperature": temperature,
            "repetition_penalty": self.repetition_penalty,
            "num_samples": 1,
            "iterative_prompt": False,
            "chunk_length": 200,
            "compile": self._compiled,
        }

        # Submit request to LLM queue using GenerateRequest dataclass
        generate_request = GenerateRequest(request=request_dict, response_queue=response_queue)
        self.llm_queue.put(generate_request)

        # Wait for semantic tokens from LLM
        # The response is a WrappedGenerateResponse containing GenerateResponse with .codes
        all_codes = []
        try:
            while True:
                response = response_queue.get(timeout=300)  # 5 minute timeout

                if isinstance(response, Exception):
                    raise response

                # Handle WrappedGenerateResponse
                if hasattr(response, 'response'):
                    inner_response = response.response
                    if inner_response is None:
                        continue
                    if isinstance(inner_response, Exception):
                        raise inner_response
                    if hasattr(inner_response, 'codes') and inner_response.codes is not None:
                        all_codes.append(inner_response.codes)
                    # Check for end of generation (action='next' without codes typically)
                    if hasattr(inner_response, 'action') and inner_response.action == 'next' and inner_response.codes is None:
                        break
                elif hasattr(response, 'codes') and response.codes is not None:
                    all_codes.append(response.codes)
                elif isinstance(response, (np.ndarray, torch.Tensor)):
                    all_codes.append(response)
                else:
                    logger.warning("unknown_response_type", response_type=type(response).__name__)
                    break

        except queue.Empty:
            if not all_codes:
                raise RuntimeError("LLM generation timed out")

        if not all_codes:
            raise RuntimeError("No semantic tokens generated")

        # Concatenate all code chunks
        semantic_tokens = torch.cat(all_codes, dim=-1) if len(all_codes) > 1 else all_codes[0]

        # Ensure tensor is on correct device
        if not isinstance(semantic_tokens, torch.Tensor):
            semantic_tokens = torch.from_numpy(np.array(semantic_tokens))
        semantic_tokens = semantic_tokens.to(self.device)

        # Ensure correct shape for decoder (batch, codebooks, seq_len)
        if semantic_tokens.ndim == 1:
            # Reshape flat tokens to (codebooks, seq_len)
            num_codebooks = 8
            seq_len = semantic_tokens.shape[0] // num_codebooks
            if seq_len > 0:
                semantic_tokens = semantic_tokens[:num_codebooks * seq_len].view(num_codebooks, seq_len)
            else:
                raise RuntimeError("Generated tokens are too short")

        if semantic_tokens.ndim == 2:
            semantic_tokens = semantic_tokens.unsqueeze(0)  # Add batch dimension

        # Decode semantic tokens to audio
        with torch.no_grad():
            feature_lengths = torch.tensor([semantic_tokens.shape[-1]], device=self.device)
            audio, audio_lengths = self.decoder_model.decode(
                indices=semantic_tokens,
                feature_lengths=feature_lengths,
            )

        # Convert to numpy
        audio = audio.squeeze().cpu().numpy()

        return audio, self.SAMPLE_RATE

    @property
    def available_voices(self) -> list[str]:
        """List of available voice IDs."""
        return list(self.voice_refs.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded."""
        return self.llm_queue is not None and self.decoder_model is not None

    @property
    def has_voices(self) -> bool:
        """Check if any voices are available."""
        return len(self.voice_refs) > 0

    @property
    def is_compiled(self) -> bool:
        """Check if model is compiled for acceleration."""
        return self._compiled
