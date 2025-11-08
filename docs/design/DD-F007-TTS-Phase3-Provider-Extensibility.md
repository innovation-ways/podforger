# DD-F007-TTS-Phase3-Provider-Extensibility.md

**Design Document: TTS Service Enhancement - Phase 3: Provider Extensibility & Future-Proofing**

---

## Document Information

- **Document ID**: DD-F007-TTS-Phase3
- **Version**: 1.0
- **Last Updated**: 2025-11-08
- **Status**: Draft
- **Author**: AI Development Team
- **Related Documents**:
  - DD-F007-TTS-Phase1-Core-Architecture.md
  - DD-F007-TTS-Phase2-Quality-Operations.md
  - tts_service_enhancement.md (source conversation)
  - podforger_description.md (application requirements)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Business Context](#2-business-context)
3. [Technical Architecture](#3-technical-architecture)
4. [Database Schema Changes](#4-database-schema-changes)
5. [Implementation Specifications](#5-implementation-specifications)
6. [Testing Requirements](#6-testing-requirements)
7. [Security Considerations](#7-security-considerations)
8. [Performance Metrics](#8-performance-metrics)
9. [Dependencies](#9-dependencies)
10. [Migration Strategy](#10-migration-strategy)
11. [Risk Assessment](#11-risk-assessment)
12. [Success Criteria](#12-success-criteria)

---

## 1. Executive Summary

### 1.1 Phase Overview

**Phase 3: Provider Extensibility & Future-Proofing** establishes a flexible architecture for supporting multiple TTS providers while maintaining backward compatibility with the existing VibeVoice implementation. This phase prepares the system for future expansion to cloud-based providers (ElevenLabs, OpenAI TTS, Azure Speech) and multi-language support without requiring immediate implementation.

### 1.2 Key Objectives

1. **Provider Abstraction**: Define TTSProvider interface for any TTS implementation
2. **VibeVoice Wrapper**: Encapsulate existing VibeVoiceClient as VibeVoiceProvider
3. **Model Configuration**: Enable per-podcast provider and model selection
4. **Future-Ready Design**: Document interfaces for ElevenLabs, OpenAI, Azure (design only)
5. **Factory Pattern**: Implement provider instantiation with dependency injection

### 1.3 Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Provider interface completeness | 100% | All methods documented and typed |
| VibeVoiceProvider compatibility | 100% | All existing functionality preserved |
| Configuration flexibility | Per-podcast | Different podcasts use different providers |
| Test coverage | 80%+ | Unit and integration tests |
| Zero breaking changes | 0 | Existing API contracts unchanged |
| Documentation completeness | 100% | All interfaces with examples |

### 1.4 Estimated Timeline

- **Implementation Time**: 1-2 weeks
- **Testing Time**: 3-4 days
- **Documentation**: 1-2 days
- **Total**: ~2 weeks

---

## 2. Business Context

### 2.1 Current Limitations

**Single Provider Lock-In**:
- System tightly coupled to VibeVoice implementation
- No mechanism for A/B testing different TTS providers
- Cannot leverage cloud-based providers for specific use cases
- Multi-language support requires provider flexibility

**Configuration Rigidity**:
- All podcasts use same TTS model and settings
- No per-podcast customization of voice quality vs speed
- Cannot experiment with new providers without code changes

**Future Provider Requirements** (from conversation):
> "I think we should be ready for other TTS models that work differently including the ones that support multiple languages even if at first we just use vibevoice. We dont need to implement anything just leave it ready for it."

### 2.2 Business Value

**Flexibility**:
- Support future multi-language podcasts (Spanish, French, German, etc.)
- Enable A/B testing of TTS quality across providers
- Optimize cost vs quality per podcast (local vs cloud)

**Scalability**:
- Offload TTS to cloud during peak demand
- Reduce GPU infrastructure costs for low-volume podcasts
- Support hybrid deployment (local + cloud)

**Risk Mitigation**:
- Reduce dependency on single TTS provider
- Enable quick provider switching if VibeVoice issues occur
- Support custom/private models via provider interface

### 2.3 User Impact

**Minimal Disruption**:
- Existing podcasts continue using VibeVoice unchanged
- New podcasts can opt-in to alternative providers
- Admin can configure provider per podcast

**Future Capabilities**:
- Multi-language podcast support
- Voice cloning via cloud providers
- Real-time TTS for interactive features

---

## 3. Technical Architecture

### 3.1 Provider Abstraction Design

**Core Principle**: Abstract TTS generation behind a common interface while allowing provider-specific configuration and capabilities.

#### 3.1.1 TTSProvider Base Class

```python
# tts_service/providers/base.py

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel

class TTSCapability(str, Enum):
    """TTS provider capabilities"""
    MULTI_SPEAKER = "multi_speaker"          # Multiple voices in single output
    VOICE_CLONING = "voice_cloning"          # Clone voice from sample
    STREAMING = "streaming"                   # Stream audio during generation
    SSML_SUPPORT = "ssml"                    # Speech Synthesis Markup Language
    EMOTION_CONTROL = "emotion_control"      # Control emotional tone
    SPEED_CONTROL = "speed_control"          # Adjust speaking rate
    PITCH_CONTROL = "pitch_control"          # Adjust voice pitch
    BACKGROUND_MUSIC = "background_music"    # Mix with background audio

class VoiceMetadata(BaseModel):
    """Voice configuration metadata"""
    voice_id: str                            # Provider-specific voice identifier
    name: str                                # Human-readable voice name
    language: str                            # ISO 639-1 language code (en, es, fr)
    gender: Optional[str] = None             # male, female, neutral
    description: Optional[str] = None        # Voice characteristics
    sample_url: Optional[str] = None         # Audio sample URL
    provider_specific: Dict[str, Any] = {}   # Provider custom fields

class TTSGenerationRequest(BaseModel):
    """Unified TTS generation request"""
    text: str                                # Text to synthesize
    voice_id: str                            # Voice identifier for this provider
    output_path: str                         # Local file path for output
    sample_rate: int = 24000                 # Audio sample rate (Hz)
    format: str = "wav"                      # Output format (wav, mp3, ogg)

    # Optional parameters (provider-dependent)
    speed: Optional[float] = None            # Speaking rate multiplier (0.5-2.0)
    pitch: Optional[float] = None            # Pitch adjustment (-12 to +12 semitones)
    emotion: Optional[str] = None            # Emotion tag (happy, sad, neutral, etc.)
    ssml: bool = False                       # Whether text contains SSML markup

    # Provider-specific overrides
    provider_params: Dict[str, Any] = {}     # Custom provider parameters

class TTSGenerationResult(BaseModel):
    """TTS generation result with metadata"""
    success: bool                            # Whether generation succeeded
    output_path: Optional[str] = None        # Path to generated audio file
    duration_seconds: Optional[float] = None # Audio duration
    sample_rate: int                         # Actual sample rate used
    file_size_bytes: Optional[int] = None    # Generated file size

    # Usage tracking
    characters_processed: int                # Number of characters synthesized
    generation_time_seconds: float           # Wall-clock time to generate

    # Provider-specific metadata
    provider_metadata: Dict[str, Any] = {}   # Custom provider data

    # Error information
    error_message: Optional[str] = None      # Error description if failed
    error_code: Optional[str] = None         # Provider-specific error code

class TTSProvider(ABC):
    """
    Abstract base class for TTS providers.

    All TTS implementations must inherit from this class and implement
    the required methods. This ensures consistent interface across
    VibeVoice, ElevenLabs, OpenAI TTS, Azure Speech, etc.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize provider with configuration.

        Args:
            config: Provider-specific configuration dict
                Common keys:
                - model_version: str (e.g., "1.5b", "7b", "eleven_multilingual_v2")
                - api_key: Optional[str] (for cloud providers)
                - endpoint_url: Optional[str] (custom endpoints)
                - timeout_seconds: int (generation timeout)
        """
        self.config = config
        self._initialized = False

    @abstractmethod
    async def initialize(self) -> None:
        """
        Initialize provider resources (models, connections, etc.).

        For local models (VibeVoice):
            - Load model weights into GPU memory
            - Initialize tokenizer and processor
            - Warm up model with test generation

        For cloud providers (ElevenLabs, OpenAI):
            - Validate API key
            - Test connectivity to endpoint
            - Cache voice list

        Raises:
            ProviderInitializationError: If initialization fails
        """
        pass

    @abstractmethod
    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> TTSGenerationResult:
        """
        Generate speech audio from text.

        Args:
            request: TTS generation parameters
            progress_callback: Optional async callback for progress updates
                Signature: async def callback(percent: int) -> None

        Returns:
            TTSGenerationResult with output path and metadata

        Raises:
            TTSGenerationError: If generation fails
            VoiceNotFoundError: If voice_id is invalid
            TextTooLongError: If text exceeds provider limits
        """
        pass

    @abstractmethod
    async def list_voices(
        self,
        language: Optional[str] = None
    ) -> List[VoiceMetadata]:
        """
        List available voices for this provider.

        Args:
            language: Optional ISO 639-1 language code filter (en, es, fr, etc.)

        Returns:
            List of VoiceMetadata objects describing available voices

        Example:
            >>> voices = await provider.list_voices(language="en")
            >>> print(voices[0].name)
            "Alex - Male American English"
        """
        pass

    @abstractmethod
    def get_capabilities(self) -> List[TTSCapability]:
        """
        Return list of capabilities this provider supports.

        Returns:
            List of TTSCapability enum values

        Example:
            >>> caps = provider.get_capabilities()
            >>> TTSCapability.MULTI_SPEAKER in caps
            True
        """
        pass

    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """
        Return list of supported language codes.

        Returns:
            List of ISO 639-1 language codes (en, es, fr, de, etc.)

        Example:
            >>> langs = provider.get_supported_languages()
            >>> "en" in langs
            True
        """
        pass

    @abstractmethod
    async def validate_voice(self, voice_id: str) -> bool:
        """
        Check if voice_id is valid for this provider.

        Args:
            voice_id: Provider-specific voice identifier

        Returns:
            True if voice exists and is accessible

        Example:
            >>> is_valid = await provider.validate_voice("voice_alex_en")
            >>> print(is_valid)
            True
        """
        pass

    @abstractmethod
    async def cleanup(self) -> None:
        """
        Release provider resources (GPU memory, connections, etc.).

        For local models:
            - Unload model from GPU
            - Clear tokenizer cache

        For cloud providers:
            - Close HTTP connections
            - Cancel pending requests
        """
        pass

    @abstractmethod
    def estimate_cost(
        self,
        text: str,
        voice_id: str
    ) -> float:
        """
        Estimate generation cost in USD for given text.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier

        Returns:
            Estimated cost in USD (0.00 for local models)

        Example:
            >>> cost = provider.estimate_cost("Hello world", "voice_1")
            >>> print(f"${cost:.4f}")
            $0.0015
        """
        pass

    def get_provider_name(self) -> str:
        """
        Return human-readable provider name.

        Returns:
            Provider name (e.g., "VibeVoice", "ElevenLabs", "OpenAI TTS")
        """
        return self.__class__.__name__.replace("Provider", "")

    def is_initialized(self) -> bool:
        """Check if provider has been initialized."""
        return self._initialized
```

#### 3.1.2 Provider Exceptions

```python
# tts_service/providers/exceptions.py

class TTSProviderError(Exception):
    """Base exception for TTS provider errors"""
    pass

class ProviderInitializationError(TTSProviderError):
    """Provider failed to initialize (model load, API connection, etc.)"""
    pass

class TTSGenerationError(TTSProviderError):
    """TTS generation failed"""
    pass

class VoiceNotFoundError(TTSProviderError):
    """Requested voice_id does not exist for this provider"""
    pass

class TextTooLongError(TTSProviderError):
    """Text exceeds provider's maximum character limit"""
    pass

class UnsupportedCapabilityError(TTSProviderError):
    """Provider does not support requested capability"""
    pass

class ProviderRateLimitError(TTSProviderError):
    """Cloud provider rate limit exceeded"""
    pass

class ProviderQuotaExceededError(TTSProviderError):
    """Cloud provider quota/balance exhausted"""
    pass
```

### 3.2 VibeVoiceProvider Implementation

**Goal**: Wrap existing VibeVoiceClient to conform to TTSProvider interface with zero breaking changes.

#### 3.2.1 VibeVoiceProvider Class

```python
# tts_service/providers/vibevoice.py

import asyncio
import os
from typing import Dict, List, Optional, Any
from pathlib import Path

from .base import (
    TTSProvider,
    TTSCapability,
    VoiceMetadata,
    TTSGenerationRequest,
    TTSGenerationResult
)
from .exceptions import (
    ProviderInitializationError,
    TTSGenerationError,
    VoiceNotFoundError,
    TextTooLongError
)
from ..vibevoice_client import VibeVoiceClient
from ..database import get_db_connection

class VibeVoiceProvider(TTSProvider):
    """
    VibeVoice TTS provider implementation.

    Wraps existing VibeVoiceClient to conform to TTSProvider interface.
    Supports multi-speaker generation with local GPU inference.

    Configuration:
        model_version: "1.5b" or "7b" (default: "7b")
        device: "cuda" or "cpu" (default: "cuda")
        cache_dir: Path to model cache (default: "./models")
        max_text_length: Maximum characters (default: 5000)
    """

    # VibeVoice-specific constants
    SUPPORTED_SAMPLE_RATES = [24000, 44100, 48000]
    DEFAULT_SAMPLE_RATE = 24000
    MAX_TEXT_LENGTH = 5000  # Conservative limit to avoid OOM

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        # Extract VibeVoice-specific config
        self.model_version = config.get("model_version", "7b")
        self.device = config.get("device", "cuda")
        self.cache_dir = config.get("cache_dir", "./models")
        self.max_text_length = config.get("max_text_length", self.MAX_TEXT_LENGTH)

        # Client instance (initialized in initialize())
        self.client: Optional[VibeVoiceClient] = None

        # Voice database connection
        self.db_pool = None

    async def initialize(self) -> None:
        """
        Initialize VibeVoice model and voice database.

        Steps:
            1. Create VibeVoiceClient instance
            2. Load model weights into GPU
            3. Initialize database connection pool
            4. Validate at least one voice exists in DB

        Raises:
            ProviderInitializationError: If model load or DB connection fails
        """
        try:
            # Initialize VibeVoice client
            self.client = VibeVoiceClient(
                model_version=self.model_version,
                device=self.device,
                cache_dir=self.cache_dir
            )

            # Load model (heavy operation - 7GB for 7b model)
            await asyncio.to_thread(self.client.load_model)

            # Initialize database pool for voice queries
            self.db_pool = await get_db_connection()

            # Validate at least one voice exists
            voices = await self.list_voices()
            if not voices:
                raise ProviderInitializationError(
                    "No voices found in database. Please insert voice samples via admin API."
                )

            self._initialized = True

        except Exception as e:
            raise ProviderInitializationError(
                f"Failed to initialize VibeVoice provider: {str(e)}"
            ) from e

    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> TTSGenerationResult:
        """
        Generate speech using VibeVoice.

        Steps:
            1. Validate text length
            2. Fetch voice sample from database
            3. Call VibeVoiceClient.generate() with progress callback
            4. Validate output file created
            5. Collect metadata (duration, file size)

        Args:
            request: TTS generation parameters
            progress_callback: Optional progress update callback

        Returns:
            TTSGenerationResult with output path and metadata

        Raises:
            TTSGenerationError: If generation fails
            VoiceNotFoundError: If voice_id not in database
            TextTooLongError: If text exceeds max_text_length
        """
        if not self._initialized:
            raise TTSGenerationError("Provider not initialized. Call initialize() first.")

        # Validate text length
        if len(request.text) > self.max_text_length:
            raise TextTooLongError(
                f"Text length {len(request.text)} exceeds maximum {self.max_text_length}"
            )

        # Fetch voice sample from database
        voice_sample_path = await self._get_voice_sample_path(request.voice_id)
        if not voice_sample_path:
            raise VoiceNotFoundError(
                f"Voice '{request.voice_id}' not found in database"
            )

        # Track generation start time
        import time
        start_time = time.time()

        try:
            # Wrap progress callback for VibeVoice client
            async def wrapped_progress(percent: int):
                if progress_callback:
                    await progress_callback(percent)

            # Generate audio using VibeVoiceClient
            await asyncio.to_thread(
                self.client.generate,
                text=request.text,
                voice_sample_path=voice_sample_path,
                output_path=request.output_path,
                sample_rate=request.sample_rate,
                progress_callback=wrapped_progress
            )

            # Validate output file exists
            if not os.path.exists(request.output_path):
                raise TTSGenerationError(
                    f"Output file not created: {request.output_path}"
                )

            # Get file size
            file_size = os.path.getsize(request.output_path)

            # Get audio duration using ffprobe
            duration = await self._get_audio_duration(request.output_path)

            # Calculate generation time
            generation_time = time.time() - start_time

            return TTSGenerationResult(
                success=True,
                output_path=request.output_path,
                duration_seconds=duration,
                sample_rate=request.sample_rate,
                file_size_bytes=file_size,
                characters_processed=len(request.text),
                generation_time_seconds=generation_time,
                provider_metadata={
                    "model_version": self.model_version,
                    "device": self.device,
                    "voice_sample_path": voice_sample_path
                }
            )

        except Exception as e:
            return TTSGenerationResult(
                success=False,
                characters_processed=len(request.text),
                generation_time_seconds=time.time() - start_time,
                error_message=str(e),
                error_code="VIBEVOICE_GENERATION_ERROR"
            )

    async def list_voices(
        self,
        language: Optional[str] = None
    ) -> List[VoiceMetadata]:
        """
        List voices from casters_ref database table.

        Args:
            language: Optional language filter (en, es, fr, etc.)

        Returns:
            List of VoiceMetadata for each caster reference

        Query:
            SELECT id, name, description, language, voice_sample_uri
            FROM casters_ref
            WHERE is_active = TRUE
              AND has_voice_sample = TRUE
              AND (language = $1 OR $1 IS NULL)
            ORDER BY name
        """
        if not self.db_pool:
            raise TTSGenerationError("Database pool not initialized")

        async with self.db_pool.acquire() as conn:
            query = """
                SELECT
                    id,
                    name,
                    description,
                    language,
                    voice_sample_uri,
                    gender
                FROM casters_ref
                WHERE is_active = TRUE
                  AND has_voice_sample = TRUE
                  AND ($1::text IS NULL OR language = $1)
                ORDER BY name
            """

            rows = await conn.fetch(query, language)

            voices = []
            for row in rows:
                voices.append(VoiceMetadata(
                    voice_id=str(row["id"]),
                    name=row["name"],
                    language=row["language"],
                    gender=row.get("gender"),
                    description=row.get("description"),
                    sample_url=row.get("voice_sample_uri"),
                    provider_specific={
                        "caster_ref_id": row["id"]
                    }
                ))

            return voices

    def get_capabilities(self) -> List[TTSCapability]:
        """
        VibeVoice capabilities.

        Returns:
            - MULTI_SPEAKER: Supports multiple voices (via voice samples)
            - VOICE_CLONING: Can clone from short audio sample
            - SPEED_CONTROL: Limited (via preprocessing)
        """
        return [
            TTSCapability.MULTI_SPEAKER,
            TTSCapability.VOICE_CLONING,
            TTSCapability.SPEED_CONTROL,  # Limited via audio processing
        ]

    def get_supported_languages(self) -> List[str]:
        """
        VibeVoice currently supports English only.

        Future: Model may support multilingual with different voice samples.

        Returns:
            ["en"]
        """
        return ["en"]

    async def validate_voice(self, voice_id: str) -> bool:
        """
        Check if voice_id exists in casters_ref table.

        Args:
            voice_id: Caster reference ID (as string)

        Returns:
            True if voice exists and has voice sample
        """
        if not self.db_pool:
            return False

        try:
            voice_id_int = int(voice_id)
        except ValueError:
            return False

        async with self.db_pool.acquire() as conn:
            query = """
                SELECT 1
                FROM casters_ref
                WHERE id = $1
                  AND is_active = TRUE
                  AND has_voice_sample = TRUE
            """

            result = await conn.fetchval(query, voice_id_int)
            return result is not None

    async def cleanup(self) -> None:
        """
        Release VibeVoice model from GPU memory.

        Steps:
            1. Call client.unload_model()
            2. Clear CUDA cache
            3. Close database pool
        """
        if self.client:
            await asyncio.to_thread(self.client.unload_model)

            # Clear CUDA cache if using GPU
            if self.device == "cuda":
                import torch
                torch.cuda.empty_cache()

        if self.db_pool:
            await self.db_pool.close()

        self._initialized = False

    def estimate_cost(
        self,
        text: str,
        voice_id: str
    ) -> float:
        """
        VibeVoice is free (local inference).

        Returns:
            0.0 (no API costs)
        """
        return 0.0

    # Helper methods

    async def _get_voice_sample_path(self, voice_id: str) -> Optional[str]:
        """
        Fetch voice sample file path from database.

        Args:
            voice_id: Caster reference ID

        Returns:
            Local file path to voice sample, or None if not found
        """
        try:
            voice_id_int = int(voice_id)
        except ValueError:
            return None

        async with self.db_pool.acquire() as conn:
            query = """
                SELECT voice_sample_uri
                FROM casters_ref
                WHERE id = $1
                  AND is_active = TRUE
                  AND has_voice_sample = TRUE
            """

            uri = await conn.fetchval(query, voice_id_int)

            if uri:
                # Resolve URI to local path
                # For local storage: file:///path/to/sample.wav → /path/to/sample.wav
                # For MinIO: download to temp location
                return await self._resolve_voice_uri(uri)

            return None

    async def _resolve_voice_uri(self, uri: str) -> str:
        """
        Resolve voice sample URI to local file path.

        Args:
            uri: Storage URI (file://, s3://, minio://)

        Returns:
            Local file path

        Note:
            For Phase 3, assume local file:// URIs only.
            Future: Integrate with StorageService from Phase 1.
        """
        if uri.startswith("file://"):
            return uri.replace("file://", "")

        # TODO: Integration with StorageService for MinIO/S3
        raise NotImplementedError(
            f"Non-file URIs not yet supported: {uri}"
        )

    async def _get_audio_duration(self, audio_path: str) -> float:
        """
        Get audio duration in seconds using ffprobe.

        Args:
            audio_path: Path to audio file

        Returns:
            Duration in seconds
        """
        import subprocess
        import json

        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            audio_path
        ]

        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        stdout, _ = await result.communicate()
        data = json.loads(stdout)

        duration = float(data.get("format", {}).get("duration", 0.0))
        return duration
```

### 3.3 Provider Factory Pattern

**Goal**: Centralized provider instantiation with configuration lookup and caching.

#### 3.3.1 Provider Factory

```python
# tts_service/providers/factory.py

from typing import Dict, Optional, Type
from .base import TTSProvider
from .vibevoice import VibeVoiceProvider
from .exceptions import ProviderInitializationError

class ProviderRegistry:
    """
    Registry of available TTS providers.

    Providers register themselves with a unique name.
    Factory uses registry to instantiate providers by name.
    """

    _providers: Dict[str, Type[TTSProvider]] = {}

    @classmethod
    def register(cls, name: str, provider_class: Type[TTSProvider]):
        """
        Register a provider implementation.

        Args:
            name: Provider name (lowercase, e.g., "vibevoice", "elevenlabs")
            provider_class: Provider class that inherits from TTSProvider

        Example:
            >>> ProviderRegistry.register("vibevoice", VibeVoiceProvider)
        """
        cls._providers[name.lower()] = provider_class

    @classmethod
    def get(cls, name: str) -> Optional[Type[TTSProvider]]:
        """
        Get provider class by name.

        Args:
            name: Provider name

        Returns:
            Provider class or None if not registered
        """
        return cls._providers.get(name.lower())

    @classmethod
    def list_providers(cls) -> list[str]:
        """List all registered provider names."""
        return list(cls._providers.keys())

# Register built-in providers
ProviderRegistry.register("vibevoice", VibeVoiceProvider)

# Future providers (commented out until implemented)
# ProviderRegistry.register("elevenlabs", ElevenLabsProvider)
# ProviderRegistry.register("openai", OpenAITTSProvider)
# ProviderRegistry.register("azure", AzureSpeechProvider)

class ProviderFactory:
    """
    Factory for creating and caching TTS provider instances.

    Supports:
        - Provider lookup by name
        - Configuration from database
        - Instance caching (avoid multiple model loads)
        - Automatic initialization
    """

    _cache: Dict[str, TTSProvider] = {}

    @classmethod
    async def create_provider(
        cls,
        provider_name: str,
        config: Optional[Dict] = None,
        use_cache: bool = True
    ) -> TTSProvider:
        """
        Create or retrieve cached provider instance.

        Args:
            provider_name: Provider name (vibevoice, elevenlabs, etc.)
            config: Optional provider configuration dict
                If None, loads default config for provider
            use_cache: Whether to return cached instance if available

        Returns:
            Initialized TTSProvider instance

        Raises:
            ProviderInitializationError: If provider unknown or init fails

        Example:
            >>> provider = await ProviderFactory.create_provider(
            ...     "vibevoice",
            ...     config={"model_version": "7b", "device": "cuda"}
            ... )
            >>> result = await provider.generate(request)
        """
        cache_key = f"{provider_name}:{cls._config_hash(config or {})}"

        # Return cached instance if available
        if use_cache and cache_key in cls._cache:
            provider = cls._cache[cache_key]
            if provider.is_initialized():
                return provider

        # Get provider class from registry
        provider_class = ProviderRegistry.get(provider_name)
        if not provider_class:
            raise ProviderInitializationError(
                f"Unknown provider: {provider_name}. "
                f"Available: {ProviderRegistry.list_providers()}"
            )

        # Load default config if not provided
        if config is None:
            config = await cls._load_default_config(provider_name)

        # Instantiate provider
        provider = provider_class(config)

        # Initialize provider
        await provider.initialize()

        # Cache instance
        if use_cache:
            cls._cache[cache_key] = provider

        return provider

    @classmethod
    async def create_provider_for_podcast(
        cls,
        podcast_id: int,
        use_cache: bool = True
    ) -> TTSProvider:
        """
        Create provider instance configured for specific podcast.

        Loads provider name and config from podcasts table.

        Args:
            podcast_id: Podcast database ID
            use_cache: Whether to use cached instances

        Returns:
            Initialized provider for this podcast

        Raises:
            ProviderInitializationError: If podcast not found or provider invalid

        Example:
            >>> provider = await ProviderFactory.create_provider_for_podcast(123)
            >>> # Uses podcast's configured provider (vibevoice, elevenlabs, etc.)
        """
        from ..database import get_db_connection

        async with (await get_db_connection()).acquire() as conn:
            query = """
                SELECT
                    tts_provider,
                    tts_provider_config,
                    tts_model_version
                FROM podcasts
                WHERE podcast_id = $1
            """

            row = await conn.fetchrow(query, podcast_id)
            if not row:
                raise ProviderInitializationError(
                    f"Podcast {podcast_id} not found"
                )

            provider_name = row["tts_provider"] or "vibevoice"
            provider_config = row["tts_provider_config"] or {}

            # Merge model_version into config
            if row["tts_model_version"]:
                provider_config["model_version"] = row["tts_model_version"]

            return await cls.create_provider(
                provider_name=provider_name,
                config=provider_config,
                use_cache=use_cache
            )

    @classmethod
    async def cleanup_all(cls):
        """
        Cleanup all cached provider instances.

        Useful for graceful shutdown or memory management.
        """
        for provider in cls._cache.values():
            await provider.cleanup()

        cls._cache.clear()

    @classmethod
    def _config_hash(cls, config: Dict) -> str:
        """Generate hash of config dict for cache key."""
        import hashlib
        import json

        config_str = json.dumps(config, sort_keys=True)
        return hashlib.md5(config_str.encode()).hexdigest()[:8]

    @classmethod
    async def _load_default_config(cls, provider_name: str) -> Dict:
        """
        Load default configuration for provider.

        Args:
            provider_name: Provider name

        Returns:
            Default config dict

        Note:
            For Phase 3, returns hardcoded defaults.
            Future: Load from podforger_config table.
        """
        defaults = {
            "vibevoice": {
                "model_version": "7b",
                "device": "cuda",
                "cache_dir": "./tts_service/models",
                "max_text_length": 5000
            },
            "elevenlabs": {
                "api_key": os.getenv("ELEVENLABS_API_KEY", ""),
                "model": "eleven_multilingual_v2",
                "timeout_seconds": 120
            },
            "openai": {
                "api_key": os.getenv("OPENAI_API_KEY", ""),
                "model": "tts-1",
                "voice": "alloy",
                "timeout_seconds": 60
            },
            "azure": {
                "subscription_key": os.getenv("AZURE_SPEECH_KEY", ""),
                "region": os.getenv("AZURE_SPEECH_REGION", "eastus"),
                "timeout_seconds": 60
            }
        }

        return defaults.get(provider_name, {})
```

### 3.4 Model Configuration System

**Goal**: Allow per-podcast selection of TTS provider and model configuration.

#### 3.4.1 Database Schema Changes

```sql
-- Add provider configuration columns to podcasts table

ALTER TABLE podcasts
ADD COLUMN tts_provider VARCHAR(50) DEFAULT 'vibevoice',
ADD COLUMN tts_model_version VARCHAR(20) DEFAULT '7b',
ADD COLUMN tts_provider_config JSONB DEFAULT '{}';

-- Add check constraint for known providers
ALTER TABLE podcasts
ADD CONSTRAINT check_tts_provider CHECK (
    tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')
);

-- Add indexes for provider queries
CREATE INDEX idx_podcasts_tts_provider ON podcasts(tts_provider);

-- Add comments
COMMENT ON COLUMN podcasts.tts_provider IS 'TTS provider name (vibevoice, elevenlabs, openai, azure)';
COMMENT ON COLUMN podcasts.tts_model_version IS 'Provider-specific model version (7b, 1.5b, eleven_multilingual_v2, tts-1, etc.)';
COMMENT ON COLUMN podcasts.tts_provider_config IS 'Provider-specific configuration JSON (API keys should be in environment, not here)';
```

**Configuration Examples**:

```json
// VibeVoice podcast
{
    "tts_provider": "vibevoice",
    "tts_model_version": "7b",
    "tts_provider_config": {
        "device": "cuda",
        "sample_rate": 24000
    }
}

// ElevenLabs podcast (future)
{
    "tts_provider": "elevenlabs",
    "tts_model_version": "eleven_multilingual_v2",
    "tts_provider_config": {
        "stability": 0.75,
        "similarity_boost": 0.85,
        "style": 0.5
    }
}

// OpenAI TTS podcast (future)
{
    "tts_provider": "openai",
    "tts_model_version": "tts-1-hd",
    "tts_provider_config": {
        "voice": "nova",
        "speed": 1.0
    }
}
```

#### 3.4.2 Worker Integration

**Worker Changes** (minimal):

```python
# tts_service/worker/tts_job_worker.py

from providers.factory import ProviderFactory

class TTSJobWorker:
    """TTS job worker with provider abstraction support."""

    async def process_job(self, job: TTSJob) -> None:
        """
        Process TTS job using podcast's configured provider.

        Before Phase 3:
            client = VibeVoiceClient(...)  # Hardcoded

        After Phase 3:
            provider = await ProviderFactory.create_provider_for_podcast(...)
        """
        # Get provider for podcast
        provider = await ProviderFactory.create_provider_for_podcast(
            podcast_id=job.podcast_id,
            use_cache=True  # Reuse initialized instances
        )

        # Create generation request
        request = TTSGenerationRequest(
            text=job.text,
            voice_id=str(job.caster_id),  # Maps to voice in provider
            output_path=job.output_path,
            sample_rate=24000
        )

        # Generate with progress tracking
        result = await provider.generate(
            request,
            progress_callback=lambda p: self.update_progress(job.job_id, p)
        )

        if result.success:
            # Existing success handling
            await self.mark_job_completed(job, result)
        else:
            # Existing error handling
            await self.mark_job_failed(job, result.error_message)
```

**No Breaking Changes**:
- Existing VibeVoice podcasts continue working (default provider)
- Worker code change is internal (API contracts unchanged)
- Database migration sets default provider to "vibevoice"

### 3.5 Future Provider Designs (Design Only)

**Note**: These providers are NOT implemented in Phase 3. Interfaces documented for future expansion.

#### 3.5.1 ElevenLabs Provider (Design)

```python
# tts_service/providers/elevenlabs.py (FUTURE)

class ElevenLabsProvider(TTSProvider):
    """
    ElevenLabs TTS provider (future implementation).

    Capabilities:
        - Multi-speaker with voice cloning
        - Multilingual (29+ languages)
        - Emotion and style control
        - High-quality voices

    Configuration:
        api_key: ElevenLabs API key (from env: ELEVENLABS_API_KEY)
        model: eleven_multilingual_v2, eleven_turbo_v2, eleven_monolingual_v1
        stability: Voice stability (0-1, default 0.75)
        similarity_boost: Voice similarity (0-1, default 0.85)
        style: Style exaggeration (0-1, default 0.5)

    Costs:
        ~$0.15 per 1K characters (Starter tier)
        ~$0.06 per 1K characters (Creator tier)

    Rate Limits:
        Starter: 30K characters/month
        Creator: 100K characters/month

    Supported Languages:
        en, es, fr, de, it, pt, pl, hi, zh, ja, ko, and 18 more

    API Reference:
        https://docs.elevenlabs.io/api-reference/text-to-speech
    """

    async def initialize(self) -> None:
        """
        Initialize ElevenLabs client.

        Steps:
            1. Validate API key exists
            2. Test API connectivity
            3. Cache available voices
        """
        # Implementation would use elevenlabs SDK
        pass

    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> TTSGenerationResult:
        """
        Generate speech via ElevenLabs API.

        Steps:
            1. Validate voice_id maps to ElevenLabs voice
            2. Call ElevenLabs text-to-speech API
            3. Stream response to output_path
            4. Track character usage for billing

        API Call:
            POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}
            Headers:
                xi-api-key: {api_key}
            Body:
                {
                    "text": "...",
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {
                        "stability": 0.75,
                        "similarity_boost": 0.85,
                        "style": 0.5
                    }
                }
        """
        # Implementation would call ElevenLabs API
        pass

    async def list_voices(
        self,
        language: Optional[str] = None
    ) -> List[VoiceMetadata]:
        """
        List ElevenLabs voices.

        API Call:
            GET https://api.elevenlabs.io/v1/voices

        Response includes:
            - Pre-made voices (public library)
            - Custom cloned voices (if any)
        """
        # Implementation would call ElevenLabs API
        pass

    def get_capabilities(self) -> List[TTSCapability]:
        return [
            TTSCapability.MULTI_SPEAKER,
            TTSCapability.VOICE_CLONING,
            TTSCapability.STREAMING,
            TTSCapability.EMOTION_CONTROL,
            TTSCapability.SPEED_CONTROL,
            TTSCapability.PITCH_CONTROL,
        ]

    def get_supported_languages(self) -> List[str]:
        return [
            "en", "es", "fr", "de", "it", "pt", "pl", "hi", "zh", "ja", "ko",
            "nl", "tr", "sv", "id", "fil", "cs", "ru", "ar", "hu", "fi",
            "uk", "el", "ro", "da", "bg", "ms", "sk", "hr", "ta"
        ]

    def estimate_cost(self, text: str, voice_id: str) -> float:
        """
        Estimate ElevenLabs cost.

        Pricing (as of 2024):
            Starter: $0.15 per 1K characters
            Creator: $0.06 per 1K characters

        Args:
            text: Text to synthesize
            voice_id: Voice ID

        Returns:
            Estimated cost in USD (assumes Creator tier)
        """
        characters = len(text)
        cost_per_1k = 0.06  # Creator tier
        return (characters / 1000) * cost_per_1k
```

#### 3.5.2 OpenAI TTS Provider (Design)

```python
# tts_service/providers/openai_tts.py (FUTURE)

class OpenAITTSProvider(TTSProvider):
    """
    OpenAI TTS provider (future implementation).

    Capabilities:
        - 6 built-in voices (alloy, echo, fable, onyx, nova, shimmer)
        - Two quality tiers (tts-1, tts-1-hd)
        - Speed control
        - Streaming support

    Configuration:
        api_key: OpenAI API key (from env: OPENAI_API_KEY)
        model: "tts-1" (standard) or "tts-1-hd" (high quality)
        voice: alloy, echo, fable, onyx, nova, shimmer
        speed: 0.25 to 4.0 (default 1.0)

    Costs:
        tts-1: $0.015 per 1K characters
        tts-1-hd: $0.030 per 1K characters

    Rate Limits:
        Tier 1: 3 requests/min
        Tier 2: 50 requests/min

    Supported Languages:
        Afrikaans, Arabic, Armenian, Azerbaijani, Belarusian, Bosnian,
        Bulgarian, Catalan, Chinese, Croatian, Czech, Danish, Dutch,
        English, Estonian, Finnish, French, Galician, German, Greek,
        Hebrew, Hindi, Hungarian, Icelandic, Indonesian, Italian,
        Japanese, Kannada, Kazakh, Korean, Latvian, Lithuanian,
        Macedonian, Malay, Marathi, Maori, Nepali, Norwegian, Persian,
        Polish, Portuguese, Romanian, Russian, Serbian, Slovak, Slovenian,
        Spanish, Swahili, Swedish, Tagalog, Tamil, Thai, Turkish,
        Ukrainian, Urdu, Vietnamese, Welsh

    API Reference:
        https://platform.openai.com/docs/api-reference/audio/createSpeech
    """

    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> TTSGenerationResult:
        """
        Generate speech via OpenAI TTS API.

        API Call:
            POST https://api.openai.com/v1/audio/speech
            Headers:
                Authorization: Bearer {api_key}
            Body:
                {
                    "model": "tts-1-hd",
                    "input": "...",
                    "voice": "nova",
                    "speed": 1.0,
                    "response_format": "wav"
                }

        Note: OpenAI TTS does not support progress callbacks.
        """
        # Implementation would call OpenAI API
        pass

    def get_capabilities(self) -> List[TTSCapability]:
        return [
            TTSCapability.STREAMING,
            TTSCapability.SPEED_CONTROL,
        ]

    def estimate_cost(self, text: str, voice_id: str) -> float:
        """
        Estimate OpenAI TTS cost.

        Pricing:
            tts-1: $0.015 per 1K characters
            tts-1-hd: $0.030 per 1K characters
        """
        characters = len(text)

        # Check model from config
        model = self.config.get("model", "tts-1")
        cost_per_1k = 0.030 if model == "tts-1-hd" else 0.015

        return (characters / 1000) * cost_per_1k
```

#### 3.5.3 Azure Speech Provider (Design)

```python
# tts_service/providers/azure_speech.py (FUTURE)

class AzureSpeechProvider(TTSProvider):
    """
    Azure Cognitive Services Speech provider (future implementation).

    Capabilities:
        - 400+ voices across 140+ languages
        - Neural voices with emotional styles
        - SSML support for advanced control
        - Custom neural voices (voice cloning)

    Configuration:
        subscription_key: Azure Speech subscription key
        region: Azure region (eastus, westus, etc.)
        voice_name: Full voice name (en-US-JennyNeural, es-ES-ElviraNeural, etc.)
        style: speaking style (cheerful, sad, angry, etc.)
        rate: Speaking rate (-50% to +100%)
        pitch: Pitch adjustment (-50% to +50%)

    Costs:
        Neural voices: $16 per 1M characters
        Custom neural: $31 per 1M characters

    Supported Languages:
        140+ languages including rare languages

    API Reference:
        https://docs.microsoft.com/en-us/azure/cognitive-services/speech-service/
    """

    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[callable] = None
    ) -> TTSGenerationResult:
        """
        Generate speech via Azure Speech API.

        Uses SSML for advanced control:
            <speak version="1.0" xml:lang="en-US">
                <voice name="en-US-JennyNeural">
                    <prosody rate="1.0" pitch="0%">
                        {text}
                    </prosody>
                </voice>
            </speak>
        """
        # Implementation would call Azure SDK
        pass

    def get_capabilities(self) -> List[TTSCapability]:
        return [
            TTSCapability.MULTI_SPEAKER,
            TTSCapability.VOICE_CLONING,  # Custom neural voices
            TTSCapability.SSML_SUPPORT,
            TTSCapability.EMOTION_CONTROL,
            TTSCapability.SPEED_CONTROL,
            TTSCapability.PITCH_CONTROL,
        ]

    def get_supported_languages(self) -> List[str]:
        # 140+ languages - return subset for brevity
        return ["en", "es", "fr", "de", "it", "pt", "zh", "ja", "ko", "ar", "hi", "..."]

    def estimate_cost(self, text: str, voice_id: str) -> float:
        """
        Estimate Azure Speech cost.

        Pricing:
            Neural: $16 per 1M characters
            Custom neural: $31 per 1M characters
        """
        characters = len(text)
        cost_per_1m = 16.00  # Neural voices

        return (characters / 1_000_000) * cost_per_1m
```

---

## 4. Database Schema Changes

### 4.1 Migration Summary

**Phase 3 Migration**: `alembic/versions/2025_11_xx_xxxx_tts_phase3_providers.py`

**Changes**:
1. Add `tts_provider`, `tts_model_version`, `tts_provider_config` to `podcasts` table
2. Add check constraint for valid providers
3. Add index for provider queries

### 4.2 Complete Migration File

```python
"""TTS Phase 3: Provider Extensibility

Revision ID: tts_phase3_providers
Revises: tts_phase2_quality
Create Date: 2025-11-xx xx:xx:xx.xxxxxx

Changes:
    - Add tts_provider column to podcasts (default: vibevoice)
    - Add tts_model_version column to podcasts (default: 7b)
    - Add tts_provider_config JSONB column for provider-specific settings
    - Add check constraint for valid provider names
    - Add index for provider-based queries
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers
revision = 'tts_phase3_providers'
down_revision = 'tts_phase2_quality'
branch_labels = None
depends_on = None

def upgrade() -> None:
    """Apply Phase 3 provider extensibility schema changes."""

    # Add provider configuration columns to podcasts
    op.add_column('podcasts',
        sa.Column('tts_provider', sa.String(50), nullable=False, server_default='vibevoice')
    )

    op.add_column('podcasts',
        sa.Column('tts_model_version', sa.String(20), nullable=False, server_default='7b')
    )

    op.add_column('podcasts',
        sa.Column('tts_provider_config', postgresql.JSONB, nullable=False, server_default='{}')
    )

    # Add check constraint for known providers
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')"
    )

    # Add index for provider-based queries
    op.create_index(
        'idx_podcasts_tts_provider',
        'podcasts',
        ['tts_provider']
    )

    # Add column comments
    op.execute("""
        COMMENT ON COLUMN podcasts.tts_provider IS
        'TTS provider name (vibevoice, elevenlabs, openai, azure)';
    """)

    op.execute("""
        COMMENT ON COLUMN podcasts.tts_model_version IS
        'Provider-specific model version (7b, 1.5b, eleven_multilingual_v2, tts-1, etc.)';
    """)

    op.execute("""
        COMMENT ON COLUMN podcasts.tts_provider_config IS
        'Provider-specific configuration JSON (API keys should be in environment, not here)';
    """)

def downgrade() -> None:
    """Rollback Phase 3 provider extensibility changes."""

    # Drop index
    op.drop_index('idx_podcasts_tts_provider', 'podcasts')

    # Drop check constraint
    op.drop_constraint('check_tts_provider', 'podcasts', type_='check')

    # Drop columns
    op.drop_column('podcasts', 'tts_provider_config')
    op.drop_column('podcasts', 'tts_model_version')
    op.drop_column('podcasts', 'tts_provider')
```

### 4.3 Updated `podcasts` Table Schema

```sql
CREATE TABLE podcasts (
    podcast_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    language VARCHAR(10) DEFAULT 'en',

    -- Cover image
    cover_image BYTEA,

    -- Episode configuration
    segment_mix JSONB NOT NULL,
    episode_frequency VARCHAR(20) DEFAULT 'daily',
    publication_schedule JSONB,

    -- TTS provider configuration (Phase 3)
    tts_provider VARCHAR(50) NOT NULL DEFAULT 'vibevoice',
    tts_model_version VARCHAR(20) NOT NULL DEFAULT '7b',
    tts_provider_config JSONB NOT NULL DEFAULT '{}',

    -- Status and timestamps
    status VARCHAR(20) DEFAULT 'active',
    is_public BOOLEAN DEFAULT FALSE,
    archived_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    CONSTRAINT check_tts_provider CHECK (
        tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')
    )
);

-- Indexes
CREATE INDEX idx_podcasts_user_id ON podcasts(user_id);
CREATE INDEX idx_podcasts_status ON podcasts(status);
CREATE INDEX idx_podcasts_tts_provider ON podcasts(tts_provider);
```

**Example Rows**:

```sql
-- Podcast using VibeVoice 7b (default)
INSERT INTO podcasts (
    user_id, title, description, tts_provider, tts_model_version, tts_provider_config
) VALUES (
    1,
    'Tech News Daily',
    'Daily technology news podcast',
    'vibevoice',
    '7b',
    '{"device": "cuda", "sample_rate": 24000}'::jsonb
);

-- Podcast using VibeVoice 1.5b (faster, lower quality)
INSERT INTO podcasts (
    user_id, title, description, tts_provider, tts_model_version, tts_provider_config
) VALUES (
    1,
    'Quick Updates',
    'Rapid news updates',
    'vibevoice',
    '1.5b',
    '{"device": "cuda", "sample_rate": 16000}'::jsonb
);

-- Future: Podcast using ElevenLabs
INSERT INTO podcasts (
    user_id, title, description, tts_provider, tts_model_version, tts_provider_config
) VALUES (
    2,
    'Global News',
    'Multilingual news podcast',
    'elevenlabs',
    'eleven_multilingual_v2',
    '{"stability": 0.75, "similarity_boost": 0.85}'::jsonb
);
```

---

## 5. Implementation Specifications

### 5.1 File Structure

```
tts_service/
├── providers/
│   ├── __init__.py
│   ├── base.py                    # TTSProvider, TTSCapability, VoiceMetadata, etc.
│   ├── exceptions.py              # Provider exception classes
│   ├── factory.py                 # ProviderRegistry, ProviderFactory
│   ├── vibevoice.py               # VibeVoiceProvider implementation
│   └── future/                    # Future provider implementations
│       ├── elevenlabs.py          # ElevenLabsProvider (stub)
│       ├── openai_tts.py          # OpenAITTSProvider (stub)
│       └── azure_speech.py        # AzureSpeechProvider (stub)
├── worker/
│   └── tts_job_worker.py          # Updated to use ProviderFactory
├── api/
│   └── api_server.py              # No changes (providers transparent to API)
└── tests/
    ├── unit/
    │   ├── providers/
    │   │   ├── test_base.py
    │   │   ├── test_vibevoice_provider.py
    │   │   └── test_factory.py
    │   └── ...
    └── integration/
        ├── test_provider_integration.py
        └── ...
```

### 5.2 Implementation Order

**Step 1: Base Abstractions** (1-2 days)
- Implement `TTSProvider` abstract class
- Implement `TTSCapability`, `VoiceMetadata`, `TTSGenerationRequest`, `TTSGenerationResult`
- Implement provider exceptions
- Write 10 unit tests for base classes

**Step 2: VibeVoice Provider** (2-3 days)
- Implement `VibeVoiceProvider` wrapping existing `VibeVoiceClient`
- Implement voice database queries (list_voices, validate_voice)
- Implement progress callback integration
- Write 15 unit tests for VibeVoiceProvider

**Step 3: Provider Factory** (1-2 days)
- Implement `ProviderRegistry` with registration system
- Implement `ProviderFactory` with caching
- Implement `create_provider_for_podcast()`
- Write 8 unit tests for factory

**Step 4: Database Migration** (1 day)
- Create Alembic migration for podcasts table changes
- Test migration on development database
- Verify default values apply correctly
- Write 2 integration tests for migration

**Step 5: Worker Integration** (1-2 days)
- Update `TTSJobWorker.process_job()` to use ProviderFactory
- Test with existing VibeVoice podcasts (backward compatibility)
- Write 5 integration tests for worker with providers

**Step 6: Future Provider Stubs** (1 day)
- Create stub files for ElevenLabs, OpenAI, Azure providers
- Document interfaces and configuration
- Add placeholder implementations that raise NotImplementedError
- No tests required (stubs only)

**Step 7: Documentation** (1-2 days)
- Update `docs/db_datamodel.md` with new columns
- Update `CLAUDE.md` with provider architecture
- Create `docs/tts-providers.md` usage guide
- Document configuration examples

**Total**: 8-12 days (~2 weeks)

### 5.3 Key Implementation Notes

**Backward Compatibility**:
- All existing podcasts default to `tts_provider='vibevoice'`
- Worker code change is internal (API unchanged)
- No breaking changes to API endpoints

**Security**:
- API keys MUST be in environment variables, NOT in `tts_provider_config`
- Example: `ELEVENLABS_API_KEY`, `OPENAI_API_KEY`, `AZURE_SPEECH_KEY`
- Config field is for provider settings only (stability, speed, etc.)

**Performance**:
- Provider instances cached by ProviderFactory (avoid re-loading models)
- Cache key includes provider name and config hash
- Single VibeVoice instance shared across workers (from Phase 1)

**Testing**:
- Mock provider responses for unit tests
- Use real database for integration tests
- Test provider switching (vibevoice → vibevoice with different config)
- Test error handling (unknown provider, missing API key)

---

## 6. Testing Requirements

### 6.1 Test Coverage Goals

**Overall Coverage**: 80%+ for Phase 3 code
**Unit Tests**: 30+ tests
**Integration Tests**: 5+ tests
**Total**: 35+ tests

### 6.2 Unit Tests (30 tests)

#### 6.2.1 Base Classes Tests (10 tests)

**File**: `tests/unit/providers/test_base.py`

1. **test_tts_capability_enum**:
   - Verify all capability values exist
   - Test string conversion

2. **test_voice_metadata_creation**:
   - Create VoiceMetadata with all fields
   - Validate Pydantic validation

3. **test_voice_metadata_optional_fields**:
   - Create with minimal fields
   - Verify optional fields default correctly

4. **test_tts_generation_request_defaults**:
   - Create with minimal params
   - Verify defaults (sample_rate, format, etc.)

5. **test_tts_generation_request_validation**:
   - Test invalid sample rate
   - Test invalid format
   - Verify Pydantic errors

6. **test_tts_generation_result_success**:
   - Create successful result
   - Verify all metadata fields

7. **test_tts_generation_result_failure**:
   - Create failed result
   - Verify error_message and error_code

8. **test_tts_provider_abstract_methods**:
   - Verify cannot instantiate TTSProvider directly
   - Verify subclass must implement all abstract methods

9. **test_provider_initialization_state**:
   - Mock provider initialization
   - Verify is_initialized() returns correct state

10. **test_provider_get_provider_name**:
    - Create mock provider
    - Verify name extraction from class name

#### 6.2.2 VibeVoiceProvider Tests (15 tests)

**File**: `tests/unit/providers/test_vibevoice_provider.py`

1. **test_vibevoice_provider_initialization**:
   - Create provider with config
   - Mock model loading
   - Verify initialization success

2. **test_vibevoice_provider_initialization_failure**:
   - Mock model load failure
   - Verify ProviderInitializationError raised

3. **test_vibevoice_provider_generate_success**:
   - Mock VibeVoiceClient.generate()
   - Verify TTSGenerationResult success
   - Check output_path, duration, file_size

4. **test_vibevoice_provider_generate_with_progress**:
   - Mock generation with progress callback
   - Verify callback called with correct percentages

5. **test_vibevoice_provider_generate_text_too_long**:
   - Text > max_text_length
   - Verify TextTooLongError raised

6. **test_vibevoice_provider_generate_voice_not_found**:
   - Invalid voice_id
   - Verify VoiceNotFoundError raised

7. **test_vibevoice_provider_generate_not_initialized**:
   - Call generate() before initialize()
   - Verify TTSGenerationError raised

8. **test_vibevoice_provider_list_voices_all**:
   - Mock database query
   - Verify returns all active voices

9. **test_vibevoice_provider_list_voices_language_filter**:
   - Mock database with multiple languages
   - Filter by "en"
   - Verify only English voices returned

10. **test_vibevoice_provider_get_capabilities**:
    - Call get_capabilities()
    - Verify contains MULTI_SPEAKER, VOICE_CLONING

11. **test_vibevoice_provider_get_supported_languages**:
    - Call get_supported_languages()
    - Verify returns ["en"]

12. **test_vibevoice_provider_validate_voice_valid**:
    - Mock database with voice
    - Verify validate_voice() returns True

13. **test_vibevoice_provider_validate_voice_invalid**:
    - Mock database without voice
    - Verify validate_voice() returns False

14. **test_vibevoice_provider_cleanup**:
    - Mock model unload
    - Verify cleanup() succeeds
    - Verify is_initialized() returns False

15. **test_vibevoice_provider_estimate_cost**:
    - Call estimate_cost()
    - Verify returns 0.0 (free local inference)

#### 6.2.3 ProviderFactory Tests (8 tests)

**File**: `tests/unit/providers/test_factory.py`

1. **test_provider_registry_register**:
   - Register mock provider
   - Verify registry.get() returns provider class

2. **test_provider_registry_list_providers**:
   - Register multiple providers
   - Verify list_providers() returns all names

3. **test_provider_factory_create_vibevoice**:
   - Mock VibeVoiceProvider initialization
   - Call create_provider("vibevoice")
   - Verify provider initialized

4. **test_provider_factory_create_unknown_provider**:
   - Call create_provider("unknown")
   - Verify ProviderInitializationError raised

5. **test_provider_factory_caching**:
   - Create provider twice with same config
   - Verify second call returns cached instance

6. **test_provider_factory_no_cache**:
   - Create provider with use_cache=False
   - Verify new instance created each time

7. **test_provider_factory_create_for_podcast**:
   - Mock database query
   - Call create_provider_for_podcast(123)
   - Verify correct provider created with podcast config

8. **test_provider_factory_cleanup_all**:
   - Create multiple cached providers
   - Call cleanup_all()
   - Verify all providers cleaned up

### 6.3 Integration Tests (5 tests)

#### 6.3.1 Provider Integration Tests

**File**: `tests/integration/providers/test_provider_integration.py`

1. **test_vibevoice_provider_end_to_end**:
   - Initialize VibeVoiceProvider with real model (GPU required)
   - Insert test voice in database
   - Generate TTS for "Hello world"
   - Verify output file created
   - Verify audio duration > 0
   - Cleanup provider

2. **test_provider_factory_podcast_integration**:
   - Insert test podcast with tts_provider='vibevoice'
   - Create provider via create_provider_for_podcast()
   - Verify provider initialized
   - Generate TTS
   - Cleanup

3. **test_database_migration_defaults**:
   - Create new podcast without specifying tts_provider
   - Verify defaults: tts_provider='vibevoice', tts_model_version='7b'
   - Verify tts_provider_config={}

4. **test_worker_with_provider_factory**:
   - Insert test job with podcast_id
   - Run worker with ProviderFactory integration
   - Verify job completes
   - Verify audio file created

5. **test_multiple_providers_caching**:
   - Create provider for podcast A (vibevoice, 7b)
   - Create provider for podcast B (vibevoice, 7b) - should reuse cache
   - Create provider for podcast C (vibevoice, 1.5b) - should create new
   - Verify cache contains 2 instances (not 3)

### 6.4 Test Data Requirements

**Database Setup**:
- Test podcast with default provider (vibevoice)
- Test podcast with custom config (vibevoice, 1.5b)
- Test voices in casters_ref table (at least 2)

**File System**:
- Voice sample WAV files for testing
- Output directory for generated audio

**Mocking**:
- Mock VibeVoiceClient for unit tests
- Mock database queries for factory tests
- Real database for integration tests

### 6.5 Performance Tests (Optional)

**Not required for Phase 3, but recommended**:

1. **test_provider_initialization_time**:
   - Measure time to load VibeVoice 7b model
   - Target: < 30 seconds on GPU

2. **test_cache_hit_performance**:
   - Measure time for cached provider lookup
   - Target: < 10ms

3. **test_concurrent_provider_usage**:
   - Simulate 4 workers using same cached provider
   - Verify no race conditions

---

## 7. Security Considerations

### 7.1 API Key Management

**Critical Security Rule**: API keys MUST NEVER be stored in database.

**Correct Approach**:
```python
# Environment variables (set in .env or docker-compose)
ELEVENLABS_API_KEY=sk-...
OPENAI_API_KEY=sk-...
AZURE_SPEECH_KEY=...

# Provider config (safe to store in DB)
tts_provider_config = {
    "stability": 0.75,         # Safe: provider setting
    "similarity_boost": 0.85,  # Safe: provider setting
    "model": "eleven_multilingual_v2"  # Safe: model selection
}

# Provider initialization (reads from environment)
provider = ElevenLabsProvider({
    "api_key": os.getenv("ELEVENLABS_API_KEY"),  # From environment
    **podcast.tts_provider_config                # From database
})
```

**Wrong Approach** (NEVER DO THIS):
```python
# WRONG: Storing API key in database
tts_provider_config = {
    "api_key": "sk-secret123",  # SECURITY VULNERABILITY!
    "stability": 0.75
}
```

### 7.2 Input Validation

**Text Injection Prevention**:
- Sanitize text input before TTS generation
- Limit text length per provider (VibeVoice: 5000 chars)
- Reject SSML injection if provider doesn't support it

**Voice ID Validation**:
- Validate voice_id format before database queries
- Prevent SQL injection via parameterized queries
- Verify voice belongs to podcast's provider

**Configuration Validation**:
- Validate tts_provider against whitelist
- Validate JSONB structure for tts_provider_config
- Reject malicious JSON (oversized objects, nested depth)

### 7.3 Rate Limiting

**Cloud Provider Protection**:
- Track API usage per provider per day
- Implement circuit breaker for repeated failures
- Respect provider rate limits (ElevenLabs: 30 req/min)

**Cost Control**:
- Set maximum monthly spend per cloud provider
- Alert admin when 80% of budget reached
- Auto-disable cloud providers if quota exceeded

### 7.4 Access Control

**Admin-Only Provider Configuration**:
- Only admin can change podcast's tts_provider
- Only admin can update tts_provider_config
- Regular users cannot access provider settings API

**Voice Sample Security**:
- Voice samples stored with restricted permissions
- No public URLs for voice samples
- Admin-only voice upload (from Phase 1)

---

## 8. Performance Metrics

### 8.1 Provider Initialization Benchmarks

| Provider | Model | Initialization Time | VRAM Usage | Notes |
|----------|-------|---------------------|------------|-------|
| VibeVoice | 1.5b | ~10 seconds | ~2 GB | Fast, lower quality |
| VibeVoice | 7b | ~25 seconds | ~7 GB | Slower, high quality |
| ElevenLabs | API | < 1 second | 0 GB | Network latency |
| OpenAI TTS | API | < 1 second | 0 GB | Network latency |
| Azure Speech | API | < 1 second | 0 GB | Network latency |

### 8.2 Generation Performance

| Provider | Model | Speed (chars/sec) | Latency | Cost per 1K chars |
|----------|-------|-------------------|---------|-------------------|
| VibeVoice 1.5b | Local | ~500 | Low | $0.00 |
| VibeVoice 7b | Local | ~200 | Low | $0.00 |
| ElevenLabs | eleven_multilingual_v2 | ~1000 | Medium | $0.06-$0.15 |
| OpenAI TTS | tts-1 | ~2000 | Medium | $0.015 |
| OpenAI TTS | tts-1-hd | ~1500 | Medium | $0.030 |
| Azure Speech | Neural | ~1500 | Medium | $0.016 |

**Assumptions**:
- VibeVoice on RTX 5090 (32GB VRAM)
- Cloud providers with stable network connection
- Costs based on 2024 pricing

### 8.3 Caching Impact

**Cache Hit Ratio Target**: 90%+

**Scenario**:
- 4 workers processing jobs for same podcast
- Podcast uses VibeVoice 7b
- All workers share cached provider instance

**Savings**:
- Without cache: 4 workers × 7GB = 28GB VRAM (exceeds RTX 5090 capacity)
- With cache: 1 provider × 7GB = 7GB VRAM (75% savings)

**Cache Invalidation**:
- Provider config changes invalidate cache
- Provider cleanup invalidates cache
- System restart clears cache

### 8.4 Scalability Targets

**Local Inference (VibeVoice)**:
- Support 4 concurrent workers on RTX 5090
- Generate 200-500 chars/sec per worker
- Total throughput: 800-2000 chars/sec

**Cloud Providers (Future)**:
- Unlimited concurrent requests (rate limit permitting)
- Fallback to cloud during peak demand
- Hybrid local + cloud for cost optimization

---

## 9. Dependencies

### 9.1 Python Package Requirements

**New Dependencies**:
```txt
# Phase 3 additions
pydantic>=2.0.0         # For provider schemas (already in project)
aiohttp>=3.8.0          # For cloud provider HTTP clients (future)

# Optional (for future cloud providers)
elevenlabs>=0.2.0       # ElevenLabs SDK
openai>=1.0.0           # OpenAI SDK
azure-cognitiveservices-speech>=1.30.0  # Azure Speech SDK
```

**No New Dependencies Required for Phase 3**:
- VibeVoiceProvider uses existing VibeVoiceClient
- Pydantic already in project (from FastAPI)
- asyncpg already in project (database queries)

### 9.2 Infrastructure Dependencies

**Existing**:
- PostgreSQL 15+ (database with JSONB support)
- Docker and Docker Compose (containerization)
- FFmpeg (audio processing)

**Optional (for cloud providers)**:
- Outbound internet access for API calls
- DNS resolution for provider endpoints
- TLS/SSL for HTTPS connections

### 9.3 Database Migration Dependencies

**Requires**:
- Alembic migration from Phase 2 (`tts_phase2_quality`)
- PostgreSQL 15+ with JSONB type
- Existing `podcasts` table

**Backward Compatibility**:
- Migration applies defaults (tts_provider='vibevoice')
- Existing podcasts continue working without changes

---

## 10. Migration Strategy

### 10.1 Deployment Steps

**Step 1: Database Migration**
```bash
# Apply Phase 3 migration
cd backend
alembic upgrade head

# Verify migration
psql -d podforger -c "SELECT tts_provider, tts_model_version FROM podcasts LIMIT 5;"
```

**Step 2: Code Deployment**
```bash
# Deploy updated TTS service
cd tts_service
docker-compose build tts-worker
docker-compose up -d tts-worker

# Verify workers started
docker-compose ps tts-worker
```

**Step 3: Validation**
```bash
# Test existing podcast (should use VibeVoice)
pytest tests/integration/providers/test_provider_integration.py::test_provider_factory_podcast_integration

# Check worker logs
docker-compose logs tts-worker | grep "VibeVoiceProvider initialized"
```

**Step 4: Monitoring**
- Monitor worker VRAM usage (should be ~7GB, not 14GB)
- Monitor TTS job completion rate
- Check for provider initialization errors

### 10.2 Rollback Plan

**If Phase 3 Issues Occur**:

**Step 1: Database Rollback**
```bash
# Rollback migration
alembic downgrade -1

# Verify rollback
psql -d podforger -c "\d podcasts" | grep tts_provider
# Should return empty (columns removed)
```

**Step 2: Code Rollback**
```bash
# Revert to Phase 2 worker code
git checkout phase2-tag
docker-compose build tts-worker
docker-compose up -d tts-worker
```

**Step 3: Verification**
```bash
# Verify workers processing jobs
docker-compose logs tts-worker | grep "Job completed"
```

### 10.3 Data Migration

**No Data Migration Required**:
- New columns have default values
- Existing podcasts automatically get `tts_provider='vibevoice'`
- Empty `tts_provider_config={}` is valid

**Optional: Customize Existing Podcasts**:
```sql
-- Upgrade low-priority podcast to faster model
UPDATE podcasts
SET tts_model_version = '1.5b',
    tts_provider_config = '{"sample_rate": 16000}'::jsonb
WHERE podcast_id = 123;

-- Future: Migrate podcast to cloud provider
UPDATE podcasts
SET tts_provider = 'elevenlabs',
    tts_model_version = 'eleven_multilingual_v2',
    tts_provider_config = '{"stability": 0.75}'::jsonb
WHERE podcast_id = 456;
```

### 10.4 Testing in Staging

**Before Production Deployment**:

1. **Database Migration Test**:
   - Apply migration on staging database
   - Verify default values applied
   - Test rollback and re-apply

2. **Worker Compatibility Test**:
   - Deploy Phase 3 worker to staging
   - Process 10 jobs with existing podcasts
   - Verify no errors or performance regression

3. **Provider Factory Test**:
   - Create test podcast with custom config
   - Verify correct provider instantiated
   - Verify caching works (check VRAM usage)

4. **Backward Compatibility Test**:
   - Process jobs for podcasts created before Phase 3
   - Verify default provider used (vibevoice)
   - Verify audio quality unchanged

**Acceptance Criteria**:
- ✅ All existing podcasts continue working
- ✅ Worker VRAM usage reduced (14GB → 7GB)
- ✅ No increase in job failure rate
- ✅ Provider factory caching effective
- ✅ Migration rollback successful

---

## 11. Risk Assessment

### 11.1 Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Provider abstraction introduces bugs | Medium | High | Comprehensive unit/integration tests |
| Worker performance regression | Low | High | Benchmark before/after, rollback plan |
| Database migration failure | Low | Critical | Test in staging, backup before migration |
| Cache invalidation issues | Medium | Medium | Clear cache on config changes, logging |
| Future provider integration complexity | High | Low | Design-only in Phase 3, defer implementation |

### 11.2 Operational Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Increased complexity for developers | Medium | Medium | Comprehensive documentation, examples |
| Configuration errors by admins | Medium | Medium | Validation, sane defaults |
| Provider switching breaks existing jobs | Low | High | Jobs tied to podcast config at creation time |
| VRAM savings not realized | Low | High | Monitor VRAM usage, validate caching |

### 11.3 Business Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Over-engineering for future needs | High | Low | Minimal implementation (VibeVoice only) |
| Delayed Phase 3 delivery | Medium | Low | Clear scope, no cloud provider implementation |
| Cloud provider costs exceed budget | Low | Medium | Cost tracking, alerts, provider disable |

### 11.4 Risk Mitigation Actions

**Before Implementation**:
- Review provider interface design with team
- Validate backward compatibility strategy
- Agree on testing requirements (35+ tests)

**During Implementation**:
- TDD: Write tests before implementation
- Code reviews for all provider code
- Monitor VRAM usage during development

**After Deployment**:
- Monitor worker logs for provider initialization errors
- Track job failure rate (should not increase)
- Measure VRAM savings (target: 7GB vs 14GB)
- Set up alerts for provider errors

---

## 12. Success Criteria

### 12.1 Functional Requirements

**Must Have (P0)**:
- ✅ TTSProvider interface fully defined with all methods
- ✅ VibeVoiceProvider wraps existing client correctly
- ✅ Provider factory creates and caches providers
- ✅ Database migration adds provider columns
- ✅ Worker uses ProviderFactory transparently
- ✅ All existing podcasts continue working (vibevoice default)
- ✅ 35+ tests pass with 80%+ coverage

**Should Have (P1)**:
- ✅ Future provider designs documented (ElevenLabs, OpenAI, Azure)
- ✅ Provider capabilities system working
- ✅ Voice listing works via list_voices()
- ✅ Cost estimation works (0.0 for VibeVoice)

**Nice to Have (P2)**:
- Documentation with usage examples
- Admin UI for changing podcast provider (future)
- Provider performance benchmarks

### 12.2 Technical Acceptance Criteria

**Code Quality**:
- [ ] All code follows PEP 8 style guide
- [ ] Type hints on all public functions
- [ ] Docstrings in Google style
- [ ] No pylint errors or warnings

**Testing**:
- [ ] 30+ unit tests pass
- [ ] 5+ integration tests pass
- [ ] Overall coverage ≥ 80%
- [ ] No skipped or disabled tests

**Performance**:
- [ ] Worker VRAM usage ≤ 7GB (down from 14GB)
- [ ] Provider initialization ≤ 30 seconds
- [ ] Cache hit ratio ≥ 90% in production
- [ ] No performance regression vs Phase 2

**Documentation**:
- [ ] db_datamodel.md updated with new columns
- [ ] CLAUDE.md updated with provider architecture
- [ ] Code comments explain non-obvious logic
- [ ] Migration file has clear docstring

### 12.3 Business Acceptance Criteria

**Backward Compatibility**:
- [ ] All existing podcasts work without changes
- [ ] No increase in job failure rate
- [ ] Audio quality unchanged for VibeVoice podcasts

**Operational Readiness**:
- [ ] Migration tested in staging
- [ ] Rollback procedure documented and tested
- [ ] Monitoring dashboards updated
- [ ] Admin runbook updated

**Future Readiness**:
- [ ] Provider interface supports 4 planned providers
- [ ] Configuration system supports provider-specific settings
- [ ] Voice management ready for multi-provider

### 12.4 Validation Checklist

**Pre-Deployment Validation**:
```bash
# Run all tests
pytest tests/ -v --cov=tts_service --cov-report=term-missing

# Check coverage
# Expect: Overall ≥ 80%, providers/ ≥ 85%

# Test migration in staging
alembic upgrade head

# Verify defaults
psql -d podforger_staging -c "
    SELECT
        COUNT(*) as total,
        COUNT(*) FILTER (WHERE tts_provider = 'vibevoice') as vibevoice,
        COUNT(*) FILTER (WHERE tts_model_version = '7b') as model_7b
    FROM podcasts;
"
# Expect: total = vibevoice = model_7b

# Test worker with factory
docker-compose -f docker-compose.staging.yml up -d tts-worker
docker-compose -f docker-compose.staging.yml logs tts-worker | grep "VibeVoiceProvider initialized"
# Expect: Initialization log appears

# Check VRAM usage
nvidia-smi --query-gpu=memory.used --format=csv
# Expect: ~7GB (not 14GB)
```

**Post-Deployment Validation**:
```bash
# Monitor job completion rate
psql -d podforger -c "
    SELECT
        COUNT(*) FILTER (WHERE status = 'completed') as completed,
        COUNT(*) FILTER (WHERE status = 'failed') as failed,
        COUNT(*) as total
    FROM tts_jobs
    WHERE submitted_at > NOW() - INTERVAL '1 hour';
"
# Expect: failed rate < 5%

# Check provider cache hits
# (Add logging to ProviderFactory)
docker-compose logs tts-worker | grep "Provider cache hit"
# Expect: 90%+ cache hit ratio

# Monitor VRAM over time
watch -n 5 'nvidia-smi --query-gpu=memory.used --format=csv,noheader'
# Expect: Stable ~7GB (not fluctuating to 14GB)
```

---

## Appendix A: Provider Comparison Matrix

| Feature | VibeVoice | ElevenLabs | OpenAI TTS | Azure Speech |
|---------|-----------|------------|------------|--------------|
| **Deployment** | Local GPU | Cloud API | Cloud API | Cloud API |
| **Cost** | Free | $0.06-$0.15/1K | $0.015-$0.030/1K | $0.016/1M |
| **Languages** | English | 29+ | 57+ | 140+ |
| **Voices** | Custom (cloned) | 120+ premade | 6 built-in | 400+ neural |
| **Voice Cloning** | ✅ | ✅ | ❌ | ✅ (custom) |
| **Multi-Speaker** | ✅ | ✅ | ❌ | ✅ |
| **SSML** | ❌ | ❌ | ❌ | ✅ |
| **Emotion Control** | ❌ | ✅ | ❌ | ✅ |
| **Speed Control** | Limited | ✅ | ✅ | ✅ |
| **Streaming** | ❌ | ✅ | ✅ | ✅ |
| **Setup Complexity** | High | Low | Low | Medium |
| **Latency** | Low | Medium | Medium | Medium |
| **Quality** | High | Very High | High | High |

**Use Case Recommendations**:
- **VibeVoice**: English podcasts, unlimited free generation, GPU available
- **ElevenLabs**: Multilingual, high quality, voice cloning needed
- **OpenAI TTS**: Simple setup, good quality, low cost
- **Azure Speech**: Enterprise features, SSML control, many languages

---

## Appendix B: Configuration Examples

### B.1 VibeVoice Configurations

**High Quality (7b model)**:
```json
{
    "tts_provider": "vibevoice",
    "tts_model_version": "7b",
    "tts_provider_config": {
        "device": "cuda",
        "sample_rate": 24000,
        "max_text_length": 5000
    }
}
```

**Fast Generation (1.5b model)**:
```json
{
    "tts_provider": "vibevoice",
    "tts_model_version": "1.5b",
    "tts_provider_config": {
        "device": "cuda",
        "sample_rate": 16000,
        "max_text_length": 5000
    }
}
```

### B.2 ElevenLabs Configurations (Future)

**Standard Quality**:
```json
{
    "tts_provider": "elevenlabs",
    "tts_model_version": "eleven_multilingual_v2",
    "tts_provider_config": {
        "stability": 0.75,
        "similarity_boost": 0.85,
        "style": 0.5
    }
}
```

**High Quality, Slower**:
```json
{
    "tts_provider": "elevenlabs",
    "tts_model_version": "eleven_multilingual_v2",
    "tts_provider_config": {
        "stability": 0.9,
        "similarity_boost": 0.95,
        "style": 0.3,
        "use_speaker_boost": true
    }
}
```

### B.3 OpenAI TTS Configurations (Future)

**Standard Quality**:
```json
{
    "tts_provider": "openai",
    "tts_model_version": "tts-1",
    "tts_provider_config": {
        "voice": "nova",
        "speed": 1.0,
        "response_format": "wav"
    }
}
```

**HD Quality**:
```json
{
    "tts_provider": "openai",
    "tts_model_version": "tts-1-hd",
    "tts_provider_config": {
        "voice": "alloy",
        "speed": 1.1,
        "response_format": "wav"
    }
}
```

### B.4 Azure Speech Configurations (Future)

**English Neural Voice**:
```json
{
    "tts_provider": "azure",
    "tts_model_version": "neural",
    "tts_provider_config": {
        "voice_name": "en-US-JennyNeural",
        "style": "cheerful",
        "rate": "1.0",
        "pitch": "0%"
    }
}
```

**Multilingual Custom Voice**:
```json
{
    "tts_provider": "azure",
    "tts_model_version": "custom_neural",
    "tts_provider_config": {
        "endpoint_id": "your-custom-endpoint",
        "deployment_id": "your-deployment",
        "style": "neutral"
    }
}
```

---

## Appendix C: Future Implementation Roadmap

### C.1 Phase 3.5: ElevenLabs Provider (Future)

**Estimated Effort**: 1-2 weeks

**Tasks**:
- Implement ElevenLabsProvider class
- Integrate elevenlabs SDK
- Voice management (list, clone)
- API key management (environment)
- Cost tracking and quota management
- Rate limiting (30 req/min)
- Testing (20+ tests)

**Database Changes**:
```sql
-- Track cloud provider usage
CREATE TABLE tts_provider_usage (
    usage_id SERIAL PRIMARY KEY,
    provider VARCHAR(50) NOT NULL,
    podcast_id INTEGER REFERENCES podcasts(podcast_id),
    characters_processed INTEGER NOT NULL,
    cost_usd DECIMAL(10, 4) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_provider_usage_date ON tts_provider_usage(provider, created_at);
```

### C.2 Phase 3.6: OpenAI TTS Provider (Future)

**Estimated Effort**: 1 week

**Tasks**:
- Implement OpenAITTSProvider class
- Integrate openai SDK
- 6 built-in voices support
- Speed control implementation
- Testing (15+ tests)

**Challenges**:
- No progress callbacks (API limitation)
- Limited voice customization
- Single-speaker only

### C.3 Phase 3.7: Azure Speech Provider (Future)

**Estimated Effort**: 2 weeks

**Tasks**:
- Implement AzureSpeechProvider class
- Integrate azure-cognitiveservices-speech SDK
- SSML support for advanced control
- Custom neural voice support
- 140+ language support
- Testing (25+ tests)

**Advantages**:
- Most languages supported
- Enterprise features (SSML, custom voices)
- High reliability (Microsoft infrastructure)

---

**Document Status**: Ready for Review
**Next Step**: Implementation in TDD workflow following Phase 3 specifications
