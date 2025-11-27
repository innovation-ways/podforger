"""
Episode Generation Tasks

Background tasks for episode lifecycle automation using task queue.
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker
from app.services.episode_service import EpisodeService
from app.services.episode_state_machine import EpisodeStatus, InvalidTransitionError
from app.services.email_alerting import EmailAlertingService, AlertLevel, AlertContext
from app.models import Episode
from app.tasks.registry import register_task
from app.core.episode_context import episode_context
from app.core.episode_stage import track_stage
import structlog

logger = structlog.get_logger(__name__)

# Initialize email alerting service (singleton)
email_alerting = EmailAlertingService()


@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> None:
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

        # Get episode first to obtain episode_id for context
        episode = await session.get(Episode, episode_id)
        if not episode:
            logger.error("episode_not_found", episode_id=episode_id)
            return {"status": "error", "message": "Episode not found"}

        # Wrap entire episode processing in episode_context
        async with episode_context(episode_id=episode_id):
            try:
                # Stage 1: Transition to generating_content
                async with track_stage(stage_name="transition_generating_content"):
                    episode = await service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.GENERATING_CONTENT.value
                    )

                # Stage 2: Select and associate articles
                async with track_stage(stage_name="select_articles"):
                    result = await service.select_and_associate_articles(
                        episode_id=episode_id
                    )

                    logger.info(
                        "episode_articles_selected",
                        article_count=result["selected_count"]
                    )

                # Stage 3: Transition to generating_topics
                async with track_stage(stage_name="transition_generating_topics"):
                    episode = await service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.GENERATING_TOPICS.value
                    )

                # Stage 4: Queue topic discovery task
                async with track_stage(stage_name="queue_topic_discovery"):
                    from app.services.task_queue_service import TaskQueueService
                    task_service = TaskQueueService(session)
                    await task_service.enqueue(
                        task_type="topic_discovery",
                        payload={
                            "podcast_id": episode.podcast_id,
                            "episode_id": episode_id,
                            "target_count": 3
                        },
                        priority=1
                    )

                    logger.info(
                        "topic_discovery_task_queued",
                        podcast_id=episode.podcast_id
                    )

                return {
                    "status": "success",
                    "episode_id": episode_id,
                    "article_count": result["selected_count"],
                    "current_state": episode.status
                }

            except InvalidTransitionError as e:
                logger.error(
                    "invalid_state_transition",
                    error=str(e)
                )
                # Transition to failed state
                try:
                    await service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass  # Already in failed or completed state

                return {"status": "error", "message": str(e)}

            except Exception as e:
                logger.exception(
                    "episode_content_generation_failed",
                    error=str(e)
                )

                # Send critical failure alert
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Episode Content Generation Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=episode.podcast_id if episode else None,
                        podcast_title=episode.podcast.title if episode and episode.podcast else None,
                        error_message=str(e),
                        failed_stage="content_generation",
                    ),
                )

                # Transition to failed state
                try:
                    await service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass

                return {"status": "error", "message": str(e)}


async def transition_episode_state_task(
    episode_id: int,
    new_state: str
) -> dict:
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
            episode = await service.transition_state(
                episode_id=episode_id,
                new_state=new_state
            )

            logger.info(
                "episode_state_transitioned_via_task",
                episode_id=episode_id,
                new_state=new_state
            )

            return {
                "status": "success",
                "episode_id": episode_id,
                "current_state": episode.status
            }

        except InvalidTransitionError as e:
            logger.error(
                "invalid_state_transition_task",
                episode_id=episode_id,
                new_state=new_state,
                error=str(e)
            )
            return {"status": "error", "message": str(e)}

        except Exception as e:
            logger.exception(
                "state_transition_task_failed",
                episode_id=episode_id,
                new_state=new_state,
                error=str(e)
            )
            return {"status": "error", "message": str(e)}


# DD-07: Topic Discovery and Script Generation Tasks

@register_task("topic_discovery")
async def discover_topics_task(payload: dict) -> None:
    """
    Background task: Discover topics from classified articles

    Payload:
        podcast_id (int): Podcast ID
        episode_id (int): Episode ID
        target_count (int): Number of topics to discover (default: 3)

    Raises:
        ValueError: If required payload fields are missing
    """
    from app.services.topic_discovery_service import TopicDiscoveryService
    from app.services.article_selection_service import ArticleSelectionService

    podcast_id = payload.get("podcast_id")
    episode_id = payload.get("episode_id")
    target_count = payload.get("target_count", 3)

    if not podcast_id or not episode_id:
        raise ValueError("podcast_id and episode_id are required in payload")

    async with async_session_maker() as session:
        # Get episode first to obtain episode_id for context
        episode = await session.get(Episode, episode_id)
        if not episode:
            logger.error("episode_not_found", episode_id=episode_id)
            raise ValueError(f"Episode {episode_id} not found")

        # Wrap entire topic discovery in episode_context
        async with episode_context(episode_id=episode_id):
            try:
                # Stage 1: Select articles
                async with track_stage(stage_name="select_articles"):
                    article_service = ArticleSelectionService(session)
                    article_classifications = await article_service.select_articles(
                        podcast_id=podcast_id,
                        target_date=episode.created_date.strftime("%Y-%m-%d") if episode.created_date else None,
                        min_articles=5,
                        max_articles=20,
                    )

                # Stage 2: Convert to (article, classification) tuples
                async with track_stage(stage_name="fetch_article_details"):
                    from app.models.rss import RSSArticle
                    articles_with_classifications = []
                    for classification in article_classifications:
                        article = await session.get(RSSArticle, classification.article_id)
                        if article:
                            articles_with_classifications.append((article, classification))

                # Stage 3: Check for existing topics or discover new ones
                async with track_stage(stage_name="discover_topics"):
                    topic_service = TopicDiscoveryService(session)

                    # Step 1: Check for existing unused topics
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
                    else:
                        # Need to discover more topics from articles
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

                # Stage 4: Assign topics to episode and mark as used
                async with track_stage(stage_name="assign_topics_to_episode"):
                    from app.models.topic import EpisodeTopic, Topic
                    for order, topic in enumerate(topics, 1):
                        # Create episode-topic association
                        episode_topic = EpisodeTopic(
                            episode_id=episode_id,
                            topic_id=topic.topic_id,
                            topic_order=order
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
                    if len(topic_titles) == 1:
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
                        episode_id=episode_id,
                        new_state=EpisodeStatus.WRITING_SCRIPT.value
                    )

                # Stage 6: Queue script generation task
                async with track_stage(stage_name="queue_script_generation"):
                    from app.services.task_queue_service import TaskQueueService
                    task_service = TaskQueueService(session)
                    await task_service.enqueue(
                        task_type="generate_episode_scripts",
                        payload={"episode_id": episode_id},
                        priority=1
                    )

                    logger.info("script_generation_task_queued")

            except Exception as e:
                logger.exception(
                    "topic_discovery_failed",
                    error=str(e),
                )

                # Send critical failure alert
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Topic Discovery Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=episode.podcast_id if episode else None,
                        podcast_title=episode.podcast.title if episode and episode.podcast else None,
                        error_message=str(e),
                        failed_stage="topic_discovery",
                    ),
                )

                # Transition to failed state
                try:
                    episode_service = EpisodeService(session)
                    await episode_service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.FAILED.value
                    )
                except Exception:
                    pass
                raise


@register_task("generate_episode_scripts")
async def generate_episode_scripts_task(payload: dict) -> None:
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
        # Get episode for context
        episode = await session.get(Episode, episode_id)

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
                        priority=1
                    )

                    logger.info("audio_generation_task_queued")

            except Exception as e:
                logger.exception(
                    "episode_script_generation_failed",
                    error=str(e),
                )

                # Send critical failure alert
                await email_alerting.send_alert(
                    level=AlertLevel.CRITICAL,
                    subject="Episode Script Generation Failed",
                    context=AlertContext(
                        episode_id=episode_id,
                        podcast_id=episode.podcast_id if episode else None,
                        podcast_title=episode.podcast.title if episode and episode.podcast else None,
                        error_message=str(e),
                        failed_stage="script_generation",
                    ),
                )

                # Transition to failed state
                try:
                    episode_service = EpisodeService(session)
                    await episode_service.transition_state(
                        episode_id=episode_id,
                        new_state=EpisodeStatus.FAILED.value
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
