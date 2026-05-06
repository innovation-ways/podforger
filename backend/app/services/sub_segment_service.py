"""
Sub-Segment Service for F111 - TTS Parallelization.

Handles management of sub-segments and audio concatenation for parallel TTS processing.

Sub-segment Creation:
- **New episodes (F111+)**: Sub-segments are created during script generation in
  ScriptGenerationService._create_news_sub_segments(), which preserves individual
  LLM-generated scripts for each article/intro/outro.
- **Legacy episodes**: The create_news_sub_segments() method falls back to parsing
  the concatenated script using markers. This is kept for backward compatibility
  but typically results in a single sub-segment for unmarked scripts.

This service provides:
- get_sub_segments(): Retrieve existing sub-segments for a segment
- create_news_sub_segments(): Legacy fallback for parsing older scripts
- update_sub_segment_status(): Update status of a sub-segment
- concatenate_audio_files(): Combine sub-segment audio into segment audio
"""

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.episode import EpisodeSegment
from app.models.episode_sub_segment import (
    EpisodeSubSegment,
    SubSegmentStatus,
    SubSegmentType,
)

logger = structlog.get_logger(__name__)


class SubSegmentCreationError(Exception):
    """Raised when sub-segment creation fails."""

    pass


class AudioConcatenationError(Exception):
    """Raised when audio concatenation fails."""

    pass


class SubSegmentService:
    """
    Service for managing episode sub-segments.

    F111: Enables parallel TTS processing for news segments by splitting
    them into sub-segments (intro, articles, transitions, outro) that
    can be processed concurrently.
    """

    def __init__(self, db_session: AsyncSession):
        """
        Initialize sub-segment service.

        Args:
            db_session: Database session
        """
        self.db = db_session

    async def _fetch_from_tts_service(
        self,
        source_path: str,
        local_path: str,
    ) -> str:
        """
        Fetch audio file from remote TTS service via HTTP.

        When TTS runs on a different server, files need to be fetched via HTTP
        from the TTS service's /api/audio/{filename} endpoint.

        Args:
            source_path: Original source path (e.g., /output/job_123.mp3)
            local_path: Local path to save the fetched file

        Returns:
            Path to the locally saved file

        Raises:
            RuntimeError: If fetch fails
        """
        if not settings.TTS_SERVICE_URL:
            raise RuntimeError(
                f"TTS_SERVICE_URL not configured but source file not found locally: {source_path}"
            )

        # Extract filename from source path
        filename = Path(source_path).name

        # Build URL to fetch the file
        url = f"{settings.TTS_SERVICE_URL.rstrip('/')}/api/audio/{filename}"

        logger.info(
            "fetching_audio_from_tts_service",
            source_path=source_path,
            url=url,
            local_path=local_path,
        )

        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.get(url)
                response.raise_for_status()

                # Ensure directory exists
                Path(local_path).parent.mkdir(parents=True, exist_ok=True)

                # Write to local file
                with open(local_path, "wb") as f:
                    f.write(response.content)

                logger.info(
                    "audio_fetched_from_tts_service",
                    url=url,
                    local_path=local_path,
                    size_bytes=len(response.content),
                )

                return local_path

        except httpx.HTTPStatusError as e:
            raise RuntimeError(
                f"Failed to fetch audio from TTS service: HTTP {e.response.status_code} for {url}"
            ) from e
        except httpx.RequestError as e:
            raise RuntimeError(f"Failed to connect to TTS service at {url}: {e}") from e

    async def _ensure_local_file(self, source_path: str) -> str:
        """
        Ensure a file is available locally, fetching from TTS service if needed.

        Args:
            source_path: Path to the audio file (may be remote)

        Returns:
            Path to local file (may be in /tmp if fetched remotely)

        Raises:
            RuntimeError: If file cannot be made available locally
        """
        # Remove file:// prefix if present
        source_path = source_path.replace("file://", "")
        source = Path(source_path)

        # If file exists locally, use it
        if source.exists():
            return source_path

        # If TTS service URL configured, try to fetch
        if settings.TTS_SERVICE_URL:
            local_path = f"/tmp/tts_audio/{source.name}"
            await self._fetch_from_tts_service(source_path, local_path)
            return local_path

        raise RuntimeError(f"Audio file not found: {source_path}")

    def parse_news_script(self, script: str) -> dict[str, Any]:
        """
        Parse news segment script into sections.

        .. deprecated::
            This method is kept for backward compatibility with episodes created
            before F111 (sub-segment creation during script generation). New episodes
            have sub-segments created directly in ScriptGenerationService._create_news_sub_segments()
            with the individual LLM-generated scripts preserved.

            For legacy episodes without pre-created sub-segments, this method falls back
            to parsing the concatenated script using markers. However, since older episodes
            don't have markers, this typically creates a single sub-segment with the full script.

            Consider re-generating scripts for old episodes to benefit from parallel TTS.

        Expected markers in script (legacy format):
        - [INTRO] - Opening of news segment
        - [ARTICLE_N] - Individual article content
        - [TRANSITION] - Transition between articles
        - [OUTRO] - Closing of news segment

        Args:
            script: Full news segment script text

        Returns:
            Dictionary with keys: intro, articles, transitions, outro
        """
        result: dict[str, Any] = {
            "intro": "",
            "articles": [],
            "transitions": [],
            "outro": "",
        }

        if not script:
            return result

        # Split by markers
        # Pattern matches [INTRO], [ARTICLE_1], [TRANSITION], [OUTRO], etc.
        pattern = r"\[(INTRO|ARTICLE_\d+|TRANSITION|OUTRO)\]"

        parts = re.split(pattern, script)

        current_section = None
        current_content = ""

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Check if this is a marker
            if part == "INTRO":
                if current_section:
                    self._store_section(result, current_section, current_content)
                current_section = "intro"
                current_content = ""
            elif part.startswith("ARTICLE_"):
                if current_section:
                    self._store_section(result, current_section, current_content)
                current_section = "article"
                current_content = ""
            elif part == "TRANSITION":
                if current_section:
                    self._store_section(result, current_section, current_content)
                current_section = "transition"
                current_content = ""
            elif part == "OUTRO":
                if current_section:
                    self._store_section(result, current_section, current_content)
                current_section = "outro"
                current_content = ""
            else:
                # This is content
                current_content += part

        # Store last section
        if current_section:
            self._store_section(result, current_section, current_content)

        return result

    def _store_section(self, result: dict[str, Any], section: str, content: str) -> None:
        """Store parsed content in result dictionary."""
        content = content.strip()
        if not content:
            return

        if section == "intro":
            result["intro"] = content
        elif section == "article":
            result["articles"].append(content)
        elif section == "transition":
            result["transitions"].append(content)
        elif section == "outro":
            result["outro"] = content

    async def create_news_sub_segments(
        self,
        segment: EpisodeSegment,
        articles: list[Any] | None = None,
    ) -> list[EpisodeSubSegment]:
        """
        Create sub-segments from a news segment by parsing script markers.

        .. deprecated::
            This method is now a legacy fallback for episodes created before F111.
            New episodes have sub-segments created directly during script generation
            via ScriptGenerationService._create_news_sub_segments(), which preserves
            the individual LLM-generated scripts for each sub-segment.

            This method is only used when processing older episodes that don't have
            pre-existing sub-segments in the database. It attempts to parse the
            concatenated script using markers, but legacy scripts without markers
            will result in a single sub-segment containing the full script.

        Parses the segment script and creates individual sub-segments
        for intro, each article, transitions, and outro.

        Args:
            segment: News segment to split
            articles: Optional list of article objects with article_id

        Returns:
            List of created EpisodeSubSegment instances

        Raises:
            SubSegmentCreationError: If segment is not a news segment
        """
        if segment.segment_type != "news":
            raise SubSegmentCreationError(
                f"Cannot create sub-segments for non-news segment type: {segment.segment_type}"
            )

        articles = articles or []
        parsed = self.parse_news_script(segment.script_text)
        sub_segments: list[EpisodeSubSegment] = []
        order = 0

        # Create intro sub-segment
        if parsed["intro"]:
            intro_sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=order,
                sub_segment_type=SubSegmentType.NEWS_INTRO.value,
                script_text=parsed["intro"],
                status=SubSegmentStatus.PENDING.value,
            )
            sub_segments.append(intro_sub)
            order += 1

        # Create article sub-segments
        for i, article_content in enumerate(parsed["articles"]):
            # Get article_id if available
            article_id = None
            if i < len(articles):
                article_id = getattr(articles[i], "article_id", None)

            article_sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=order,
                sub_segment_type=SubSegmentType.ARTICLE.value,
                script_text=article_content,
                article_id=article_id,
                status=SubSegmentStatus.PENDING.value,
            )
            sub_segments.append(article_sub)
            order += 1

            # Add transition after article (except last one)
            if i < len(parsed["articles"]) - 1:
                # Use parsed transition if available
                transition_content = ""
                if i < len(parsed["transitions"]):
                    transition_content = parsed["transitions"][i]

                if transition_content:
                    transition_sub = EpisodeSubSegment(
                        segment_id=segment.segment_id,
                        sub_segment_order=order,
                        sub_segment_type=SubSegmentType.ARTICLE_TRANSITION.value,
                        script_text=transition_content,
                        status=SubSegmentStatus.PENDING.value,
                    )
                    sub_segments.append(transition_sub)
                    order += 1

        # Create outro sub-segment
        if parsed["outro"]:
            outro_sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=order,
                sub_segment_type=SubSegmentType.NEWS_OUTRO.value,
                script_text=parsed["outro"],
                status=SubSegmentStatus.PENDING.value,
            )
            sub_segments.append(outro_sub)

        # If no markers found, create single sub-segment with all content
        if not sub_segments and segment.script_text:
            single_sub = EpisodeSubSegment(
                segment_id=segment.segment_id,
                sub_segment_order=0,
                sub_segment_type=SubSegmentType.ARTICLE.value,
                script_text=segment.script_text,
                status=SubSegmentStatus.PENDING.value,
            )
            sub_segments.append(single_sub)

        # Persist to database
        if sub_segments:
            self.db.add_all(sub_segments)
            await self.db.commit()
            for sub in sub_segments:
                await self.db.refresh(sub)

        logger.info(
            "news_sub_segments_created",
            segment_id=segment.segment_id,
            sub_segment_count=len(sub_segments),
            article_count=len([s for s in sub_segments if s.sub_segment_type == "article"]),
        )

        return sub_segments

    async def get_sub_segments(self, segment_id: int) -> list[EpisodeSubSegment]:
        """
        Get all sub-segments for a segment, ordered by sub_segment_order.

        Args:
            segment_id: Parent segment ID

        Returns:
            List of sub-segments in order
        """
        result = await self.db.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment_id)
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        return list(result.scalars().all())

    async def get_pending_sub_segments(self, segment_id: int) -> list[EpisodeSubSegment]:
        """
        Get pending sub-segments for a segment.

        Args:
            segment_id: Parent segment ID

        Returns:
            List of pending sub-segments
        """
        result = await self.db.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment_id)
            .where(EpisodeSubSegment.status == SubSegmentStatus.PENDING.value)
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        return list(result.scalars().all())

    async def mark_as_generating(self, sub_segment_id: int) -> None:
        """Mark sub-segment as generating audio."""
        sub_segment = await self.db.get(EpisodeSubSegment, sub_segment_id)
        if sub_segment:
            sub_segment.mark_as_generating()
            await self.db.commit()

    async def mark_as_completed(
        self,
        sub_segment_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
    ) -> None:
        """
        Mark sub-segment as completed with audio metadata.

        Args:
            sub_segment_id: Sub-segment ID
            audio_file_path: Path to generated audio
            audio_duration_seconds: Audio duration in seconds
        """
        sub_segment = await self.db.get(EpisodeSubSegment, sub_segment_id)
        if sub_segment:
            sub_segment.mark_as_completed(audio_file_path, audio_duration_seconds)
            await self.db.commit()

    async def mark_as_failed(self, sub_segment_id: int, error_message: str) -> None:
        """
        Mark sub-segment as failed.

        Args:
            sub_segment_id: Sub-segment ID
            error_message: Error description
        """
        sub_segment = await self.db.get(EpisodeSubSegment, sub_segment_id)
        if sub_segment:
            sub_segment.mark_as_failed(error_message)
            await self.db.commit()

    async def concatenate_sub_segment_audio(
        self,
        sub_segments: list[EpisodeSubSegment],
        output_path: str,
    ) -> str:
        """
        Concatenate audio files from sub-segments into single file.

        Uses FFmpeg to concatenate audio files in sub_segment_order.
        If files are on a remote TTS service, fetches them first via HTTP.

        Args:
            sub_segments: List of sub-segments with audio
            output_path: Output file path for concatenated audio

        Returns:
            Path to concatenated audio file

        Raises:
            AudioConcatenationError: If concatenation fails
        """
        if not sub_segments:
            raise AudioConcatenationError("No sub-segments to concatenate")

        # Sort by sub_segment_order
        sorted_subs = sorted(sub_segments, key=lambda s: s.sub_segment_order)

        # Validate all have audio files
        for sub in sorted_subs:
            if not sub.audio_file_path:
                raise AudioConcatenationError(
                    f"Sub-segment {sub.sub_segment_id} is missing audio file path"
                )

        # Ensure all audio files are available locally (fetch from TTS service if needed)
        local_paths: list[str] = []
        for sub in sorted_subs:
            try:
                if sub.audio_file_path is None:
                    raise AudioConcatenationError(
                        f"Sub-segment {sub.sub_segment_id} has no audio file path"
                    )
                local_path = await self._ensure_local_file(sub.audio_file_path)
                local_paths.append(local_path)
            except RuntimeError as e:
                raise AudioConcatenationError(
                    f"Failed to get audio file for sub-segment {sub.sub_segment_id}: {e}"
                ) from e

        # Create temp file for FFmpeg concat list
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            concat_list_path = f.name
            for local_path in local_paths:
                # FFmpeg concat format: file 'path'
                f.write(f"file '{local_path}'\n")

        try:
            # Ensure output directory exists
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)

            # Run FFmpeg concatenation
            cmd = [
                "ffmpeg",
                "-y",  # Overwrite output
                "-f",
                "concat",
                "-safe",
                "0",  # Allow absolute paths
                "-i",
                concat_list_path,
                "-c",
                "copy",  # Copy codec (no re-encoding)
                output_path,
            ]

            subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            logger.info(
                "sub_segment_audio_concatenated",
                segment_count=len(sorted_subs),
                output_path=output_path,
            )

            return output_path

        except subprocess.CalledProcessError as e:
            error_msg = f"FFmpeg concatenation failed: {e.stderr}"
            logger.error(
                "audio_concatenation_failed",
                error=error_msg,
                stderr=e.stderr,
            )
            raise AudioConcatenationError(error_msg) from e
        except Exception as e:
            error_msg = f"Audio concatenation failed: {e}"
            logger.error("audio_concatenation_failed", error=str(e))
            raise AudioConcatenationError(error_msg) from e
        finally:
            # Clean up temp concat list file
            try:
                Path(concat_list_path).unlink()
            except Exception:
                pass

            # Clean up any temp files fetched from TTS service
            for local_path in local_paths:
                if local_path.startswith("/tmp/tts_audio/"):
                    try:
                        Path(local_path).unlink()
                    except Exception:
                        pass

    async def get_total_duration(self, sub_segments: list[EpisodeSubSegment]) -> float:
        """
        Calculate total audio duration from sub-segments.

        Args:
            sub_segments: List of sub-segments with audio

        Returns:
            Total duration in seconds
        """
        return sum(
            sub.audio_duration_seconds or 0.0
            for sub in sub_segments
            if sub.status == SubSegmentStatus.AUDIO_GENERATED.value
        )
