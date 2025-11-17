"""
Audio Concatenator (DD-F007 Phase 1 Step 1.3)

Async wrapper for FFmpeg-based audio concatenation with crossfades.
Simpler interface than EpisodeConcatenator for worker usage.
"""

from pathlib import Path
from typing import List, Dict
import subprocess
import structlog

logger = structlog.get_logger()


class ConcatenationError(Exception):
    """Concatenation operation error"""
    pass


class AudioConcatenator:
    """FFmpeg-based audio concatenation with crossfades"""

    def __init__(self, output_dir: str = "/tmp"):
        """
        Initialize concatenator.

        Args:
            output_dir: Temporary directory for operations
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def concatenate(
        self,
        segments: List[Dict],
        output_path: str,
        sample_rate: int = 24000
    ) -> Dict:
        """
        Concatenate audio segments with crossfades.

        Args:
            segments: List of segment dicts with keys:
                - audio_file_path: Path to segment audio file
                - crossfade_duration_ms: Crossfade duration in milliseconds
            output_path: Path to save final concatenated audio
            sample_rate: Target sample rate (default: 24000 Hz)

        Returns:
            Dict with keys:
                - duration_seconds: Total duration of concatenated audio
                - file_size_bytes: Size of output file

        Raises:
            ValueError: If segments list is empty
            ConcatenationError: If FFmpeg fails
        """
        if not segments:
            raise ValueError("No segments to concatenate")

        logger.info(
            "concatenation_start",
            segment_count=len(segments),
            output_path=output_path
        )

        # Build FFmpeg filter complex for crossfades
        filter_parts = []
        current_input = "[0:a]"

        for i in range(len(segments) - 1):
            crossfade_ms = segments[i].get("crossfade_duration_ms", 0)
            crossfade_sec = crossfade_ms / 1000.0

            if crossfade_sec > 0:
                # Apply crossfade between current and next segment
                next_input = f"[{i+1}:a]"
                output = f"[a{i}]"
                filter_parts.append(
                    f"{current_input}{next_input}acrossfade=d={crossfade_sec}:c1=tri:c2=tri{output}"
                )
                current_input = output
            else:
                # No crossfade, just concat
                next_input = f"[{i+1}:a]"
                output = f"[a{i}]"
                filter_parts.append(
                    f"{current_input}{next_input}concat=n=2:v=0:a=1{output}"
                )
                current_input = output

        # Build FFmpeg command
        input_args = []
        for segment in segments:
            input_args.extend(["-i", segment["audio_file_path"]])

        filter_complex = ";".join(filter_parts)

        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output file
            *input_args,
            "-filter_complex", filter_complex,
            "-ar", str(sample_rate),  # Resample to target rate
            "-ac", "1",  # Mono
            "-c:a", "libmp3lame",  # MP3 codec
            "-b:a", "128k",  # 128 kbps
            output_path
        ]

        # Run FFmpeg
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5 minute timeout
            )

            logger.info(
                "concatenation_success",
                output_path=output_path,
                stderr=result.stderr[-500:]  # Last 500 chars of stderr
            )

        except subprocess.CalledProcessError as e:
            logger.error(
                "concatenation_failed",
                error=str(e),
                stderr=e.stderr,
                stdout=e.stdout
            )
            raise ConcatenationError(f"FFmpeg failed: {e.stderr}") from e

        except subprocess.TimeoutExpired as e:
            logger.error("concatenation_timeout", timeout_seconds=300)
            raise ConcatenationError("FFmpeg timeout after 5 minutes") from e

        # Get output file metadata
        output_file = Path(output_path)
        file_size = output_file.stat().st_size

        # Get duration using ffprobe
        duration = await self._get_duration(output_path)

        return {
            "duration_seconds": duration,
            "file_size_bytes": file_size
        }

    async def _get_duration(self, audio_path: str) -> float:
        """
        Get audio duration in seconds using ffprobe.

        Args:
            audio_path: Path to audio file

        Returns:
            Duration in seconds
        """
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration
