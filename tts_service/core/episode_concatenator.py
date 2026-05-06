"""
Episode Concatenator for multi-segment assembly with crossfade.

Combines multiple audio segments into final episode with smooth transitions
and final normalization.
"""

import shutil
import subprocess
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class EpisodeConcatenator:
    """
    Episode concatenator for multi-segment assembly with crossfade transitions.

    Handles segment ordering, crossfade application, and final normalization.
    """

    def __init__(self):
        """Initialize episode concatenator."""
        logger.info("episode_concatenator_initialized")

    def concatenate(
        self,
        episode_id: int,
        segments: list[dict[str, Any]],
        output_path: str,
        normalize: bool = True,
    ) -> tuple[str, float]:
        """
        Concatenate multiple segments with crossfade transitions.

        Args:
            episode_id: Episode ID for logging
            segments: List of segment dicts with 'audio_file_path', 'crossfade_duration_ms', 'sequence_number'
            output_path: Path to save final episode audio
            normalize: Whether to apply final loudness normalization

        Returns:
            Tuple of (final_audio_path, total_duration)

        Raises:
            FileNotFoundError: If any segment file is missing
            subprocess.CalledProcessError: If FFmpeg command fails
        """
        logger.info(
            "concatenating_episode",
            episode_id=episode_id,
            num_segments=len(segments),
            output_path=output_path,
        )

        # Sort segments by sequence_number
        sorted_segments = sorted(segments, key=lambda s: s.get("sequence_number", 0))

        # Validate all segment files exist
        for segment in sorted_segments:
            segment_path = Path(segment["audio_file_path"])
            if not segment_path.exists():
                raise FileNotFoundError(
                    f"Segment file not found: {segment['audio_file_path']}"
                )

        # Special case: single segment - just copy
        if len(sorted_segments) == 1:
            logger.info("single_segment_copy", segment=sorted_segments[0]["audio_file_path"])
            shutil.copy2(sorted_segments[0]["audio_file_path"], output_path)

            # Get duration from metadata
            duration = self._get_duration(output_path)

            logger.info("episode_concatenated", output_path=output_path, duration=duration)
            return output_path, duration

        # Build FFmpeg filter chain: crossfade → compressor → loudnorm
        # Compressor balances volume differences between speakers
        # Applied to final audio so it sees all speakers together
        filter_complex = self._build_filter_chain(sorted_segments, normalize)

        # Build FFmpeg command
        cmd = ["ffmpeg"]

        # Add input files
        for segment in sorted_segments:
            cmd.extend(["-i", segment["audio_file_path"]])

        # Add filter complex with mapping
        cmd.extend(["-filter_complex", filter_complex, "-map", "[final]"])

        # Output settings
        cmd.extend(["-ar", "44100", "-y", output_path])

        logger.info("running_ffmpeg_concatenation", command=" ".join(cmd))

        # Execute FFmpeg
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        if result.returncode != 0:
            logger.error("concatenation_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        # Get final duration
        duration = self._get_duration(output_path)

        logger.info(
            "episode_concatenated",
            episode_id=episode_id,
            output_path=output_path,
            duration=duration,
        )

        return output_path, duration

    def _build_filter_chain(
        self, segments: list[dict[str, Any]], normalize: bool
    ) -> str:
        """
        Build complete FFmpeg filter chain: crossfade → compressor → loudnorm.

        The compressor is applied BEFORE loudnorm to level out speaker volume
        differences first. This matches the approach from test_normalize.py
        where 05_compressor.wav produced the best balanced audio.

        Args:
            segments: List of segments with crossfade_duration_ms
            normalize: Whether to apply loudnorm at the end

        Returns:
            FFmpeg filter_complex string with [final] output label
        """
        filter_parts = []

        # Step 1: Build crossfade chain
        crossfade_section = self._build_crossfade_section(segments)
        filter_parts.append(crossfade_section)
        current_label = "crossfaded"

        # Step 2: Apply compressor to balance speaker volumes
        # Same settings as 05_compressor.wav from test_normalize.py
        compressor = "acompressor=threshold=-20dB:ratio=8:attack=5:release=50:makeup=6dB"
        filter_parts.append(f"[{current_label}]{compressor}[compressed]")
        current_label = "compressed"

        # Step 3: Apply loudnorm if requested
        if normalize:
            loudnorm = "loudnorm=I=-16.0:TP=-1.5:LRA=11.0"
            filter_parts.append(f"[{current_label}]{loudnorm}[normalized]")
            current_label = "normalized"

        # Step 4: Final output label
        filter_parts.append(f"[{current_label}]acopy[final]")

        return ";".join(filter_parts)

    def _build_crossfade_section(self, segments: list[dict[str, Any]]) -> str:
        """
        Build the crossfade portion of the filter chain.

        Args:
            segments: List of segments with crossfade_duration_ms

        Returns:
            FFmpeg crossfade filter string ending with [crossfaded] label
        """
        if len(segments) < 2:
            return "[0:a]anull[crossfaded]"

        filter_parts = []
        current_label = "0:a"

        for i in range(len(segments) - 1):
            next_input = f"{i+1}:a"
            crossfade_duration = segments[i].get("crossfade_duration_ms", 500) / 1000.0
            output_label = f"a{i}{i+1}" if i < len(segments) - 2 else "crossfaded"

            filter_part = (
                f"[{current_label}][{next_input}]"
                f"acrossfade=d={crossfade_duration}:c1=tri:c2=tri"
                f"[{output_label}]"
            )
            filter_parts.append(filter_part)
            current_label = output_label

        return ";".join(filter_parts)

    def _build_crossfade_filter(self, segments: list[dict[str, Any]]) -> str:
        """
        Build FFmpeg crossfade filter complex string.

        DEPRECATED: Use _build_filter_chain instead for proper compression.

        Args:
            segments: List of segments with crossfade_duration_ms

        Returns:
            FFmpeg filter_complex string
        """
        if len(segments) < 2:
            return "[0:a]anull[out]"

        # Build crossfade chain
        # Example: [0:a][1:a]acrossfade=d=0.5:c1=tri:c2=tri[a01];[a01][2:a]acrossfade=d=0.5:c1=tri:c2=tri[out]

        filter_parts = []
        current_label = "0:a"

        for i in range(len(segments) - 1):
            next_input = f"{i+1}:a"
            crossfade_duration = segments[i].get("crossfade_duration_ms", 500) / 1000.0  # Convert to seconds
            output_label = f"a{i}{i+1}" if i < len(segments) - 2 else "out"

            filter_part = f"[{current_label}][{next_input}]acrossfade=d={crossfade_duration}:c1=tri:c2=tri[{output_label}]"
            filter_parts.append(filter_part)

            current_label = output_label

        return ";".join(filter_parts)

    def _get_duration(self, audio_path: str) -> float:
        """
        Get audio duration using ffprobe.

        Args:
            audio_path: Path to audio file

        Returns:
            Duration in seconds
        """
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode != 0:
            logger.warning("duration_extraction_failed", path=audio_path)
            return 0.0

        try:
            duration = float(result.stdout.strip())
            return duration
        except ValueError:
            logger.warning("invalid_duration_format", output=result.stdout)
            return 0.0
