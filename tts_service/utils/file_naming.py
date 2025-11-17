"""
Utilities for generating structured audio file paths.

Provides FilenameGenerator class for creating standardized paths for segment
and episode audio files with proper validation and sanitization.
"""

import re
from datetime import datetime


class FilenameGenerator:
    """Generate structured filenames for audio files."""

    @staticmethod
    def generate_segment_path(
        podcast_id: int,
        episode_number: int,
        segment_type: str,
        segment_order: int,
        date: datetime | None = None,
    ) -> str:
        """
        Generate relative path for segment audio file.

        Path format: podcast_<id>/episode_<num>/YYYYMMDD_Episode_<num>_<type>_<order>.mp3

        Args:
            podcast_id: Podcast ID from database
            episode_number: Episode number from database
            segment_type: Segment type (intro, news, topic, outro, etc.)
            segment_order: Segment order within episode
            date: Date for filename (default: today)

        Returns:
            Relative path string (e.g., "podcast_1/episode_5/20251109_Episode_5_intro_1.mp3")

        Raises:
            ValueError: If segment_type is invalid or IDs are not positive

        Example:
            >>> generate_segment_path(42, 5, "intro", 1, datetime(2025, 11, 9))
            "podcast_42/episode_5/20251109_Episode_5_intro_1.mp3"
        """
        # Validate inputs
        if podcast_id <= 0:
            raise ValueError(f"podcast_id must be positive, got {podcast_id}")

        if episode_number <= 0:
            raise ValueError(f"episode_number must be positive, got {episode_number}")

        valid_types = {'intro', 'news', 'main_transition', 'topic', 'quick_transition', 'outro'}
        if segment_type not in valid_types:
            raise ValueError(f"Invalid segment_type: {segment_type}. Must be one of {valid_types}")

        if segment_order <= 0:
            raise ValueError(f"segment_order must be positive, got {segment_order}")

        # Use provided date or current date
        if date is None:
            date = datetime.utcnow()

        date_str = date.strftime("%Y%m%d")

        # Build path
        filename = f"{date_str}_Episode_{episode_number}_{segment_type}_{segment_order}.mp3"
        relative_path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"

        return relative_path

    @staticmethod
    def generate_episode_path(
        podcast_id: int,
        podcast_title: str,
        episode_number: int,
    ) -> str:
        """
        Generate relative path for final episode audio file.

        Path format: podcast_<id>/episode_<num>/<sanitized_title>_Episode_<num>.mp3

        Args:
            podcast_id: Podcast ID from database
            podcast_title: Podcast title from database
            episode_number: Episode number from database

        Returns:
            Relative path string (e.g., "podcast_1/episode_5/Tech_News_Daily_Episode_5.mp3")

        Raises:
            ValueError: If podcast_title is empty or IDs are not positive

        Example:
            >>> generate_episode_path(42, "Tech News Daily", 5)
            "podcast_42/episode_5/Tech_News_Daily_Episode_5.mp3"
        """
        # Validate inputs
        if podcast_id <= 0:
            raise ValueError(f"podcast_id must be positive, got {podcast_id}")

        if episode_number <= 0:
            raise ValueError(f"episode_number must be positive, got {episode_number}")

        if not podcast_title or not podcast_title.strip():
            raise ValueError("podcast_title cannot be empty")

        # Sanitize title
        sanitized_title = FilenameGenerator.sanitize_title(podcast_title)

        # Build path
        filename = f"{sanitized_title}_Episode_{episode_number}.mp3"
        relative_path = f"podcast_{podcast_id}/episode_{episode_number}/{filename}"

        return relative_path

    @staticmethod
    def sanitize_title(title: str, max_length: int = 20) -> str:
        """
        Sanitize podcast title for use in filename.

        Rules:
        - Replace spaces with underscores
        - Replace all non-alphanumeric characters (except underscores) with underscores
        - Remove consecutive underscores
        - Truncate to max_length characters
        - Strip leading/trailing underscores

        Args:
            title: Raw podcast title from database
            max_length: Maximum length (default: 20)

        Returns:
            Sanitized title safe for filesystem

        Example:
            >>> sanitize_title("Tech/News: AI & ML!")
            "Tech_News_AI_ML"

            >>> sanitize_title("This Is A Very Long Podcast Title", max_length=20)
            "This_Is_A_Very_Long"
        """
        # Replace spaces with underscores
        sanitized = title.replace(" ", "_")

        # Replace all non-alphanumeric characters (except underscores) with underscores
        # This handles / \ : * ? " < > | & ! and any other special chars
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', sanitized)

        # Remove consecutive underscores
        sanitized = re.sub(r'_+', '_', sanitized)

        # Truncate to max length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]

        # Strip leading/trailing underscores
        sanitized = sanitized.strip('_')

        return sanitized
