"""
Progress Tracker (DD-F007 Phase 2)

Tracks TTS job progress with 5% threshold to reduce database writes.
"""

import structlog

logger = structlog.get_logger()


class ProgressTracker:
    """
    Track job progress with threshold-based updates.

    Only updates database when progress changes by >= 5% to reduce DB load.
    """

    def __init__(self, threshold_percent: int = 5):
        """
        Initialize progress tracker.

        Args:
            threshold_percent: Minimum change to trigger DB update (default: 5%)
        """
        self.threshold = threshold_percent
        self.last_reported = {}  # {job_id: last_percent}

    async def update(self, job_id: int, percent: int, db) -> bool:
        """
        Update progress if threshold exceeded.

        Args:
            job_id: Job ID
            percent: Current progress (0-100)
            db: Database connection

        Returns:
            True if database was updated, False if skipped
        """
        # Validate percent
        percent = max(0, min(100, percent))

        # Get last reported progress
        last = self.last_reported.get(job_id, -1)

        # Always update at 0% and 100%, or if threshold exceeded
        should_update = (
            percent == 0 or
            percent == 100 or
            abs(percent - last) >= self.threshold
        )

        if should_update:
            await db.execute(
                "UPDATE tts_jobs SET progress_percent = $1 WHERE job_id = $2",
                percent,
                job_id
            )

            self.last_reported[job_id] = percent

            logger.debug(
                "progress_updated",
                job_id=job_id,
                percent=percent,
                last=last
            )

            return True

        return False

    def reset(self, job_id: int):
        """Reset tracking for job (call after completion)"""
        self.last_reported.pop(job_id, None)
