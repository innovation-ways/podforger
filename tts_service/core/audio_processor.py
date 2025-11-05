"""
Audio processing with FFmpeg for normalization and format conversion.

Handles loudness normalization (-16 LUFS), MP3 conversion, compression,
and metadata extraction.
"""

import re
import subprocess
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class AudioProcessor:
    """
    Audio processing with FFmpeg for normalization and format conversion.

    Handles loudness normalization (-16 LUFS), MP3 conversion, compression,
    and metadata extraction.
    """

    def __init__(self):
        """
        Initialize audio processor.

        Raises:
            RuntimeError: If FFmpeg is not installed
        """
        # Verify FFmpeg is available
        try:
            subprocess.run(
                ["ffmpeg", "-version"], capture_output=True, check=True, timeout=5
            )
        except FileNotFoundError:
            raise RuntimeError(
                "FFmpeg not found. Please install FFmpeg: apt-get install ffmpeg"
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("FFmpeg command timed out during version check")

        logger.info("audio_processor_initialized")

    def normalize_audio(
        self,
        input_path: str,
        target_lufs: float = -16.0,
        true_peak: float = -1.5,
        lra: float = 11.0,
    ) -> str:
        """
        Normalize audio loudness to target LUFS.

        Uses FFmpeg loudnorm filter for EBU R128 loudness normalization.

        Args:
            input_path: Path to input audio file
            target_lufs: Target integrated loudness in LUFS (default: -16.0)
            true_peak: Target true peak in dBTP (default: -1.5)
            lra: Target loudness range in LU (default: 11.0)

        Returns:
            Path to normalized audio file

        Raises:
            subprocess.CalledProcessError: If FFmpeg command fails

        Example:
            >>> processor = AudioProcessor()
            >>> normalized = processor.normalize_audio("/tmp/audio.wav")
        """
        input_path_obj = Path(input_path)
        output_path = (
            input_path_obj.parent
            / f"{input_path_obj.stem}_normalized{input_path_obj.suffix}"
        )

        logger.info(
            "normalizing_audio",
            input_path=str(input_path),
            target_lufs=target_lufs,
        )

        cmd = [
            "ffmpeg",
            "-i",
            str(input_path),
            "-af",
            f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra}",
            "-ar",
            "44100",
            "-y",
            str(output_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("normalization_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        logger.info("audio_normalized", output_path=str(output_path))
        return str(output_path)

    def convert_to_mp3(
        self, input_path: str, bitrate: str = "192k", sample_rate: int = 44100
    ) -> str:
        """
        Convert audio to MP3 format.

        Args:
            input_path: Path to input audio file
            bitrate: Output bitrate (default: "192k")
            sample_rate: Output sample rate (default: 44100)

        Returns:
            Path to MP3 file

        Raises:
            subprocess.CalledProcessError: If FFmpeg command fails
        """
        input_path_obj = Path(input_path)
        output_path = input_path_obj.parent / f"{input_path_obj.stem}.mp3"

        logger.info(
            "converting_to_mp3", input_path=str(input_path), bitrate=bitrate
        )

        cmd = [
            "ffmpeg",
            "-i",
            str(input_path),
            "-acodec",
            "libmp3lame",
            "-ab",
            bitrate,
            "-ar",
            str(sample_rate),
            "-ac",
            "2",  # Stereo
            "-y",
            str(output_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("conversion_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        logger.info("audio_converted", output_path=str(output_path))
        return str(output_path)

    def get_metadata(self, audio_path: str) -> dict[str, Any]:
        """
        Extract audio metadata (duration, sample rate, etc.).

        Args:
            audio_path: Path to audio file

        Returns:
            Dictionary with keys: duration, sample_rate

        Raises:
            subprocess.CalledProcessError: If ffprobe command fails
        """
        logger.info("extracting_metadata", audio_path=audio_path)

        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=sample_rate",
            "-of",
            "default=noprint_wrappers=1",
            str(audio_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode != 0:
            logger.error("metadata_extraction_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        # Parse output
        metadata = {}
        for line in result.stdout.split("\n"):
            if "=" in line:
                key, value = line.split("=", 1)
                if key == "duration":
                    metadata["duration"] = float(value)
                elif key == "sample_rate":
                    metadata["sample_rate"] = int(value)

        logger.info("metadata_extracted", metadata=metadata)
        return metadata

    def process(
        self,
        input_path: str,
        normalize: bool = True,
        target_loudness: float = -16.0,
        bitrate: str = "192k",
    ) -> str:
        """
        Complete audio processing pipeline.

        Applies normalization (optional) and MP3 conversion.

        Args:
            input_path: Path to input audio file
            normalize: Whether to apply loudness normalization
            target_loudness: Target LUFS for normalization
            bitrate: MP3 output bitrate

        Returns:
            Path to processed MP3 file

        Raises:
            subprocess.CalledProcessError: If any processing step fails
        """
        logger.info(
            "processing_audio",
            input_path=input_path,
            normalize=normalize,
            target_loudness=target_loudness,
            bitrate=bitrate,
        )

        current_path = input_path

        # Step 1: Normalize (optional)
        if normalize:
            current_path = self.normalize_audio(
                input_path=current_path, target_lufs=target_loudness
            )

        # Step 2: Convert to MP3
        mp3_path = self.convert_to_mp3(input_path=current_path, bitrate=bitrate)

        logger.info("audio_processing_complete", output_path=mp3_path)
        return mp3_path
