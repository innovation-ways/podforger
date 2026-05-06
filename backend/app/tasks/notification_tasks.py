"""
Notification Tasks

F106: Deferred notification tasks for scheduled episodes.
"""

from datetime import UTC, datetime
from typing import Any

import structlog

from app.core.database import async_session_maker
from app.models import Episode, Podcast
from app.services.episode_notification_service import EpisodeNotificationService
from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)


@register_task("send_episode_notification")
async def send_episode_notification_task(payload: dict) -> dict[str, Any]:
    """
    Send episode notification (in-app + email).

    F106: This task is queued with scheduled_at for deferred execution.

    Payload:
        episode_id (int): Episode to notify about
        user_id (int): User to notify
        podcast_id (int): Podcast ID for context

    Returns:
        Dict with status and details
    """
    episode_id = payload.get("episode_id")
    user_id = payload.get("user_id")

    if episode_id is None or user_id is None:
        raise ValueError("episode_id and user_id are required")
    episode_id = int(episode_id)
    user_id = int(user_id)

    async with async_session_maker() as session:
        episode = await session.get(Episode, episode_id)

        if not episode:
            logger.warning(
                "notification_episode_not_found",
                episode_id=episode_id,
            )
            return {"status": "error", "message": "Episode not found"}

        if episode.status != "completed":
            logger.warning(
                "notification_episode_not_completed",
                episode_id=episode_id,
                status=episode.status,
            )
            return {"status": "skipped", "message": "Episode not completed"}

        # Fetch podcast for title
        podcast = await session.get(Podcast, episode.podcast_id)
        if not podcast:
            logger.warning(
                "notification_podcast_not_found",
                episode_id=episode_id,
                podcast_id=episode.podcast_id,
            )
            return {"status": "error", "message": "Podcast not found"}

        # Send notification
        notification_service = EpisodeNotificationService(session)
        await notification_service.notify_episode_completed(
            user_id=user_id,
            podcast_id=podcast.podcast_id,
            podcast_title=podcast.title,
            episode_id=episode_id,
            episode_title=episode.title or f"Episode {episode.episode_id}",
        )

        logger.info(
            "episode_notification_sent",
            episode_id=episode_id,
            user_id=user_id,
        )

        return {
            "status": "success",
            "episode_id": episode_id,
            "user_id": user_id,
            "sent_at": datetime.now(UTC).isoformat(),
        }
