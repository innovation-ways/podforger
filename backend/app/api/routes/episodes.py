"""
Episodes API endpoints

Endpoints for episode generation and script management.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.episode import Episode, EpisodeSegment
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.episode import (
    EpisodeGenerateRequest,
    EpisodeRegenerateRequest,
    EpisodeResponse,
    EpisodeSegmentResponse,
)
from app.services.episode_workflow_service import EpisodeWorkflowService

router = APIRouter(prefix="/episodes", tags=["episodes"])


@router.post("/generate", response_model=EpisodeResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_episode(
    request: EpisodeGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """
    Trigger episode generation (async).

    Creates episode record and queues background task for:
    1. Article selection
    2. Topic discovery
    3. Script generation for all segments

    Returns 202 Accepted with episode ID for status polling.
    """
    # Verify podcast ownership
    podcast = await db.get(Podcast, request.podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Get next episode number
    result = await db.execute(
        select(Episode)
        .where(Episode.podcast_id == request.podcast_id)
        .order_by(Episode.episode_number.desc())
        .limit(1)
    )
    last_episode = result.scalar_one_or_none()
    next_number = (last_episode.episode_number + 1) if last_episode else 1

    # Create episode record
    episode = Episode(
        podcast_id=request.podcast_id,
        episode_number=next_number,
        title=f"{podcast.title} - Episode {next_number}",
        description=f"Episode {next_number}",
        status="pending",
    )

    db.add(episode)
    await db.commit()
    await db.refresh(episode)

    # Queue background task
    background_tasks.add_task(_run_episode_generation, episode.episode_id, db)

    return EpisodeResponse.from_orm(episode)


async def _run_episode_generation(episode_id: int, db: AsyncSession) -> None:
    """Background task for episode generation."""
    workflow_service = EpisodeWorkflowService(db)
    try:
        await workflow_service.generate_complete_episode(episode_id, target_topic_count=3)
    except Exception:
        # Error logging handled in workflow service
        pass


@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """Get episode details including generation status."""
    episode = await db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Verify ownership
    podcast = await db.get(Podcast, episode.podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Episode not found")

    return EpisodeResponse.from_orm(episode)


@router.get("/{episode_id}/segments", response_model=list[EpisodeSegmentResponse])
async def get_episode_segments(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[EpisodeSegmentResponse]:
    """Get all segments for an episode."""
    episode = await db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Verify ownership
    podcast = await db.get(Podcast, episode.podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Get segments
    result = await db.execute(
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
        .order_by(EpisodeSegment.segment_order)
    )
    segments = result.scalars().all()

    return [EpisodeSegmentResponse.from_orm(segment) for segment in segments]


@router.post("/{episode_id}/regenerate", response_model=EpisodeResponse)
async def regenerate_episode(
    episode_id: int,
    request: EpisodeRegenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """
    Regenerate episode scripts.

    Options:
    - regenerate_topics: Discover new topics (default: false)
    - regenerate_scripts: Regenerate all scripts (default: true)
    - regenerate_audio: Regenerate audio after scripts (default: false)
    """
    episode = await db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Verify ownership
    podcast = await db.get(Podcast, episode.podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Update status
    episode.status = "regenerating"
    await db.commit()

    # Queue regeneration task
    background_tasks.add_task(
        _run_episode_regeneration,
        episode_id,
        request.regenerate_topics,
        db,
    )

    return EpisodeResponse.from_orm(episode)


async def _run_episode_regeneration(
    episode_id: int, regenerate_topics: bool, db: AsyncSession
) -> None:
    """Background task for episode regeneration."""
    workflow_service = EpisodeWorkflowService(db)
    try:
        await workflow_service.regenerate_episode_scripts(
            episode_id, regenerate_topics=regenerate_topics
        )
    except Exception:
        # Error logging handled in workflow service
        pass


@router.get("/podcast/{podcast_id}", response_model=list[EpisodeResponse])
async def list_podcast_episodes(
    podcast_id: int,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[EpisodeResponse]:
    """List episodes for a podcast."""
    # Verify ownership
    podcast = await db.get(Podcast, podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Get episodes
    result = await db.execute(
        select(Episode)
        .where(Episode.podcast_id == podcast_id)
        .order_by(Episode.created_date.desc())
        .limit(limit)
        .offset(offset)
    )
    episodes = result.scalars().all()

    return [EpisodeResponse.from_orm(episode) for episode in episodes]


@router.delete("/{episode_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_episode(
    episode_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an episode and all associated segments."""
    episode = await db.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Verify ownership
    podcast = await db.get(Podcast, episode.podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Cascade delete will handle segments
    await db.delete(episode)
    await db.commit()

    return None
