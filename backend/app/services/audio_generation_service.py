"""
Audio Generation Service

Handles segment-by-segment TTS audio generation with multi-speaker support.

F111: Added parallel TTS processing integration with feature flag control.
"""

import asyncio
import re
from collections.abc import Callable
from typing import cast

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.episode import Episode, EpisodeSegment
from app.models.podcast import Podcast
from app.services.audio_storage_service import AudioStorageService
from app.services.config_service import get_config_value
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
        self.tts_client = tts_client or VibeVoiceClient()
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
            voice_files: list[str] = []
            language = None
            for caster_id in segment.participating_casters:
                caster = await self.db.get(Caster, caster_id)
                if not caster:
                    raise ValueError(f"Caster {caster_id} not found")
                if not caster.voice_filename:
                    raise ValueError(f"Caster {caster_id} has no voice_filename")
                voice_files.append(caster.voice_filename)
                # Use first caster's language for all
                if language is None:
                    language = caster.language_code

            # Calculate final path to check if file already exists
            # For integration testing, use simple path if Episode/Podcast not available
            episode = await self.db.get(Episode, segment.episode_id)
            podcast = None  # Initialize to avoid NameError in else branch

            if episode and hasattr(episode, "podcast_id") and episode.podcast_id:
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

            # Get TTS provider from podcast (F085 multi-provider support)
            tts_provider = "vibevoice"  # Default
            if podcast:
                tts_provider = getattr(podcast, "tts_provider", "vibevoice") or "vibevoice"

            # Submit TTS job (DD-16 async pattern - F090 direct DB)
            async with self.semaphore:  # Limit concurrent job submissions
                job_id = await self.tts_client.submit_tts_job(
                    db=self.db,
                    segment_id=segment_id,
                    script_text=segment.script_text,
                    voice_files=voice_files,
                    num_speakers=len(voice_files),
                    language=language or "en",
                    tts_provider=tts_provider,
                )

                logger.info(
                    "tts_job_submitted",
                    segment_id=segment_id,
                    job_id=job_id,
                )

                # Wait for job completion (polls database every 5 seconds)
                audio_file_path = await self.tts_client.wait_for_tts_job_completion(
                    db=self.db,
                    job_id=job_id,
                    progress_callback=lambda p: (
                        progress_callback(segment_id, p) if progress_callback else None
                    ),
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
                import subprocess
                from pathlib import Path

                # Get source path (remove file:// prefix if present)
                source_path = audio_file_path.replace("file://", "")

                # Check if final file already exists (from previous attempt that succeeded but failed to update DB)
                if Path(final_path).exists():
                    # Verify the existing file is valid (not a WAV file with .mp3 extension)
                    valid_existing = True
                    if final_path.lower().endswith(".mp3"):
                        try:
                            from mutagen.mp3 import MP3

                            MP3(final_path)
                        except Exception:
                            logger.warning(
                                "existing_mp3_invalid_will_regenerate",
                                segment_id=segment_id,
                                final_path=final_path,
                            )
                            valid_existing = False
                            Path(final_path).unlink()  # Remove corrupt file

                    if valid_existing:
                        logger.info(
                            "final_file_already_exists_skipping_move",
                            segment_id=segment_id,
                            final_path=final_path,
                            source_path=source_path,
                        )
                        final_uri = final_path
                    # If not valid, fall through to regeneration below
                    else:
                        final_uri = None  # Will be set below
                else:
                    final_uri = None  # Will be set below

                # Process file if needed (either final doesn't exist or was invalid)
                if final_uri is None and Path(source_path).exists():
                    # Check if source is WAV and final is MP3 - need to convert
                    if source_path.lower().endswith(".wav") and final_path.lower().endswith(".mp3"):
                        try:
                            # Convert WAV to MP3 using ffmpeg
                            cmd = [
                                "ffmpeg",
                                "-y",  # Overwrite output
                                "-i",
                                source_path,
                                "-codec:a",
                                "libmp3lame",
                                "-b:a",
                                "192k",
                                final_path,
                            ]
                            subprocess.run(cmd, capture_output=True, check=True)
                            final_uri = final_path
                            logger.info(
                                "wav_converted_to_mp3",
                                segment_id=segment_id,
                                from_path=source_path,
                                to_path=final_path,
                            )
                            # Optionally remove source WAV to save space
                            try:
                                Path(source_path).unlink()
                            except Exception:
                                pass  # Not critical if cleanup fails
                        except subprocess.CalledProcessError as e:
                            logger.error(
                                "wav_to_mp3_conversion_failed",
                                segment_id=segment_id,
                                error=str(e),
                                stderr=e.stderr.decode() if e.stderr else None,
                            )
                            raise RuntimeError(f"Failed to convert WAV to MP3: {e}") from e
                    else:
                        # Same format or non-standard - just move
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
                elif final_uri is None:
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

            return cast(str, final_uri)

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
            raise RuntimeError(f"Audio generation failed for segment {segment_id}: {e}") from e

    async def generate_segment_audio(
        self,
        segment_id: int,
        max_retries: int = 3,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> str:
        """
        Generate audio for a single segment (LEGACY - synchronous pattern).

        DEPRECATED: Use generate_segment_audio_async() for non-blocking async pattern (DD-16/F090).

        Raises:
            NotImplementedError: Always - this legacy method is no longer supported.
                Use generate_segment_audio_async() instead.
        """
        raise NotImplementedError(
            "Legacy synchronous generate_segment_audio() is no longer supported. "
            "Use generate_segment_audio_async() for the async job pattern (DD-16/F090)."
        )

    async def _is_parallel_tts_enabled(self) -> bool:
        """Check if parallel TTS processing is enabled via feature flag."""
        try:
            value = await get_config_value(self.db, "parallel_tts", "enabled", "true")
            return str(value).lower() in ("true", "1", "yes")
        except Exception as e:
            logger.warning("parallel_tts_config_check_failed", error=str(e))
            return True

    async def generate_all_segments(
        self,
        episode_id: int,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> list[str]:
        """
        Generate audio for all episode segments.

        F111: Uses parallel TTS processing if enabled via feature flag.
        Falls back to sequential processing for backward compatibility.

        Args:
            episode_id: Episode database ID
            progress_callback: Optional callback(segment_id, progress_percent)

        Returns:
            List of S3 URIs for generated audio

        Raises:
            ValueError: If episode not found
            RuntimeError: If any generation fails
        """
        # Check feature flag for parallel processing
        use_parallel = await self._is_parallel_tts_enabled()

        if use_parallel:
            return await self._generate_all_segments_parallel(episode_id, progress_callback)
        else:
            return await self._generate_all_segments_sequential(episode_id, progress_callback)

    async def _generate_all_segments_parallel(
        self,
        episode_id: int,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> list[str]:
        """
        Generate audio for all segments using parallel TTS processing (F111).

        Uses ParallelTTSService for concurrent job submission and polling.

        Args:
            episode_id: Episode database ID
            progress_callback: Optional callback(segment_id, progress_percent)

        Returns:
            List of audio file paths in segment order
        """
        from app.services.parallel_tts_service import ParallelTTSService

        logger.info(
            "parallel_tts_generation_starting",
            episode_id=episode_id,
        )

        # Update episode status
        episode = await self.db.get(Episode, episode_id)
        if episode:
            episode.status = "generating_audio"
            await self.db.commit()

        try:
            # Create parallel TTS service
            parallel_service = ParallelTTSService(
                db_session=self.db,
                tts_client=self.tts_client,
            )

            # Progress wrapper
            def parallel_progress(percent: int, stage: str) -> None:
                if progress_callback:
                    # Map parallel progress to segment-based callback
                    progress_callback(episode_id, percent)

            # Process all segments in parallel
            audio_paths = await parallel_service.process_episode_parallel(
                episode_id=episode_id,
                progress_callback=parallel_progress,
            )

            logger.info(
                "parallel_tts_generation_completed",
                episode_id=episode_id,
                segment_count=len(audio_paths),
            )

            return audio_paths

        except Exception as e:
            if episode:
                from app.services.episode_service import EpisodeService
                from app.services.episode_state_machine import EpisodeStatus

                episode_service = EpisodeService(self.db)
                try:
                    await episode_service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception as transition_error:
                    logger.warning(
                        "transition_state_failed_fallback_to_direct",
                        episode_id=episode_id,
                        error=str(transition_error),
                    )
                    episode.status = "failed"
                    await self.db.commit()

            logger.error(
                "parallel_tts_generation_failed",
                episode_id=episode_id,
                error=str(e),
            )
            raise

    async def _generate_all_segments_sequential(
        self,
        episode_id: int,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> list[str]:
        """
        Generate audio for all episode segments sequentially (legacy behavior).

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
                # Use EpisodeService.transition_state to ensure cleanup of article/topic associations
                from app.services.episode_service import EpisodeService
                from app.services.episode_state_machine import EpisodeStatus

                episode_service = EpisodeService(self.db)
                try:
                    await episode_service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception as transition_error:
                    # If transition fails, fall back to direct update
                    logger.warning(
                        "transition_state_failed_fallback_to_direct",
                        episode_id=episode_id,
                        error=str(transition_error),
                    )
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

            subprocess.run(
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
            raise RuntimeError(f"FFmpeg audio merge failed: {e.stderr}") from None

        finally:
            # Cleanup all temp files
            import shutil

            if temp_dir.exists():
                shutil.rmtree(temp_dir)
