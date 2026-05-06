"""
Admin Dashboard API endpoints.

Provides dashboard statistics, recent activity feed, quick actions,
and chart data for the admin panel.

Created for DD-F005 Phase 1 - Admin Dashboard implementation.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Annotated, cast

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import Result, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.episode import Episode
from app.models.feedback_submission import FeedbackSubmission
from app.models.podcast import Podcast
from app.models.task_queue import TaskQueue
from app.models.user import User
from app.schemas.admin.dashboard import (
    ActivityEntry,
    DashboardStatsResponse,
    EpisodeStats,
    EpisodeTrendData,
    EpisodeTrendsResponse,
    FeedbackStats,
    QuickActionResponse,
    RecentActivityResponse,
    TaskBreakdownData,
    TaskBreakdownResponse,
    TaskQueueStats,
    UserGrowthData,
    UserGrowthResponse,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/admin/dashboard", tags=["admin-dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DashboardStatsResponse:
    """
    Get dashboard statistics overview.

    Returns comprehensive system statistics including:
    - Active podcasts count (non-archived)
    - Total and active users
    - Task queue breakdown by status
    - Episode stats by status
    - Recent activity count (last 24h)

    Performance target: <200ms
    """
    logger.info("dashboard_stats_requested", admin_id=admin.user_id)

    # Build parallel queries for performance
    active_podcasts_query = select(func.count(Podcast.podcast_id)).where(
        Podcast.archived_at.is_(None)
    )

    total_users_query = select(func.count(User.id))

    active_users_query = select(func.count(User.id)).where(User.is_active)

    task_queue_query = select(
        TaskQueue.status, func.count(TaskQueue.task_id).label("count")
    ).group_by(TaskQueue.status)

    episode_query = select(Episode.status, func.count(Episode.episode_id).label("count")).group_by(
        Episode.status
    )

    # Recent activity in last 24h
    twenty_four_hours_ago = datetime.now(UTC) - timedelta(days=1)
    recent_activity_query = select(func.count(AuditLog.log_id)).where(
        AuditLog.created_date >= twenty_four_hours_ago
    )

    # Feedback stats query (F100)
    feedback_stats_query = select(
        FeedbackSubmission.status,
        func.count(FeedbackSubmission.feedback_id).label("count"),
    ).group_by(FeedbackSubmission.status)

    # Execute all queries in parallel for performance
    (
        active_podcasts_result,
        total_users_result,
        active_users_result,
        task_queue_result,
        episode_result,
        recent_activity_result,
        feedback_stats_result,
    ) = await asyncio.gather(
        session.scalar(active_podcasts_query),
        session.scalar(total_users_query),
        session.scalar(active_users_query),
        session.execute(task_queue_query),
        session.execute(episode_query),
        session.scalar(recent_activity_query),
        session.execute(feedback_stats_query),  # F100
    )

    # Process task queue stats
    task_queue_result_typed = cast("Result[tuple[str, int]]", task_queue_result)
    task_stats_raw: dict[str, int] = {
        row.status: int(row[1]) for row in task_queue_result_typed.all()
    }
    task_stats = TaskQueueStats(
        pending=task_stats_raw.get("pending", 0),
        running=task_stats_raw.get("running", 0),
        completed=task_stats_raw.get("completed", 0),
        failed=task_stats_raw.get("failed", 0),
    )

    # Process episode stats - aggregate generating states
    episode_result_typed = cast("Result[tuple[str, int]]", episode_result)
    episode_stats_raw: dict[str, int] = {
        row.status: int(row[1]) for row in episode_result_typed.all()
    }
    generating_count = sum(
        count for status, count in episode_stats_raw.items() if status.startswith("generating_")
    )
    episode_stats = EpisodeStats(
        pending=episode_stats_raw.get("pending", 0),
        generating=generating_count,
        completed=episode_stats_raw.get("completed", 0),
        failed=episode_stats_raw.get("failed", 0),
    )

    # Process feedback stats (F100)
    feedback_stats_result_typed = cast("Result[tuple[str, int]]", feedback_stats_result)
    feedback_raw: dict[str, int] = {
        row.status: int(row[1]) for row in feedback_stats_result_typed.all()
    }
    new_count = feedback_raw.get("new", 0)
    in_review_count = feedback_raw.get("in_review", 0)
    feedback_stats = FeedbackStats(
        new=new_count,
        in_review=in_review_count,
        total=sum(feedback_raw.values()),
        actionable_count=new_count + in_review_count,
    )

    logger.info(
        "dashboard_stats_success",
        admin_id=admin.user_id,
        active_podcasts=active_podcasts_result,
        total_users=total_users_result,
    )

    # Record metrics
    # METRICS REMOVED: admin_dashboard_requests_total.labels(endpoint="stats", method="GET", status_code="200").inc()
    # METRICS REMOVED: admin_dashboard_latency_seconds.labels(endpoint="stats").observe(duration)

    return DashboardStatsResponse(
        active_podcasts=active_podcasts_result or 0,
        total_users=total_users_result or 0,
        active_users=active_users_result or 0,
        task_queue_stats=task_stats,
        episode_stats=episode_stats,
        recent_activity_count=recent_activity_result or 0,
        feedback_stats=feedback_stats,  # F100
    )


@router.get("/activity", response_model=RecentActivityResponse)
async def get_recent_activity(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RecentActivityResponse:
    """
    Get recent audit log entries with pagination.

    Returns recent administrative actions with user context.

    Args:
        limit: Number of entries to return (1-100, default 20)
        offset: Number of entries to skip (default 0)

    Returns:
        Paginated list of audit log entries with user information
    """
    logger.info("recent_activity_requested", admin_id=admin.user_id, limit=limit, offset=offset)

    # Query with JOIN to get user information
    query = (
        select(
            AuditLog.log_id,
            AuditLog.action_type,
            AuditLog.resource_type,
            AuditLog.resource_id,
            AuditLog.action_details,
            AuditLog.ip_address,
            AuditLog.created_date,
            User.email,
            User.first_name,
            User.last_name,
        )
        .outerjoin(User, AuditLog.user_id == User.id)
        .order_by(AuditLog.created_date.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await session.execute(query)
    rows = result.all()

    # Get total count
    count_query = select(func.count(AuditLog.log_id))
    total = await session.scalar(count_query) or 0

    # Build response
    activities = [
        ActivityEntry(
            id=row.log_id,
            user_email=row.email or "unknown",
            user_name=f"{row.first_name or ''} {row.last_name or ''}".strip() or "Unknown User",
            action_type=row.action_type,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            details=row.action_details,
            ip_address=row.ip_address,
            created_at=row.created_date,
        )
        for row in rows
    ]

    logger.info(
        "recent_activity_success", admin_id=admin.user_id, count=len(activities), total=total
    )

    # Record metrics
    # METRICS REMOVED: admin_dashboard_requests_total.labels(
    #     endpoint="activity", method="GET", status_code="200"
    # ).inc()
    # METRICS REMOVED: admin_dashboard_latency_seconds.labels(endpoint="activity").observe(duration)

    return RecentActivityResponse(activities=activities, total=total, limit=limit, offset=offset)


@router.post("/actions/launch-rss-fetch", response_model=QuickActionResponse)
async def launch_rss_fetch(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> QuickActionResponse:
    """
    Launch RSS fetch task for all sources.

    Checks for existing running tasks to prevent duplicates.
    Creates audit log entry for tracking.

    Returns:
        Task ID and status message
    """
    logger.info("rss_fetch_launch_requested", admin_id=admin.user_id)

    # Check for existing running or pending task
    existing_query = select(TaskQueue).where(
        TaskQueue.task_type == "rss_fetch", TaskQueue.status.in_(["pending", "running"])
    )
    existing_task = await session.scalar(existing_query)

    if existing_task:
        logger.warning(
            "rss_fetch_already_running", admin_id=admin.user_id, task_id=existing_task.task_id
        )
        # Record failure metric
        # METRICS REMOVED: admin_actions_total.labels(action_type="rss_fetch", success="false").inc()
        return QuickActionResponse(
            success=False, task_id=existing_task.task_id, message="RSS fetch task already running"
        )

    # Create new task
    task = TaskQueue(
        task_type="rss_fetch",
        status="pending",
        priority=5,  # High priority for manual triggers
        task_payload={"triggered_by": "admin", "admin_id": admin.user_id},
    )
    session.add(task)
    await session.flush()

    # Create audit log
    audit_log = AuditLog(
        user_id=admin.user_id,
        action_type="launch_rss_fetch",
        resource_type="task_queue",
        resource_id=task.task_id,
        action_details={"task_type": "rss_fetch"},
        success=1,
    )
    session.add(audit_log)
    await session.commit()

    logger.info("rss_fetch_launched", task_id=task.task_id, admin_id=admin.user_id)

    # Record success metric
    # METRICS REMOVED: admin_actions_total.labels(action_type="rss_fetch", success="true").inc()

    return QuickActionResponse(
        success=True, task_id=task.task_id, message="RSS fetch task launched successfully"
    )


@router.post("/actions/launch-classification", response_model=QuickActionResponse)
async def launch_classification(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> QuickActionResponse:
    """
    Launch article classification task.

    Checks for existing running tasks to prevent duplicates.
    Creates audit log entry for tracking.

    Returns:
        Task ID and status message
    """
    logger.info("classification_launch_requested", admin_id=admin.user_id)

    # Check for existing running or pending task
    existing_query = select(TaskQueue).where(
        TaskQueue.task_type == "classification", TaskQueue.status.in_(["pending", "running"])
    )
    existing_task = await session.scalar(existing_query)

    if existing_task:
        logger.warning(
            "classification_already_running", admin_id=admin.user_id, task_id=existing_task.task_id
        )
        # Record failure metric
        # METRICS REMOVED: admin_actions_total.labels(action_type="classification", success="false").inc()
        return QuickActionResponse(
            success=False,
            task_id=existing_task.task_id,
            message="Classification task already running",
        )

    # Create new task
    task = TaskQueue(
        task_type="classification",
        status="pending",
        priority=5,  # High priority for manual triggers
        task_payload={"triggered_by": "admin", "admin_id": admin.user_id},
    )
    session.add(task)
    await session.flush()

    # Create audit log
    audit_log = AuditLog(
        user_id=admin.user_id,
        action_type="launch_classification",
        resource_type="task_queue",
        resource_id=task.task_id,
        action_details={"task_type": "classification"},
        success=1,
    )
    session.add(audit_log)
    await session.commit()

    logger.info("classification_launched", task_id=task.task_id, admin_id=admin.user_id)

    # Record success metric
    # METRICS REMOVED: admin_actions_total.labels(action_type="classification", success="true").inc()

    return QuickActionResponse(
        success=True, task_id=task.task_id, message="Classification task launched successfully"
    )


@router.get("/charts/episode-trends", response_model=EpisodeTrendsResponse)
async def get_episode_trends(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> EpisodeTrendsResponse:
    """
    Get episode creation trends over time.

    Returns daily episode counts grouped by status for the specified time period.

    Args:
        days: Number of days to include (1-90, default 30)

    Returns:
        Daily episode counts with completed, failed, and pending breakdown
    """
    logger.info("episode_trends_requested", admin_id=admin.user_id, days=days)

    start_date = datetime.now(UTC).date() - timedelta(days=days - 1)
    end_date = datetime.now(UTC).date()

    # Query episode counts by date and status
    query = (
        select(
            func.date(Episode.created_date).label("date"),
            Episode.status,
            func.count(Episode.episode_id).label("count"),
        )
        .where(func.date(Episode.created_date) >= start_date)
        .group_by(func.date(Episode.created_date), Episode.status)
        .order_by(func.date(Episode.created_date))
    )

    result = await session.execute(query)
    rows = result.all()

    # Group by date
    date_map = {}
    for row in rows:
        date_str = row.date.strftime("%Y-%m-%d")
        if date_str not in date_map:
            date_map[date_str] = {"completed": 0, "failed": 0, "pending": 0}

        row_count = int(row[2])
        if row.status == "completed":
            date_map[date_str]["completed"] = row_count
        elif row.status == "failed":
            date_map[date_str]["failed"] = row_count
        elif row.status == "pending":
            date_map[date_str]["pending"] = row_count

    # Fill missing dates with zeros
    data = []
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        data.append(
            EpisodeTrendData(
                date=date_str,
                completed=date_map.get(date_str, {}).get("completed", 0),
                failed=date_map.get(date_str, {}).get("failed", 0),
                pending=date_map.get(date_str, {}).get("pending", 0),
            )
        )
        current_date += timedelta(days=1)

    logger.info("episode_trends_success", admin_id=admin.user_id, data_points=len(data))

    # Record metrics
    # METRICS REMOVED: admin_dashboard_requests_total.labels(
    #     endpoint="charts/episode-trends", method="GET", status_code="200"
    # ).inc()
    # METRICS REMOVED: admin_dashboard_latency_seconds.labels(endpoint="charts/episode-trends").observe(duration)

    return EpisodeTrendsResponse(data=data)


@router.get("/charts/task-breakdown", response_model=TaskBreakdownResponse)
async def get_task_breakdown(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskBreakdownResponse:
    """
    Get task queue breakdown by status for pie chart.

    Returns current task counts grouped by status.

    Returns:
        Task counts by status (pending, running, completed, failed)
    """
    logger.info("task_breakdown_requested", admin_id=admin.user_id)

    # Query task counts by status
    query = (
        select(TaskQueue.status, func.count(TaskQueue.task_id).label("count"))
        .group_by(TaskQueue.status)
        .order_by(TaskQueue.status)
    )

    result = await session.execute(query)
    rows = result.all()

    data = [TaskBreakdownData(status=row.status, count=row.count) for row in rows]

    logger.info("task_breakdown_success", admin_id=admin.user_id, statuses=len(data))

    # Record metrics
    # METRICS REMOVED: admin_dashboard_requests_total.labels(
    #     endpoint="charts/task-breakdown", method="GET", status_code="200"
    # ).inc()
    # METRICS REMOVED: admin_dashboard_latency_seconds.labels(endpoint="charts/task-breakdown").observe(duration)

    return TaskBreakdownResponse(data=data)


@router.get("/charts/user-growth", response_model=UserGrowthResponse)
async def get_user_growth(
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_db)],
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> UserGrowthResponse:
    """
    Get user registration trends over time.

    Returns daily new user registrations and cumulative totals.

    Args:
        days: Number of days to include (1-90, default 30)

    Returns:
        Daily new user counts and cumulative totals
    """
    logger.info("user_growth_requested", admin_id=admin.user_id, days=days)

    start_date = datetime.now(UTC).date() - timedelta(days=days - 1)
    end_date = datetime.now(UTC).date()

    # Query new user registrations by date
    query = (
        select(func.date(User.created_date).label("date"), func.count(User.id).label("count"))
        .where(func.date(User.created_date) >= start_date)
        .group_by(func.date(User.created_date))
        .order_by(func.date(User.created_date))
    )

    result = await session.execute(query)
    rows = result.all()

    # Build date map
    date_map: dict[str, int] = {row.date.strftime("%Y-%m-%d"): int(row[1]) for row in rows}

    # Calculate cumulative totals
    # Get total users before start date
    initial_count_query = select(func.count(User.id)).where(
        func.date(User.created_date) < start_date
    )
    cumulative_total = await session.scalar(initial_count_query) or 0

    data = []
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        new_users = date_map.get(date_str, 0)
        cumulative_total += new_users

        data.append(
            UserGrowthData(date=date_str, new_users=new_users, total_users=cumulative_total)
        )
        current_date += timedelta(days=1)

    logger.info("user_growth_success", admin_id=admin.user_id, data_points=len(data))

    # Record metrics
    # METRICS REMOVED: admin_dashboard_requests_total.labels(
    #     endpoint="charts/user-growth", method="GET", status_code="200"
    # ).inc()
    # METRICS REMOVED: admin_dashboard_latency_seconds.labels(endpoint="charts/user-growth").observe(duration)

    return UserGrowthResponse(data=data)
