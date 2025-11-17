"""
Mock utilities for TTS tests.

Provides mocked audio segments, TTS clients, and file system operations
to enable unit testing without real file I/O.
"""

from io import BytesIO
from unittest.mock import AsyncMock, Mock
import torch
import numpy as np


def create_mock_audio_segment(duration_ms=1000, sample_rate=44100, channels=2):
    """
    Create mock AudioSegment for pydub.

    Args:
        duration_ms: Duration in milliseconds
        sample_rate: Sample rate in Hz
        channels: Number of audio channels

    Returns:
        Mock AudioSegment object
    """
    mock_audio = Mock()
    mock_audio.duration_seconds = duration_ms / 1000
    mock_audio.frame_rate = sample_rate
    mock_audio.channels = channels
    mock_audio.sample_width = 2
    mock_audio.dBFS = -20.0
    mock_audio.max_dBFS = -10.0
    mock_audio.rms = 1000.0
    mock_audio.export = Mock(return_value=BytesIO(b"fake audio data"))
    mock_audio.apply_gain = Mock(return_value=mock_audio)
    mock_audio.__add__ = Mock(return_value=mock_audio)
    mock_audio.__len__ = Mock(return_value=duration_ms)
    return mock_audio


def create_mock_torch_audio(duration_seconds=1.0, sample_rate=24000):
    """
    Create mock torch audio tensor.

    Args:
        duration_seconds: Duration in seconds
        sample_rate: Sample rate in Hz

    Returns:
        Torch tensor with audio data
    """
    num_samples = int(duration_seconds * sample_rate)
    return torch.randn(1, num_samples) * 0.1


def create_mock_numpy_audio(duration_seconds=1.0, sample_rate=24000):
    """
    Create mock numpy audio array.

    Args:
        duration_seconds: Duration in seconds
        sample_rate: Sample rate in Hz

    Returns:
        Numpy array with audio data
    """
    num_samples = int(duration_seconds * sample_rate)
    return np.random.randn(num_samples).astype(np.float32) * 0.1


def create_mock_vibevoice_client():
    """
    Create mock VibeVoice TTS client.

    Returns:
        AsyncMock VibeVoice client with standard methods
    """
    client = AsyncMock()
    client.initialize = AsyncMock()
    client.is_initialized = True
    client.available_voices = {
        "en-Alice_woman": "/voices/en-Alice_woman.wav",
        "en-Carter_man": "/voices/en-Carter_man.wav",
    }

    # Mock generate to return fake audio path and metadata
    async def mock_generate(*args, **kwargs):
        return ("/tmp/audio.wav", {
            "duration": 10.0,
            "num_speakers": 2,
            "sample_rate": 24000,
        })

    client.generate = AsyncMock(side_effect=mock_generate)
    client.cleanup = AsyncMock()
    return client


def create_mock_tts_client():
    """
    Create mock generic TTS client.

    Returns:
        AsyncMock TTS client
    """
    client = AsyncMock()
    client.synthesize = AsyncMock(return_value=b"WAV audio data")
    client.list_voices = AsyncMock(return_value=[
        {"voice_id": "en-US-Standard-A", "language": "en-US"},
        {"voice_id": "en-US-Standard-B", "language": "en-US"},
    ])
    client.get_voice_info = AsyncMock(return_value={
        "voice_id": "en-US-Standard-A",
        "language": "en-US",
        "gender": "female"
    })
    return client


def create_mock_audio_processor():
    """
    Create mock audio processor.

    Returns:
        Mock AudioProcessor with standard methods
    """
    processor = Mock()
    processor.normalize_audio = Mock(return_value="/tmp/audio_normalized.wav")
    processor.convert_to_mp3 = Mock(return_value="/tmp/audio.mp3")
    processor.get_metadata = Mock(return_value={
        "duration": 10.0,
        "sample_rate": 44100,
        "channels": 2,
        "bitrate": "192k"
    })
    processor.process = Mock(return_value="/tmp/audio_processed.mp3")
    return processor


def create_mock_file_system():
    """
    Create mock file system operations.

    Returns:
        Mock file system object
    """
    mock_fs = Mock()
    mock_fs.exists = Mock(return_value=True)
    mock_fs.read_bytes = Mock(return_value=b"fake audio data")
    mock_fs.write_bytes = Mock()
    mock_fs.unlink = Mock()
    mock_fs.mkdir = Mock()
    return mock_fs


def create_mock_audio_file_data(size_bytes=1024):
    """
    Create mock audio file data (fake WAV format).

    Args:
        size_bytes: Size of fake audio data

    Returns:
        Bytes representing fake WAV file
    """
    # Create minimal WAV header
    header = b'RIFF'
    header += (size_bytes - 8).to_bytes(4, 'little')
    header += b'WAVE'
    header += b'fmt '
    header += (16).to_bytes(4, 'little')  # Format chunk size
    header += (1).to_bytes(2, 'little')   # Audio format (PCM)
    header += (2).to_bytes(2, 'little')   # Channels
    header += (44100).to_bytes(4, 'little')  # Sample rate
    header += (176400).to_bytes(4, 'little')  # Byte rate
    header += (4).to_bytes(2, 'little')   # Block align
    header += (16).to_bytes(2, 'little')  # Bits per sample
    header += b'data'
    header += (size_bytes - 44).to_bytes(4, 'little')  # Data size

    # Add fake audio data
    data = b'\x00' * (size_bytes - 44)
    return header + data


def create_mock_subprocess_result(returncode=0, stdout="", stderr=""):
    """
    Create mock subprocess.CompletedProcess result.

    Args:
        returncode: Process return code
        stdout: Standard output
        stderr: Standard error

    Returns:
        Mock subprocess result
    """
    result = Mock()
    result.returncode = returncode
    result.stdout = stdout
    result.stderr = stderr
    return result


def create_mock_vibevoice_model():
    """
    Create mock VibeVoice model for testing.

    Returns:
        Mock VibeVoice model
    """
    model = Mock()
    model.eval = Mock(return_value=None)
    model.to = Mock(return_value=model)

    # Mock noise scheduler
    model.model = Mock()
    model.model.noise_scheduler = Mock()
    model.model.noise_scheduler.from_config = Mock(return_value=Mock())

    # Mock generation
    model.set_ddpm_inference_steps = Mock()
    fake_audio = create_mock_torch_audio(duration_seconds=3.0)
    mock_outputs = Mock()
    mock_outputs.speech_outputs = [fake_audio]
    model.generate = Mock(return_value=mock_outputs)

    return model


def create_mock_vibevoice_processor():
    """
    Create mock VibeVoice processor for testing.

    Returns:
        Mock VibeVoice processor
    """
    processor = Mock()
    processor.tokenizer = Mock()

    # Mock processor call
    processor.return_value = {
        'input_ids': torch.tensor([[1, 2, 3]]),
        'attention_mask': torch.tensor([[1, 1, 1]]),
    }

    return processor
