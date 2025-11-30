"""
Admin API endpoints for launching processes.

Provides endpoints for manually triggering:
- RSS feed retrieval (single source or all sources)
- Article classification (for specific podcast)
- Episode generation (for specific podcast and date)
"""

from typing import Optional, List
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from datetime import date as date_type

from app.core.database import get_db
from app.models.user import User
from app.models.rss import RSSSource
from app.models.podcast import Podcast
from app.auth.permissions import require_admin
from app.services.task_queue_service import TaskQueueService

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/launch-processes",
    tags=["admin-launch-processes"],
    dependencies=[Depends(require_admin)]
)


# Request/Response Schemas
class RSSFetchRequest(BaseModel):
    """Request schema for RSS feed retrieval."""
    source_ids: Optional[List[int]] = Field(
        None,
        validation_alias="sourceIds",
        description="List of RSS source IDs to fetch (None = all active sources)"
    )


class RSSFetchResponse(BaseModel):
    """Response schema for RSS feed retrieval."""
    message: str
    task_ids: List[int] = Field(..., serialization_alias="taskIds")
    source_count: int = Field(..., serialization_alias="sourceCount")


class ClassificationRequest(BaseModel):
    """Request schema for article classification."""
    podcast_id: int = Field(..., validation_alias="podcastId", description="Podcast ID to classify articles for")
    limit: Optional[int] = Field(100, description="Maximum number of articles to classify", ge=1, le=1000)


class ClassificationResponse(BaseModel):
    """Response schema for article classification."""
    message: str
    task_id: int = Field(..., serialization_alias="taskId")
    podcast_id: int = Field(..., serialization_alias="podcastId")


class EpisodeGenerationRequest(BaseModel):
    """Request schema for episode generation."""
    podcast_id: int = Field(..., validation_alias="podcastId", description="Podcast ID to generate episode for")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")


class EpisodeGenerationResponse(BaseModel):
    """Response schema for episode generation."""
    message: str
    task_id: int = Field(..., serialization_alias="taskId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    date: str


class RSSSourceInfo(BaseModel):
    """RSS source information for listing."""
    rss_id: int = Field(..., serialization_alias="rssId")
    rss_name: str = Field(..., serialization_alias="rssName")
    feed_url: str = Field(..., serialization_alias="feedUrl")
    is_active: bool = Field(..., serialization_alias="isActive")


class PodcastInfo(BaseModel):
    """Podcast information for listing."""
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    is_active: bool = Field(..., serialization_alias="isActive")


class UserWithPodcastsInfo(BaseModel):
    """User information with active podcast count."""
    user_id: int = Field(..., serialization_alias="userId")
    first_name: str | None = Field(None, serialization_alias="firstName")
    last_name: str | None = Field(None, serialization_alias="lastName")
    email: str
    active_podcast_count: int = Field(..., serialization_alias="activePodcastCount")


class PodcastWithEpisodeCount(BaseModel):
    """Podcast information with episode count for user selection."""
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    episode_count: int = Field(..., serialization_alias="episodeCount")
    is_active: bool = Field(..., serialization_alias="isActive")


@router.get("/rss-sources", response_model=List[RSSSourceInfo])
async def list_active_rss_sources(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List all active RSS sources for selection."""
    result = await session.execute(
        select(RSSSource)
        .where(RSSSource.is_active == True)
        .order_by(RSSSource.rss_name)
    )
    sources = result.scalars().all()

    return [
        RSSSourceInfo(
            rss_id=source.rss_id,
            rss_name=source.rss_name,
            feed_url=source.feed_url,
            is_active=source.is_active,
        )
        for source in sources
    ]


@router.get("/podcasts", response_model=List[PodcastInfo])
async def list_active_podcasts(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List all active podcasts for selection."""
    result = await session.execute(
        select(Podcast)
        .where(Podcast.is_active == True)
        .order_by(Podcast.title)
    )
    podcasts = result.scalars().all()

    return [
        PodcastInfo(
            podcast_id=podcast.podcast_id,
            title=podcast.title,
            is_active=podcast.is_active,
        )
        for podcast in podcasts
    ]


@router.get("/users-with-podcasts", response_model=List[UserWithPodcastsInfo])
async def list_users_with_active_podcasts(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List active users who have at least one active podcast."""
    from sqlalchemy import func as sql_func

    # Subquery to count active podcasts per user
    podcast_count_subq = (
        select(
            Podcast.user_id,
            sql_func.count(Podcast.podcast_id).label("active_podcast_count")
        )
        .where(Podcast.is_active == True)
        .group_by(Podcast.user_id)
        .subquery()
    )

    # Join users with podcast count, filter to only users with active podcasts
    result = await session.execute(
        select(
            User.id,
            User.first_name,
            User.last_name,
            User.email,
            podcast_count_subq.c.active_podcast_count
        )
        .join(podcast_count_subq, User.id == podcast_count_subq.c.user_id)
        .where(User.is_active == True)
        .order_by(User.last_name, User.first_name, User.email)
    )
    rows = result.all()

    return [
        UserWithPodcastsInfo(
            user_id=row.id,
            first_name=row.first_name,
            last_name=row.last_name,
            email=row.email,
            active_podcast_count=row.active_podcast_count,
        )
        for row in rows
    ]


@router.get("/users/{user_id}/podcasts", response_model=List[PodcastWithEpisodeCount])
async def list_user_podcasts_with_episode_count(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List active podcasts for a specific user with episode counts."""
    from sqlalchemy import func as sql_func
    from app.models.episode import Episode

    # Verify user exists
    user_result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    # Get podcasts with episode counts using a subquery
    episode_count_subq = (
        select(
            Episode.podcast_id,
            sql_func.count(Episode.episode_id).label("episode_count")
        )
        .group_by(Episode.podcast_id)
        .subquery()
    )

    result = await session.execute(
        select(
            Podcast.podcast_id,
            Podcast.title,
            Podcast.is_active,
            sql_func.coalesce(episode_count_subq.c.episode_count, 0).label("episode_count")
        )
        .outerjoin(episode_count_subq, Podcast.podcast_id == episode_count_subq.c.podcast_id)
        .where(Podcast.user_id == user_id)
        .where(Podcast.is_active == True)
        .order_by(Podcast.title)
    )
    rows = result.all()

    return [
        PodcastWithEpisodeCount(
            podcast_id=row.podcast_id,
            title=row.title,
            episode_count=row.episode_count,
            is_active=row.is_active,
        )
        for row in rows
    ]


@router.post("/rss-fetch", response_model=RSSFetchResponse, status_code=status.HTTP_202_ACCEPTED)
async def launch_rss_fetch(
    request: RSSFetchRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Launch RSS feed retrieval for selected sources or all active sources.

    If source_ids is None or empty, fetches all active sources.
    Otherwise, fetches only the specified sources.
    """
    task_queue = TaskQueueService(session)
    task_ids = []

    if request.source_ids is None or len(request.source_ids) == 0:
        # Fetch all active sources
        result = await session.execute(
            select(RSSSource).where(RSSSource.is_active == True)
        )
        sources = result.scalars().all()

        if not sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active RSS sources found"
            )

        # Enqueue individual tasks for each source
        for source in sources:
            task_id = await task_queue.enqueue(
                task_type="rss_fetch_single",
                payload={"source_id": source.rss_id},
                priority=5,
            )
            task_ids.append(task_id)

        logger.info(
            "admin_rss_fetch_all_launched",
            admin_id=admin.id,
            source_count=len(sources),
            task_ids=task_ids,
        )

        return RSSFetchResponse(
            message=f"Launched RSS fetch for all {len(sources)} active sources",
            task_ids=task_ids,
            source_count=len(sources),
        )

    else:
        # Fetch specific sources
        result = await session.execute(
            select(RSSSource).where(RSSSource.rss_id.in_(request.source_ids))
        )
        sources = result.scalars().all()

        if not sources:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No RSS sources found with the specified IDs"
            )

        # Enqueue individual tasks for each source
        for source in sources:
            task_id = await task_queue.enqueue(
                task_type="rss_fetch_single",
                payload={"source_id": source.rss_id},
                priority=5,
            )
            task_ids.append(task_id)

        logger.info(
            "admin_rss_fetch_selected_launched",
            admin_id=admin.id,
            source_ids=request.source_ids,
            source_count=len(sources),
            task_ids=task_ids,
        )

        return RSSFetchResponse(
            message=f"Launched RSS fetch for {len(sources)} selected sources",
            task_ids=task_ids,
            source_count=len(sources),
        )


@router.post("/classify", response_model=ClassificationResponse, status_code=status.HTTP_202_ACCEPTED)
async def launch_classification(
    request: ClassificationRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Launch article classification for a specific podcast.

    Classifies unclassified articles for the specified podcast.
    """
    # Verify podcast exists and is active
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == request.podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {request.podcast_id} not found"
        )

    if not podcast.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Podcast {request.podcast_id} is not active"
        )

    # Enqueue classification task
    task_queue = TaskQueueService(session)
    task_id = await task_queue.enqueue(
        task_type="classify_batch",
        payload={
            "podcast_id": request.podcast_id,
            "limit": request.limit,
        },
        priority=5,
    )

    logger.info(
        "admin_classification_launched",
        admin_id=admin.id,
        podcast_id=request.podcast_id,
        limit=request.limit,
        task_id=task_id,
    )

    return ClassificationResponse(
        message=f"Launched classification for podcast '{podcast.title}'",
        task_id=task_id,
        podcast_id=request.podcast_id,
    )


@router.post("/generate-episode", response_model=EpisodeGenerationResponse, status_code=status.HTTP_202_ACCEPTED)
async def launch_episode_generation(
    request: EpisodeGenerationRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Launch episode generation for a specific podcast and date.

    Creates a new episode and queues it for generation.
    """
    # Verify podcast exists and is active
    result = await session.execute(
        select(Podcast).where(Podcast.podcast_id == request.podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Podcast {request.podcast_id} not found"
        )

    if not podcast.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Podcast {request.podcast_id} is not active"
        )

    # Enqueue episode generation task
    task_queue = TaskQueueService(session)
    task_id = await task_queue.enqueue(
        task_type="episode_full_generation",
        payload={
            "podcast_id": request.podcast_id,
            "date": request.date.isoformat(),
        },
        priority=3,  # Higher priority for episode generation
    )

    logger.info(
        "admin_episode_generation_launched",
        admin_id=admin.id,
        podcast_id=request.podcast_id,
        date=request.date.isoformat(),
        task_id=task_id,
    )

    return EpisodeGenerationResponse(
        message=f"Launched episode generation for podcast '{podcast.title}' on {request.date}",
        task_id=task_id,
        podcast_id=request.podcast_id,
        date=request.date.isoformat(),
    )
