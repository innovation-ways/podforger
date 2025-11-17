"""
Test data fixtures for TTS tests.

Provides test audio file generators and sample data for integration tests.
"""

from pathlib import Path
import numpy as np
import soundfile as sf


def create_test_voice_file(tmp_path: Path, name="test_voice.wav", duration_seconds=1.0, sample_rate=24000):
    """
    Create a test voice file for integration tests.

    Args:
        tmp_path: Temporary directory path
        name: Filename for the voice file
        duration_seconds: Duration in seconds
        sample_rate: Sample rate in Hz

    Returns:
        Path to created voice file
    """
    voice_file = tmp_path / name

    # Create realistic audio data (sine wave)
    num_samples = int(duration_seconds * sample_rate)
    t = np.linspace(0, duration_seconds, num_samples)
    # 440 Hz sine wave (A note)
    audio_data = (np.sin(2 * np.pi * 440 * t) * 0.3).astype(np.float32)

    # Write WAV file
    sf.write(str(voice_file), audio_data, sample_rate)

    return voice_file


def create_test_audio_file(tmp_path: Path, name="test_audio.wav", duration_seconds=5.0, sample_rate=44100):
    """
    Create a test audio file for integration tests.

    Args:
        tmp_path: Temporary directory path
        name: Filename for the audio file
        duration_seconds: Duration in seconds
        sample_rate: Sample rate in Hz

    Returns:
        Path to created audio file
    """
    audio_file = tmp_path / name

    # Create realistic audio data (multiple sine waves)
    num_samples = int(duration_seconds * sample_rate)
    t = np.linspace(0, duration_seconds, num_samples)

    # Mix of frequencies for more realistic audio
    audio_data = (
        0.3 * np.sin(2 * np.pi * 440 * t) +  # A note
        0.2 * np.sin(2 * np.pi * 554 * t) +  # C# note
        0.1 * np.sin(2 * np.pi * 659 * t)    # E note
    ).astype(np.float32)

    # Write WAV file
    sf.write(str(audio_file), audio_data, sample_rate)

    return audio_file


def create_minimal_wav_file(tmp_path: Path, name="minimal.wav", size_bytes=1024):
    """
    Create a minimal WAV file with proper header structure.

    Args:
        tmp_path: Temporary directory path
        name: Filename for the WAV file
        size_bytes: Total file size in bytes

    Returns:
        Path to created WAV file
    """
    wav_file = tmp_path / name

    # Create minimal WAV header (44 bytes)
    wav_header = b'RIFF'
    wav_header += (size_bytes - 8).to_bytes(4, 'little')  # File size minus 8
    wav_header += b'WAVE'
    wav_header += b'fmt '
    wav_header += (16).to_bytes(4, 'little')  # Format chunk size
    wav_header += (1).to_bytes(2, 'little')   # Audio format (PCM)
    wav_header += (2).to_bytes(2, 'little')   # Channels
    wav_header += (44100).to_bytes(4, 'little')  # Sample rate
    wav_header += (176400).to_bytes(4, 'little')  # Byte rate
    wav_header += (4).to_bytes(2, 'little')   # Block align
    wav_header += (16).to_bytes(2, 'little')  # Bits per sample
    wav_header += b'data'
    wav_header += (size_bytes - 44).to_bytes(4, 'little')  # Data size

    # Add silent audio data
    audio_data = b'\x00' * (size_bytes - 44)

    wav_file.write_bytes(wav_header + audio_data)
    return wav_file


# Sample test data
TEST_VOICE_SAMPLES = {
    "male_us": "en-US-Male-Standard-A",
    "female_us": "en-US-Female-Standard-B",
    "male_uk": "en-GB-Male-Standard-A",
}

SAMPLE_SCRIPTS = {
    "single_speaker": "Speaker 0: This is a test sentence for text-to-speech generation.",
    "two_speakers": """Speaker 0: Welcome to today's podcast episode!
Speaker 1: Thanks for having me, it's great to be here!""",
    "multi_speaker": """Speaker 0: Hello, I'm Alice.
Speaker 1: Hi Alice, I'm Bob.
Speaker 2: And I'm Carol!
Speaker 0: Let's get started with today's discussion.""",
    "long_form": " ".join([f"Speaker 0: This is sentence number {i}." for i in range(50)]),
}

SAMPLE_SEGMENTS = {
    "intro": {
        "id": 1,
        "episode_id": 1,
        "segment_type": "intro",
        "script_content": "Speaker 0: Welcome to the show!",
        "sequence_number": 1,
        "participating_casters": {"CASTER_1": 1},
        "status": "pending",
        "processing_stage": "queued",
        "progress_percent": 0,
        "retry_count": 0,
        "crossfade_duration_ms": 500,
        "podcast_id": 1,
    },
    "news": {
        "id": 2,
        "episode_id": 1,
        "segment_type": "news",
        "script_content": "Speaker 0: Here are today's top stories.",
        "sequence_number": 2,
        "participating_casters": {"CASTER_1": 1, "CASTER_2": 2},
        "status": "pending",
        "processing_stage": "queued",
        "progress_percent": 0,
        "retry_count": 0,
        "crossfade_duration_ms": 500,
        "podcast_id": 1,
    },
    "outro": {
        "id": 3,
        "episode_id": 1,
        "segment_type": "outro",
        "script_content": "Speaker 0: Thanks for listening!",
        "sequence_number": 3,
        "participating_casters": {"CASTER_1": 1},
        "status": "pending",
        "processing_stage": "queued",
        "progress_percent": 0,
        "retry_count": 0,
        "crossfade_duration_ms": 500,
        "podcast_id": 1,
    },
}
