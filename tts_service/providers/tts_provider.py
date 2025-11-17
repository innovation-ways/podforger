"""
TTS Provider Abstract Base Class (DD-F007 Phase 3)

Defines the interface that all TTS providers must implement.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Callable
from enum import Enum


class TTSCapability(str, Enum):
    """TTS provider capabilities"""
    MULTI_SPEAKER = "multi_speaker"
    VOICE_CLONING = "voice_cloning"
    STREAMING = "streaming"
    EMOTIONS = "emotions"
    SSML = "ssml"


@dataclass
class VoiceMetadata:
    """Voice metadata"""
    voice_id: str
    name: str
    language: str
    gender: Optional[str] = None
    age: Optional[str] = None
    description: Optional[str] = None


@dataclass
class TTSGenerationRequest:
    """TTS generation request"""
    text: str
    voice_id: str
    output_path: str
    language: str = "en"
    sample_rate: int = 24000
    num_speakers: int = 1
    voice_files: Optional[List[str]] = None
    metadata: Optional[Dict] = None


@dataclass
class TTSGenerationResult:
    """TTS generation result"""
    success: bool
    output_path: str
    duration_seconds: float
    file_size_bytes: int
    metadata: Dict
    error: Optional[str] = None


class ProviderError(Exception):
    """TTS provider error"""
    pass


class TTSProvider(ABC):
    """
    Abstract base class for TTS providers.

    All TTS providers must implement this interface.
    """

    def __init__(self, config: Dict):
        """
        Initialize provider with configuration.

        Args:
            config: Provider-specific configuration
        """
        self.config = config
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """
        Initialize provider (load models, connect to API, etc.).

        Raises:
            ProviderError: If initialization fails
        """
        pass

    @abstractmethod
    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> TTSGenerationResult:
        """
        Generate audio from text.

        Args:
            request: Generation request
            progress_callback: Optional callback for progress updates (0-100)

        Returns:
            Generation result with output path and metadata

        Raises:
            ProviderError: If generation fails
        """
        pass

    @abstractmethod
    async def get_voices(self) -> List[VoiceMetadata]:
        """
        Get list of available voices.

        Returns:
            List of voice metadata

        Raises:
            ProviderError: If voice listing fails
        """
        pass

    @abstractmethod
    def get_capabilities(self) -> List[TTSCapability]:
        """
        Get provider capabilities.

        Returns:
            List of supported capabilities
        """
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """
        Cleanup provider resources.

        Called when provider is no longer needed.
        """
        pass

    def is_initialized(self) -> bool:
        """Check if provider is initialized"""
        return self._initialized

    @property
    def name(self) -> str:
        """Provider name (for logging/debugging)"""
        return self.__class__.__name__
