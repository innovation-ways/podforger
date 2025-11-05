"""
Unit tests for VibeVoice Client.

These tests define the expected behavior of the VibeVoice TTS client.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch, MagicMock
import torch
import numpy as np
import soundfile as sf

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


def create_dummy_audio_file(path: Path, duration_seconds: float = 1.0, sample_rate: int = 24000):
    """Create a dummy audio file for testing."""
    num_samples = int(duration_seconds * sample_rate)
    audio_data = np.random.randn(num_samples).astype(np.float32) * 0.1
    sf.write(str(path), audio_data, sample_rate)


class TestVibeVoiceClient:
    """Test suite for VibeVoiceClient"""

    @pytest.mark.asyncio
    async def test_initialize_loads_model_and_voices(self, tmp_models_dir, tmp_voices_dir, mock_vibevoice_imports):
        """Should load model and scan voice files on initialization"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports

        # Create dummy voice audio files (not .npy)
        create_dummy_audio_file(tmp_voices_dir / "en-Alice_woman.wav")
        create_dummy_audio_file(tmp_voices_dir / "en-Carter_man.wav")

        # Mock the model and processor
        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(
            models_dir=str(tmp_models_dir),
            voices_dir=str(tmp_voices_dir)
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
    async def test_generate_creates_audio_file(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, sample_script, mock_vibevoice_imports):
        """Should generate audio file from multi-speaker script"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports

        # Create dummy voice files
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav", duration_seconds=2.0)
        create_dummy_audio_file(tmp_voices_dir / "voice2.wav", duration_seconds=2.0)

        # Mock the model to return fake audio
        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None

        # Mock generate method to return fake audio
        fake_audio = torch.randn(1, 24000 * 3)  # 3 seconds of audio
        mock_outputs = MagicMock()
        mock_outputs.speech_outputs = [fake_audio]
        mock_model.generate.return_value = mock_outputs
        mock_model_class.from_pretrained.return_value = mock_model

        # Mock processor
        mock_processor = MagicMock()
        mock_processor_result = {
            'input_ids': torch.tensor([[1, 2, 3]]),
            'attention_mask': torch.tensor([[1, 1, 1]]),
        }
        mock_processor.return_value = mock_processor_result
        mock_processor.tokenizer = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(
            models_dir=str(tmp_models_dir),
            voices_dir=str(tmp_voices_dir)
        )
        await client.initialize()

        # Act
        audio_path, metadata = await client.generate(
            script=sample_script,
            voice_files=["voice1", "voice2"],
            num_speakers=2,
            output_dir=str(tmp_audio_dir)
        )

        # Assert
        assert Path(audio_path).exists()
        assert Path(audio_path).suffix == ".wav"
        assert Path(audio_path).stat().st_size > 0  # File has content
        assert metadata["duration"] > 0
        assert metadata["num_speakers"] == 2
        assert metadata["sample_rate"] == 24000

    @pytest.mark.asyncio
    async def test_generate_multi_speaker_script(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, mock_vibevoice_imports):
        """Should handle multi-speaker script with correct speaker assignments"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports

        create_dummy_audio_file(tmp_voices_dir / "alice.wav")
        create_dummy_audio_file(tmp_voices_dir / "bob.wav")
        create_dummy_audio_file(tmp_voices_dir / "carol.wav")

        # Mock model and processor
        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        fake_audio = torch.randn(1, 24000 * 2)
        mock_outputs = MagicMock()
        mock_outputs.speech_outputs = [fake_audio]
        mock_model.generate.return_value = mock_outputs
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor.return_value = {'input_ids': torch.tensor([[1]]), 'attention_mask': torch.tensor([[1]])}
        mock_processor.tokenizer = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        multi_speaker_script = """Speaker 0: Hello, I'm Alice.
Speaker 1: Hi Alice, I'm Bob.
Speaker 2: And I'm Carol!"""

        # Act
        audio_path, metadata = await client.generate(
            script=multi_speaker_script,
            voice_files=["alice", "bob", "carol"],
            num_speakers=3,
            output_dir=str(tmp_audio_dir)
        )

        # Assert
        assert Path(audio_path).exists()
        assert metadata["num_speakers"] == 3
        assert metadata["duration"] > 0

    @pytest.mark.asyncio
    async def test_generate_validates_empty_script(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, mock_vibevoice_imports):
        """Should raise ValueError for empty script"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav")

        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        # Act & Assert
        with pytest.raises(ValueError, match="Script cannot be empty"):
            await client.generate(
                script="",
                voice_files=["voice1"],
                num_speakers=1,
                output_dir=str(tmp_audio_dir)
            )

    @pytest.mark.asyncio
    async def test_generate_validates_voice_file_count(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, mock_vibevoice_imports):
        """Should raise ValueError when voice_files don't match num_speakers"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav")

        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        # Act & Assert
        with pytest.raises(ValueError, match="must match"):
            await client.generate(
                script="Speaker 0: Hello",
                voice_files=["voice1"],
                num_speakers=2,  # Mismatch!
                output_dir=str(tmp_audio_dir)
            )

    @pytest.mark.asyncio
    async def test_generate_validates_cfg_scale_range(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, mock_vibevoice_imports):
        """Should raise ValueError for cfg_scale outside valid range"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav")

        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        # Act & Assert
        with pytest.raises(ValueError, match="cfg_scale must be between"):
            await client.generate(
                script="Speaker 0: Hello",
                voice_files=["voice1"],
                num_speakers=1,
                cfg_scale=3.0,  # Out of range!
                output_dir=str(tmp_audio_dir)
            )

    @pytest.mark.asyncio
    async def test_generate_validates_missing_voice_file(self, tmp_models_dir, tmp_voices_dir, tmp_audio_dir, mock_vibevoice_imports):
        """Should raise ValueError when voice file doesn't exist"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav")

        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        # Act & Assert
        with pytest.raises(ValueError, match="not found"):
            await client.generate(
                script="Speaker 0: Hello",
                voice_files=["nonexistent"],  # Doesn't exist!
                num_speakers=1,
                output_dir=str(tmp_audio_dir)
            )

    @pytest.mark.asyncio
    async def test_cleanup_releases_gpu_memory(self, tmp_models_dir, tmp_voices_dir, mock_vibevoice_imports):
        """Should release GPU memory on cleanup"""
        # Arrange
        mock_model_class, mock_processor_class = mock_vibevoice_imports
        create_dummy_audio_file(tmp_voices_dir / "voice1.wav")

        mock_model = MagicMock()
        mock_model.eval.return_value = None
        mock_model.model.noise_scheduler.from_config.return_value = MagicMock()
        mock_model.set_ddpm_inference_steps.return_value = None
        mock_model_class.from_pretrained.return_value = mock_model

        mock_processor = MagicMock()
        mock_processor_class.from_pretrained.return_value = mock_processor

        client = VibeVoiceClient(str(tmp_models_dir), str(tmp_voices_dir))
        await client.initialize()

        # Act
        await client.cleanup()

        # Assert
        assert client.model is None
        assert client.processor is None
