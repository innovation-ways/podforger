"""
ScheduleRunHistoryService (DD-F060).

Service layer for schedule run history management operations.
Tracks execution history for scheduled tasks with 30-day retention.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from sqlalchemy import and_, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.schedule_run_history import ScheduleRunHistory

logger = structlog.get_logger(__name__)


class ScheduleRunHistoryService:
    """Service for schedule run history management."""

    DEFAULT_RETENTION_DAYS = 30

    def __init__(self, session: AsyncSession):
        self.session = session

    # =========================================================================
    # Query Methods
    # =========================================================================

    async def get_history_by_schedule(
        self,
        schedule_id: int,
        limit: int = 50,
        offset: int = 0,
        status_filter: str | None = None
    ) -> list[dict]:
        """
        Get run history for a specific schedule.

        Args:
            schedule_id: Schedule ID
            limit: Maximum number of records to return
            offset: Number of records to skip
            status_filter: Optional status filter (success, failed, skipped_quota)

        Returns:
            List of run history dictionaries
        """
        query = select(ScheduleRunHistory).where(
            ScheduleRunHistory.schedule_id == schedule_id
        )

        if status_filter:
            query = query.where(ScheduleRunHistory.run_status == status_filter)

        query = query.order_by(ScheduleRunHistory.started_at.desc())
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        runs = result.scalars().all()

        return [run.to_dict() for run in runs]

    async def count_history_by_schedule(
        self,
        schedule_id: int,
        status_filter: str | None = None
    ) -> int:
        """
        Count run history records for a schedule (efficient for pagination).

        Args:
            schedule_id: Schedule ID
            status_filter: Optional status filter (success, failed, skipped_quota)

        Returns:
            Total count of matching records
        """
        query = select(func.count(ScheduleRunHistory.run_id)).where(
            ScheduleRunHistory.schedule_id == schedule_id
        )

        if status_filter:
            query = query.where(ScheduleRunHistory.run_status == status_filter)

        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_history_by_podcast(
        self,
        podcast_id: int,
        limit: int = 50,
        offset: int = 0,
        days: int = 30
    ) -> list[dict]:
        """
        Get run history for a specific podcast.

        Args:
            podcast_id: Podcast ID
            limit: Maximum number of records to return
            offset: Number of records to skip
            days: Number of days to look back

        Returns:
            List of run history dictionaries
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=days)

        query = select(ScheduleRunHistory).where(
            and_(
                ScheduleRunHistory.podcast_id == podcast_id,
                ScheduleRunHistory.created_date >= cutoff_date
            )
        )

        query = query.order_by(ScheduleRunHistory.started_at.desc())
        query = query.offset(offset).limit(limit)

        result = await self.session.execute(query)
        runs = result.scalars().all()

        return [run.to_dict() for run in runs]

    async def count_history_by_podcast(
        self,
        podcast_id: int,
        days: int = 30
    ) -> int:
        """
        Count run history records for a podcast (efficient for pagination).

        Args:
            podcast_id: Podcast ID
            days: Number of days to look back

        Returns:
            Total count of matching records
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=days)

        query = select(func.count(ScheduleRunHistory.run_id)).where(
            and_(
                ScheduleRunHistory.podcast_id == podcast_id,
                ScheduleRunHistory.created_date >= cutoff_date
            )
        )

        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_run_by_id(
        self,
        run_id: int
    ) -> dict | None:
        """
        Get a specific run by ID.

        Args:
            run_id: Run ID

        Returns:
            Run history dictionary or None if not found
        """
        query = select(ScheduleRunHistory).where(
            ScheduleRunHistory.run_id == run_id
        )
        result = await self.session.execute(query)
        run = result.scalar_one_or_none()

        if run:
            return run.to_dict()
        return None

    async def get_recent_runs(
        self,
        user_id: int,
        limit: int = 20
    ) -> list[dict]:
        """
        Get recent runs for all schedules owned by a user.

        Args:
            user_id: User ID (owner of podcasts)
            limit: Maximum number of records to return

        Returns:
            List of run history dictionaries with podcast info
        """
        # Join through podcast.user_id to filter by ownership
        query = (
            select(ScheduleRunHistory)
            .options(joinedload(ScheduleRunHistory.podcast))
            .join(
                ScheduleRunHistory.podcast
            )
            .where(
                ScheduleRunHistory.podcast.has(user_id=user_id)
            )
            .order_by(ScheduleRunHistory.started_at.desc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        runs = result.unique().scalars().all()

        results = []
        for run in runs:
            run_dict = run.to_dict()
            if run.podcast:
                run_dict["podcast_title"] = run.podcast.title
            results.append(run_dict)

        return results

    # =========================================================================
    # Create Methods
    # =========================================================================

    async def start_run(
        self,
        schedule_id: int,
        podcast_id: int
    ) -> ScheduleRunHistory:
        """
        Start a new run record.

        Args:
            schedule_id: Schedule ID
            podcast_id: Podcast ID

        Returns:
            Created ScheduleRunHistory instance (not yet completed)
        """
        run = ScheduleRunHistory(
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            run_status="running",  # Initial status
            started_at=datetime.now(UTC)
        )

        self.session.add(run)
        await self.session.flush()  # Get run_id without committing

        logger.debug(
            "schedule_run_started",
            run_id=run.run_id,
            schedule_id=schedule_id,
            podcast_id=podcast_id
        )

        return run

    async def complete_run(
        self,
        run: ScheduleRunHistory,
        status: str,
        error_message: str | None = None,
        episode_id: int | None = None,
        quota_info: dict[str, Any] | None = None
    ) -> dict:
        """
        Complete a run record.

        Args:
            run: The run instance to complete
            status: Final status (success, failed, skipped_quota, skipped_paused)
            error_message: Error message if failed
            episode_id: Created episode ID if successful
            quota_info: Quota details if skipped due to quota

        Returns:
            Completed run dictionary
        """
        run.complete(status, error_message, episode_id)
        if quota_info:
            run.quota_info = quota_info

        await self.session.commit()
        await self.session.refresh(run)

        logger.info(
            "schedule_run_completed",
            run_id=run.run_id,
            schedule_id=run.schedule_id,
            status=status,
            duration_ms=run.duration_ms,
            episode_id=episode_id
        )

        return run.to_dict()

    async def log_run(
        self,
        schedule_id: int,
        podcast_id: int,
        run_status: str,
        started_at: datetime,
        duration_ms: int | None = None,
        episode_id: int | None = None,
        error_message: str | None = None,
        quota_info: dict[str, Any] | None = None
    ) -> dict:
        """
        Log a complete run record in one call.

        Args:
            schedule_id: Schedule ID
            podcast_id: Podcast ID
            run_status: Run status (success, failed, skipped_quota, skipped_paused)
            started_at: When the run started
            duration_ms: Run duration in milliseconds
            episode_id: Created episode ID if successful
            error_message: Error message if failed
            quota_info: Quota details if skipped due to quota

        Returns:
            Created run dictionary
        """
        completed_at = datetime.now(UTC)

        run = ScheduleRunHistory(
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            run_status=run_status,
            started_at=started_at,
            completed_at=completed_at,
            duration_ms=duration_ms,
            episode_id=episode_id,
            error_message=error_message,
            quota_info=quota_info
        )

        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)

        logger.info(
            "schedule_run_logged",
            run_id=run.run_id,
            schedule_id=schedule_id,
            podcast_id=podcast_id,
            status=run_status
        )

        return run.to_dict()

    # =========================================================================
    # Statistics Methods
    # =========================================================================

    async def get_schedule_stats(
        self,
        schedule_id: int,
        days: int = 30
    ) -> dict[str, Any]:
        """
        Get statistics for a schedule.

        Args:
            schedule_id: Schedule ID
            days: Number of days to analyze

        Returns:
            Statistics dictionary with success rate, counts, avg duration
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=days)

        # Count by status
        count_query = (
            select(
                ScheduleRunHistory.run_status,
                func.count(ScheduleRunHistory.run_id).label("count")
            )
            .where(
                and_(
                    ScheduleRunHistory.schedule_id == schedule_id,
                    ScheduleRunHistory.created_date >= cutoff_date
                )
            )
            .group_by(ScheduleRunHistory.run_status)
        )
        count_result = await self.session.execute(count_query)
        status_counts = {row[0]: row[1] for row in count_result}

        # Average duration for successful runs
        avg_duration_query = (
            select(func.avg(ScheduleRunHistory.duration_ms))
            .where(
                and_(
                    ScheduleRunHistory.schedule_id == schedule_id,
                    ScheduleRunHistory.run_status == ScheduleRunHistory.STATUS_SUCCESS,
                    ScheduleRunHistory.created_date >= cutoff_date
                )
            )
        )
        avg_result = await self.session.execute(avg_duration_query)
        avg_duration = avg_result.scalar() or 0

        # Calculate totals
        total_runs = sum(status_counts.values())
        successful_runs = status_counts.get(ScheduleRunHistory.STATUS_SUCCESS, 0)
        failed_runs = status_counts.get(ScheduleRunHistory.STATUS_FAILED, 0)
        skipped_quota = status_counts.get(ScheduleRunHistory.STATUS_SKIPPED_QUOTA, 0)
        skipped_paused = status_counts.get(ScheduleRunHistory.STATUS_SKIPPED_PAUSED, 0)

        success_rate = (successful_runs / total_runs * 100) if total_runs > 0 else 0

        return {
            "schedule_id": schedule_id,
            "period_days": days,
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "failed_runs": failed_runs,
            "skipped_quota": skipped_quota,
            "skipped_paused": skipped_paused,
            "success_rate": round(success_rate, 2),
            "avg_duration_ms": int(avg_duration),
            "status_breakdown": status_counts
        }

    async def get_podcast_stats(
        self,
        podcast_id: int,
        days: int = 30
    ) -> dict[str, Any]:
        """
        Get statistics for all schedules of a podcast.

        Args:
            podcast_id: Podcast ID
            days: Number of days to analyze

        Returns:
            Statistics dictionary
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=days)

        # Count by status
        count_query = (
            select(
                ScheduleRunHistory.run_status,
                func.count(ScheduleRunHistory.run_id).label("count")
            )
            .where(
                and_(
                    ScheduleRunHistory.podcast_id == podcast_id,
                    ScheduleRunHistory.created_date >= cutoff_date
                )
            )
            .group_by(ScheduleRunHistory.run_status)
        )
        count_result = await self.session.execute(count_query)
        status_counts = {row[0]: row[1] for row in count_result}

        # Calculate totals
        total_runs = sum(status_counts.values())
        successful_runs = status_counts.get(ScheduleRunHistory.STATUS_SUCCESS, 0)
        success_rate = (successful_runs / total_runs * 100) if total_runs > 0 else 0

        # Get last successful run
        last_success_query = (
            select(ScheduleRunHistory.completed_at)
            .where(
                and_(
                    ScheduleRunHistory.podcast_id == podcast_id,
                    ScheduleRunHistory.run_status == ScheduleRunHistory.STATUS_SUCCESS
                )
            )
            .order_by(ScheduleRunHistory.completed_at.desc())
            .limit(1)
        )
        last_success_result = await self.session.execute(last_success_query)
        last_success = last_success_result.scalar()

        return {
            "podcast_id": podcast_id,
            "period_days": days,
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "success_rate": round(success_rate, 2),
            "last_successful_run": last_success.isoformat() if last_success else None,
            "status_breakdown": status_counts
        }

    # =========================================================================
    # Cleanup Methods
    # =========================================================================

    async def cleanup_old_records(
        self,
        retention_days: int = DEFAULT_RETENTION_DAYS
    ) -> int:
        """
        Delete records older than retention period.

        Args:
            retention_days: Number of days to retain records

        Returns:
            Number of records deleted
        """
        cutoff_date = datetime.now(UTC) - timedelta(days=retention_days)

        # Count first for logging
        count_query = select(func.count(ScheduleRunHistory.run_id)).where(
            ScheduleRunHistory.created_date < cutoff_date
        )
        count_result = await self.session.execute(count_query)
        count = count_result.scalar() or 0

        if count > 0:
            # Delete old records
            delete_stmt = delete(ScheduleRunHistory).where(
                ScheduleRunHistory.created_date < cutoff_date
            )
            await self.session.execute(delete_stmt)
            await self.session.commit()

            logger.info(
                "schedule_run_history_cleanup",
                retention_days=retention_days,
                deleted_count=count
            )

        return count
