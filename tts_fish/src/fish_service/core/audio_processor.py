"""
Audio post-processing for Fish Speech output.

Handles normalization, format conversion, and quality checks.
"""

import io
from pathlib import Path

import numpy as np
import soundfile as sf
import structlog
from pydub import AudioSegment

logger = structlog.get_logger(__name__)


class AudioProcessor:
    """Audio post-processing utilities."""

    def __init__(
        self,
        target_sample_rate: int = 44100,
        target_loudness_lufs: float = -16.0,
    ):
        """
        Initialize processor.

        Args:
            target_sample_rate: Target sample rate for output (Fish Speech uses 44100)
            target_loudness_lufs: Target loudness in LUFS
        """
        self.target_sample_rate = target_sample_rate
        self.target_loudness_lufs = target_loudness_lufs

    def normalize_loudness(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """
        Normalize audio to target loudness.

        Args:
            audio: Audio samples as numpy array
            sample_rate: Sample rate of audio

        Returns:
            Normalized audio array
        """
        # Convert to AudioSegment for processing
        audio_int16 = (audio * 32767).astype(np.int16)
        segment = AudioSegment(
            audio_int16.tobytes(),
            frame_rate=sample_rate,
            sample_width=2,
            channels=1,
        )

        # Calculate current loudness and apply gain
        current_loudness = segment.dBFS
        target_dbfs = self.target_loudness_lufs  # Approximate LUFS as dBFS
        gain = target_dbfs - current_loudness

        # Apply gain with limits
        gain = max(-20, min(20, gain))
        normalized = segment.apply_gain(gain)

        # Convert back to numpy
        samples = np.array(normalized.get_array_of_samples())
        return samples.astype(np.float32) / 32767

    def resample(
        self,
        audio: np.ndarray,
        source_rate: int,
        target_rate: int,
    ) -> np.ndarray:
        """
        Resample audio to target rate.

        Args:
            audio: Audio samples
            source_rate: Source sample rate
            target_rate: Target sample rate

        Returns:
            Resampled audio
        """
        if source_rate == target_rate:
            return audio

        from scipy import signal

        num_samples = int(len(audio) * target_rate / source_rate)
        resampled = signal.resample(audio, num_samples)
        return resampled.astype(np.float32)

    def to_wav_bytes(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> bytes:
        """
        Convert audio array to WAV bytes.

        Args:
            audio: Audio samples
            sample_rate: Sample rate

        Returns:
            WAV file as bytes
        """
        buffer = io.BytesIO()
        sf.write(buffer, audio, sample_rate, format="WAV", subtype="PCM_16")
        buffer.seek(0)
        return buffer.read()

    def save_wav(
        self,
        audio: np.ndarray,
        sample_rate: int,
        output_path: Path,
    ) -> Path:
        """
        Save audio to WAV file.

        Args:
            audio: Audio samples
            sample_rate: Sample rate
            output_path: Output file path

        Returns:
            Path to saved file
        """
        sf.write(str(output_path), audio, sample_rate, subtype="PCM_16")
        logger.info(
            "audio_saved",
            path=str(output_path),
            duration_seconds=round(len(audio) / sample_rate, 2),
        )
        return output_path

    def validate_audio(
        self,
        audio: np.ndarray,
        sample_rate: int,
        min_duration: float = 0.1,
        max_duration: float = 1200.0,
    ) -> bool:
        """
        Validate audio meets quality requirements.

        Args:
            audio: Audio samples
            sample_rate: Sample rate
            min_duration: Minimum duration in seconds
            max_duration: Maximum duration in seconds

        Returns:
            True if audio is valid
        """
        duration = len(audio) / sample_rate

        if duration < min_duration:
            logger.warning("audio_too_short", duration=duration, min_duration=min_duration)
            return False

        if duration > max_duration:
            logger.warning("audio_too_long", duration=duration, max_duration=max_duration)
            return False

        # Check for silence or clipping
        rms = np.sqrt(np.mean(audio**2))
        if rms < 0.001:
            logger.warning("audio_too_quiet", rms=rms)
            return False

        max_amp = np.max(np.abs(audio))
        if max_amp > 0.99:
            logger.warning("audio_clipping", max_amplitude=max_amp)
            # Don't fail, just warn

        return True

    def process(
        self,
        audio: np.ndarray,
        sample_rate: int,
        normalize: bool = True,
        target_rate: int | None = None,
    ) -> tuple[np.ndarray, int]:
        """
        Full processing pipeline.

        Args:
            audio: Raw audio samples
            sample_rate: Source sample rate
            normalize: Whether to normalize loudness
            target_rate: Target sample rate (None = use default)

        Returns:
            Tuple of (processed_audio, sample_rate)
        """
        target = target_rate or self.target_sample_rate

        # Resample if needed
        if sample_rate != target:
            audio = self.resample(audio, sample_rate, target)
            sample_rate = target

        # Normalize loudness
        if normalize:
            audio = self.normalize_loudness(audio, sample_rate)

        return audio, sample_rate
