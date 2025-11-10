"""
Audio Path Utilities

Generates standardized paths for episode and segment audio files according to DD-F055.
"""

import re
from datetime import datetime
from pathlib import Path


def sanitize_filename(text: str) -> str:
    """
    Sanitize text for use in filenames

    Args:
        text: Raw text to sanitize

    Returns:
        Sanitized filename-safe string
    """
    # Remove invalid filename characters
    text = re.sub(r'[<>:"/\\|?*]', '', text)
    # Replace spaces with underscores
    text = text.replace(' ', '_')
    # Remove multiple underscores
    text = re.sub(r'_+', '_', text)
    # Trim underscores from ends
    text = text.strip('_')
    # Limit length
    return text[:100]


def get_segment_audio_path(
    podcast_id: int,
    episode_number: int,
    episode_date: datetime,
    segment_type: str,
    segment_order: int,
) -> str:
    """
    Generate standardized path for segment audio file

    Format: /output/podcast_<podcast_id>/episode_<episode_number>/YYYYMMDD_Episode_<episode_number>_<segment_type>_<segment_order>.mp3

    Args:
        podcast_id: Podcast database ID
        episode_number: Episode number
        episode_date: Episode date for YYYYMMDD prefix
        segment_type: Segment type (intro, news, topic, outro, etc.)
        segment_order: Segment order number

    Returns:
        Full path string for segment audio file
    """
    date_str = episode_date.strftime("%Y%m%d")
    filename = f"{date_str}_Episode_{episode_number}_{segment_type}_{segment_order}.mp3"

    return f"/output/podcast_{podcast_id}/episode_{episode_number}/{filename}"


def get_episode_audio_path(
    podcast_id: int,
    episode_number: int,
    episode_title: str,
) -> str:
    """
    Generate standardized path for final episode audio file

    Format: /output/podcast_<podcast_id>/episode_<episode_number>/<sanitized_title>_Episode_<episode_number>.mp3

    Args:
        podcast_id: Podcast database ID
        episode_number: Episode number
        episode_title: Episode title to sanitize

    Returns:
        Full path string for episode audio file
    """
    sanitized_title = sanitize_filename(episode_title)
    filename = f"{sanitized_title}_Episode_{episode_number}.mp3"

    return f"/output/podcast_{podcast_id}/episode_{episode_number}/{filename}"


def ensure_directory_exists(file_path: str) -> None:
    """
    Ensure directory for file path exists

    Args:
        file_path: Full file path
    """
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
