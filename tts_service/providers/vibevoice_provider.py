"""
VibeVoice TTS Provider (DD-F007 Phase 3)

Wraps existing VibeVoiceClient as a TTSProvider implementation.
"""

from typing import Dict, List, Optional, Callable
from pathlib import Path
import structlog

from .tts_provider import (
    TTSProvider,
    TTSGenerationRequest,
    TTSGenerationResult,
    TTSCapability,
    VoiceMetadata,
    ProviderError
)

logger = structlog.get_logger()


class VibeVoiceProvider(TTSProvider):
    """
    VibeVoice TTS provider implementation.

    Wraps VibeVoiceClient to conform to TTSProvider interface.
    """

    def __init__(self, config: Dict):
        """
        Initialize VibeVoice provider.

        Args:
            config: Configuration with keys:
                - models_dir: Path to models directory
                - voices_dir: Path to voices directory
                - model_version: Model version ("1.5b" or "7b")
                - inference_steps: Number of inference steps (default: 10)
        """
        super().__init__(config)
        self.client = None
        self.voices_cache = {}

    async def initialize(self) -> None:
        """Initialize VibeVoice client and load model"""
        try:
            from tts_service.core.vibevoice_client import VibeVoiceClient

            models_dir = self.config.get("models_dir", "/models")
            voices_dir = self.config.get("voices_dir", "/voices")
            model_version = self.config.get("model_version", "7b")
            inference_steps = self.config.get("inference_steps", 5)  # Reduced from 10 for 2x speedup

            logger.info(
                "vibevoice_provider_init",
                models_dir=models_dir,
                voices_dir=voices_dir,
                model_version=model_version
            )

            self.client = VibeVoiceClient(
                models_dir=models_dir,
                voices_dir=voices_dir,
                inference_steps=inference_steps
            )

            await self.client.initialize()

            # Load voices
            await self._load_voices()

            self._initialized = True

            logger.info(
                "vibevoice_provider_ready",
                voices_count=len(self.voices_cache)
            )

        except Exception as e:
            logger.error("vibevoice_provider_init_failed", error=str(e))
            raise ProviderError(f"Failed to initialize VibeVoice: {e}") from e

    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> TTSGenerationResult:
        """Generate audio using VibeVoice"""
        if not self._initialized:
            raise ProviderError("Provider not initialized")

        try:
            logger.info(
                "vibevoice_generate_start",
                text_length=len(request.text),
                voice_id=request.voice_id,
                num_speakers=request.num_speakers
            )

            # Determine voice files
            voice_files = request.voice_files or [request.voice_id]

            # Generate audio
            audio_path, metadata = await self.client.generate(
                script=request.text,
                voice_files=voice_files,
                num_speakers=request.num_speakers,
                output_dir=str(Path(request.output_path).parent)
            )

            # Get file size
            file_size = Path(audio_path).stat().st_size

            # If output path is different, move file
            if audio_path != request.output_path:
                import shutil
                logger.info(
                    "vibevoice_moving_file",
                    from_path=audio_path,
                    to_path=request.output_path
                )
                try:
                    shutil.move(audio_path, request.output_path)
                    audio_path = request.output_path  # Update audio_path after successful move
                    logger.info("vibevoice_file_moved_successfully", final_path=audio_path)
                except Exception as e:
                    logger.error("vibevoice_file_move_failed", error=str(e), from_path=audio_path, to_path=request.output_path)
                    raise

            logger.info(
                "vibevoice_generate_success",
                output_path=request.output_path,
                duration=metadata.get("duration", 0),
                file_size=file_size
            )

            return TTSGenerationResult(
                success=True,
                output_path=request.output_path,
                duration_seconds=metadata.get("duration", 0.0),
                file_size_bytes=file_size,
                metadata=metadata
            )

        except Exception as e:
            logger.error("vibevoice_generate_failed", error=str(e))
            return TTSGenerationResult(
                success=False,
                output_path="",
                duration_seconds=0.0,
                file_size_bytes=0,
                metadata={},
                error=str(e)
            )

    async def get_voices(self) -> List[VoiceMetadata]:
        """Get available voices"""
        if not self._initialized:
            raise ProviderError("Provider not initialized")

        return list(self.voices_cache.values())

    def get_capabilities(self) -> List[TTSCapability]:
        """Get VibeVoice capabilities"""
        return [
            TTSCapability.MULTI_SPEAKER,
            TTSCapability.VOICE_CLONING
        ]

    async def cleanup(self) -> None:
        """Cleanup VibeVoice resources"""
        if self.client:
            await self.client.cleanup()
            self.client = None

        self._initialized = False

        logger.info("vibevoice_provider_cleanup_complete")

    async def _load_voices(self) -> None:
        """Load voices from client"""
        if not self.client:
            return

        # Get available voices from VibeVoiceClient (list of voice IDs)
        available_voices = getattr(self.client, 'available_voices', [])

        # available_voices is a list of voice IDs (stems from voice files)
        for voice_id in available_voices:
            self.voices_cache[voice_id] = VoiceMetadata(
                voice_id=voice_id,
                name=voice_id.replace("_", " ").title(),
                language="en",
                description=f"VibeVoice cloned voice: {voice_id}"
            )

        logger.info("vibevoice_voices_loaded", count=len(self.voices_cache))
