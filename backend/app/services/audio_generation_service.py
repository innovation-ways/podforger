"""
Audio Generation Service

Handles segment-by-segment TTS audio generation with multi-speaker support.
"""

import asyncio
import os
import re
from collections.abc import Callable

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.episode import Episode, EpisodeSegment
from app.models.podcast import Podcast
from app.services.audio_storage_service import AudioStorageService
from app.services.local_audio_storage_service import LocalAudioStorageService
from app.services.storage_factory import create_storage_service
from app.services.vibevoice_client import VibeVoiceClient
from app.utils.audio_paths import ensure_directory_exists, get_segment_audio_path

logger = structlog.get_logger(__name__)


class AudioGenerationService:
    """
    Service for generating TTS audio from episode scripts

    Features:
    - Segment-by-segment generation
    - Multi-speaker script parsing
    - Parallel generation with concurrency control
    - Progress tracking and error recovery
    """

    def __init__(
        self,
        db_session: AsyncSession,
        tts_client: VibeVoiceClient | None = None,
        storage_service: AudioStorageService | LocalAudioStorageService | None = None,
        max_concurrent: int = 3,
    ):
        """
        Initialize audio generation service

        Args:
            db_session: Database session
            tts_client: VibeVoice TTS client (optional, will create default)
            storage_service: Audio storage service (optional, will create based on config)
            max_concurrent: Maximum concurrent TTS requests
        """
        self.db = db_session
        audio_api_url = os.getenv("AUDIO_API_URL", "http://podforger-tts-api:5000")
        self.tts_client = tts_client or VibeVoiceClient(api_url=audio_api_url)
        self.storage = storage_service or create_storage_service()
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def generate_segment_audio_async(
        self,
        segment_id: int,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> str:
        """
        Generate audio for a single segment using async job pattern (DD-16).

        Submits TTS job and polls for completion without blocking HTTP connection.

        Args:
            segment_id: Segment database ID
            progress_callback: Optional callback(segment_id, progress_percent)

        Returns:
            Audio file path from shared storage

        Raises:
            ValueError: If segment not found or invalid
            RuntimeError: If generation fails
        """
        # Fetch segment from database
        segment = await self.db.get(EpisodeSegment, segment_id)
        if not segment:
            raise ValueError(f"Segment {segment_id} not found")

        if not segment.script_text:
            raise ValueError(f"Segment {segment_id} has no script text")

        # Update status to generating
        segment.status = "generating"
        await self.db.commit()

        try:
            # Get participating casters for this segment
            if not segment.participating_casters:
                raise ValueError(f"Segment {segment_id} has no participating casters")

            # Get caster voice files in order (Speaker 0, Speaker 1, etc.)
            voice_files = []
            language = None
            for caster_id in segment.participating_casters:
                caster = await self.db.get(Caster, caster_id)
                if not caster:
                    raise ValueError(f"Caster {caster_id} not found")
                voice_files.append(caster.voice_filename)
                # Use first caster's language for all
                if language is None:
                    language = caster.language_code

            # Calculate final path to check if file already exists
            # For integration testing, use simple path if Episode/Podcast not available
            episode = await self.db.get(Episode, segment.episode_id)

            if episode and hasattr(episode, 'podcast_id') and episode.podcast_id:
                podcast = await self.db.get(Podcast, episode.podcast_id)
                if podcast:
                    final_path = get_segment_audio_path(
                        podcast_id=podcast.podcast_id,
                        episode_number=episode.episode_number,
                        episode_date=episode.created_date,
                        segment_type=segment.segment_type,
                        segment_order=segment.segment_order,
                    )
                else:
                    # Fallback to simple path for testing
                    final_path = f"/output/segments/{segment.episode_id}/{segment_id}.mp3"
            else:
                # Fallback to simple path for testing
                final_path = f"/output/segments/{segment.episode_id}/{segment_id}.mp3"

            # CHECK: If final file already exists (from previous retry), use it
            from pathlib import Path

            if Path(final_path).exists():
                logger.info(
                    "segment_audio_file_already_exists",
                    segment_id=segment_id,
                    audio_file_path=final_path,
                    message="Skipping TTS job submission - file already exists from previous attempt",
                )

                # Extract duration - handle both WAV and MP3
                if final_path.lower().endswith(".mp3"):
                    from mutagen.mp3 import MP3

                    audio = MP3(final_path)
                    duration_seconds = audio.info.length
                else:
                    import wave

                    with wave.open(final_path, "rb") as wav:
                        frames = wav.getnframes()
                        rate = wav.getframerate()
                        duration_seconds = frames / float(rate)

                # Update segment and return
                segment.audio_file_path = final_path
                segment.audio_duration_seconds = duration_seconds
                segment.status = "completed"
                await self.db.commit()

                logger.info(
                    "segment_audio_generation_completed_from_existing",
                    segment_id=segment_id,
                    audio_uri=final_path,
                    duration_seconds=duration_seconds,
                )
                return final_path

            # Submit TTS job (DD-16 async pattern)
            async with self.semaphore:  # Limit concurrent job submissions
                job_id = await self.tts_client.submit_tts_job(
                    segment_id=segment_id,
                    script_text=segment.script_text,
                    voice_files=voice_files,
                    num_speakers=len(voice_files),
                    language=language,
                )

                logger.info(
                    "tts_job_submitted",
                    segment_id=segment_id,
                    job_id=job_id,
                )

                # Wait for job completion (polls every 5 seconds)
                audio_file_path = await self.tts_client.wait_for_tts_job_completion(
                    job_id=job_id,
                    progress_callback=lambda p: progress_callback(segment_id, p)
                    if progress_callback
                    else None,
                )

            # Add small delay to allow filesystem sync after job completion
            await asyncio.sleep(0.5)

            logger.info(
                "segment_audio_generated_async",
                segment_id=segment_id,
                audio_file_path=audio_file_path,
            )

            # Ensure directory exists for final path (already calculated above)
            ensure_directory_exists(final_path)

            # For async pattern, audio is already in shared storage
            # We need to move/copy it to the correct location
            if hasattr(self.storage, "upload_from_path"):
                # Copy from shared storage to S3 with new path
                object_key = final_path[8:] if final_path.startswith("/output/") else final_path
                s3_uri = await self.storage.upload_from_path(audio_file_path, object_key)
                final_uri = s3_uri
            else:
                # Using local storage - move file to standardized location
                from pathlib import Path

                # Get source path (remove file:// prefix if present)
                source_path = audio_file_path.replace("file://", "")

                # Check if final file already exists (from previous attempt that succeeded but failed to update DB)
                if Path(final_path).exists():
                    logger.info(
                        "final_file_already_exists_skipping_move",
                        segment_id=segment_id,
                        final_path=final_path,
                        source_path=source_path,
                    )
                    final_uri = final_path
                elif Path(source_path).exists():
                    # Move file to new location
                    try:
                        Path(source_path).rename(final_path)
                        final_uri = final_path
                        logger.info(
                            "file_moved_successfully",
                            segment_id=segment_id,
                            from_path=source_path,
                            to_path=final_path,
                        )
                    except Exception as move_error:
                        # Check one more time if final file exists (race condition)
                        if Path(final_path).exists():
                            logger.warning(
                                "move_failed_but_final_exists",
                                segment_id=segment_id,
                                error=str(move_error),
                                final_path=final_path,
                            )
                            final_uri = final_path
                        else:
                            raise
                else:
                    # Neither source nor final exists - this is the error case
                    raise FileNotFoundError(
                        f"Neither source file {source_path} nor final file {final_path} exists. "
                        f"Job completed but file is missing."
                    )

            # Extract duration (if storage supports it)
            try:
                duration_seconds = await self.storage.get_audio_duration(final_uri)
            except Exception:
                # Fallback: read duration from file metadata
                # Use final_uri (NEW location) instead of audio_file_path (OLD location)

                # If final_uri is relative (starts with /output/), prepend base path
                file_path_for_read = final_uri
                if final_uri.startswith("/output/") and hasattr(self.storage, "base_path"):
                    # Convert /output/file.wav to /mnt/.../tts_service/output/file.wav
                    file_path_for_read = str(
                        self.storage.base_path / final_uri[8:]
                    )  # Remove '/output/' prefix

                # Handle both WAV and MP3 files
                if file_path_for_read.lower().endswith(".mp3"):
                    # Use mutagen for MP3 duration
                    from mutagen.mp3 import MP3

                    audio = MP3(file_path_for_read)
                    duration_seconds = audio.info.length
                else:
                    # Use wave for WAV files
                    import wave

                    with wave.open(file_path_for_read, "rb") as wav:
                        frames = wav.getnframes()
                        rate = wav.getframerate()
                        duration_seconds = frames / float(rate)

            # Update segment in database
            segment.audio_file_path = final_uri
            segment.audio_duration_seconds = duration_seconds
            segment.status = "completed"
            await self.db.commit()

            logger.info(
                "segment_audio_generation_completed_async",
                segment_id=segment_id,
                audio_uri=final_uri,
                duration_seconds=duration_seconds,
            )

            return final_uri

        except Exception as e:
            # Mark as failed
            segment.status = "failed"
            segment.error_message = str(e)
            await self.db.commit()

            logger.error(
                "segment_audio_generation_failed_async",
                segment_id=segment_id,
                error=str(e),
            )
            raise RuntimeError(f"Audio generation failed for segment {segment_id}: {e}")

    async def generate_segment_audio(
        self,
        segment_id: int,
        max_retries: int = 3,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> str:
        """
        Generate audio for a single segment (LEGACY - synchronous pattern).

        DEPRECATED: Use generate_segment_audio_async() for non-blocking async pattern (DD-16).

        Args:
            segment_id: Segment database ID
            max_retries: Maximum retry attempts
            progress_callback: Optional callback(segment_id, progress_percent)

        Returns:
            S3 URI of generated audio

        Raises:
            ValueError: If segment not found or invalid
            RuntimeError: If generation fails after retries
        """
        # Fetch segment from database
        segment = await self.db.get(EpisodeSegment, segment_id)
        if not segment:
            raise ValueError(f"Segment {segment_id} not found")

        if not segment.script_text:
            raise ValueError(f"Segment {segment_id} has no script text")

        # Update status to generating
        segment.status = "generating"
        await self.db.commit()

        try:
            # Progress tracking - start
            if progress_callback:
                progress_callback(segment_id, 0)

            # Get participating casters for this segment
            if not segment.participating_casters:
                raise ValueError(f"Segment {segment_id} has no participating casters")

            # Get caster voice files in order (Speaker 0, Speaker 1, etc.)
            voice_files = []
            casters = []
            language = None
            for caster_id in segment.participating_casters:
                caster = await self.db.get(Caster, caster_id)
                if not caster:
                    raise ValueError(f"Caster {caster_id} not found")
                voice_files.append(caster.voice_filename)
                casters.append(caster)
                # Use first caster's language for all (or could make language per-segment)
                if language is None:
                    language = caster.language_code

            # Generate audio per speaker and merge
            if len(voice_files) == 1:
                # Single speaker - direct generation
                async with self.semaphore:  # Limit concurrent TTS requests
                    final_audio = await self.tts_client.generate_audio(
                        text=segment.script_text,
                        voice_file=voice_files[0],
                        language=language,
                    )
            else:
                # Multi-speaker - generate each speaker's audio separately and merge
                # Parse multi-speaker script to extract text for each speaker
                caster_scripts = await self._parse_multi_speaker_script(
                    segment.script_text,
                    segment.participating_casters
                )

                # Generate audio for each speaker
                audio_parts = []
                for caster_id in segment.participating_casters:
                    caster = next(c for c in casters if c.caster_id == caster_id)
                    caster_text = caster_scripts.get(caster_id, "")

                    if caster_text:
                        async with self.semaphore:
                            audio_data = await self.tts_client.generate_audio(
                                text=caster_text,
                                voice_file=caster.voice_filename,
                                language=language,
                            )
                            audio_parts.append(audio_data)

                # Merge audio parts
                if len(audio_parts) > 1:
                    final_audio = await self._merge_audio_parts(audio_parts)
                elif len(audio_parts) == 1:
                    final_audio = audio_parts[0]
                else:
                    raise ValueError(f"No audio generated for segment {segment_id}")

            # Upload to S3
            object_key = f"segments/{segment.episode_id}/{segment_id}.wav"
            s3_uri = await self.storage.upload_audio(final_audio, object_key)

            # Extract duration
            duration_seconds = await self.storage.get_audio_duration(s3_uri)

            # Update segment in database
            segment.audio_file_path = s3_uri
            segment.audio_duration_seconds = duration_seconds
            segment.status = "completed"
            await self.db.commit()

            # Progress tracking - complete
            if progress_callback:
                progress_callback(segment_id, 100)

            logger.info(
                "segment_audio_generation_completed",
                segment_id=segment_id,
                s3_uri=s3_uri,
                duration_seconds=duration_seconds,
            )

            return s3_uri

        except Exception as e:
            # Mark as failed
            segment.status = "failed"
            segment.error_message = str(e)
            await self.db.commit()

            logger.error(
                "segment_audio_generation_failed",
                segment_id=segment_id,
                error=str(e),
            )
            raise RuntimeError(f"Audio generation failed for segment {segment_id}: {e}")

    async def generate_all_segments(
        self,
        episode_id: int,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> list[str]:
        """
        Generate audio for all episode segments in parallel

        Args:
            episode_id: Episode database ID
            progress_callback: Optional callback(segment_id, progress_percent)

        Returns:
            List of S3 URIs for generated audio

        Raises:
            ValueError: If episode not found
            RuntimeError: If any generation fails
        """
        # Fetch all segments for episode
        result = await self.db.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .where(EpisodeSegment.status.in_(["pending", "failed"]))
            .order_by(EpisodeSegment.segment_order)
        )
        segments = list(result.scalars().all())

        if not segments:
            logger.warning("no_segments_to_generate", episode_id=episode_id)
            return []

        # Update episode status
        episode = await self.db.get(Episode, episode_id)
        if episode:
            episode.status = "generating_audio"
            await self.db.commit()

        # Generate audio for all segments sequentially (to avoid session concurrency issues)
        s3_uris = []
        try:
            for segment in segments:
                s3_uri = await self.generate_segment_audio_async(
                    segment_id=segment.segment_id,
                    progress_callback=progress_callback,
                )
                s3_uris.append(s3_uri)

            logger.info(
                "episode_audio_generation_completed",
                episode_id=episode_id,
                segments_generated=len(s3_uris),
            )

            return s3_uris

        except Exception as e:
            if episode:
                episode.status = "failed"
                await self.db.commit()

            logger.error(
                "episode_audio_generation_failed",
                episode_id=episode_id,
                error=str(e),
            )
            raise

    async def _parse_multi_speaker_script(
        self,
        script_text: str,
        participating_casters: list[int],
    ) -> dict[int, str]:
        """
        Parse multi-speaker script into caster-specific text

        Expected format:
        Speaker 1: Hello everyone!
        Speaker 2: Hi there!

        Args:
            script_text: Full script with speaker attributions
            participating_casters: List of caster IDs

        Returns:
            Dictionary mapping caster_id to their text
        """
        caster_scripts: dict[int, list[str]] = {cid: [] for cid in participating_casters}

        # Parse script line by line
        for line in script_text.split("\n"):
            line = line.strip()
            if not line:
                continue

            # Check for caster attribution pattern (supports both "Speaker N:" and "CASTER_N:")
            match = re.match(r"(?:Speaker|CASTER_)(\d+):\s*(.+)", line)
            if match:
                caster_index = int(match.group(1)) - 1  # Convert to 0-indexed
                text = match.group(2)

                if caster_index < len(participating_casters):
                    caster_id = participating_casters[caster_index]
                    caster_scripts[caster_id].append(text)
            else:
                # No attribution - assign to first caster
                if participating_casters:
                    caster_scripts[participating_casters[0]].append(line)

        # Join text for each caster
        return {caster_id: " ".join(texts) for caster_id, texts in caster_scripts.items() if texts}

    async def _merge_audio_parts(
        self,
        audio_parts: list[bytes],
    ) -> bytes:
        """
        Merge multiple audio parts into single audio file using FFmpeg amerge filter

        For multi-speaker segments, mixes audio properly using FFmpeg's amerge filter
        to avoid corrupted output from byte concatenation.

        Args:
            audio_parts: List of WAV audio data

        Returns:
            Merged WAV audio data

        Raises:
            RuntimeError: If FFmpeg fails to merge audio
        """
        import subprocess
        import tempfile
        from pathlib import Path

        # Write each audio part to temp file
        temp_files = []
        temp_dir = Path(tempfile.mkdtemp(prefix="audio_merge_"))

        try:
            for i, audio_data in enumerate(audio_parts):
                temp_path = temp_dir / f"part_{i}.wav"
                temp_path.write_bytes(audio_data)
                temp_files.append(temp_path)

            # Output file
            output_path = temp_dir / "merged.wav"

            # Build FFmpeg command with amerge filter
            # Pattern: ffmpeg -i part1.wav -i part2.wav -filter_complex "amerge=inputs=2" -ac 2 output.wav
            cmd = [
                "ffmpeg",
                *[arg for f in temp_files for arg in ["-i", str(f)]],
                "-filter_complex",
                f"amerge=inputs={len(temp_files)}",
                "-ac",
                "2",  # Stereo output
                "-y",  # Overwrite output file
                str(output_path),
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            # Read merged audio
            if not output_path.exists():
                raise RuntimeError("FFmpeg failed to create merged audio file")

            merged_audio = output_path.read_bytes()

            logger.info(
                "audio_parts_merged",
                num_parts=len(audio_parts),
                output_size_bytes=len(merged_audio),
            )

            return merged_audio

        except subprocess.CalledProcessError as e:
            logger.error(
                "audio_merge_failed",
                error=str(e),
                stderr=e.stderr,
            )
            raise RuntimeError(f"FFmpeg audio merge failed: {e.stderr}")

        finally:
            # Cleanup all temp files
            import shutil

            if temp_dir.exists():
                shutil.rmtree(temp_dir)
