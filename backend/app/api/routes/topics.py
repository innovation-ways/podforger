"""
Topics API endpoints

Endpoints for managing podcast topics and topic discovery.
"""

from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.podcast import Podcast
from app.models.topic import Topic
from app.models.user import User
from app.schemas.topic import (
    TopicCreate,
    TopicListResponse,
    TopicResponse,
    TopicUpdate,
)

router = APIRouter(tags=["topics"])


async def verify_podcast_access(
    podcast_id: int,
    current_user: User,
    db: AsyncSession,
    require_owner: bool = False,
) -> Podcast:
    """
    Verify user has access to podcast.

    Args:
        podcast_id: Podcast ID to verify
        current_user: Current authenticated user
        db: Database session
        require_owner: If True, require owner access (not just viewer)

    Returns:
        Podcast object if access granted

    Raises:
        HTTPException: 403 if user lacks access, 404 if podcast not found
    """
    podcast = await db.get(Podcast, podcast_id)
    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Admin users have access to all podcasts
    if current_user.is_superuser:
        return cast(Podcast, podcast)

    # Check if user owns the podcast
    if podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You don't have access to this podcast")

    return cast(Podcast, podcast)


@router.post(
    "/api/v1/podcasts/{podcast_id}/topics",
    response_model=TopicResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create manual topic",
    description="Create a manually defined topic for a podcast. Manual topics take precedence over LLM-generated topics.",
)
async def create_manual_topic(
    podcast_id: int,
    topic_data: TopicCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TopicResponse:
    """
    Create a manual topic (user-provided).

    Manual topics take precedence over LLM-generated topics in episode selection.
    Requires authentication and editor role for the podcast.
    """
    # Verify podcast access (owner or admin)
    await verify_podcast_access(podcast_id, current_user, db, require_owner=True)

    # Create manual topic
    topic = Topic(
        podcast_id=podcast_id,
        topic_title=topic_data.title,
        topic_description=topic_data.description,
        topic_source="manual",
        status="active",
        is_used=False,
        relevance_score=100,  # Manual topics get max relevance
        source_article_count=0,
    )

    db.add(topic)
    await db.commit()
    await db.refresh(topic)

    return TopicResponse.model_validate(topic)


@router.get(
    "/api/v1/podcasts/{podcast_id}/topics",
    response_model=TopicListResponse,
    summary="List podcast topics",
    description="List topics for a podcast with filtering and pagination support.",
)
async def list_podcast_topics(
    podcast_id: int,
    status: str | None = Query(None, description="Filter by status: active, used, archived"),
    source: str | None = Query(None, description="Filter by source: manual, llm, search"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TopicListResponse:
    """
    List topics for a podcast.

    Supports filtering by status and source, with pagination.
    """
    # Verify podcast access
    await verify_podcast_access(podcast_id, current_user, db)

    # Build base query
    query = select(Topic).where(Topic.podcast_id == podcast_id)

    # Apply filters
    if status:
        query = query.where(Topic.status == status)

    if source:
        query = query.where(Topic.topic_source == source)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Topic.created_date.desc()).offset(offset).limit(page_size)

    # Execute query
    result = await db.execute(query)
    topics = result.scalars().all()

    return TopicListResponse(
        topics=[TopicResponse.model_validate(topic) for topic in topics],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/api/v1/podcasts/{podcast_id}/topics/{topic_id}",
    response_model=TopicResponse,
    summary="Get topic details",
    description="Get detailed information about a specific topic.",
)
async def get_topic(
    podcast_id: int,
    topic_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TopicResponse:
    """Get a specific topic by ID."""
    # Verify podcast access
    await verify_podcast_access(podcast_id, current_user, db)

    # Get topic
    topic = await db.get(Topic, topic_id)
    if not topic or topic.podcast_id != podcast_id:
        raise HTTPException(status_code=404, detail="Topic not found")

    return TopicResponse.model_validate(topic)


@router.patch(
    "/api/v1/podcasts/{podcast_id}/topics/{topic_id}",
    response_model=TopicResponse,
    summary="Update topic",
    description="Update topic title, description, or status. Supports partial updates.",
)
async def update_topic(
    podcast_id: int,
    topic_id: int,
    updates: TopicUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TopicResponse:
    """
    Update a topic.

    Supports partial updates - only provided fields are updated.
    """
    # Verify podcast access (owner or admin)
    await verify_podcast_access(podcast_id, current_user, db, require_owner=True)

    # Get topic
    topic = await db.get(Topic, topic_id)
    if not topic or topic.podcast_id != podcast_id:
        raise HTTPException(status_code=404, detail="Topic not found")

    # Validate status if provided
    if updates.status is not None:
        valid_statuses = ["active", "used", "archived"]
        if updates.status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
            )

    # Apply updates
    if updates.title is not None:
        topic.topic_title = updates.title

    if updates.description is not None:
        topic.topic_description = updates.description

    if updates.status is not None:
        topic.status = updates.status

    await db.commit()
    await db.refresh(topic)

    return TopicResponse.model_validate(topic)


@router.delete(
    "/api/v1/podcasts/{podcast_id}/topics/{topic_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete topic",
    description="Soft-delete a topic by archiving it. Topic remains in database but is marked as archived.",
)
async def delete_topic(
    podcast_id: int,
    topic_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete a topic (soft delete - archives it).

    Topics are not hard-deleted but marked as archived to preserve history.
    """
    # Verify podcast access (owner or admin)
    await verify_podcast_access(podcast_id, current_user, db, require_owner=True)

    # Get topic
    topic = await db.get(Topic, topic_id)
    if not topic or topic.podcast_id != podcast_id:
        raise HTTPException(status_code=404, detail="Topic not found")

    # Soft delete by archiving
    topic.status = "archived"

    await db.commit()

    return None
