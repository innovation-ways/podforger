"""
Segment Service for audio streaming (F058).

Handles streaming of segment audio files.
"""

import os
from typing import Tuple

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import EpisodeSegment

logger = structlog.get_logger()


class SegmentService:
    """
    Service for episode segment operations.

    Features:
    - Audio file streaming from disk
    - Content-type detection
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize SegmentService.

        Args:
            session: Async SQLAlchemy session
        """
        self.session = session

    async def get_segment_audio(self, segment_id: int) -> Tuple[bytes, str]:
        """
        Get audio data for segment (F058).

        Args:
            segment_id: Segment ID

        Returns:
            Tuple of (audio_bytes, content_type)

        Raises:
            ValueError: Segment not found or no audio file
            FileNotFoundError: Audio file doesn't exist on disk
        """
        # Get segment
        result = await self.session.execute(
            select(EpisodeSegment).where(EpisodeSegment.segment_id == segment_id)
        )
        segment = result.scalar_one_or_none()

        if not segment:
            raise ValueError(f"Segment {segment_id} not found")

        if not segment.audio_file_path:
            raise ValueError(f"No audio file for segment {segment_id}")

        # Check if file exists
        if not os.path.exists(segment.audio_file_path):
            logger.error(
                "audio_file_not_found",
                segment_id=segment_id,
                path=segment.audio_file_path
            )
            raise FileNotFoundError(f"Audio file not found: {segment.audio_file_path}")

        # Read audio file
        with open(segment.audio_file_path, 'rb') as f:
            audio_bytes = f.read()

        # Determine content type from file extension
        ext = os.path.splitext(segment.audio_file_path)[1].lower()
        content_type_map = {
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.ogg': 'audio/ogg',
            '.m4a': 'audio/mp4',
            '.flac': 'audio/flac',
        }
        content_type = content_type_map.get(ext, 'audio/mpeg')  # Default to mp3

        logger.info(
            "segment_audio_retrieved",
            segment_id=segment_id,
            size_bytes=len(audio_bytes),
            content_type=content_type
        )

        return audio_bytes, content_type
