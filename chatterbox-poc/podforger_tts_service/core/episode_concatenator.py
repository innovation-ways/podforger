"""
Episode Concatenator for multi-segment assembly with crossfade.

Combines multiple audio segments into final episode with smooth transitions,
loudness normalization, and speech compression for consistent voice levels.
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

    Handles segment ordering, crossfade application, loudness normalization,
    and speech compression for consistent voice levels across speakers.
    """

    # Audio processing defaults
    TARGET_LUFS = -16.0
    TRUE_PEAK = -1.5
    LOUDNESS_RANGE = 11.0

    def __init__(self):
        """Initialize episode concatenator."""
        logger.info("episode_concatenator_initialized")

    def concatenate(
        self,
        episode_id: int,
        segments: list[dict[str, Any]],
        output_path: str,
        normalize: bool = True,
        apply_compression: bool = True,
    ) -> tuple[str, float]:
        """
        Concatenate multiple segments with crossfade transitions.

        Applies proper filter chain: crossfade → compression → normalization
        to ensure consistent voice levels across all speakers. Compression is
        applied first to level out speaker volume differences, then normalization
        brings the result to target LUFS.

        Args:
            episode_id: Episode ID for logging
            segments: List of segment dicts with 'audio_file_path', 'crossfade_duration_ms', 'sequence_number'
            output_path: Path to save final episode audio
            normalize: Whether to apply final loudness normalization
            apply_compression: Whether to apply speech compression for consistent levels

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
            normalize=normalize,
            apply_compression=apply_compression,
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

        # Special case: single segment - apply normalization/compression directly
        if len(sorted_segments) == 1:
            return self._process_single_segment(
                sorted_segments[0]["audio_file_path"],
                output_path,
                normalize,
                apply_compression,
            )

        # Build complete FFmpeg filter chain
        filter_complex = self._build_filter_chain(
            sorted_segments, normalize, apply_compression
        )

        # Build FFmpeg command
        cmd = ["ffmpeg"]

        # Add input files
        for segment in sorted_segments:
            cmd.extend(["-i", segment["audio_file_path"]])

        # Add filter complex with proper output mapping
        cmd.extend(["-filter_complex", filter_complex, "-map", "[final]"])

        # Output settings
        cmd.extend(["-ar", "44100", "-ac", "1", "-y", output_path])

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

    def _process_single_segment(
        self,
        input_path: str,
        output_path: str,
        normalize: bool,
        apply_compression: bool,
    ) -> tuple[str, float]:
        """
        Process a single segment with normalization and compression.

        Args:
            input_path: Path to input audio file
            output_path: Path to save processed audio
            normalize: Whether to apply loudness normalization
            apply_compression: Whether to apply speech compression

        Returns:
            Tuple of (output_path, duration)
        """
        logger.info("single_segment_processing", input_path=input_path)

        filters = []

        # Apply compression BEFORE normalization to level speaker volumes first
        if apply_compression:
            filters.append(self._get_speech_compression_filter())

        # Apply normalization AFTER compression to reach target LUFS
        if normalize:
            filters.append(
                f"loudnorm=I={self.TARGET_LUFS}:TP={self.TRUE_PEAK}:LRA={self.LOUDNESS_RANGE}"
            )

        if filters:
            filter_str = ",".join(filters)
            cmd = [
                "ffmpeg",
                "-i", input_path,
                "-af", filter_str,
                "-ar", "44100",
                "-ac", "1",
                "-y", output_path,
            ]
        else:
            # No processing, just copy
            shutil.copy2(input_path, output_path)
            duration = self._get_duration(output_path)
            return output_path, duration

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            logger.error("single_segment_processing_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode, cmd, stderr=result.stderr
            )

        duration = self._get_duration(output_path)
        logger.info("single_segment_processed", output_path=output_path, duration=duration)
        return output_path, duration

    def _build_filter_chain(
        self,
        segments: list[dict[str, Any]],
        normalize: bool,
        apply_compression: bool,
    ) -> str:
        """
        Build complete FFmpeg filter chain: crossfade → compression → normalization.

        Compression is applied BEFORE normalization to level out speaker volume
        differences first, then normalize to target LUFS. This matches the order
        used in audio_processor.process() and produces better results for
        multi-speaker content.

        Args:
            segments: List of segments with crossfade_duration_ms
            normalize: Whether to apply loudness normalization
            apply_compression: Whether to apply speech compression

        Returns:
            FFmpeg filter_complex string with [final] output label
        """
        filter_parts = []

        # Step 1: Build crossfade chain
        crossfade_output = self._build_crossfade_section(segments)
        filter_parts.append(crossfade_output)

        # Current output label after crossfade
        current_label = "crossfaded"

        # Step 2: Add speech compression if requested (BEFORE normalization)
        # This levels out volume differences between speakers first
        if apply_compression:
            compression_filter = f"[{current_label}]{self._get_speech_compression_filter()}[compressed]"
            filter_parts.append(compression_filter)
            current_label = "compressed"

        # Step 3: Add normalization if requested (AFTER compression)
        # This brings the compressed audio to target LUFS
        if normalize:
            norm_filter = (
                f"[{current_label}]loudnorm=I={self.TARGET_LUFS}:"
                f"TP={self.TRUE_PEAK}:LRA={self.LOUDNESS_RANGE}[normalized]"
            )
            filter_parts.append(norm_filter)
            current_label = "normalized"

        # Step 4: Final output label
        if current_label != "crossfaded":
            # Rename final output to [final]
            filter_parts.append(f"[{current_label}]acopy[final]")
        else:
            # No post-processing, just rename crossfaded to final
            filter_parts[-1] = filter_parts[-1].replace("[crossfaded]", "[final]")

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

        # Build crossfade chain
        # Example: [0:a][1:a]acrossfade=d=0.5:c1=tri:c2=tri[a01];
        #          [a01][2:a]acrossfade=d=0.5:c1=tri:c2=tri[crossfaded]

        filter_parts = []
        current_label = "0:a"

        for i in range(len(segments) - 1):
            next_input = f"{i+1}:a"
            crossfade_duration = segments[i].get("crossfade_duration_ms", 500) / 1000.0
            # Last crossfade outputs to [crossfaded], others to intermediate labels
            output_label = f"a{i}{i+1}" if i < len(segments) - 2 else "crossfaded"

            filter_part = (
                f"[{current_label}][{next_input}]"
                f"acrossfade=d={crossfade_duration}:c1=tri:c2=tri"
                f"[{output_label}]"
            )
            filter_parts.append(filter_part)
            current_label = output_label

        return ";".join(filter_parts)

    def _get_speech_compression_filter(self) -> str:
        """
        Get FFmpeg filter string for speech volume normalization.

        Uses a simple but effective compressor that levels out volume
        differences between speakers. This is fast and works on all
        FFmpeg versions.

        Returns:
            FFmpeg filter string (without brackets)
        """
        # Simple compressor that levels out speaker volume differences
        # - threshold=-20dB: Start compressing at -20dB
        # - ratio=8: 8:1 compression ratio (aggressive but natural for speech)
        # - attack=5: 5ms attack (fast enough for speech transients)
        # - release=50: 50ms release (natural decay)
        # - makeup=6dB: Makeup gain to restore overall level
        return "acompressor=threshold=-20dB:ratio=8:attack=5:release=50:makeup=6dB"

    def _build_crossfade_filter(self, segments: list[dict[str, Any]]) -> str:
        """
        Build FFmpeg crossfade filter complex string.

        DEPRECATED: Use _build_filter_chain instead for proper normalization.

        Args:
            segments: List of segments with crossfade_duration_ms

        Returns:
            FFmpeg filter_complex string
        """
        if len(segments) < 2:
            return "[0:a]anull[out]"

        filter_parts = []
        current_label = "0:a"

        for i in range(len(segments) - 1):
            next_input = f"{i+1}:a"
            crossfade_duration = segments[i].get("crossfade_duration_ms", 500) / 1000.0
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
