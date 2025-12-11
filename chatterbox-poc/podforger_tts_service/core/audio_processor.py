"""
Audio processing with FFmpeg for normalization and format conversion.

Handles loudness normalization (-16 LUFS), MP3 conversion, compression,
and metadata extraction.
"""

import json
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

    def normalize_audio_two_pass(
        self,
        input_path: str,
        target_lufs: float = -16.0,
        true_peak: float = -1.5,
        lra: float = 11.0,
    ) -> str:
        """
        Normalize audio loudness using two-pass method for precise results.

        Two-pass normalization first measures the actual loudness values,
        then applies precise correction. This produces more consistent
        results across different source materials (different voices).

        Args:
            input_path: Path to input audio file
            target_lufs: Target integrated loudness in LUFS (default: -16.0)
            true_peak: Target true peak in dBTP (default: -1.5)
            lra: Target loudness range in LU (default: 11.0)

        Returns:
            Path to normalized audio file
        """
        input_path_obj = Path(input_path)
        output_path = (
            input_path_obj.parent
            / f"{input_path_obj.stem}_normalized{input_path_obj.suffix}"
        )

        logger.info(
            "normalizing_audio_two_pass",
            input_path=str(input_path),
            target_lufs=target_lufs,
        )

        # Pass 1: Measure loudness values
        measure_cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra}:print_format=json",
            "-f", "null",
            "-"
        ]

        result = subprocess.run(measure_cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("loudness_measurement_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, measure_cmd, stderr=result.stderr
            )

        # Parse loudness stats from stderr (FFmpeg outputs to stderr)
        measured_values = self._parse_loudnorm_stats(result.stderr)

        if not measured_values:
            logger.warning("could_not_parse_loudness_stats, falling_back_to_single_pass")
            return self.normalize_audio(input_path, target_lufs, true_peak, lra)

        logger.info("loudness_measured", **measured_values)

        # Pass 2: Apply normalization with measured values
        normalize_cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-af", (
                f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra}:"
                f"measured_I={measured_values['input_i']}:"
                f"measured_TP={measured_values['input_tp']}:"
                f"measured_LRA={measured_values['input_lra']}:"
                f"measured_thresh={measured_values['input_thresh']}:"
                f"offset={measured_values['target_offset']}:"
                f"linear=true:print_format=summary"
            ),
            "-ar", "44100",
            "-y",
            str(output_path),
        ]

        result = subprocess.run(normalize_cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("two_pass_normalization_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, normalize_cmd, stderr=result.stderr
            )

        logger.info("audio_normalized_two_pass", output_path=str(output_path))
        return str(output_path)

    def _parse_loudnorm_stats(self, ffmpeg_output: str) -> dict[str, float] | None:
        """
        Parse loudnorm statistics from FFmpeg output.

        Args:
            ffmpeg_output: FFmpeg stderr output containing JSON stats

        Returns:
            Dictionary with measured values or None if parsing fails
        """
        try:
            # Find JSON block in output (loudnorm outputs JSON at the end)
            json_match = re.search(r'\{[^{}]*"input_i"[^{}]*\}', ffmpeg_output, re.DOTALL)
            if not json_match:
                # Try multiline JSON format
                json_start = ffmpeg_output.rfind('{')
                json_end = ffmpeg_output.rfind('}') + 1
                if json_start == -1 or json_end == 0:
                    return None
                json_str = ffmpeg_output[json_start:json_end]
            else:
                json_str = json_match.group()

            stats = json.loads(json_str)

            return {
                "input_i": float(stats.get("input_i", -16.0)),
                "input_tp": float(stats.get("input_tp", -1.5)),
                "input_lra": float(stats.get("input_lra", 11.0)),
                "input_thresh": float(stats.get("input_thresh", -26.0)),
                "target_offset": float(stats.get("target_offset", 0.0)),
            }
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning("loudnorm_stats_parse_error", error=str(e))
            return None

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
        two_pass: bool = True,
        apply_dynaudnorm: bool = True,
    ) -> str:
        """
        Complete audio processing pipeline.

        Applies normalization (optional), dynamic normalization for
        consistent speaker volumes, and MP3 conversion.

        Args:
            input_path: Path to input audio file
            normalize: Whether to apply loudness normalization
            target_loudness: Target LUFS for normalization
            bitrate: MP3 output bitrate
            two_pass: Use two-pass normalization for better accuracy (default: True)
            apply_dynaudnorm: Apply dynamic normalization for multi-speaker content (default: True)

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
            two_pass=two_pass,
            apply_dynaudnorm=apply_dynaudnorm,
        )

        current_path = input_path

        # Step 1: Apply dynamic normalization for multi-speaker content
        # This evens out volume differences between speakers BEFORE LUFS normalization
        if apply_dynaudnorm:
            current_path = self.apply_dynamic_normalization(current_path)

        # Step 2: Normalize to target LUFS
        if normalize:
            if two_pass:
                current_path = self.normalize_audio_two_pass(
                    input_path=current_path, target_lufs=target_loudness
                )
            else:
                current_path = self.normalize_audio(
                    input_path=current_path, target_lufs=target_loudness
                )

        # Step 3: Convert to MP3
        mp3_path = self.convert_to_mp3(input_path=current_path, bitrate=bitrate)

        logger.info("audio_processing_complete", output_path=mp3_path)
        return mp3_path

    def apply_dynamic_normalization(self, input_path: str) -> str:
        """
        Apply compression to even out volume differences between speakers.

        Uses a simple but effective compressor filter that levels out
        volume differences without complex processing or measurement.

        Args:
            input_path: Path to input audio file

        Returns:
            Path to compressed audio file
        """
        input_path_obj = Path(input_path)
        output_path = (
            input_path_obj.parent
            / f"{input_path_obj.stem}_compressed{input_path_obj.suffix}"
        )

        logger.info("applying_compression", input_path=str(input_path))

        # Simple compressor that levels out speaker volume differences
        # - threshold=-20dB: Start compressing at -20dB
        # - ratio=8: 8:1 compression ratio (aggressive but natural for speech)
        # - attack=5: 5ms attack (fast enough for speech transients)
        # - release=50: 50ms release (natural decay)
        # - makeup=6dB: Makeup gain to restore overall level
        compressor = "acompressor=threshold=-20dB:ratio=8:attack=5:release=50:makeup=6dB"

        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-af", compressor,
            "-y",
            str(output_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("compression_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        logger.info("compression_complete", output_path=str(output_path))
        return str(output_path)

    def _measure_loudness(self, input_path: str) -> float | None:
        """
        Measure integrated loudness (LUFS) of an audio file.

        Args:
            input_path: Path to audio file

        Returns:
            Integrated loudness in LUFS, or None if measurement fails
        """
        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-af", "loudnorm=print_format=json",
            "-f", "null",
            "-"
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0:
            logger.warning("loudness_measurement_failed", error=result.stderr)
            return None

        # Parse the JSON output from stderr
        try:
            # Find the JSON block in stderr
            stderr = result.stderr
            json_start = stderr.rfind('{')
            json_end = stderr.rfind('}') + 1

            if json_start == -1 or json_end == 0:
                return None

            json_str = stderr[json_start:json_end]
            data = json.loads(json_str)

            input_i = float(data.get("input_i", 0))
            logger.info("loudness_measured", input_lufs=input_i)
            return input_i

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning("loudness_parse_failed", error=str(e))
            return None
