"""
Unit tests for TTS Provider Base Classes (DD-F007 Phase 3)

Tests the abstract base class and data structures used by all TTS providers.
Achieves 80%+ coverage with comprehensive edge case testing.
"""

import pytest
from typing import Optional, Callable
from unittest.mock import AsyncMock

from app.services.tts_providers.base import (
    TTSProviderError,
    TTSJobResult,
    TTSProvider,
)


# ============================================================================
# TTSJobResult Dataclass Tests
# ============================================================================


class TestTTSJobResult:
    """Test suite for TTSJobResult dataclass"""

    def test_create_result_with_required_fields(self):
        """Should create TTSJobResult with only required fields"""
        # Arrange & Act
        result = TTSJobResult(
            audio_data=b"fake_audio_data",
            duration_seconds=10.5,
            file_size_bytes=1024,
        )

        # Assert
        assert result.audio_data == b"fake_audio_data"
        assert result.duration_seconds == 10.5
        assert result.file_size_bytes == 1024
        assert result.provider_metadata is None

    def test_create_result_with_all_fields(self):
        """Should create TTSJobResult with all fields including metadata"""
        # Arrange & Act
        metadata = {"model": "vibevoice-7b", "language": "en"}
        result = TTSJobResult(
            audio_data=b"fake_audio_data",
            duration_seconds=15.7,
            file_size_bytes=2048,
            provider_metadata=metadata,
        )

        # Assert
        assert result.audio_data == b"fake_audio_data"
        assert result.duration_seconds == 15.7
        assert result.file_size_bytes == 2048
        assert result.provider_metadata == metadata
        assert result.provider_metadata["model"] == "vibevoice-7b"

    def test_create_result_with_empty_audio_data(self):
        """Should create TTSJobResult with empty audio data (edge case)"""
        # Arrange & Act
        result = TTSJobResult(
            audio_data=b"",
            duration_seconds=0.0,
            file_size_bytes=0,
        )

        # Assert
        assert result.audio_data == b""
        assert result.duration_seconds == 0.0
        assert result.file_size_bytes == 0

    def test_create_result_with_large_audio_data(self):
        """Should create TTSJobResult with large audio data"""
        # Arrange
        large_audio = b"x" * 10_000_000  # 10 MB

        # Act
        result = TTSJobResult(
            audio_data=large_audio,
            duration_seconds=600.0,  # 10 minutes
            file_size_bytes=10_000_000,
        )

        # Assert
        assert len(result.audio_data) == 10_000_000
        assert result.duration_seconds == 600.0
        assert result.file_size_bytes == 10_000_000

    def test_result_metadata_can_be_none(self):
        """Should allow provider_metadata to be None"""
        # Arrange & Act
        result = TTSJobResult(
            audio_data=b"test",
            duration_seconds=5.0,
            file_size_bytes=100,
            provider_metadata=None,
        )

        # Assert
        assert result.provider_metadata is None

    def test_result_metadata_can_be_complex_dict(self):
        """Should support complex nested metadata structures"""
        # Arrange
        complex_metadata = {
            "provider": "vibevoice",
            "model": "vibevoice-7b",
            "processing_time_ms": 1500,
            "voice_stats": {
                "speaker_1": {"similarity": 0.95},
                "speaker_2": {"similarity": 0.88},
            },
            "warnings": ["voice_file_quality_low"],
        }

        # Act
        result = TTSJobResult(
            audio_data=b"audio",
            duration_seconds=30.0,
            file_size_bytes=5000,
            provider_metadata=complex_metadata,
        )

        # Assert
        assert result.provider_metadata["provider"] == "vibevoice"
        assert result.provider_metadata["voice_stats"]["speaker_1"]["similarity"] == 0.95
        assert len(result.provider_metadata["warnings"]) == 1


# ============================================================================
# TTSProviderError Exception Tests
# ============================================================================


class TestTTSProviderError:
    """Test suite for TTSProviderError exception"""

    def test_raise_provider_error_with_message(self):
        """Should raise TTSProviderError with custom message"""
        # Arrange
        error_msg = "Failed to connect to TTS API"

        # Act & Assert
        with pytest.raises(TTSProviderError, match=error_msg):
            raise TTSProviderError(error_msg)

    def test_provider_error_is_exception_subclass(self):
        """Should be a subclass of Exception"""
        # Arrange & Act
        error = TTSProviderError("test")

        # Assert
        assert isinstance(error, Exception)
        assert isinstance(error, TTSProviderError)

    def test_provider_error_with_empty_message(self):
        """Should raise TTSProviderError with empty message"""
        # Act & Assert
        with pytest.raises(TTSProviderError):
            raise TTSProviderError("")

    def test_provider_error_preserves_message(self):
        """Should preserve error message for later inspection"""
        # Arrange
        error_msg = "Audio validation failed: duration mismatch"

        # Act
        try:
            raise TTSProviderError(error_msg)
        except TTSProviderError as e:
            # Assert
            assert str(e) == error_msg

    def test_provider_error_can_be_caught_as_exception(self):
        """Should be catchable as generic Exception"""
        # Arrange
        caught = False

        # Act
        try:
            raise TTSProviderError("Test error")
        except Exception:
            caught = True

        # Assert
        assert caught is True


# ============================================================================
# Concrete Test Implementation of TTSProvider
# ============================================================================


class MockTTSProvider(TTSProvider):
    """
    Concrete implementation of TTSProvider for testing.

    Implements all abstract methods with simple mock behavior.
    """

    def __init__(self, config: dict, max_speakers: int = 4):
        """Initialize with optional custom max_speakers for testing"""
        super().__init__(config)
        self._max_speakers = max_speakers

    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> TTSJobResult:
        """Mock implementation that returns fake audio data"""
        self._validate_inputs(text, voice_files, num_speakers)

        # Simulate progress callback
        if progress_callback:
            progress_callback(50)
            progress_callback(100)

        return TTSJobResult(
            audio_data=b"mock_audio_data",
            duration_seconds=10.0,
            file_size_bytes=len(b"mock_audio_data"),
            provider_metadata={"language": language, "speakers": num_speakers},
        )

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: Optional[float] = None,
    ) -> bool:
        """Mock implementation that validates non-empty audio"""
        if not audio_data:
            return False
        if expected_duration_seconds is not None and expected_duration_seconds <= 0:
            return False
        return True

    async def get_provider_info(self) -> dict:
        """Mock implementation returning fake provider info"""
        return {
            "name": "mock",
            "version": "1.0.0",
            "max_speakers": self.max_speakers_supported,
            "supported_languages": ["en", "es", "fr"],
            "features": ["multi_speaker", "voice_cloning"],
        }

    @property
    def provider_name(self) -> str:
        """Return mock provider name"""
        return "mock"

    @property
    def max_speakers_supported(self) -> int:
        """Return configured max speakers"""
        return self._max_speakers


# ============================================================================
# TTSProvider Base Class Tests
# ============================================================================


class TestTTSProvider:
    """Test suite for TTSProvider abstract base class"""

    def test_init_stores_config(self):
        """Should store configuration in __init__"""
        # Arrange
        config = {"api_key": "test123", "endpoint": "http://localhost:5055"}

        # Act
        provider = MockTTSProvider(config)

        # Assert
        assert provider.config == config
        assert provider.config["api_key"] == "test123"

    def test_init_with_empty_config(self):
        """Should accept empty configuration dict"""
        # Arrange & Act
        provider = MockTTSProvider({})

        # Assert
        assert provider.config == {}

    def test_default_max_speakers_supported(self):
        """Should return 4 as default max speakers"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        assert provider.max_speakers_supported == 4

    def test_custom_max_speakers_supported(self):
        """Should support custom max_speakers override"""
        # Arrange
        provider = MockTTSProvider({}, max_speakers=8)

        # Act & Assert
        assert provider.max_speakers_supported == 8

    @pytest.mark.asyncio
    async def test_generate_audio_with_valid_inputs(self):
        """Should generate audio with valid inputs"""
        # Arrange
        provider = MockTTSProvider({"test": "config"})

        # Act
        result = await provider.generate_audio(
            text="Hello world",
            voice_files=["voice1.wav"],
            language="en",
            num_speakers=1,
        )

        # Assert
        assert isinstance(result, TTSJobResult)
        assert result.audio_data == b"mock_audio_data"
        assert result.duration_seconds == 10.0
        assert result.provider_metadata["language"] == "en"

    @pytest.mark.asyncio
    async def test_generate_audio_with_progress_callback(self):
        """Should call progress callback during generation"""
        # Arrange
        provider = MockTTSProvider({})
        progress_values = []

        def callback(progress: int):
            progress_values.append(progress)

        # Act
        await provider.generate_audio(
            text="Test",
            voice_files=["voice1.wav"],
            progress_callback=callback,
        )

        # Assert
        assert 50 in progress_values
        assert 100 in progress_values

    @pytest.mark.asyncio
    async def test_validate_audio_with_valid_data(self):
        """Should return True for valid audio data"""
        # Arrange
        provider = MockTTSProvider({})

        # Act
        is_valid = await provider.validate_audio(
            audio_data=b"valid_audio_data",
            expected_duration_seconds=10.0,
        )

        # Assert
        assert is_valid is True

    @pytest.mark.asyncio
    async def test_validate_audio_with_empty_data(self):
        """Should return False for empty audio data"""
        # Arrange
        provider = MockTTSProvider({})

        # Act
        is_valid = await provider.validate_audio(audio_data=b"")

        # Assert
        assert is_valid is False

    @pytest.mark.asyncio
    async def test_get_provider_info_returns_dict(self):
        """Should return provider information dictionary"""
        # Arrange
        provider = MockTTSProvider({})

        # Act
        info = await provider.get_provider_info()

        # Assert
        assert isinstance(info, dict)
        assert info["name"] == "mock"
        assert info["max_speakers"] == 4
        assert "en" in info["supported_languages"]

    def test_provider_name_property(self):
        """Should return provider name"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        assert provider.provider_name == "mock"


# ============================================================================
# _validate_inputs() Method Tests (Comprehensive Edge Cases)
# ============================================================================


class TestValidateInputs:
    """Test suite for _validate_inputs() method with comprehensive coverage"""

    def test_validate_with_all_valid_inputs(self):
        """Should pass validation with all valid inputs"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

    def test_validate_with_multiple_speakers(self):
        """Should pass validation with multiple speakers and voice files"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Multi-speaker podcast",
            voice_files=["voice1.wav", "voice2.wav", "voice3.wav"],
            num_speakers=3,
        )

    def test_validate_fails_with_empty_text(self):
        """Should raise ValueError for empty text"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(ValueError, match="Text cannot be empty"):
            provider._validate_inputs(
                text="",
                voice_files=["voice1.wav"],
                num_speakers=1,
            )

    def test_validate_fails_with_whitespace_only_text(self):
        """Should raise ValueError for whitespace-only text"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(ValueError, match="Text cannot be empty"):
            provider._validate_inputs(
                text="   \n\t  ",
                voice_files=["voice1.wav"],
                num_speakers=1,
            )

    def test_validate_fails_with_empty_voice_files(self):
        """Should raise ValueError for empty voice files list"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(ValueError, match="At least one voice file required"):
            provider._validate_inputs(
                text="Hello",
                voice_files=[],
                num_speakers=1,
            )

    def test_validate_fails_with_num_speakers_zero(self):
        """Should raise ValueError for num_speakers = 0"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(ValueError, match="num_speakers must be >= 1"):
            provider._validate_inputs(
                text="Hello",
                voice_files=["voice1.wav"],
                num_speakers=0,
            )

    def test_validate_fails_with_negative_num_speakers(self):
        """Should raise ValueError for negative num_speakers"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(ValueError, match="num_speakers must be >= 1"):
            provider._validate_inputs(
                text="Hello",
                voice_files=["voice1.wav"],
                num_speakers=-1,
            )

    def test_validate_fails_when_exceeds_max_speakers(self):
        """Should raise ValueError when num_speakers exceeds max_speakers_supported"""
        # Arrange
        provider = MockTTSProvider({})  # Default max is 4

        # Act & Assert
        with pytest.raises(
            ValueError,
            match=r"num_speakers \(5\) exceeds max supported \(4\)"
        ):
            provider._validate_inputs(
                text="Too many speakers",
                voice_files=["v1.wav", "v2.wav", "v3.wav", "v4.wav", "v5.wav"],
                num_speakers=5,
            )

    def test_validate_fails_with_insufficient_voice_files(self):
        """Should raise ValueError when voice_files < num_speakers"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert
        with pytest.raises(
            ValueError,
            match=r"Need at least 3 voice files for 3 speakers, got 2"
        ):
            provider._validate_inputs(
                text="Three speakers",
                voice_files=["voice1.wav", "voice2.wav"],
                num_speakers=3,
            )

    def test_validate_passes_with_exact_voice_files(self):
        """Should pass when voice_files exactly matches num_speakers"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Two speakers",
            voice_files=["voice1.wav", "voice2.wav"],
            num_speakers=2,
        )

    def test_validate_passes_with_extra_voice_files(self):
        """Should pass when voice_files > num_speakers (extras ignored)"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Two speakers",
            voice_files=["v1.wav", "v2.wav", "v3.wav", "v4.wav"],
            num_speakers=2,
        )

    def test_validate_with_max_speakers_at_limit(self):
        """Should pass when num_speakers equals max_speakers_supported"""
        # Arrange
        provider = MockTTSProvider({})  # Default max is 4

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Four speakers at limit",
            voice_files=["v1.wav", "v2.wav", "v3.wav", "v4.wav"],
            num_speakers=4,
        )

    def test_validate_with_custom_max_speakers(self):
        """Should respect custom max_speakers_supported value"""
        # Arrange
        provider = MockTTSProvider({}, max_speakers=8)

        # Act & Assert (should not raise for 8 speakers)
        provider._validate_inputs(
            text="Eight speakers",
            voice_files=["v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8"],
            num_speakers=8,
        )

    def test_validate_fails_with_custom_max_speakers_exceeded(self):
        """Should fail when exceeding custom max_speakers"""
        # Arrange
        provider = MockTTSProvider({}, max_speakers=2)

        # Act & Assert
        with pytest.raises(
            ValueError,
            match=r"num_speakers \(3\) exceeds max supported \(2\)"
        ):
            provider._validate_inputs(
                text="Three speakers",
                voice_files=["v1", "v2", "v3"],
                num_speakers=3,
            )

    def test_validate_with_long_text(self):
        """Should pass validation with very long text"""
        # Arrange
        provider = MockTTSProvider({})
        long_text = "This is a very long podcast script. " * 1000

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text=long_text,
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

    def test_validate_with_unicode_text(self):
        """Should pass validation with Unicode characters"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Hello 世界 مرحبا мир",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

    def test_validate_with_special_characters_text(self):
        """Should pass validation with special characters"""
        # Arrange
        provider = MockTTSProvider({})

        # Act & Assert (should not raise)
        provider._validate_inputs(
            text="Special chars: !@#$%^&*()_+-=[]{}|;:',.<>?/`~",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )


# ============================================================================
# Abstract Method Enforcement Tests
# ============================================================================


class TestAbstractMethodEnforcement:
    """Test that abstract methods must be implemented"""

    def test_cannot_instantiate_abstract_base_class(self):
        """Should raise TypeError when trying to instantiate TTSProvider directly"""
        # Act & Assert
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            TTSProvider({})  # Should fail - abstract class

    def test_missing_generate_audio_raises_error(self):
        """Should raise TypeError if generate_audio is not implemented"""

        # Arrange
        class IncompleteProvider(TTSProvider):
            async def validate_audio(self, audio_data: bytes, expected_duration_seconds: Optional[float] = None) -> bool:
                return True

            async def get_provider_info(self) -> dict:
                return {}

            @property
            def provider_name(self) -> str:
                return "incomplete"

        # Act & Assert
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteProvider({})

    def test_missing_validate_audio_raises_error(self):
        """Should raise TypeError if validate_audio is not implemented"""

        # Arrange
        class IncompleteProvider(TTSProvider):
            async def generate_audio(
                self,
                text: str,
                voice_files: list[str],
                language: str = "en",
                num_speakers: int = 1,
                progress_callback: Optional[Callable[[int], None]] = None,
            ) -> TTSJobResult:
                return TTSJobResult(b"", 0.0, 0)

            async def get_provider_info(self) -> dict:
                return {}

            @property
            def provider_name(self) -> str:
                return "incomplete"

        # Act & Assert
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteProvider({})

    def test_missing_get_provider_info_raises_error(self):
        """Should raise TypeError if get_provider_info is not implemented"""

        # Arrange
        class IncompleteProvider(TTSProvider):
            async def generate_audio(
                self,
                text: str,
                voice_files: list[str],
                language: str = "en",
                num_speakers: int = 1,
                progress_callback: Optional[Callable[[int], None]] = None,
            ) -> TTSJobResult:
                return TTSJobResult(b"", 0.0, 0)

            async def validate_audio(self, audio_data: bytes, expected_duration_seconds: Optional[float] = None) -> bool:
                return True

            @property
            def provider_name(self) -> str:
                return "incomplete"

        # Act & Assert
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteProvider({})

    def test_missing_provider_name_raises_error(self):
        """Should raise TypeError if provider_name property is not implemented"""

        # Arrange
        class IncompleteProvider(TTSProvider):
            async def generate_audio(
                self,
                text: str,
                voice_files: list[str],
                language: str = "en",
                num_speakers: int = 1,
                progress_callback: Optional[Callable[[int], None]] = None,
            ) -> TTSJobResult:
                return TTSJobResult(b"", 0.0, 0)

            async def validate_audio(self, audio_data: bytes, expected_duration_seconds: Optional[float] = None) -> bool:
                return True

            async def get_provider_info(self) -> dict:
                return {}

        # Act & Assert
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteProvider({})

    def test_complete_implementation_can_be_instantiated(self):
        """Should successfully instantiate provider with all methods implemented"""
        # Arrange & Act
        provider = MockTTSProvider({"test": "config"})

        # Assert
        assert provider is not None
        assert isinstance(provider, TTSProvider)
        assert provider.provider_name == "mock"
