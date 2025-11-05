"""
Topic Management API endpoints.

Provides REST API for manual topic CRUD operations. Topics can be created manually
by users or automatically discovered by the system. Manual topics have priority
in episode generation.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.topic import Topic
from app.schemas.topic import (
    TopicCreate,
    TopicUpdate,
    TopicResponse,
    TopicListResponse,
)
from app.services.podcast_service import PodcastService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/podcasts", tags=["topics"])


# Helper functions
async def get_podcast_with_access_check(
    podcast_id: int, user: User, session: AsyncSession, required_role: str = "viewer"
):
    """
    Verify user has required access to podcast.

    Args:
        podcast_id: Podcast ID
        user: Current user
        session: Database session
        required_role: Required role (owner/editor/viewer)

    Raises:
        HTTPException: 404 if not found, 403 if no access
    """
    service = PodcastService(session)

    podcast = await service.get_podcast(podcast_id)
    if not podcast:
        logger.warning("podcast_not_found_api", podcast_id=podcast_id, user_id=user.user_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    # Check access (admins bypass ownership checks)
    if not user.is_superuser:
        has_access = await service.check_user_access(
            user_id=user.user_id, podcast_id=podcast_id, required_role=required_role
        )
        if not has_access:
            logger.warning(
                "podcast_access_denied",
                podcast_id=podcast_id,
                user_id=user.user_id,
                required_role=required_role,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this podcast",
            )


# Endpoints

@router.post(
    "/{podcast_id}/topics",
    response_model=TopicResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create manual topic",
    description="""
    Create a manual topic for a podcast.

    Manual topics are created by users and have highest priority when selecting
    topics for episode generation. They override LLM-discovered topics.

    **Required Permissions**: Editor or Owner role on podcast
    """,
)
async def create_topic(
    podcast_id: int,
    topic_data: TopicCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TopicResponse:
    """Create a manual topic for a podcast."""

    # Verify podcast access
    await get_podcast_with_access_check(podcast_id, current_user, session, required_role="editor")

    # Create topic
    topic = Topic(
        podcast_id=podcast_id,
        topic_title=topic_data.title,
        topic_description=topic_data.description,
        topic_source="manual",
        status="active",
        is_used=False,
        relevance_score=100,  # Manual topics have max relevance
        source_article_count=0,
    )

    session.add(topic)
    await session.commit()
    await session.refresh(topic)

    logger.info(
        "manual_topic_created",
        podcast_id=podcast_id,
        topic_id=topic.topic_id,
        user_id=current_user.user_id,
    )

    return TopicResponse.model_validate(topic)


@router.get(
    "/{podcast_id}/topics",
    response_model=TopicListResponse,
    summary="List podcast topics",
    description="""
    List all topics for a podcast with pagination and filtering.

    Topics are returned in priority order:
    1. Manual topics (highest priority)
    2. LLM-discovered topics
    3. Search-based topics

    **Filters**:
    - status: Filter by status (active, used, archived)
    - topic_source: Filter by source (manual, llm, search)

    **Required Permissions**: Viewer, Editor, or Owner role on podcast
    """,
)
async def list_topics(
    podcast_id: int,
    status_filter: str | None = Query(None, alias="status", description="Filter by status"),
    source_filter: str | None = Query(None, alias="source", description="Filter by source"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TopicListResponse:
    """List topics for a podcast."""

    # Verify podcast access
    await get_podcast_with_access_check(podcast_id, current_user, session, required_role="viewer")

    # Build query
    query = select(Topic).where(Topic.podcast_id == podcast_id)

    if status_filter:
        query = query.where(Topic.status == status_filter)

    if source_filter:
        query = query.where(Topic.topic_source == source_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar()

    # Apply pagination and ordering
    query = query.order_by(Topic.created_date.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await session.execute(query)
    topics = result.scalars().all()

    logger.info(
        "topics_listed",
        podcast_id=podcast_id,
        total=total,
        page=page,
        user_id=current_user.user_id,
    )

    return TopicListResponse(
        topics=[TopicResponse.model_validate(topic) for topic in topics],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{podcast_id}/topics/{topic_id}",
    response_model=TopicResponse,
    summary="Get topic details",
    description="""
    Get detailed information about a specific topic.

    **Required Permissions**: Viewer, Editor, or Owner role on podcast
    """,
)
async def get_topic(
    podcast_id: int,
    topic_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TopicResponse:
    """Get topic details."""

    # Verify podcast access
    await get_podcast_with_access_check(podcast_id, current_user, session, required_role="viewer")

    # Get topic
    result = await session.execute(
        select(Topic)
        .where(Topic.topic_id == topic_id)
        .where(Topic.podcast_id == podcast_id)
    )
    topic = result.scalar_one_or_none()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic {topic_id} not found in podcast {podcast_id}",
        )

    return TopicResponse.model_validate(topic)


@router.patch(
    "/{podcast_id}/topics/{topic_id}",
    response_model=TopicResponse,
    summary="Update topic",
    description="""
    Update topic details or status.

    Can update:
    - Title
    - Description
    - Status (active/archived)

    Note: Cannot change topic_source or is_used fields.

    **Required Permissions**: Editor or Owner role on podcast
    """,
)
async def update_topic(
    podcast_id: int,
    topic_id: int,
    update_data: TopicUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TopicResponse:
    """Update a topic."""

    # Verify podcast access
    await get_podcast_with_access_check(podcast_id, current_user, session, required_role="editor")

    # Get topic
    result = await session.execute(
        select(Topic)
        .where(Topic.topic_id == topic_id)
        .where(Topic.podcast_id == podcast_id)
    )
    topic = result.scalar_one_or_none()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic {topic_id} not found in podcast {podcast_id}",
        )

    # Update fields
    if update_data.title is not None:
        topic.topic_title = update_data.title

    if update_data.description is not None:
        topic.topic_description = update_data.description

    if update_data.status is not None:
        if update_data.status not in ("active", "used", "archived"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Status must be 'active', 'used', or 'archived'",
            )
        topic.status = update_data.status

    await session.commit()
    await session.refresh(topic)

    logger.info(
        "topic_updated",
        podcast_id=podcast_id,
        topic_id=topic_id,
        user_id=current_user.user_id,
    )

    return TopicResponse.model_validate(topic)


@router.delete(
    "/{podcast_id}/topics/{topic_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete (archive) topic",
    description="""
    Soft-delete a topic by marking it as archived.

    Topics are not hard-deleted from the database to maintain referential integrity
    with episodes. Instead, they are marked with status='archived'.

    **Required Permissions**: Editor or Owner role on podcast
    """,
)
async def delete_topic(
    podcast_id: int,
    topic_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Soft-delete a topic by archiving it."""

    # Verify podcast access
    await get_podcast_with_access_check(podcast_id, current_user, session, required_role="editor")

    # Get topic
    result = await session.execute(
        select(Topic)
        .where(Topic.topic_id == topic_id)
        .where(Topic.podcast_id == podcast_id)
    )
    topic = result.scalar_one_or_none()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Topic {topic_id} not found in podcast {podcast_id}",
        )

    # Archive instead of delete
    topic.status = "archived"

    await session.commit()

    logger.info(
        "topic_archived",
        podcast_id=podcast_id,
        topic_id=topic_id,
        user_id=current_user.user_id,
    )
