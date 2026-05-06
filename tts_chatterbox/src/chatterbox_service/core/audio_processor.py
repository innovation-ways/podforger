"""
Audio Processor for TTS output.

Handles audio concatenation, normalization, and format conversion.
"""

import asyncio
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf


@dataclass
class NormalizationResult:
    """Result of audio normalization."""

    output_path: Path
    input_loudness_lufs: float
    output_loudness_lufs: float
    true_peak_dbtp: float
    loudness_range_lu: float


class AudioProcessorError(Exception):
    """Error during audio processing."""

    pass


class AudioProcessor:
    """
    Audio processing pipeline for TTS output.

    Features:
    - Segment concatenation
    - Two-pass loudnorm normalization at -16 LUFS
    - MP3 conversion at 192kbps

    Requires FFmpeg 7.x with loudnorm filter support.
    """

    # Podcast-standard normalization parameters
    TARGET_LOUDNESS_LUFS = -16.0
    TRUE_PEAK_DBTP = -1.5
    LOUDNESS_RANGE_LU = 11.0

    # MP3 encoding parameters
    MP3_BITRATE = "192k"
    MP3_QUALITY = 2  # VBR quality (0-9, lower is better)

    def __init__(
        self,
        sample_rate: int = 24000,
        target_loudness: float = -16.0,
    ):
        """
        Initialize processor.

        Args:
            sample_rate: Audio sample rate (default: 24000 for Chatterbox)
            target_loudness: Target loudness in LUFS
        """
        self.sample_rate = sample_rate
        self.target_loudness = target_loudness

    async def process(
        self,
        audio_segments: list[np.ndarray],
        output_path: Path,
        normalize: bool = True,
        convert_to_mp3: bool = True,
    ) -> tuple[Path, dict]:
        """
        Full audio processing pipeline.

        Args:
            audio_segments: List of audio arrays to concatenate
            output_path: Output file path (without extension)
            normalize: Apply loudness normalization
            convert_to_mp3: Convert final output to MP3

        Returns:
            Tuple of (final_path, metadata_dict)
        """
        # 1. Concatenate segments
        full_audio = self.concatenate(audio_segments)

        # 2. Save raw WAV
        raw_wav_path = output_path.with_suffix(".raw.wav")
        sf.write(str(raw_wav_path), full_audio, self.sample_rate)

        # 3. Normalize if requested
        if normalize:
            normalized_path = output_path.with_suffix(".normalized.wav")
            norm_result = await self.normalize_two_pass(raw_wav_path, normalized_path)
            working_path = normalized_path
            metadata = {
                "input_loudness_lufs": norm_result.input_loudness_lufs,
                "output_loudness_lufs": norm_result.output_loudness_lufs,
                "true_peak_dbtp": norm_result.true_peak_dbtp,
            }
        else:
            working_path = raw_wav_path
            metadata = {}

        # 4. Convert to MP3 if requested
        if convert_to_mp3:
            final_path = output_path.with_suffix(".mp3")
            await self.convert_to_mp3(working_path, final_path)
        else:
            final_path = working_path

        # 5. Cleanup intermediate files
        if raw_wav_path.exists() and raw_wav_path != final_path:
            raw_wav_path.unlink()
        if normalize and normalized_path.exists() and normalized_path != final_path:
            normalized_path.unlink()

        # 6. Add file metadata
        metadata["duration_seconds"] = len(full_audio) / self.sample_rate
        metadata["file_size_bytes"] = final_path.stat().st_size
        metadata["format"] = final_path.suffix.lstrip(".")

        return final_path, metadata

    def concatenate(self, segments: list[np.ndarray]) -> np.ndarray:
        """
        Concatenate audio segments.

        Args:
            segments: List of audio numpy arrays

        Returns:
            Single concatenated audio array
        """
        if not segments:
            raise AudioProcessorError("No segments to concatenate")

        if len(segments) == 1:
            return segments[0]

        return np.concatenate(segments)

    async def normalize_two_pass(
        self,
        input_path: Path,
        output_path: Path,
    ) -> NormalizationResult:
        """
        Two-pass loudness normalization using FFmpeg loudnorm.

        Pass 1: Measure input loudness
        Pass 2: Apply normalization with measured values

        This produces more accurate results than single-pass normalization.
        """
        # Pass 1: Measure loudness
        measure_cmd = [
            "ffmpeg",
            "-i",
            str(input_path),
            "-af",
            f"loudnorm=I={self.target_loudness}:TP={self.TRUE_PEAK_DBTP}:LRA={self.LOUDNESS_RANGE_LU}:print_format=json",
            "-f",
            "null",
            "-",
        ]

        result = await asyncio.to_thread(
            subprocess.run,
            measure_cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        # Parse loudness measurements from stderr
        loudness_info = self._parse_loudnorm_output(result.stderr)

        # Pass 2: Apply normalization with measured values
        normalize_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-af",
            (
                f"loudnorm=I={self.target_loudness}:TP={self.TRUE_PEAK_DBTP}:LRA={self.LOUDNESS_RANGE_LU}:"
                f"measured_I={loudness_info['input_i']}:"
                f"measured_TP={loudness_info['input_tp']}:"
                f"measured_LRA={loudness_info['input_lra']}:"
                f"measured_thresh={loudness_info['input_thresh']}:"
                f"offset={loudness_info['target_offset']}:"
                f"linear=true:print_format=summary"
            ),
            "-ar",
            str(self.sample_rate),
            str(output_path),
        ]

        await asyncio.to_thread(
            subprocess.run,
            normalize_cmd,
            capture_output=True,
            check=True,
            timeout=120,
        )

        return NormalizationResult(
            output_path=output_path,
            input_loudness_lufs=float(loudness_info["input_i"]),
            output_loudness_lufs=self.target_loudness,
            true_peak_dbtp=float(loudness_info["input_tp"]),
            loudness_range_lu=float(loudness_info["input_lra"]),
        )

    def _parse_loudnorm_output(self, stderr: str) -> dict:
        """Parse loudnorm JSON output from FFmpeg stderr."""
        # Find JSON block in output
        try:
            json_start = stderr.rfind("{")
            json_end = stderr.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                json_str = stderr[json_start:json_end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass

        raise AudioProcessorError(
            f"Failed to parse loudnorm output. FFmpeg stderr: {stderr[-500:]}"
        )

    async def convert_to_mp3(
        self,
        input_path: Path,
        output_path: Path,
    ) -> None:
        """
        Convert audio to MP3 format.

        Uses libmp3lame encoder with VBR quality.
        """
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-codec:a",
            "libmp3lame",
            "-b:a",
            self.MP3_BITRATE,
            "-q:a",
            str(self.MP3_QUALITY),
            str(output_path),
        ]

        await asyncio.to_thread(
            subprocess.run,
            cmd,
            capture_output=True,
            check=True,
            timeout=60,
        )
