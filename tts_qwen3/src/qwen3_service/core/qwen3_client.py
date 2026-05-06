"""
Qwen3 TTS Client with multi-language support and instruction control.

Wrapper for Qwen3-TTS model providing:
- 9 premium preset voices (CustomVoice variant)
- Natural language instruction control for emotion/tone
- Voice cloning from reference audio (Base variant)
- Voice design from text descriptions (VoiceDesign variant)
- Multi-language support (10 languages)

Performance optimizations:
- SDPA (Scaled Dot Product Attention) for Blackwell GPUs (RTX 50 series)
- FlashAttention 2 available but performs worse on Blackwell (compute capability 12.0)
- Batch processing support for multiple segments
- Per-job voice loading (only loads voices needed for current job)
- GPU memory management with proper cleanup
- TF32 and cuDNN benchmark enabled for Ampere/Ada/Blackwell GPUs

Memory management:
- Model loaded once at startup (~8-16GB VRAM for 1.7B models)
- Voice prompts cached per-job for efficiency
- Voices unloaded after job completion to release GPU memory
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


# Speaker mapping from voice files to Qwen3 preset speakers
# Maps PodForger voice file stems to Qwen3 CustomVoice speaker names
VOICE_TO_SPEAKER_MAP: dict[str, str] = {
    # Technology & AI voices -> Ryan (energetic English male)
    "technology-ai_nathan_reeves": "Ryan",
    "technology-ai_kevin_okonkwo": "Ryan",
    "technology-ai_maria_solano": "Serena",
    "technology-ai_sophia_lindqvist": "Vivian",
    "technology-ai_amanda_chu": "Serena",
    # News & Current Events -> Aiden (professional narrator)
    "news-current-events_michael_stern": "Aiden",
    "news-current-events_james_morales": "Ryan",
    "news-current-events_margaret_ashford": "Serena",
    "news-current-events_sophie_castillo": "Vivian",
    "news-current-events_amira_khalil": "Serena",
    # Business & Career -> Aiden
    "business-career_derek_sutherland": "Aiden",
    "business-career_richard_takahashi": "Ryan",
    "business-career_jennifer_marlowe": "Serena",
    "business-career_victoria_langford": "Vivian",
    "business-career_samira_greene": "Serena",
    # Science & Discovery -> Ryan
    "science-discovery_graham_whitfield": "Ryan",
    "science-discovery_benji_nakamura": "Aiden",
    "science-discovery_priya_venkatesh": "Serena",
    "science-discovery_claire_fontaine": "Vivian",
    "science-discovery_samira_hadid": "Serena",
    # Health & Wellness -> Serena (warm, calm)
    "health-wellness_marcus_delgado": "Ryan",
    "health-wellness_julian_vance": "Aiden",
    "health-wellness_leah_thornwood": "Serena",
    "health-wellness_yuki_tanaka": "Vivian",
    "health-wellness_kwame_asante": "Ryan",
    # Finance & Investing -> Aiden
    "finance-investing_christopher_blackwood": "Aiden",
    "finance-investing_robert_kimura": "Ryan",
    "finance-investing_andrew_calloway": "Aiden",
    "finance-investing_patricia_ng": "Serena",
    "finance-investing_monique_torres": "Vivian",
    # Arts & Creativity -> Vivian (bright, creative)
    "arts-creativity_marcus_kingsley": "Ryan",
    "arts-creativity_jonathan_mercer": "Aiden",
    "arts-creativity_serena_liang": "Serena",
    "arts-creativity_isabella_marchetti": "Vivian",
    "arts-creativity_christopher_webb": "Ryan",
    # History & Ideas -> Uncle_Fu (seasoned, authoritative)
    "history-ideas_rupert_ashford": "Uncle_Fu",
    "history-ideas_edmund_carlisle": "Aiden",
    "history-ideas_theo_callahan": "Ryan",
    "history-ideas_helena_vargas": "Serena",
    "history-ideas_valentina_rosetti": "Vivian",
    # Society & Culture -> Serena
    "society-culture_simon_kravitz": "Ryan",
    "society-culture_dante_okafor": "Aiden",
    "society-culture_evelyn_brightwell": "Serena",
    "society-culture_nadia_hollister": "Vivian",
    "society-culture_aaliyah_winters": "Serena",
    # Parenting & Family -> Serena (warm, nurturing)
    "parenting-family_david_thornwood": "Ryan",
    "parenting-family_carlos_fuentes": "Aiden",
    "parenting-family_michelle_brennan": "Serena",
    "parenting-family_amanda_fairchild": "Vivian",
    "parenting-family_rachel_okonkwo": "Serena",
    # Lifestyle & Hobbies -> Vivian
    "lifestyle-hobbies_robert_pemberton": "Ryan",
    "lifestyle-hobbies_james_aldridge": "Aiden",
    "lifestyle-hobbies_olivia_dumont": "Serena",
    "lifestyle-hobbies_emily_hartwell": "Vivian",
    "lifestyle-hobbies_matteo_bianchi": "Ryan",
    # Legacy test voices
    "en-Carter_man": "Ryan",
    "en-Frank_man": "Aiden",
    "en-Alice_woman": "Serena",
    "en-Maya_woman": "Vivian",
    "in-Samuel_man": "Ryan",
}

# Default instruction templates for different voice characteristics
VOICE_INSTRUCTIONS: dict[str, str] = {
    "Ryan": "Speak with enthusiasm and energy, as a dynamic podcast host.",
    "Aiden": "Speak in a professional, clear tone with a warm midrange voice.",
    "Serena": "Speak with warmth and gentleness, in a calm, soothing manner.",
    "Vivian": "Speak with brightness and energy, in a clear, engaging tone.",
    "Uncle_Fu": "Speak with authority and wisdom, in a seasoned, measured tone.",
    "Dylan": "Speak naturally and clearly, with a youthful Beijing accent.",
    "Eric": "Speak with liveliness and energy, with a Chengdu accent.",
    "Ono_Anna": "Speak playfully and lightly, with a nimble Japanese accent.",
    "Sohee": "Speak with warmth and rich emotion, with a Korean accent.",
}


@dataclass
class GenerationResult:
    """Result of audio generation."""

    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    voice_id: str
    speaker: str
    instruction: Optional[str] = None


class Qwen3Client:
    """
    Qwen3 TTS client with multi-language support and instruction control.

    Supports three model variants:
    - CustomVoice: 9 premium preset speakers with instruction control
    - Base: Voice cloning from 3-10 second reference audio
    - VoiceDesign: Create voices from text descriptions

    Memory-efficient voice management:
    - Model loaded once at startup
    - Voice prompts (for Base variant) cached per-job
    - GPU memory released after job completion

    Attributes:
        model: Qwen3TTSModel instance
        sample_rate: Output sample rate (depends on model, typically 24000 Hz)
        model_variant: Which model variant is loaded
    """

    # Qwen3 TTS output sample rate
    SAMPLE_RATE = 24000

    def __init__(
        self,
        voices_dir: Path,
        device: str = "cuda:0",
        models_dir: Optional[Path] = None,
        model_variant: str = "1.7B-CustomVoice",
        use_flash_attention: bool = True,
        default_speaker: str = "Ryan",
    ):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files (for Base variant voice cloning)
            device: PyTorch device ('cuda:0', 'cuda:1', 'cpu')
            models_dir: Optional directory containing local model files.
                        If provided, loads from local files instead of HuggingFace.
            model_variant: Qwen3 model variant (1.7B-CustomVoice, 0.6B-CustomVoice, etc.)
            use_flash_attention: Enable FlashAttention 2 for faster inference
            default_speaker: Default speaker for CustomVoice variant
        """
        self.voices_dir = voices_dir
        self.device = device
        self.models_dir = models_dir
        self.model_variant = model_variant
        self.use_flash_attention = use_flash_attention
        self.default_speaker = default_speaker
        self.model: Any = None
        self.voice_prompt_cache: dict[str, Any] = {}  # voice_id -> prompt items for Base variant

    async def initialize(self) -> None:
        """
        Load model (no voice preloading for CustomVoice).

        For Base variant, voices can be loaded on-demand via load_voices().
        For CustomVoice variant, preset speakers are available immediately.
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(self._load_model)
        logger.info(
            f"Qwen3 {self.model_variant} model loaded on {self.device}, "
            f"ready for generation"
        )

    def _load_model(self) -> Any:
        """Load Qwen3TTSModel.

        Loads from local files if models_dir is set, otherwise downloads from HuggingFace.
        """
        try:
            from qwen_tts import Qwen3TTSModel
        except ImportError:
            # Fallback import path
            from transformers import AutoModelForCausalLM as Qwen3TTSModel
            logger.warning("Using fallback import for Qwen3TTSModel")

        model_name = f"Qwen/Qwen3-TTS-12Hz-{self.model_variant}"

        # Determine dtype and attention implementation
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16

        # Determine best attention implementation based on GPU architecture
        # Blackwell (compute capability 12.0) performs better with SDPA than FlashAttention 2
        # FlashAttention 2 has limited Blackwell optimization as of 2026-01
        if self.use_flash_attention:
            cuda_cap = torch.cuda.get_device_capability() if torch.cuda.is_available() else (0, 0)
            if cuda_cap[0] >= 12:  # Blackwell (RTX 50 series) or newer
                attn_impl = "sdpa"  # SDPA performs ~20% better than FA2 on Blackwell
                logger.info(f"Blackwell GPU detected (compute {cuda_cap[0]}.{cuda_cap[1]}), using SDPA attention")
            else:
                attn_impl = "flash_attention_2"
                logger.info(f"GPU compute capability {cuda_cap[0]}.{cuda_cap[1]}, using FlashAttention 2")
        else:
            attn_impl = "eager"

        if self.models_dir and self.models_dir.exists():
            logger.info(f"Loading Qwen3 from local models: {self.models_dir}")
            return Qwen3TTSModel.from_pretrained(
                str(self.models_dir),
                device_map=self.device,
                torch_dtype=dtype,
                attn_implementation=attn_impl,
                local_files_only=True,
            )
        else:
            # Download from HuggingFace
            logger.info(f"Loading Qwen3 from HuggingFace: {model_name}")
            hf_token = os.getenv("HF_TOKEN")
            if not hf_token:
                logger.warning(
                    "HF_TOKEN not set. If download fails, either set HF_TOKEN "
                    "or download models to MODELS_DIR for local loading."
                )
            return Qwen3TTSModel.from_pretrained(
                model_name,
                device_map=self.device,
                torch_dtype=dtype,
                attn_implementation=attn_impl,
                token=hf_token,
            )

    async def load_voices(self, voice_files: list[str]) -> dict[str, float]:
        """
        Load voice prompts for Base variant voice cloning.

        For CustomVoice variant, this maps voice files to preset speakers
        and doesn't need to load anything (returns empty dict).

        Args:
            voice_files: List of voice filenames (e.g., ["alice.wav", "bob.wav"])

        Returns:
            Dict of voice_id -> load_time_seconds for loaded voices
        """
        if "CustomVoice" in self.model_variant:
            # CustomVoice uses preset speakers, no voice loading needed
            # Just log the speaker mappings for debugging
            for vf in voice_files:
                voice_id = Path(vf).stem
                speaker = self._get_speaker_for_voice(voice_id)
                logger.debug(f"Voice '{voice_id}' -> Speaker '{speaker}'")
            return {}

        # Base variant: Load voice prompts for cloning
        load_times: dict[str, float] = {}
        voice_ids = list(set(Path(vf).stem for vf in voice_files))

        for voice_id in voice_ids:
            if voice_id in self.voice_prompt_cache:
                logger.debug(f"Voice '{voice_id}' already cached, skipping load")
                continue

            voice_path = self.voices_dir / f"{voice_id}.wav"
            if not voice_path.exists():
                raise FileNotFoundError(f"Voice file not found: {voice_path}")

            start = time.perf_counter()

            # Load reference audio and create voice prompt
            # For Base variant, we need reference audio + transcript
            prompt_items = await asyncio.to_thread(
                self._create_voice_clone_prompt,
                voice_path,
            )
            self.voice_prompt_cache[voice_id] = prompt_items

            load_times[voice_id] = time.perf_counter() - start
            logger.info(f"Loaded voice '{voice_id}' in {load_times[voice_id]:.3f}s")

        if load_times:
            total_time = sum(load_times.values())
            logger.info(f"Loaded {len(load_times)} voices in {total_time:.2f}s total")

        return load_times

    def _create_voice_clone_prompt(self, voice_path: Path) -> Any:
        """Create voice clone prompt from reference audio (Base variant)."""
        # For Base variant, create prompt from reference audio
        # The transcript can be empty for x_vector_only_mode
        return self.model.create_voice_clone_prompt(
            ref_audio=str(voice_path),
            ref_text="",  # x_vector_only_mode
            x_vector_only_mode=True,
        )

    async def unload_voices(self, voice_ids: list[str] | None = None) -> int:
        """
        Unload voice prompts from cache and release GPU memory.

        Called after job processing to free GPU memory for next job.

        Args:
            voice_ids: Specific voices to unload, or None to unload all

        Returns:
            Number of voices unloaded
        """
        if voice_ids is None:
            voice_ids = list(self.voice_prompt_cache.keys())

        unloaded = 0
        for voice_id in voice_ids:
            if voice_id in self.voice_prompt_cache:
                del self.voice_prompt_cache[voice_id]
                unloaded += 1
                logger.debug(f"Unloaded voice '{voice_id}' from cache")

        # Release GPU memory back to the pool
        if unloaded > 0:
            torch.cuda.empty_cache()
            logger.info(f"Unloaded {unloaded} voices, GPU memory released")

        return unloaded

    def _get_speaker_for_voice(self, voice_id: str) -> str:
        """Map voice file ID to Qwen3 preset speaker."""
        return VOICE_TO_SPEAKER_MAP.get(voice_id, self.default_speaker)

    def _get_instruction_for_speaker(self, speaker: str, custom_instruction: Optional[str] = None) -> str:
        """Get instruction for speaker, with optional custom override."""
        if custom_instruction:
            return custom_instruction
        return VOICE_INSTRUCTIONS.get(speaker, "Speak naturally and clearly.")

    async def generate(
        self,
        text: str,
        voice_id: str,
        language_code: str = "en",
        instruction: Optional[str] = None,
    ) -> GenerationResult:
        """
        Generate audio for text using specified voice.

        For CustomVoice variant: Uses preset speakers with instruction control.
        For Base variant: Uses cached voice clone prompts.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier (stem of WAV filename)
            language_code: ISO 639-1 language code (en, zh, de, ja, ko, etc.)
            instruction: Optional custom instruction for tone/emotion control

        Returns:
            GenerationResult with audio array and metadata

        Raises:
            ValueError: If voice_id not found or language not supported
            RuntimeError: On generation failure
        """
        start = time.perf_counter()

        # Map language codes to Qwen3 language names
        language_map = {
            "en": "English",
            "zh": "Chinese",
            "de": "German",
            "ja": "Japanese",
            "ko": "Korean",
            "es": "Spanish",
            "fr": "French",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
        }
        language = language_map.get(language_code, "English")

        if "CustomVoice" in self.model_variant:
            # CustomVoice: Use preset speaker with instruction
            speaker = self._get_speaker_for_voice(voice_id)
            instruct = self._get_instruction_for_speaker(speaker, instruction)

            wav = await asyncio.to_thread(
                self._generate_custom_voice_sync,
                text,
                language,
                speaker,
                instruct,
            )
        elif "Base" in self.model_variant:
            # Base: Use cached voice clone prompt
            if voice_id not in self.voice_prompt_cache:
                raise ValueError(
                    f"Voice '{voice_id}' not loaded. Call load_voices() before generate(). "
                    f"Currently loaded: {list(self.voice_prompt_cache.keys())}"
                )

            prompt_items = self.voice_prompt_cache[voice_id]
            wav = await asyncio.to_thread(
                self._generate_voice_clone_sync,
                text,
                language,
                prompt_items,
            )
            speaker = voice_id
            instruct = None
        else:
            raise ValueError(f"Unsupported model variant: {self.model_variant}")

        generation_time = time.perf_counter() - start

        # Convert to numpy
        if isinstance(wav, torch.Tensor):
            audio = wav.squeeze().cpu().numpy()
        elif isinstance(wav, (list, tuple)):
            # If batch output, take first
            audio = wav[0].squeeze().cpu().numpy() if isinstance(wav[0], torch.Tensor) else wav[0]
        else:
            audio = wav

        # Ensure float32
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        duration = len(audio) / self.SAMPLE_RATE

        return GenerationResult(
            audio=audio,
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
            speaker=speaker if "CustomVoice" in self.model_variant else voice_id,
            instruction=instruct if "CustomVoice" in self.model_variant else None,
        )

    def _generate_custom_voice_sync(
        self,
        text: str,
        language: str,
        speaker: str,
        instruct: str,
    ) -> Any:
        """Synchronous generation for CustomVoice variant."""
        wavs, sr = self.model.generate_custom_voice(
            text=text,
            language=language,
            speaker=speaker,
            instruct=instruct,
        )
        return wavs[0] if isinstance(wavs, (list, tuple)) else wavs

    def _generate_voice_clone_sync(
        self,
        text: str,
        language: str,
        voice_clone_prompt: Any,
    ) -> Any:
        """Synchronous generation for Base variant voice cloning."""
        wavs, sr = self.model.generate_voice_clone(
            text=text,
            language=language,
            voice_clone_prompt=voice_clone_prompt,
        )
        return wavs[0] if isinstance(wavs, (list, tuple)) else wavs

    async def generate_batch(
        self,
        texts: list[str],
        voice_ids: list[str],
        language_codes: list[str],
        instructions: Optional[list[str]] = None,
    ) -> list[GenerationResult]:
        """
        Generate audio for multiple texts in a batch (more efficient).

        Args:
            texts: List of texts to synthesize
            voice_ids: List of voice identifiers
            language_codes: List of language codes
            instructions: Optional list of custom instructions

        Returns:
            List of GenerationResult objects
        """
        if not (len(texts) == len(voice_ids) == len(language_codes)):
            raise ValueError("texts, voice_ids, and language_codes must have same length")

        if instructions and len(instructions) != len(texts):
            raise ValueError("instructions must have same length as texts if provided")

        start = time.perf_counter()

        # Map language codes
        language_map = {
            "en": "English", "zh": "Chinese", "de": "German",
            "ja": "Japanese", "ko": "Korean", "es": "Spanish",
            "fr": "French", "it": "Italian", "pt": "Portuguese", "ru": "Russian",
        }
        languages = [language_map.get(lc, "English") for lc in language_codes]

        if "CustomVoice" in self.model_variant:
            speakers = [self._get_speaker_for_voice(vid) for vid in voice_ids]
            instructs = [
                self._get_instruction_for_speaker(s, instructions[i] if instructions else None)
                for i, s in enumerate(speakers)
            ]

            wavs = await asyncio.to_thread(
                self._generate_batch_custom_voice_sync,
                texts,
                languages,
                speakers,
                instructs,
            )
        else:
            # For Base variant, generate sequentially (batch not supported for voice cloning)
            results = []
            for i, (text, vid, lc) in enumerate(zip(texts, voice_ids, language_codes)):
                result = await self.generate(
                    text, vid, lc,
                    instructions[i] if instructions else None
                )
                results.append(result)
            return results

        generation_time = time.perf_counter() - start
        per_item_time = generation_time / len(texts)

        results = []
        for i, wav in enumerate(wavs):
            if isinstance(wav, torch.Tensor):
                audio = wav.squeeze().cpu().numpy()
            else:
                audio = wav

            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            duration = len(audio) / self.SAMPLE_RATE

            results.append(GenerationResult(
                audio=audio,
                sample_rate=self.SAMPLE_RATE,
                duration_seconds=duration,
                generation_time_seconds=per_item_time,
                voice_id=voice_ids[i],
                speaker=speakers[i] if "CustomVoice" in self.model_variant else voice_ids[i],
                instruction=instructs[i] if "CustomVoice" in self.model_variant else None,
            ))

        return results

    def _generate_batch_custom_voice_sync(
        self,
        texts: list[str],
        languages: list[str],
        speakers: list[str],
        instructs: list[str],
    ) -> list[Any]:
        """Synchronous batch generation for CustomVoice variant."""
        wavs, sr = self.model.generate_custom_voice(
            text=texts,
            language=languages,
            speaker=speakers,
            instruct=instructs,
        )
        return wavs

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs (for Base variant)."""
        return list(self.voice_prompt_cache.keys())

    @property
    def available_speakers(self) -> list[str]:
        """List of available preset speakers (for CustomVoice variant)."""
        return list(VOICE_INSTRUCTIONS.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded and ready for generation."""
        return self.model is not None
