"""
Unit tests for VibeVoice Client.

These tests define the expected behavior of the VibeVoice TTS client.
Following TDD: Write tests FIRST, then implement to make them pass.

IMPORTANT: These are UNIT tests - NO file I/O, only mocked operations.
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch, MagicMock
import torch
from tests.utils.mocks import create_mock_torch_audio, create_mock_audio_file_data

from tts_service.core.vibevoice_client import VibeVoiceClient


# Mock VibeVoice modules since they may not be installed
@pytest.fixture(autouse=True)
def mock_vibevoice_imports(monkeypatch):
    """Mock VibeVoice SDK imports for testing."""
    # Create mock modules
    mock_inference = MagicMock()
    mock_processor = MagicMock()

    # Mock the VibeVoice classes
    mock_model_class = MagicMock()
    mock_processor_class = MagicMock()

    mock_inference.VibeVoiceForConditionalGenerationInference = mock_model_class
    mock_processor.VibeVoiceProcessor = mock_processor_class

    # Patch the imports
    monkeypatch.setitem(__import__('sys').modules, 'vibevoice', MagicMock())
    monkeypatch.setitem(__import__('sys').modules, 'vibevoice.modular', MagicMock())
    monkeypatch.setitem(__import__('sys').modules, 'vibevoice.modular.modeling_vibevoice_inference', mock_inference)
    monkeypatch.setitem(__import__('sys').modules, 'vibevoice.processor', MagicMock())
    monkeypatch.setitem(__import__('sys').modules, 'vibevoice.processor.vibevoice_processor', mock_processor)

    # Make VIBEVOICE_AVAILABLE = True for tests
    import tts_service.core.vibevoice_client as vv_module
    vv_module.VIBEVOICE_AVAILABLE = True

    return mock_model_class, mock_processor_class


@pytest.mark.unit
class TestVibeVoiceClient:
    """Test suite for VibeVoiceClient"""

    @pytest.mark.asyncio
    async def test_initialize_loads_model_and_voices(self, mock_vibevoice_model, mock_vibevoice_processor, mock_vibevoice_imports):
        """Should load model and scan voice files on initialization"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        # Mock Path.glob to return voice files WITHOUT creating real files
        mock_voices = [
            MagicMock(name="en-Alice_woman.wav", stem="en-Alice_woman"),
            MagicMock(name="en-Carter_man.wav", stem="en-Carter_man"),
        ]

        with patch('pathlib.Path.glob', return_value=mock_voices):
            client = VibeVoiceClient(
                models_dir="/mock/models",
                voices_dir="/mock/voices"
            )

            # Act
            await client.initialize()

        # Assert
        assert client.is_initialized is True
        assert len(client.available_voices) == 2
        assert "en-Alice_woman" in client.available_voices
        assert "en-Carter_man" in client.available_voices
        mock_model_class.from_pretrained.assert_called_once()
        mock_processor_class.from_pretrained.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_creates_audio_file(self, mock_vibevoice_model, mock_vibevoice_processor,
                                               mock_vibevoice_imports, sample_script):
        """Should generate audio file from multi-speaker script"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        # Mock audio generation
        fake_audio = create_mock_torch_audio(duration_seconds=3.0)
        mock_outputs = MagicMock()
        mock_outputs.speech_outputs = [fake_audio]
        mock_vibevoice_model.generate.return_value = mock_outputs

        # Mock voice file existence WITHOUT creating real files
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                with patch('soundfile.write') as mock_sf_write:
                    client = VibeVoiceClient(
                        models_dir="/mock/models",
                        voices_dir="/mock/voices"
                    )
                    await client.initialize()

                    # Act
                    audio_path, metadata = await client.generate(
                        script=sample_script,
                        voice_files=["voice1", "voice2"],
                        num_speakers=2,
                        output_dir="/mock/output"
                    )

        # Assert
        assert audio_path is not None
        assert audio_path.endswith(".wav")
        assert metadata["duration"] > 0
        assert metadata["num_speakers"] == 2
        assert metadata["sample_rate"] == 24000
        mock_sf_write.assert_called_once()  # Verify write was called

    @pytest.mark.asyncio
    async def test_generate_multi_speaker_script(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                 mock_vibevoice_imports):
        """Should handle multi-speaker script with correct speaker assignments"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        fake_audio = create_mock_torch_audio(duration_seconds=2.0)
        mock_outputs = MagicMock()
        mock_outputs.speech_outputs = [fake_audio]
        mock_vibevoice_model.generate.return_value = mock_outputs

        multi_speaker_script = """Speaker 0: Hello, I'm Alice.
Speaker 1: Hi Alice, I'm Bob.
Speaker 2: And I'm Carol!"""

        # Mock without real files
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                with patch('soundfile.write'):
                    client = VibeVoiceClient("/mock/models", "/mock/voices")
                    await client.initialize()

                    # Act
                    audio_path, metadata = await client.generate(
                        script=multi_speaker_script,
                        voice_files=["alice", "bob", "carol"],
                        num_speakers=3,
                        output_dir="/mock/output"
                    )

        # Assert
        assert audio_path is not None
        assert metadata["num_speakers"] == 3
        assert metadata["duration"] > 0

    @pytest.mark.asyncio
    async def test_generate_validates_empty_script(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                   mock_vibevoice_imports):
        """Should raise ValueError for empty script"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act & Assert
                with pytest.raises(ValueError, match="Script cannot be empty"):
                    await client.generate(
                        script="",
                        voice_files=["voice1"],
                        num_speakers=1,
                        output_dir="/mock/output"
                    )

    @pytest.mark.asyncio
    async def test_generate_validates_voice_file_count(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                       mock_vibevoice_imports):
        """Should raise ValueError when voice_files don't match num_speakers"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act & Assert
                with pytest.raises(ValueError, match="must match"):
                    await client.generate(
                        script="Speaker 0: Hello",
                        voice_files=["voice1"],
                        num_speakers=2,  # Mismatch!
                        output_dir="/mock/output"
                    )

    @pytest.mark.asyncio
    async def test_generate_validates_cfg_scale_range(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                      mock_vibevoice_imports):
        """Should raise ValueError for cfg_scale outside valid range"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act & Assert
                with pytest.raises(ValueError, match="cfg_scale must be between"):
                    await client.generate(
                        script="Speaker 0: Hello",
                        voice_files=["voice1"],
                        num_speakers=1,
                        cfg_scale=3.0,  # Out of range!
                        output_dir="/mock/output"
                    )

    @pytest.mark.asyncio
    async def test_generate_validates_missing_voice_file(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                         mock_vibevoice_imports):
        """Should raise ValueError when voice file doesn't exist"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        # Mock that voice file doesn't exist
        with patch('pathlib.Path.exists', return_value=False):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act & Assert
                with pytest.raises(ValueError, match="not found"):
                    await client.generate(
                        script="Speaker 0: Hello",
                        voice_files=["nonexistent"],  # Doesn't exist!
                        num_speakers=1,
                        output_dir="/mock/output"
                    )

    @pytest.mark.asyncio
    async def test_cleanup_releases_gpu_memory(self, mock_vibevoice_model, mock_vibevoice_processor,
                                               mock_vibevoice_imports):
        """Should release GPU memory on cleanup"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act
                await client.cleanup()

        # Assert
        assert client.model is None
        assert client.processor is None

    @pytest.mark.asyncio
    async def test_generate_handles_model_error(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                mock_vibevoice_imports):
        """Should handle errors from model generation"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        # Make model.generate raise an error
        mock_vibevoice_model.generate.side_effect = RuntimeError("CUDA out of memory")

        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.glob', return_value=[]):
                client = VibeVoiceClient("/mock/models", "/mock/voices")
                await client.initialize()

                # Act & Assert
                with pytest.raises(RuntimeError, match="CUDA"):
                    await client.generate(
                        script="Speaker 0: Test",
                        voice_files=["voice1"],
                        num_speakers=1,
                        output_dir="/mock/output"
                    )

    @pytest.mark.asyncio
    async def test_initialize_without_voices_directory(self, mock_vibevoice_model, mock_vibevoice_processor,
                                                       mock_vibevoice_imports):
        """Should handle missing voices directory gracefully"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        mock_model_class.from_pretrained.return_value = mock_vibevoice_model
        mock_processor_class.from_pretrained.return_value = mock_vibevoice_processor

        with patch('pathlib.Path.exists', return_value=False):
            client = VibeVoiceClient("/mock/models", "/nonexistent/voices")

            # Act & Assert
            with pytest.raises(ValueError, match="Voices directory"):
                await client.initialize()
