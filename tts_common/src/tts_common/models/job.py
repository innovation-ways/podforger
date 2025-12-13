"""
TTS Job model.

Defines the TTSJob dataclass representing a TTS processing job.
"""

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class TTSJob:
    """
    TTS job from database.

    Represents a single TTS processing job with all necessary information
    to generate audio from script text.

    Attributes:
        job_id: Unique job identifier
        segment_id: ID of the episode segment this job is for
        script_text: The text to convert to speech
        voice_files: List of voice file paths to use
        num_speakers: Number of speakers in the script
        language_code: ISO language code (e.g., 'en', 'es')
        retry_count: Number of times this job has been retried
        max_retries: Maximum allowed retry attempts
    """

    job_id: int
    segment_id: int
    script_text: str
    voice_files: list[str]
    num_speakers: int
    language_code: str
    retry_count: int
    max_retries: int

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "TTSJob":
        """
        Create TTSJob from database row.

        Handles JSON parsing of voice_files if stored as JSON string.

        Args:
            row: Dictionary from database query

        Returns:
            TTSJob instance

        Example:
            ```python
            row = await db.fetchrow("SELECT * FROM tts_jobs WHERE job_id = $1", job_id)
            job = TTSJob.from_row(row)
            ```
        """
        voice_files = row["voice_files"]

        # Parse JSON string if needed (asyncpg may return JSONB as string)
        if isinstance(voice_files, str):
            voice_files = json.loads(voice_files)

        return cls(
            job_id=row["job_id"],
            segment_id=row["segment_id"],
            script_text=row["script_text"],
            voice_files=voice_files,
            num_speakers=row["num_speakers"],
            language_code=row["language_code"],
            retry_count=row["retry_count"],
            max_retries=row["max_retries"],
        )

    def __repr__(self) -> str:
        """Return string representation of job."""
        return (
            f"TTSJob(job_id={self.job_id}, segment_id={self.segment_id}, "
            f"num_speakers={self.num_speakers}, language_code='{self.language_code}', "
            f"retry_count={self.retry_count}/{self.max_retries})"
        )
