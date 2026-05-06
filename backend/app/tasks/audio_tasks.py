"""
Audio Generation Background Tasks

Task executors for audio generation, processing, and concatenation.
Integrated with existing task queue system.
"""

from typing import Any

import structlog

from app.core.database import async_session_maker
from app.services.audio_concatenation_service import AudioConcatenationService
from app.services.audio_generation_service import AudioGenerationService
from app.services.audio_processing_service import AudioProcessingService
from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)


async def execute_segment_audio_generation(segment_id: int, job_id: str) -> None:
    """
    Background task: Generate audio for a single segment

    Args:
        segment_id: Segment database ID
        job_id: Job identifier for tracking

    Raises:
        Exception: If generation fails (logged and re-raised)
    """
    logger.info(
        "segment_audio_generation_task_started",
        segment_id=segment_id,
        job_id=job_id,
    )

    async with async_session_maker() as session:
        service = AudioGenerationService(session)

        try:
            s3_uri = await service.generate_segment_audio(segment_id=segment_id)

            logger.info(
                "segment_audio_generation_task_completed",
                segment_id=segment_id,
                job_id=job_id,
                s3_uri=s3_uri,
            )

        except Exception as e:
            logger.error(
                "segment_audio_generation_task_failed",
                segment_id=segment_id,
                job_id=job_id,
                error=str(e),
            )
            raise


async def execute_episode_audio_generation(episode_id: int, job_id: str) -> None:
    """
    Background task: Generate audio for all episode segments

    Args:
        episode_id: Episode database ID
        job_id: Job identifier for tracking

    Raises:
        Exception: If generation fails (logged and re-raised)
    """
    logger.info(
        "episode_audio_generation_task_started",
        episode_id=episode_id,
        job_id=job_id,
    )

    async with async_session_maker() as session:
        service = AudioGenerationService(session)

        try:
            s3_uris = await service.generate_all_segments(episode_id=episode_id)

            logger.info(
                "episode_audio_generation_task_completed",
                episode_id=episode_id,
                job_id=job_id,
                segments_generated=len(s3_uris),
            )

        except Exception as e:
            logger.error(
                "episode_audio_generation_task_failed",
                episode_id=episode_id,
                job_id=job_id,
                error=str(e),
            )
            raise


async def execute_episode_processing(episode_id: int, job_id: str) -> None:
    """
    Background task: Process all episode segment audio

    Applies normalization, noise reduction, and compression to all segments.

    Args:
        episode_id: Episode database ID
        job_id: Job identifier for tracking

    Raises:
        Exception: If processing fails (logged and re-raised)
    """
    logger.info(
        "episode_audio_processing_task_started",
        episode_id=episode_id,
        job_id=job_id,
    )

    async with async_session_maker() as session:
        from sqlalchemy import select

        from app.models.episode import EpisodeSegment

        # Fetch all completed segments
        result = await session.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .where(EpisodeSegment.status == "completed")
        )
        segments = list(result.scalars().all())

        if not segments:
            logger.warning(
                "no_segments_to_process",
                episode_id=episode_id,
                job_id=job_id,
            )
            return

        # Build mapping of raw URI → segment for later update
        segments_with_audio = [seg for seg in segments if seg.audio_file_path]
        segment_uris: list[str] = [
            seg.audio_file_path for seg in segments_with_audio if seg.audio_file_path is not None
        ]

        # Process all segments
        processor = AudioProcessingService()

        try:
            processed_uris = await processor.process_all_segments(segment_uris)

            # Replace raw files with processed versions (same filename, normalized audio)
            # This keeps segment.audio_file_path unchanged while serving processed audio
            import shutil
            from pathlib import Path

            replaced_count = 0
            space_saved_bytes = 0

            for segment, raw_uri, processed_uri in zip(
                segments_with_audio, segment_uris, processed_uris, strict=False
            ):
                try:
                    # Get file paths (strip file:// prefix if present)
                    raw_path = Path(
                        raw_uri.replace("file://", "") if raw_uri.startswith("file://") else raw_uri
                    )
                    processed_path = Path(
                        processed_uri.replace("file://", "")
                        if processed_uri.startswith("file://")
                        else processed_uri
                    )

                    if raw_path.exists() and processed_path.exists():
                        # Track space saved (raw file size)
                        raw_size = raw_path.stat().st_size
                        space_saved_bytes += raw_size

                        # Use shutil.move() to handle cross-filesystem moves
                        # (Path.rename() fails with "Invalid cross-device link" across filesystems)
                        # Move processed file to raw's location first, then delete raw
                        temp_path = raw_path.with_suffix(".processed_temp")
                        shutil.move(str(processed_path), str(temp_path))
                        raw_path.unlink()
                        temp_path.rename(raw_path)
                        replaced_count += 1

                        logger.debug(
                            "segment_audio_replaced_with_processed",
                            segment_id=segment.segment_id,
                            file_path=str(raw_path),
                        )
                    elif processed_path.exists() and not raw_path.exists():
                        # Raw already deleted, move processed to raw's location
                        # Use shutil.move() for cross-filesystem compatibility
                        shutil.move(str(processed_path), str(raw_path))
                        replaced_count += 1
                except Exception as e:
                    # Log but don't fail - this is best-effort optimization
                    logger.warning(
                        "segment_audio_replace_failed",
                        segment_id=segment.segment_id,
                        raw_uri=raw_uri,
                        processed_uri=processed_uri,
                        error=str(e),
                    )

            # No need to commit - segment.audio_file_path unchanged

            logger.info(
                "episode_audio_processing_task_completed",
                episode_id=episode_id,
                job_id=job_id,
                segments_processed=len(processed_uris),
                segments_replaced=replaced_count,
                space_saved_mb=round(space_saved_bytes / 1024 / 1024, 2),
            )

        except Exception as e:
            logger.error(
                "episode_audio_processing_task_failed",
                episode_id=episode_id,
                job_id=job_id,
                error=str(e),
            )
            raise


async def execute_episode_concatenation(
    episode_id: int,
    crossfade_ms: int,
    job_id: str,
) -> None:
    """
    Background task: Concatenate episode segments into final audio

    Args:
        episode_id: Episode database ID
        crossfade_ms: Crossfade duration in milliseconds
        job_id: Job identifier for tracking

    Raises:
        Exception: If concatenation fails (logged and re-raised)
    """
    logger.info(
        "episode_concatenation_task_started",
        episode_id=episode_id,
        job_id=job_id,
        crossfade_ms=crossfade_ms,
    )

    async with async_session_maker() as session:
        concatenator = AudioConcatenationService(
            session,
            crossfade_ms=crossfade_ms,
        )

        try:
            final_s3_uri = await concatenator.concatenate_episode(episode_id=episode_id)

            logger.info(
                "episode_concatenation_task_completed",
                episode_id=episode_id,
                job_id=job_id,
                final_s3_uri=final_s3_uri,
            )

        except Exception as e:
            logger.error(
                "episode_concatenation_task_failed",
                episode_id=episode_id,
                job_id=job_id,
                error=str(e),
            )
            raise


@register_task("generate_episode_audio")
async def execute_full_episode_audio_pipeline(payload: dict) -> None:
    """
    Background task: Execute full audio pipeline for episode

    Complete workflow:
    1. Generate audio for all segments (parallel)
    2. Process all segment audio (normalization, etc.)
    3. Concatenate into final episode audio

    Payload:
        episode_id (int): Episode database ID

    Raises:
        ValueError: If episode_id is missing
        Exception: If any step fails (logged and re-raised)
    """
    episode_id = payload.get("episode_id")
    if not episode_id:
        raise ValueError("episode_id is required in payload")

    job_id = f"audio_pipeline_{episode_id}"
    logger.info(
        "full_audio_pipeline_started",
        episode_id=episode_id,
        job_id=job_id,
    )

    try:
        # Step 1: Generate audio for all segments
        await execute_episode_audio_generation(episode_id, f"{job_id}_gen")

        # Step 2: Process all segment audio
        await execute_episode_processing(episode_id, f"{job_id}_proc")

        # Step 3: Concatenate into final episode
        await execute_episode_concatenation(
            episode_id,
            crossfade_ms=500,
            job_id=f"{job_id}_concat",
        )

        # Step 4: Transition episode to completed state and track consumption
        async with async_session_maker() as session:
            from sqlalchemy.orm import selectinload

            from app.models.episode import Episode
            from app.services.episode_service import EpisodeService
            from app.services.episode_state_machine import EpisodeStatus
            from app.services.tier_service import TierService
            from app.services.usage_service import UsageService

            episode_service = EpisodeService(session)
            await episode_service.transition_state(
                episode_id=episode_id, new_state=EpisodeStatus.COMPLETED.value
            )

            # Step 5: Track consumption in usage system
            # Fetch episode with podcast relationship to get user_id
            from sqlalchemy import select

            stmt = (
                select(Episode)
                .options(selectinload(Episode.podcast))
                .where(Episode.episode_id == episode_id)
            )
            result = await session.execute(stmt)
            episode = result.scalar_one_or_none()

            if episode and episode.audio_duration_seconds and episode.podcast:
                tier_service = TierService(session)
                usage_service = UsageService(session, tier_service)

                # Convert seconds to minutes
                minutes = episode.audio_duration_seconds / 60.0

                await usage_service.track_consumption(
                    user_id=episode.podcast.user_id,
                    episode_id=episode_id,
                    minutes=minutes,
                    description=f"Episode {episode.episode_number}: {episode.title[:50] if episode.title else 'Untitled'}",
                    episode_number=episode.episode_number,
                )

                logger.info(
                    "consumption_tracked",
                    episode_id=episode_id,
                    user_id=episode.podcast.user_id,
                    minutes=round(minutes, 1),
                )
            else:
                logger.warning(
                    "consumption_tracking_skipped",
                    episode_id=episode_id,
                    reason="missing_duration_or_podcast",
                    has_duration=bool(episode and episode.audio_duration_seconds),
                    has_podcast=bool(episode and episode.podcast),
                )

            # Step 6: F097/F106 - Send notifications on episode completion (or defer for scheduled episodes)
            try:
                from datetime import UTC, datetime

                from app.services.episode_notification_service import EpisodeNotificationService
                from app.services.task_queue_service import TaskQueueService

                # Re-fetch episode with podcast relationship for notification
                stmt = (
                    select(Episode)
                    .options(selectinload(Episode.podcast))
                    .where(Episode.episode_id == episode_id)
                )
                result = await session.execute(stmt)
                episode = result.scalar_one_or_none()

                if episode and episode.podcast:
                    now = datetime.now(UTC)

                    # F106: Check if notification should be deferred
                    if episode.published_date and episode.published_date > now:
                        # Defer notification until published_date
                        task_queue_service = TaskQueueService(session)
                        await task_queue_service.enqueue(
                            task_type="send_episode_notification",
                            payload={
                                "episode_id": episode_id,
                                "user_id": episode.podcast.user_id,
                                "podcast_id": episode.podcast_id,
                            },
                            scheduled_at=episode.published_date,  # Deferred execution
                        )
                        logger.info(
                            "episode_notification_deferred",
                            episode_id=episode_id,
                            user_id=episode.podcast.user_id,
                            scheduled_for=episode.published_date.isoformat(),
                        )
                    else:
                        # Send notification immediately
                        notification_service = EpisodeNotificationService(session)
                        notification_result = await notification_service.notify_episode_completed(
                            user_id=episode.podcast.user_id,
                            podcast_id=episode.podcast_id,
                            podcast_title=episode.podcast.title,
                            episode_id=episode_id,
                            episode_title=episode.title or f"Episode {episode_id}",
                        )
                        logger.info(
                            "episode_completion_notification_sent",
                            episode_id=episode_id,
                            notification_created=notification_result["notification_created"],
                            email_sent=notification_result["email_sent"],
                            email_skipped_reason=notification_result.get("email_skipped_reason"),
                        )
            except Exception as e:
                # Don't fail the audio task if notification fails
                logger.error(
                    "failed_to_send_episode_completion_notification",
                    episode_id=episode_id,
                    error=str(e),
                )

        logger.info(
            "full_audio_pipeline_completed",
            episode_id=episode_id,
            job_id=job_id,
        )

    except Exception as e:
        logger.error(
            "full_audio_pipeline_failed",
            episode_id=episode_id,
            job_id=job_id,
            error=str(e),
        )

        # Transition to failed state
        try:
            async with async_session_maker() as session:
                from app.services.episode_service import EpisodeService
                from app.services.episode_state_machine import EpisodeStatus

                episode_service = EpisodeService(session)
                await episode_service.transition_state(
                    episode_id=episode_id, new_state=EpisodeStatus.FAILED.value
                )
        except Exception:
            pass

        raise


# Task registration for Celery (if using Celery backend)
# This integrates with the existing task queue system from DD-03


def register_audio_tasks(celery_app: Any) -> None:
    """
    Register audio tasks with Celery application

    Args:
        celery_app: Celery application instance
    """
    # Register segment generation task
    celery_app.task(name="audio.generate_segment")(execute_segment_audio_generation)

    # Register episode generation task
    celery_app.task(name="audio.generate_episode")(execute_episode_audio_generation)

    # Register processing task
    celery_app.task(name="audio.process_episode")(execute_episode_processing)

    # Register concatenation task
    celery_app.task(name="audio.concatenate_episode")(execute_episode_concatenation)

    # Register full pipeline task
    celery_app.task(name="audio.full_pipeline")(execute_full_episode_audio_pipeline)

    logger.info("audio_tasks_registered", task_count=5)
