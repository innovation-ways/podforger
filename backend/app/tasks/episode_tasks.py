"""
Episode Generation Tasks

Background tasks for episode lifecycle automation using task queue.
"""

from datetime import UTC, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import async_session_maker
from app.core.episode_context import episode_context
from app.core.episode_stage import track_stage
from app.core.exceptions import InsufficientArticlesError
from app.models import Episode, Podcast, ScheduledTask
from app.models.associations import UserPodcast
from app.models.schedule_run_history import ScheduleRunHistory
from app.models.user_notification import UserNotification
from app.services.email_alerting import AlertContext, AlertLevel, EmailAlertingService
from app.services.episode_service import EpisodeService
from app.services.episode_state_machine import EpisodeStatus, InvalidTransitionError
from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)

# Initialize email alerting service (singleton)
email_alerting = EmailAlertingService()


# ==================== DD-F060: Scheduled Episode Creation ====================


@register_task("scheduled_episode_creation")
async def scheduled_episode_creation_task(payload: dict) -> dict[str, Any]:
    """
    Scheduled task: Creates and generates episode for a podcast.

    This task is called by the scheduler and handles the full flow:
    1. Verify podcast exists and is active (not archived, not read-only)
    2. Get podcast owner for quota check
    3. Check quota for podcast.target_duration_minutes
    4. Create episode (pending state)
    5. Enqueue existing episode_generation task with episode_id
    6. Log run to schedule_run_history

    Payload:
        podcast_id (int): Podcast to generate episode for
        schedule_id (int): Schedule ID for history tracking
        scheduled_time (str): Expected publication time
        trigger (str): "scheduled"
        user_timezone (str): User's timezone

    Returns:
        dict: {status, episode_id, message}
    """
    podcast_id = payload.get("podcast_id")
    # schedule_id may come as string from template expansion (e.g., "{schedule_id}" -> "9")
    schedule_id_raw = payload.get("schedule_id")
    schedule_id = int(schedule_id_raw) if schedule_id_raw is not None else None
    scheduled_time = payload.get("scheduled_time")
    user_timezone = payload.get("user_timezone", "UTC")  # noqa: F841 - kept for future timezone display

    if not podcast_id:
        raise ValueError("podcast_id is required in payload")

    # Initialize user_id for safe reference in exception handler
    user_id: int | None = None
    start_time = datetime.now(UTC)

    async with async_session_maker() as session:
        try:
            # ========== 1. VALIDATE PODCAST ==========
            podcast = await session.get(Podcast, podcast_id)

            if not podcast:
                logger.error("scheduled_episode_podcast_not_found", podcast_id=podcast_id)
                # Raise so the task is marked failed (not silently completed) and the
                # outer exception handler records the failure against the schedule.
                raise RuntimeError(f"Podcast {podcast_id} not found")

            if podcast.status != "active":
                logger.warning(
                    "scheduled_episode_podcast_inactive",
                    podcast_id=podcast_id,
                    status=podcast.status,
                )
                await _log_run_history(
                    session,
                    schedule_id,
                    podcast_id,
                    None,
                    ScheduleRunHistory.STATUS_SKIPPED_PAUSED,
                    start_time,
                    f"Podcast is {podcast.status}",
                )
                return {"status": "skipped", "message": f"Podcast is {podcast.status}"}

            if podcast.read_only:
                logger.warning("scheduled_episode_podcast_readonly", podcast_id=podcast_id)
                await _log_run_history(
                    session,
                    schedule_id,
                    podcast_id,
                    None,
                    ScheduleRunHistory.STATUS_SKIPPED_PAUSED,
                    start_time,
                    "Podcast is read-only (tier downgrade)",
                )
                return {"status": "skipped", "message": "Podcast is read-only"}

            # ========== 2. GET PODCAST OWNER ==========
            owner_result = await session.execute(
                select(UserPodcast).where(
                    UserPodcast.podcast_id == podcast_id, UserPodcast.role == "owner"
                )
            )
            user_podcast = owner_result.scalar_one_or_none()

            if not user_podcast:
                logger.error("scheduled_episode_no_owner", podcast_id=podcast_id)
                raise RuntimeError(f"Podcast {podcast_id} has no owner")

            user_id = user_podcast.user_id

            # ========== 3. CHECK QUOTA ==========
            from app.services.quota_service import QuotaService
            from app.services.tier_service import TierService

            tier_service = TierService(session)
            quota_service = QuotaService(session, tier_service)

            # Use calculated duration from segment_mix, not stale target_duration_minutes
            target_duration = podcast.get_calculated_duration_minutes()
            # user_id is guaranteed to be set by this point (we checked user_podcast above)
            assert user_id is not None
            quota_check = await quota_service.can_generate_episode(
                user_id=user_id, requested_duration_minutes=target_duration
            )

            if not quota_check["allowed"]:
                logger.warning(
                    "scheduled_episode_quota_insufficient",
                    podcast_id=podcast_id,
                    user_id=user_id,
                    required_minutes=target_duration,
                    available_minutes=quota_check.get("available_minutes", 0),
                    reason=quota_check.get("reason"),
                )

                # Log to run history with quota info
                await _log_run_history(
                    session,
                    schedule_id,
                    podcast_id,
                    None,
                    ScheduleRunHistory.STATUS_SKIPPED_QUOTA,
                    start_time,
                    quota_check.get("reason", "Insufficient quota"),
                    quota_info={
                        "required_minutes": target_duration,
                        "available_minutes": quota_check.get("available_minutes", 0),
                    },
                )

                # Create in-app notification
                notification = UserNotification.create_quota_insufficient(
                    user_id=user_id,
                    podcast_id=podcast_id,
                    podcast_title=podcast.title,
                    required_minutes=target_duration,
                    available_minutes=quota_check.get("available_minutes", 0),
                )
                session.add(notification)

                # Send email notification
                await _send_quota_insufficient_email(
                    session,
                    user_id,
                    podcast.title,
                    target_duration,
                    quota_check.get("available_minutes", 0),
                )

                await session.commit()

                return {
                    "status": "skipped",
                    "reason": "insufficient_quota",
                    "required_minutes": target_duration,
                    "available_minutes": quota_check.get("available_minutes", 0),
                }

            # ========== 4. CREATE EPISODE ==========
            # F106: Calculate published_date from scheduled_time
            published_date = None
            if scheduled_time:
                published_date = _calculate_published_date(scheduled_time, user_timezone)
                logger.info(
                    "calculated_published_date",
                    scheduled_time=scheduled_time,
                    user_timezone=user_timezone,
                    published_date_utc=published_date.isoformat(),
                )

            episode_service = EpisodeService(session)
            try:
                trigger_result = await episode_service.trigger_episode_generation(
                    podcast_id, published_date=published_date
                )
            except ValueError as e:
                # Episode already being generated - skip, don't treat as failure
                logger.warning(
                    "scheduled_episode_skipped_duplicate",
                    podcast_id=podcast_id,
                    schedule_id=schedule_id,
                    reason=str(e),
                )
                await _log_run_history(
                    session,
                    schedule_id,
                    podcast_id,
                    None,
                    ScheduleRunHistory.STATUS_SKIPPED_DUPLICATE,
                    start_time,
                    str(e),
                )
                await session.commit()
                return {"status": "skipped", "reason": "duplicate_generation", "message": str(e)}

            episode_id = trigger_result["episode_id"]

            logger.info(
                "scheduled_episode_created",
                podcast_id=podcast_id,
                episode_id=episode_id,
                schedule_id=schedule_id,
            )

            # ========== 5. ENQUEUE EPISODE_GENERATION TASK ==========
            from app.services.task_queue_service import TaskQueueService

            task_queue_service = TaskQueueService(session)
            task_id = await task_queue_service.enqueue(
                task_type="episode_generation",
                payload={"episode_id": episode_id},
                priority=5,  # Same priority as manual trigger
            )

            logger.info(
                "scheduled_episode_generation_queued",
                podcast_id=podcast_id,
                episode_id=episode_id,
                task_id=task_id,
            )

            # ========== 6. LOG SUCCESS TO RUN HISTORY ==========
            await _log_run_history(
                session,
                schedule_id,
                podcast_id,
                episode_id,
                ScheduleRunHistory.STATUS_SUCCESS,
                start_time,
            )

            # Update schedule's success tracking
            if schedule_id:
                schedule = await session.get(ScheduledTask, schedule_id)
                if schedule:
                    schedule.record_success()

            await session.commit()

            return {
                "status": "success",
                "episode_id": episode_id,
                "task_id": task_id,
                "podcast_id": podcast_id,
            }

        except Exception as e:
            logger.exception(
                "scheduled_episode_creation_failed",
                podcast_id=podcast_id,
                schedule_id=schedule_id,
                error=str(e),
            )

            # Log failure to run history
            await _log_run_history(
                session,
                schedule_id,
                podcast_id,
                None,
                ScheduleRunHistory.STATUS_FAILED,
                start_time,
                str(e),
            )

            # Check if we should auto-pause the schedule
            if schedule_id:
                schedule = await session.get(ScheduledTask, schedule_id)
                if schedule:
                    should_pause = schedule.record_failure(str(e))
                    if should_pause:
                        schedule.pause(
                            ScheduledTask.PAUSE_FAILURE,
                            f"Auto-paused after 3 consecutive failures: {str(e)[:200]}",
                        )

                        # Create notification for schedule pause
                        if podcast and user_id is not None:
                            notification = UserNotification.create_schedule_paused(
                                user_id=user_id,
                                podcast_id=podcast_id,
                                podcast_title=podcast.title,
                                error_message=str(e)[:200],
                            )
                            if notification.user_id:
                                session.add(notification)

                            # Send email for schedule pause
                            await _send_schedule_paused_email(
                                session, user_id, podcast.title, str(e)[:200], podcast_id
                            )

                        logger.warning(
                            "schedule_auto_paused",
                            schedule_id=schedule_id,
                            consecutive_failures=schedule.consecutive_failures,
                        )

            await session.commit()

            # Send critical failure alert
            await email_alerting.send_alert(
                level=AlertLevel.ERROR,
                subject="Scheduled Episode Creation Failed",
                context=AlertContext(
                    podcast_id=podcast_id,
                    podcast_title=podcast.title if podcast else None,
                    error_message=str(e),
                    failed_stage="scheduled_episode_creation",
                    additional_context={
                        "schedule_id": schedule_id,
                        "scheduled_time": scheduled_time,
                    },
                ),
            )

            # Re-raise so the queue worker captures the error in task_queue.error_message,
            # retries with exponential backoff (max_retries=3), and eventually marks the
            # task FAILED. This also restores visibility — without re-raising, the worker
            # treats the returned dict as success and permanent task-level failure is invisible.
            raise


def _calculate_published_date(scheduled_time: str, user_timezone: str) -> datetime:
    """
    Calculate full datetime for published_date from scheduled_time and timezone.

    F106: Converts scheduled time (HH:MM) and user timezone to a UTC datetime
    representing when the episode should become visible.

    Args:
        scheduled_time: "HH:MM" format (e.g., "09:00")
        user_timezone: IANA timezone (e.g., "America/New_York")

    Returns:
        UTC datetime for the scheduled publication time (today)

    Example:
        >>> _calculate_published_date("09:00", "America/New_York")
        datetime(2026, 1, 6, 14, 0, 0, tzinfo=UTC)  # 09:00 EST = 14:00 UTC
    """
    try:
        hour, minute = map(int, scheduled_time.split(":"))
        tz = ZoneInfo(user_timezone)
        today = datetime.now(tz).date()
        local_dt = datetime.combine(today, time(hour, minute), tzinfo=tz)
        return local_dt.astimezone(ZoneInfo("UTC"))
    except Exception as e:
        logger.warning(
            "published_date_calculation_failed",
            scheduled_time=scheduled_time,
            user_timezone=user_timezone,
            error=str(e),
        )
        # Fallback to current time if calculation fails
        return datetime.now(UTC)


async def _log_run_history(
    session: AsyncSession,
    schedule_id: int | None,
    podcast_id: int | None,
    episode_id: int | None,
    status: str,
    started_at: datetime,
    error_message: str | None = None,
    quota_info: dict | None = None,
) -> None:
    """Log execution to schedule_run_history table."""
    if not schedule_id:
        return  # Can't log without schedule_id

    completed_at = datetime.now(UTC)
    duration_ms = int((completed_at - started_at).total_seconds() * 1000)

    run_history = ScheduleRunHistory(
        schedule_id=schedule_id,
        podcast_id=podcast_id,
        episode_id=episode_id,
        run_status=status,
        started_at=started_at,
        completed_at=completed_at,
        duration_ms=duration_ms,
        error_message=error_message,
        quota_info=quota_info,
    )
    session.add(run_history)


async def _send_quota_insufficient_email(
    session: AsyncSession,
    user_id: int,
    podcast_title: str,
    required_minutes: int,
    available_minutes: int,
) -> None:
    """Send email notification for insufficient quota."""
    from app.models import User
    from app.models.user_preference import UserPreference

    # Check if user wants this email
    user = await session.get(User, user_id)
    if not user:
        return

    prefs_result = await session.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    prefs = prefs_result.scalar_one_or_none()

    if prefs and not prefs.email_on_quota_insufficient:
        return  # User opted out

    # Send email (using existing email alerting infrastructure)
    await email_alerting.send_alert(
        level=AlertLevel.WARNING,
        subject=f"Episode Skipped - Insufficient Credits: {podcast_title}",
        context=AlertContext(
            podcast_title=podcast_title,
            error_message=(
                f"Scheduled episode generation was skipped because you don't have "
                f"enough credits. Required: {required_minutes} min, "
                f"Available: {available_minutes} min."
            ),
            additional_context={
                "required_minutes": required_minutes,
                "available_minutes": available_minutes,
                "action_url": "/dashboard/usage",
            },
        ),
    )


async def _send_schedule_paused_email(
    session: AsyncSession,
    user_id: int | None,
    podcast_title: str,
    error_message: str,
    podcast_id: int,
) -> None:
    """Send email notification when schedule is auto-paused."""
    if not user_id:
        return

    from app.models import User
    from app.models.user_preference import UserPreference

    # Check if user wants this email
    user = await session.get(User, user_id)
    if not user:
        return

    prefs_result = await session.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    prefs = prefs_result.scalar_one_or_none()

    if prefs and not prefs.email_on_schedule_paused:
        return  # User opted out

    # Send email
    await email_alerting.send_alert(
        level=AlertLevel.WARNING,
        subject=f"Schedule Paused: {podcast_title}",
        context=AlertContext(
            podcast_title=podcast_title,
            error_message=(
                f"Your episode schedule for '{podcast_title}' has been automatically "
                f"paused after multiple failures. Error: {error_message}"
            ),
            additional_context={
                "podcast_id": podcast_id,
                "action_url": f"/podcasts/{podcast_id}/settings?tab=schedules",
            },
        ),
    )


# ==================== Admin Full Episode Generation Task ====================


@register_task("episode_full_generation")
async def episode_full_generation_task(payload: dict) -> dict[str, Any]:
    """
    Admin task: Creates and generates episode for a podcast from a date.

    This task is called by admin endpoints and handles:
    1. Verify podcast exists and is active
    2. Create episode (pending state)
    3. Enqueue episode_generation task with episode_id

    Payload:
        podcast_id (int): Podcast to generate episode for
        date (str): Publication date (ISO format)

    Returns:
        dict: {status, episode_id, message}
    """
    from app.services.task_queue_service import TaskQueueService

    podcast_id = payload.get("podcast_id")
    date_str = payload.get("date")

    if not podcast_id:
        raise ValueError("podcast_id is required in payload")

    async with async_session_maker() as session:
        try:
            # 1. Validate podcast
            podcast = await session.get(Podcast, podcast_id)

            if not podcast:
                logger.error("episode_full_generation_podcast_not_found", podcast_id=podcast_id)
                return {"status": "error", "message": "Podcast not found"}

            if podcast.status != "active":
                logger.warning(
                    "episode_full_generation_podcast_inactive",
                    podcast_id=podcast_id,
                    status=podcast.status,
                )
                return {"status": "skipped", "message": f"Podcast is {podcast.status}"}

            # 2. Create episode
            service = EpisodeService(session)
            published_date = None
            if date_str:
                from datetime import datetime

                published_date = datetime.fromisoformat(date_str)

            result = await service.trigger_episode_generation(
                podcast_id=podcast_id,
                published_date=published_date,
            )
            episode_id = result["episode_id"]

            # 3. Enqueue episode_generation task
            task_queue = TaskQueueService(session)
            task_id = await task_queue.enqueue(
                task_type="episode_generation",
                payload={"episode_id": episode_id},
                priority=3,
            )

            logger.info(
                "episode_full_generation_queued",
                podcast_id=podcast_id,
                episode_id=episode_id,
                task_id=task_id,
            )

            return {
                "status": "success",
                "episode_id": episode_id,
                "task_id": task_id,
                "message": f"Episode {episode_id} created and generation queued",
            }

        except Exception as e:
            logger.exception(
                "episode_full_generation_failed",
                podcast_id=podcast_id,
                error=str(e),
            )
            return {"status": "error", "message": str(e)}


# ==================== Existing Episode Generation Task ====================


@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> dict[str, Any] | None:
    """
    Background task: Generate episode content

    Workflow:
    1. Transition to generating_content
    2. Select and associate articles
    3. Transition to generating_topics
    4. Queue topic generation task

    Payload:
        episode_id (int): Episode ID

    Raises:
        ValueError: If episode_id is missing
    """
    episode_id = payload.get("episode_id")
    if not episode_id:
        raise ValueError("episode_id is required in payload")

    async with async_session_maker() as session:
        service = EpisodeService(session)

        # Get episode with eagerly loaded podcast and content_areas to avoid MissingGreenlet errors
        # when accessing episode.podcast in exception handlers
        # F088: Also load content_areas for classification filtering
        episode_result = await session.execute(
            select(Episode)
            .where(Episode.episode_id == episode_id)
            .options(selectinload(Episode.podcast).selectinload(Podcast.content_areas))
        )
        episode = episode_result.scalar_one_or_none()
        if not episode:
            logger.error("episode_not_found", episode_id=episode_id)
            raise RuntimeError(f"Episode {episode_id} not found")

        # Extract podcast info early to avoid lazy loading issues
        podcast_id = episode.podcast_id
        podcast_title = episode.podcast.title if episode.podcast else None
        podcast = episode.podcast

        # Wrap entire episode processing in episode_context
        async with episode_context(episode_id=episode_id):
            try:
                # Stage 1: Transition to generating_content
                async with track_stage(stage_name="transition_generating_content"):
                    episode = await service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.GENERATING_CONTENT.value
                    )

                # Stage 2 (F088): Ensure classified articles before selection
                async with track_stage(stage_name="ensure_classified_articles"):
                    # Get LLM config for classification
                    llm_config_id = await service.get_llm_config_for_classification()

                    if llm_config_id:
                        classification_result = await service.ensure_classified_articles(
                            podcast=podcast, llm_config_id=llm_config_id
                        )

                        logger.info(
                            "episode_classification_completed",
                            episode_id=episode_id,
                            podcast_id=podcast_id,
                            classification_status=classification_result.get("status"),
                            classification_ran=classification_result.get("classification_ran"),
                            relevant_count=classification_result.get("relevant_count"),
                        )
                    else:
                        logger.warning(
                            "episode_classification_skipped_no_config",
                            episode_id=episode_id,
                            podcast_id=podcast_id,
                            reason="No LLM config for article_classification",
                        )

                # Stage 3: Select and associate articles
                async with track_stage(stage_name="select_articles"):
                    select_result = await service.select_and_associate_articles(
                        episode_id=episode_id
                    )

                    logger.info(
                        "episode_articles_selected", article_count=select_result["selected_count"]
                    )

                # Stage 3.5 (F103): Summarize articles for script generation
                async with track_stage(stage_name="summarize_articles"):
                    from app.services.article_summarization_service import (
                        ArticleSummarizationService,
                    )

                    summarization_service = ArticleSummarizationService(session)
                    summary_result = await summarization_service.summarize_articles_for_episode(
                        episode_id=episode_id,
                        podcast=podcast,
                    )

                    logger.info(
                        "episode_articles_summarized",
                        episode_id=episode_id,
                        summary_count=summary_result.get("summary_count", 0),
                        skipped_count=summary_result.get("skipped_count", 0),
                    )

                # Stage 4: Transition to generating_topics
                async with track_stage(stage_name="transition_generating_topics"):
                    episode = await service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.GENERATING_TOPICS.value
                    )

                # Stage 5: Queue topic discovery task
                async with track_stage(stage_name="queue_topic_discovery"):
                    from app.services.task_queue_service import TaskQueueService

                    task_service = TaskQueueService(session)
                    await task_service.enqueue(
                        task_type="topic_discovery",
                        payload={
                            "podcast_id": podcast_id,
                            "episode_id": episode_id,
                            "target_count": 3,
                        },
                        priority=1,
                    )

                    logger.info("topic_discovery_task_queued", podcast_id=podcast_id)

                return {
                    "status": "success",
                    "episode_id": episode_id,
                    "article_count": select_result["selected_count"],
                    "current_state": episode.status,
                }

            except InvalidTransitionError as e:
                logger.error("invalid_state_transition", error=str(e))
                # Transition to failed state
                try:
                    await service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass  # Already in failed or completed state

                raise

            except InsufficientArticlesError as e:
                # F088: Handle insufficient articles for classification
                logger.warning(
                    "insufficient_articles_for_episode",
                    episode_id=episode_id,
                    podcast_id=podcast_id,
                    required_count=e.required_count,
                    available_count=e.available_count,
                    error=str(e),
                )

                # Send warning alert for insufficient articles
                await email_alerting.send_alert(
                    level=AlertLevel.WARNING,
                    subject="Episode Generation: Insufficient Classified Articles",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=podcast_id,
                        podcast_title=podcast_title,
                        error_message=f"Required: {e.required_count}, Available: {e.available_count}",
                        failed_stage="ensure_classified_articles",
                    ),
                )

                # Transition to failed state
                try:
                    await service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass

                return {
                    "status": "error",
                    "error_type": "INSUFFICIENT_ARTICLES",
                    "message": str(e),
                    "episode_id": episode_id,
                    "required_count": e.required_count,
                    "available_count": e.available_count,
                }

            except Exception as e:
                logger.exception("episode_content_generation_failed", error=str(e))

                # Send critical failure alert (uses pre-extracted values to avoid lazy loading)
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Episode Content Generation Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=podcast_id,
                        podcast_title=podcast_title,
                        error_message=str(e),
                        failed_stage="content_generation",
                    ),
                )

                # Transition to failed state
                try:
                    await service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass

                raise


async def transition_episode_state_task(episode_id: int, new_state: str) -> dict:
    """
    Background task: Transition episode state

    Generic task for state transitions triggered by other tasks.

    Args:
        episode_id: Episode ID
        new_state: Target state

    Returns:
        Dict with status and details
    """
    async with async_session_maker() as session:
        service = EpisodeService(session)

        try:
            episode = await service.transition_state(episode_id=episode_id, new_state=new_state)

            logger.info(
                "episode_state_transitioned_via_task", episode_id=episode_id, new_state=new_state
            )

            return {"status": "success", "episode_id": episode_id, "current_state": episode.status}

        except InvalidTransitionError as e:
            logger.error(
                "invalid_state_transition_task",
                episode_id=episode_id,
                new_state=new_state,
                error=str(e),
            )
            return {"status": "error", "message": str(e)}

        except Exception as e:
            logger.exception(
                "state_transition_task_failed",
                episode_id=episode_id,
                new_state=new_state,
                error=str(e),
            )
            return {"status": "error", "message": str(e)}


# DD-07: Topic Discovery and Script Generation Tasks


@register_task("topic_discovery")
async def discover_topics_task(payload: dict) -> dict[str, Any] | None:
    """
    Background task: Discover topics for an episode

    For podcasts with news segments enabled, topics are discovered from
    classified RSS articles. For "topics only" podcasts (news disabled),
    topics are generated by LLM based on user interests (content areas
    and topic focus) without requiring articles.

    Payload:
        podcast_id (int): Podcast ID
        episode_id (int): Episode ID
        target_count (int): Number of topics to discover (default: 3)

    Raises:
        ValueError: If required payload fields are missing
    """
    from app.models.podcast import Podcast
    from app.services.article_selection_service import ArticleSelectionService
    from app.services.topic_discovery_service import TopicDiscoveryService

    podcast_id = payload.get("podcast_id")
    episode_id = payload.get("episode_id")
    target_count = payload.get("target_count", 3)

    if not podcast_id or not episode_id:
        raise ValueError("podcast_id and episode_id are required in payload")

    async with async_session_maker() as session:
        # Get episode with podcast eagerly loaded to avoid lazy loading issues
        # after Playwright operations (MissingGreenlet error)
        episode_result = await session.execute(
            select(Episode)
            .where(Episode.episode_id == episode_id)
            .options(selectinload(Episode.podcast).selectinload(Podcast.content_areas))
        )
        episode = episode_result.scalar_one_or_none()
        if not episode:
            logger.error("episode_not_found", episode_id=episode_id)
            raise ValueError(f"Episode {episode_id} not found")

        # Extract podcast info early to avoid lazy loading after Playwright
        episode_podcast_id = episode.podcast_id
        episode_podcast_title = episode.podcast.title if episode.podcast else None

        # Retry recovery: if a previous attempt set the episode to failed,
        # reset to generating_topics so this retry can proceed.
        if episode.status == EpisodeStatus.FAILED.value:
            from app.models.topic import EpisodeTopic, Topic

            logger.info(
                "topic_discovery_retry_recovery",
                episode_id=episode_id,
                resetting_to="generating_topics",
            )

            # Undo topic assignments from the previous attempt
            prev_topics_result = await session.execute(
                select(Topic).where(Topic.used_in_episode_id == episode_id)
            )
            for topic in prev_topics_result.scalars().all():
                topic.is_used = False
                topic.used_in_episode_id = None

            await session.execute(delete(EpisodeTopic).where(EpisodeTopic.episode_id == episode_id))

            # Reset episode state directly (failed is terminal in the state machine)
            episode.status = EpisodeStatus.GENERATING_TOPICS.value
            episode.title = None
            await session.commit()

        # Determine if this is a "topics only" podcast (news segment disabled)
        # If segment_mix has news.included=false, topics are generated without articles
        is_topics_only = False
        topics_enabled = True  # Default: topics are enabled
        content_area_names: list[str] = []
        topic_focus: str | None = None

        if episode.podcast:
            segment_mix = episode.podcast.segment_mix
            if segment_mix and isinstance(segment_mix, dict):
                segments = segment_mix.get("segments", {})
                news_config = segments.get("news", {})
                topics_config = segments.get("topics", {})
                is_topics_only = not news_config.get("included", True)
                topics_enabled = topics_config.get("included", True)

            # Extract content areas and topic focus for standalone topic generation
            if episode.podcast.content_areas:
                content_area_names = [ca.name for ca in episode.podcast.content_areas]
            topic_focus = episode.podcast.topic_focus

        logger.info(
            "topic_discovery_mode",
            is_topics_only=is_topics_only,
            topics_enabled=topics_enabled,
            content_areas=content_area_names,
            topic_focus=topic_focus,
        )

        # Wrap entire topic discovery in episode_context
        async with episode_context(episode_id=episode_id):
            try:
                # Early exit if topics are disabled in segment_mix configuration
                if not topics_enabled:
                    logger.info(
                        "topic_discovery_skipped_disabled",
                        episode_id=episode_id,
                        podcast_id=podcast_id,
                        reason="Topics disabled in segment_mix configuration",
                    )

                    # Generate title based on news content only (no topics)
                    async with track_stage(stage_name="generate_news_only_title"):
                        from datetime import datetime

                        episode.title = f"{datetime.now().strftime('%b %d')}: News Update"
                        await session.commit()

                    # Transition directly to script generation
                    async with track_stage(stage_name="transition_writing_script"):
                        episode_service = EpisodeService(session)
                        await episode_service.transition_state(
                            episode_id=episode_id, new_state=EpisodeStatus.WRITING_SCRIPT.value
                        )

                    # Queue script generation task (which will skip topic segments)
                    async with track_stage(stage_name="queue_script_generation"):
                        from app.services.task_queue_service import TaskQueueService

                        task_service = TaskQueueService(session)
                        await task_service.enqueue(
                            task_type="generate_episode_scripts",
                            payload={"episode_id": episode_id},
                            priority=1,
                        )
                        logger.info("script_generation_task_queued_no_topics")

                    return None

                topic_service = TopicDiscoveryService(session)

                # Stage 1: Check for existing unused topics first (common to both modes)
                async with track_stage(stage_name="check_existing_topics"):
                    existing_topics = await topic_service.select_topics_for_episode(
                        podcast_id=podcast_id,
                        episode_id=episode_id,
                        target_count=target_count,
                    )

                if len(existing_topics) >= target_count:
                    # We have enough existing topics
                    topics = existing_topics[:target_count]
                    logger.info(
                        "using_existing_topics",
                        count=len(topics),
                        topic_ids=[t.topic_id for t in topics],
                    )
                elif is_topics_only:
                    # Stage 2a: "Topics only" mode - generate topics without articles
                    async with track_stage(stage_name="discover_topics_standalone"):
                        topics_needed = target_count - len(existing_topics)
                        discovered_topics = await topic_service.discover_topics_without_articles(
                            podcast_id=podcast_id,
                            content_areas=content_area_names,
                            topic_focus=topic_focus,
                            target_count=topics_needed,
                        )
                        topics = existing_topics + discovered_topics[:topics_needed]
                        logger.info(
                            "standalone_topics_discovered",
                            existing_count=len(existing_topics),
                            discovered_count=len(discovered_topics),
                            total_count=len(topics),
                        )
                else:
                    # Stage 2b: Standard mode - discover topics from articles
                    async with track_stage(stage_name="select_articles"):
                        article_service = ArticleSelectionService(session)
                        article_classifications = await article_service.select_articles(
                            podcast_id=podcast_id,
                            target_date=episode.created_date.strftime("%Y-%m-%d")
                            if episode.created_date
                            else None,
                            min_articles=5,
                            max_articles=20,
                        )

                    async with track_stage(stage_name="fetch_article_details"):
                        from app.models.rss import RSSArticle

                        articles_with_classifications = []
                        for classification in article_classifications:
                            article = await session.get(RSSArticle, classification.article_id)
                            if article:
                                articles_with_classifications.append((article, classification))

                    async with track_stage(stage_name="discover_topics"):
                        topics_needed = target_count - len(existing_topics)
                        discovered_topics = await topic_service.discover_topics(
                            podcast_id=podcast_id,
                            articles=articles_with_classifications,
                            target_count=topics_needed,
                        )
                        topics = existing_topics + discovered_topics[:topics_needed]
                        logger.info(
                            "combined_existing_and_discovered_topics",
                            existing_count=len(existing_topics),
                            discovered_count=len(discovered_topics),
                            total_count=len(topics),
                        )

                logger.info(
                    "topics_discovered",
                    count=len(topics),
                    topic_ids=[t.topic_id for t in topics],
                )

                # Validate: Fail early if no topics available
                if len(topics) == 0:
                    if is_topics_only:
                        raise ValueError(
                            f"No topics available for episode {episode_id}. "
                            f"All existing topics are used and no new topics could be generated. "
                            f"Check that content areas are configured for the podcast."
                        )
                    else:
                        raise ValueError(
                            f"No topics available for episode {episode_id}. "
                            f"All existing topics are used and no new topics could be discovered from articles. "
                            f"Try fetching new RSS articles or wait for article availability."
                        )

                # Stage 4: Assign topics to episode and mark as used
                async with track_stage(stage_name="assign_topics_to_episode"):
                    from app.models.topic import EpisodeTopic

                    for order, topic in enumerate(topics, 1):
                        # Create episode-topic association
                        episode_topic = EpisodeTopic(
                            episode_id=episode_id, topic_id=topic.topic_id, topic_order=order
                        )
                        session.add(episode_topic)

                        # Mark topic as used (critical for preventing reuse)
                        topic.is_used = True
                        topic.used_in_episode_id = episode_id

                    await session.commit()

                    logger.info(
                        "topics_assigned_to_episode",
                        count=len(topics),
                        topic_ids=[t.topic_id for t in topics],
                    )

                # Stage 4.5: Generate episode title from topics
                async with track_stage(stage_name="generate_episode_title"):
                    from datetime import datetime

                    # Generate title from topic titles
                    topic_titles = [t.topic_title for t in topics[:3]]  # Use first 3 topics
                    if len(topic_titles) == 0:
                        generated_title = "Daily News Update"
                    elif len(topic_titles) == 1:
                        generated_title = topic_titles[0]
                    elif len(topic_titles) == 2:
                        generated_title = f"{topic_titles[0]} & {topic_titles[1]}"
                    else:
                        generated_title = f"{topic_titles[0]}, {topic_titles[1]} & More"

                    # Add date prefix for uniqueness
                    date_prefix = datetime.now().strftime("%b %d")
                    episode.title = f"{date_prefix}: {generated_title}"

                    # Truncate if too long (max 200 chars per schema)
                    if len(episode.title) > 200:
                        episode.title = episode.title[:197] + "..."

                    await session.commit()

                    logger.info(
                        "episode_title_generated",
                        episode_id=episode_id,
                        title=episode.title,
                    )

                # Stage 5: Transition episode to next state
                async with track_stage(stage_name="transition_writing_script"):
                    episode_service = EpisodeService(session)
                    await episode_service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.WRITING_SCRIPT.value
                    )

                # Stage 6: Queue script generation task
                async with track_stage(stage_name="queue_script_generation"):
                    from app.services.task_queue_service import TaskQueueService

                    task_service = TaskQueueService(session)
                    await task_service.enqueue(
                        task_type="generate_episode_scripts",
                        payload={"episode_id": episode_id},
                        priority=1,
                    )

                    logger.info("script_generation_task_queued")

                return None

            except Exception as e:
                logger.exception(
                    "topic_discovery_failed",
                    error=str(e),
                )

                # Send critical failure alert
                # Use pre-extracted values to avoid lazy loading (MissingGreenlet)
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Topic Discovery Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=episode_podcast_id,
                        podcast_title=episode_podcast_title,
                        error_message=str(e),
                        failed_stage="topic_discovery",
                    ),
                )

                # Transition to failed state
                try:
                    episode_service = EpisodeService(session)
                    await episode_service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass
                raise


@register_task("generate_episode_scripts")
async def generate_episode_scripts_task(payload: dict) -> dict[str, Any] | None:
    """
    Background task: Generate all episode segment scripts

    This task assumes topics have already been assigned to the episode
    via the discover_topics_task. It fetches existing topic assignments
    and generates scripts without re-discovering topics.

    Payload:
        episode_id (int): Episode ID

    Raises:
        ValueError: If episode_id is missing from payload
    """
    episode_id = payload.get("episode_id")
    if not episode_id:
        raise ValueError("episode_id is required in payload")
    from app.services.episode_workflow_service import EpisodeWorkflowService

    async with async_session_maker() as session:
        # Get episode with podcast eagerly loaded to avoid lazy loading issues
        # after async operations (MissingGreenlet error)
        result = await session.execute(
            select(Episode)
            .where(Episode.episode_id == episode_id)
            .options(selectinload(Episode.podcast))
        )
        episode = result.scalar_one_or_none()

        # Extract podcast info early to avoid lazy loading
        episode_podcast_id = episode.podcast_id if episode else None
        episode_podcast_title = episode.podcast.title if episode and episode.podcast else None

        # Retry recovery: if a previous attempt set the episode to failed,
        # reset to writing_script so this retry can proceed.
        if episode and episode.status == EpisodeStatus.FAILED.value:
            logger.info(
                "script_generation_retry_recovery",
                episode_id=episode_id,
                resetting_to="writing_script",
            )
            episode.status = EpisodeStatus.WRITING_SCRIPT.value
            await session.commit()

        # Wrap entire script generation in episode_context
        async with episode_context(episode_id=episode_id):
            try:
                # Stage 1: Generate scripts for all segments
                async with track_stage(stage_name="generate_episode_scripts"):
                    workflow_service = EpisodeWorkflowService(session)
                    # Use the new method that works with existing topic assignments
                    episode = await workflow_service.generate_scripts_for_existing_episode(
                        episode_id=episode_id
                    )

                    logger.info(
                        "episode_scripts_generated",
                        status=episode.status,
                    )

                # Stage 2: Queue audio generation task
                async with track_stage(stage_name="queue_audio_generation"):
                    from app.services.task_queue_service import TaskQueueService

                    task_service = TaskQueueService(session)
                    await task_service.enqueue(
                        task_type="generate_episode_audio",
                        payload={"episode_id": episode_id},
                        priority=1,
                    )

                    logger.info("audio_generation_task_queued")

                return None

            except Exception as e:
                logger.exception(
                    "episode_script_generation_failed",
                    error=str(e),
                )

                # Send critical failure alert
                # Use pre-extracted values to avoid lazy loading (MissingGreenlet)
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Episode Script Generation Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=episode_podcast_id,
                        podcast_title=episode_podcast_title,
                        error_message=str(e),
                        failed_stage="script_generation",
                    ),
                )

                # Transition to failed state
                try:
                    episode_service = EpisodeService(session)
                    await episode_service.transition_state(
                        episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass
                raise


# DD-12: Celery Task Registration for Episode Generation
# NOTE: Celery tasks are disabled for now. Using task_queue system instead.
# Uncomment when Redis/Celery is properly configured.

# from app.core.celery_app import celery_app
# import asyncio
#
#
# @celery_app.task(name="episode.generate_content", bind=True)
# def generate_episode_content_celery(self, episode_id: int):
#     """
#     Celery task wrapper for episode content generation.
#
#     This task is called by the API to queue episode generation asynchronously.
#     It wraps the async generate_episode_content_task function.
#
#     Args:
#         episode_id: Episode ID to generate
#
#     Returns:
#         Dict with status and details
#     """
#     logger.info("celery_task_started", task_id=self.request.id, episode_id=episode_id)
#     result = asyncio.run(generate_episode_content_task(episode_id))
#     logger.info("celery_task_completed", task_id=self.request.id, episode_id=episode_id, result=result)
#     return result
#
#
# @celery_app.task(name="episode.generate_full_episode", bind=True)
# def generate_full_episode_celery(self, episode_id: int):
#     """
#     Celery task wrapper for full episode generation (DD-12).
#
#     Orchestrates the complete episode generation workflow:
#     1. Content generation (article selection)
#     2. Topic discovery
#     3. Script generation
#     4. Audio generation
#     5. Audio concatenation
#
#     Args:
#         episode_id: Episode ID to generate
#
#     Returns:
#         Dict with status and details
#     """
#     logger.info("full_episode_generation_started", task_id=self.request.id, episode_id=episode_id)
#
#     try:
#         # Step 1: Generate content
#         content_result = asyncio.run(generate_episode_content_task(episode_id))
#         if content_result["status"] != "success":
#             return content_result
#
#         # Step 2: Discover topics (async call)
#         # This will be queued as a separate task in the workflow
#         logger.info("episode_content_ready", episode_id=episode_id, next_step="topic_discovery")
#
#         return {
#             "status": "success",
#             "episode_id": episode_id,
#             "message": "Episode generation initiated. Topics will be discovered next.",
#             "task_id": self.request.id,
#         }
#
#     except Exception as e:
#         logger.exception("full_episode_generation_failed", task_id=self.request.id, episode_id=episode_id, error=str(e))
#         return {"status": "error", "message": str(e), "task_id": self.request.id}
