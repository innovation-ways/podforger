"""
TTS Provider Abstract Base Class (DD-F007 Phase 3)

Defines the interface that all TTS providers must implement.
Enables seamless switching between VibeVoice, ElevenLabs, OpenAI, and Azure.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass


class TTSProviderError(Exception):
    """Base exception for TTS provider errors"""

    pass


@dataclass
class TTSProviderCapabilities:
    """
    Capabilities of a TTS provider

    Attributes:
        supports_streaming: Whether provider supports streaming audio output
        supports_ssml: Whether provider supports SSML markup
        supports_voice_cloning: Whether provider supports voice cloning
        supports_emotions: Whether provider supports emotion/expression control
        max_text_length: Maximum text length in characters
        supported_audio_formats: List of supported output formats (e.g., ["wav", "mp3"])
        sample_rate: Output audio sample rate in Hz
    """

    supports_streaming: bool = False
    supports_ssml: bool = False
    supports_voice_cloning: bool = True
    supports_emotions: bool = False
    max_text_length: int = 8192
    supported_audio_formats: list[str] | None = None
    sample_rate: int = 44100

    def __post_init__(self) -> None:
        if self.supported_audio_formats is None:
            self.supported_audio_formats = ["wav", "mp3"]


@dataclass
class TTSJobResult:
    """
    Result from TTS audio generation

    Attributes:
        audio_data: WAV audio bytes
        duration_seconds: Audio duration in seconds
        file_size_bytes: Size of audio data
        provider_metadata: Provider-specific metadata (optional)
    """

    audio_data: bytes
    duration_seconds: float
    file_size_bytes: int
    provider_metadata: dict | None = None


class TTSProvider(ABC):
    """
    Abstract base class for TTS providers

    All TTS providers (VibeVoice, ElevenLabs, OpenAI, Azure) must implement
    this interface to enable provider switching without code changes.

    Example:
        provider = VibeVoiceProvider(api_url="http://localhost:5055")
        result = await provider.generate_audio(
            text="Hello world",
            voice_files=["voice1.wav"],
            language="en"
        )
        audio_bytes = result.audio_data
    """

    def __init__(self, config: dict):
        """
        Initialize TTS provider with configuration

        Args:
            config: Provider-specific configuration dictionary
                   (e.g., API keys, endpoints, model versions)
        """
        self.config = config

    @abstractmethod
    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Callable[[int], None] | None = None,
    ) -> TTSJobResult:
        """
        Generate audio from text using voice cloning

        Args:
            text: Text to convert to speech
            voice_files: List of voice sample file paths (ordered by speaker)
            language: Language code (ISO 639-1, e.g., "en", "es", "fr")
            num_speakers: Number of speakers (1-4)
            progress_callback: Optional callback for progress updates (0-100)

        Returns:
            TTSJobResult with audio_data, duration, and metadata

        Raises:
            TTSProviderError: If generation fails
            ValueError: If parameters are invalid
        """
        pass

    @abstractmethod
    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: float | None = None,
    ) -> bool:
        """
        Validate generated audio quality

        Args:
            audio_data: WAV audio bytes to validate
            expected_duration_seconds: Expected duration (for verification)

        Returns:
            True if audio passes quality checks, False otherwise

        Raises:
            TTSProviderError: If validation process fails
        """
        pass

    @abstractmethod
    async def get_provider_info(self) -> dict:
        """
        Get provider information and capabilities

        Returns:
            Dictionary with provider metadata:
                - name: Provider name (e.g., "vibevoice")
                - version: Model/API version
                - max_speakers: Maximum concurrent speakers supported
                - supported_languages: List of ISO 639-1 language codes
                - features: List of supported features

        Example:
            {
                "name": "vibevoice",
                "version": "7b",
                "max_speakers": 4,
                "supported_languages": ["en", "es", "fr"],
                "features": ["multi_speaker", "voice_cloning", "emotion"]
            }
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Get provider identifier

        Returns:
            Provider name (e.g., "vibevoice", "elevenlabs", "openai", "azure")
        """
        pass

    @property
    def max_speakers_supported(self) -> int:
        """
        Get maximum number of concurrent speakers supported

        Returns:
            Maximum speakers (default: 4)
        """
        return 4

    def _validate_inputs(
        self,
        text: str,
        voice_files: list[str],
        num_speakers: int,
    ) -> None:
        """
        Validate common input parameters

        Args:
            text: Text to convert to speech
            voice_files: List of voice sample file paths
            num_speakers: Number of speakers

        Raises:
            ValueError: If inputs are invalid
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        if not voice_files:
            raise ValueError("At least one voice file required")

        if num_speakers < 1:
            raise ValueError("num_speakers must be >= 1")

        if num_speakers > self.max_speakers_supported:
            raise ValueError(
                f"num_speakers ({num_speakers}) exceeds max supported ({self.max_speakers_supported})"
            )

        if len(voice_files) < num_speakers:
            raise ValueError(
                f"Need at least {num_speakers} voice files for {num_speakers} speakers, got {len(voice_files)}"
            )
