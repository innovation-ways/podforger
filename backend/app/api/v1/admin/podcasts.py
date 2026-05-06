"""
Admin API endpoints for Podcasts CRUD (DD-F005 Phase 2).

Implements full CRUD operations with:
- Create, Update, Delete, Duplicate
- Bulk operations (delete, update)
- Archive instead of hard delete
- Scheduled task management
- Audit logging
- Authorization (admin-only)
"""

from datetime import UTC, datetime
from typing import cast

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.associations import PodcastRSSSource
from app.models.audit import AuditLog
from app.models.content_area import PodcastContentArea
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.schemas.admin.podcast_admin import (
    BulkOperationResponse,
    BulkUpdateRequest,
    PodcastAdminCreateRequest,
    PodcastAdminResponse,
    PodcastAdminUpdateRequest,
)
from app.schemas.podcast import PodcastResponse
from app.services.episode_scheduling_service import EpisodeSchedulingService


def derive_frequency_from_cron(cron_expression: str) -> str:
    """
    Derive a human-readable frequency from a cron expression.

    Args:
        cron_expression: A cron expression string (e.g., "0 9 * * *")

    Returns:
        "Daily", "Weekly", "Monthly", or the cron expression itself
    """
    parts = cron_expression.split()
    if len(parts) != 5:
        return cron_expression

    minute, hour, day_of_month, month, day_of_week = parts

    # Daily: runs every day (day_of_month=*, day_of_week=*)
    if day_of_month == "*" and day_of_week == "*":
        return "Daily"

    # Weekly: runs on specific day(s) of week
    if day_of_month == "*" and day_of_week != "*":
        return "Weekly"

    # Monthly: runs on specific day of month
    if day_of_month != "*" and day_of_week == "*":
        return "Monthly"

    return cron_expression


logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/podcasts", tags=["admin-podcasts"], dependencies=[Depends(require_admin)]
)


# ============================================================================
# READ OPERATIONS (Existing)
# ============================================================================


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_podcasts(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """
    List all podcasts with pagination and sorting (admin-only, read-only).

    Authentication is handled at router level via dependencies=[Depends(require_admin)].

    Query Parameters:
        page: Page number (1-indexed)
        limit: Items per page (1-100)
        sort_field: Field to sort by (default: created_date)
        sort_order: Sort direction (ASC/DESC, default: DESC)

    Returns:
        {
            "items": [...],  # List of PodcastResponse objects with user info
            "total": int     # Total number of podcasts
        }
    """
    logger.info(
        "admin_podcasts_list_request",
        page=page,
        limit=limit,
        sort_field=sort_field,
        sort_order=sort_order,
    )

    # Map frontend field names to backend column names
    field_mapping = {
        "podcastId": "podcast_id",
        "userId": "user_id",
        "createdDate": "created_date",
        "languageCode": "language_code",
        "targetDurationMinutes": "target_duration_minutes",
        "isActive": "is_active",
    }

    # Convert camelCase to snake_case if needed
    actual_sort_field = field_mapping.get(sort_field, sort_field)

    query = select(Podcast).options(selectinload(Podcast.content_areas))

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(Podcast, actual_sort_field, Podcast.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    podcasts = result.scalars().all()

    # Collect all podcast IDs and user IDs for batch queries
    podcast_ids = [p.podcast_id for p in podcasts]
    user_ids = list({p.user_id for p in podcasts})

    # Batch fetch users
    users_result = await session.execute(select(User).where(User.id.in_(user_ids)))
    users_by_id = {u.id: u for u in users_result.scalars().all()}

    # Batch fetch schedules for all podcasts
    schedules_result = await session.execute(
        select(ScheduledTask).where(
            ScheduledTask.task_type == "episode_generation",
            ScheduledTask.payload_template["podcast_id"].astext.in_(
                [str(pid) for pid in podcast_ids]
            ),
        )
    )
    schedules = schedules_result.scalars().all()

    # Group schedules by podcast_id
    schedules_by_podcast: dict[int, list[ScheduledTask]] = {}
    for schedule in schedules:
        pid = int(schedule.payload_template.get("podcast_id", 0))
        if pid not in schedules_by_podcast:
            schedules_by_podcast[pid] = []
        schedules_by_podcast[pid].append(schedule)

    # Build response with user info and schedule frequency
    items = []
    for podcast in podcasts:
        # Get user info
        user = users_by_id.get(podcast.user_id)
        user_email = user.email if user else None

        # Determine schedule frequency
        podcast_schedules = schedules_by_podcast.get(podcast.podcast_id, [])
        active_schedules = [s for s in podcast_schedules if s.is_active]

        if not active_schedules:
            schedule_frequency = "N/A"
        elif len(active_schedules) > 1:
            schedule_frequency = "Multiple"
        else:
            schedule_frequency = derive_frequency_from_cron(active_schedules[0].cron_expression)

        # Build response item
        podcast_data = PodcastResponse.model_validate(podcast).model_dump(by_alias=True)
        podcast_data["userId"] = podcast.user_id
        podcast_data["userEmail"] = user_email
        podcast_data["scheduleFrequency"] = schedule_frequency
        items.append(podcast_data)

    return {
        "items": items,
        "total": total,
    }


@router.get("/{podcast_id}", response_model=dict)
async def get_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """
    Get single podcast by ID (admin-only, read-only).

    Authentication is handled at router level via dependencies=[Depends(require_admin)].

    Args:
        podcast_id: Podcast ID to retrieve

    Returns:
        PodcastResponse object with complete podcast data

    Raises:
        404: Podcast not found
    """
    logger.info("admin_podcasts_get_request", podcast_id=podcast_id)

    result = await session.execute(
        select(Podcast)
        .options(selectinload(Podcast.content_areas))
        .where(Podcast.podcast_id == podcast_id)
    )
    podcast = result.scalar_one_or_none()

    if not podcast:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    return PodcastResponse.model_validate(podcast).model_dump(by_alias=True)


# ============================================================================
# CREATE OPERATION
# ============================================================================


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_podcast(
    request: PodcastAdminCreateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """
    Create new podcast with full configuration.

    Creates:
    - Podcast record
    - Content area relations
    - RSS source relations
    - Scheduled tasks (if not manual frequency)
    - Audit log entry
    """
    logger.info(
        "admin_create_podcast_start",
        admin_id=admin.id,
        title=request.title,
        user_id=request.user_id,
    )

    # Validate user exists
    user_result = await session.execute(select(User).where(User.id == request.user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        logger.error(
            "admin_create_podcast_user_not_found", admin_id=admin.id, user_id=request.user_id
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"User {request.user_id} not found"
        )

    try:
        # Create podcast
        podcast = Podcast(
            user_id=request.user_id,
            title=request.title,
            description=request.description,
            language_code=request.language_code,
            target_duration_minutes=request.target_duration_minutes,
            status=request.status or "active",
            segment_mix=(
                request.segment_mix.model_dump(by_alias=True) if request.segment_mix else None
            ),
            episode_frequency=request.episode_frequency,
            publication_schedule=(
                request.publication_schedule.model_dump(by_alias=True)
                if request.publication_schedule
                else None
            ),
            eligible_host_casters=request.eligible_host_casters,
            eligible_guest_casters=request.eligible_guest_casters,
        )
        session.add(podcast)
        await session.flush()

        # Add content area relations
        for ca_id in request.content_area_ids:
            pca = PodcastContentArea(podcast_id=podcast.podcast_id, content_area_id=ca_id)
            session.add(pca)

        # Add RSS source relations
        if request.rss_source_ids:
            for rss_id in request.rss_source_ids:
                prs = PodcastRSSSource(podcast_id=podcast.podcast_id, rss_id=rss_id)
                session.add(prs)

        # Create scheduled tasks (if not manual)
        if request.episode_frequency != "manual":
            scheduling_service = EpisodeSchedulingService(session)
            await scheduling_service.create_episode_schedules(
                podcast_id=podcast.podcast_id,
                episode_frequency=request.episode_frequency,
                publication_schedule=(
                    request.publication_schedule.model_dump(by_alias=True)
                    if request.publication_schedule
                    else None
                ),
            )

        # Grant user owner role
        from app.models.associations import UserPodcast

        user_podcast = UserPodcast(
            user_id=request.user_id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create audit log
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="create_podcast",
            resource_type="podcast",
            resource_id=podcast.podcast_id,
            action_details={"title": podcast.title, "user_id": request.user_id},
            success=1,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(podcast)

        logger.info(
            "admin_create_podcast_success",
            admin_id=admin.id,
            podcast_id=podcast.podcast_id,
            title=podcast.title,
        )

        return PodcastAdminResponse.model_validate(podcast).model_dump(by_alias=True)

    except Exception as e:
        await session.rollback()
        logger.error("admin_create_podcast_error", admin_id=admin.id, error=str(e))
        # Log failed attempt
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="create_podcast",
            resource_type="podcast",
            action_details={"title": request.title},
            success=0,
            error_message=str(e),
        )
        session.add(audit_log)
        await session.commit()
        raise


# ============================================================================
# UPDATE OPERATION
# ============================================================================


@router.put("/bulk", response_model=BulkOperationResponse)
async def bulk_update_podcasts(
    request: BulkUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BulkOperationResponse:
    """
    Bulk update podcast status.

    Updates status field for multiple podcasts.
    """
    logger.info(
        "admin_bulk_update_podcasts_start",
        admin_id=admin.id,
        podcast_ids=request.ids,
        status=request.status,
        count=len(request.ids),
    )

    try:
        # Update status
        result = await session.execute(
            update(Podcast).where(Podcast.podcast_id.in_(request.ids)).values(status=request.status)
        )

        # Create audit logs
        for podcast_id in request.ids:
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="bulk_update_podcast",
                resource_type="podcast",
                resource_id=podcast_id,
                action_details={"status": request.status, "bulk_count": len(request.ids)},
                success=1,
            )
            session.add(audit_log)

        await session.commit()

        rowcount = cast(CursorResult, result).rowcount
        logger.info("admin_bulk_update_podcasts_success", admin_id=admin.id, count=rowcount)

        return BulkOperationResponse(
            success=True,
            updated=rowcount,
            message=f"Successfully updated {rowcount} podcasts",
        )

    except Exception as e:
        await session.rollback()
        logger.error("admin_bulk_update_podcasts_error", admin_id=admin.id, error=str(e))
        raise


@router.put("/{podcast_id}", response_model=dict)
async def update_podcast(
    podcast_id: int,
    request: PodcastAdminUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """
    Update existing podcast with optional relations update.

    Updates scheduled tasks if episode_frequency changes.
    """
    logger.info("admin_update_podcast_start", admin_id=admin.id, podcast_id=podcast_id)

    # Get podcast
    result = await session.execute(select(Podcast).where(Podcast.podcast_id == podcast_id))
    podcast = result.scalar_one_or_none()

    if not podcast:
        logger.error("admin_update_podcast_not_found", admin_id=admin.id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    try:
        # Track if frequency changed (for schedule updates)
        frequency_changed = (
            request.episode_frequency is not None
            and request.episode_frequency != podcast.episode_frequency
        )

        # Update basic fields
        update_data = request.model_dump(
            exclude_none=True, exclude={"content_area_ids", "rss_source_ids"}
        )

        # Handle segment_mix serialization
        if "segment_mix" in update_data and update_data["segment_mix"] is not None:
            if request.segment_mix is not None:
                update_data["segment_mix"] = request.segment_mix.model_dump(by_alias=True)

        # Handle publication_schedule serialization
        if (
            "publication_schedule" in update_data
            and update_data["publication_schedule"] is not None
        ):
            if request.publication_schedule is not None:
                update_data["publication_schedule"] = request.publication_schedule.model_dump(
                    by_alias=True
                )

        for field, value in update_data.items():
            setattr(podcast, field, value)

        # Update content areas if provided
        if request.content_area_ids is not None:
            # Delete existing
            await session.execute(
                delete(PodcastContentArea).where(PodcastContentArea.podcast_id == podcast_id)
            )
            # Add new
            for ca_id in request.content_area_ids:
                pca = PodcastContentArea(podcast_id=podcast_id, content_area_id=ca_id)
                session.add(pca)

        # Update RSS sources if provided
        if request.rss_source_ids is not None:
            # Delete existing
            await session.execute(
                delete(PodcastRSSSource).where(PodcastRSSSource.podcast_id == podcast_id)
            )
            # Add new
            for rss_id in request.rss_source_ids:
                prs = PodcastRSSSource(podcast_id=podcast_id, rss_id=rss_id)
                session.add(prs)

        # Update scheduled tasks if frequency changed
        if frequency_changed:
            scheduling_service = EpisodeSchedulingService(session)

            # Delete old schedules
            await session.execute(
                delete(ScheduledTask).where(
                    ScheduledTask.task_type == "episode_generation",
                    ScheduledTask.payload_template["podcast_id"].astext == str(podcast_id),
                )
            )

            # Create new schedules (if not manual)
            if request.episode_frequency is not None and request.episode_frequency != "manual":
                await scheduling_service.create_episode_schedules(
                    podcast_id=podcast_id,
                    episode_frequency=request.episode_frequency,
                    publication_schedule=(
                        request.publication_schedule.model_dump(by_alias=True)
                        if request.publication_schedule
                        else None
                    ),
                )

        # Create audit log
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="update_podcast",
            resource_type="podcast",
            resource_id=podcast_id,
            action_details={"changes": request.model_dump(exclude_none=True)},
            success=1,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(podcast)

        logger.info("admin_update_podcast_success", admin_id=admin.id, podcast_id=podcast_id)

        return PodcastAdminResponse.model_validate(podcast).model_dump(by_alias=True)

    except Exception as e:
        await session.rollback()
        logger.error(
            "admin_update_podcast_error", admin_id=admin.id, podcast_id=podcast_id, error=str(e)
        )
        raise


# ============================================================================
# DELETE OPERATION (Soft Delete)
# ============================================================================


@router.delete("/{podcast_id}", response_model=BulkOperationResponse)
async def delete_podcast(
    podcast_id: int, admin: User = Depends(require_admin), session: AsyncSession = Depends(get_db)
) -> BulkOperationResponse:
    """
    Archive podcast (soft delete).

    Sets archived_at timestamp and removes scheduled tasks.
    """
    logger.info("admin_delete_podcast_start", admin_id=admin.id, podcast_id=podcast_id)

    # Get podcast
    result = await session.execute(select(Podcast).where(Podcast.podcast_id == podcast_id))
    podcast = result.scalar_one_or_none()

    if not podcast:
        logger.error("admin_delete_podcast_not_found", admin_id=admin.id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    try:
        # Soft delete (set archived_at)
        podcast.archived_at = datetime.now(UTC)

        # Delete scheduled tasks
        await session.execute(
            delete(ScheduledTask).where(
                ScheduledTask.task_type == "episode_generation",
                ScheduledTask.payload_template["podcast_id"].astext == str(podcast_id),
            )
        )

        # Create audit log
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="delete_podcast",
            resource_type="podcast",
            resource_id=podcast_id,
            action_details={"title": podcast.title},
            success=1,
        )
        session.add(audit_log)

        await session.commit()

        logger.info("admin_delete_podcast_success", admin_id=admin.id, podcast_id=podcast_id)

        return BulkOperationResponse(
            success=True, archived=1, message=f"Podcast {podcast_id} archived successfully"
        )

    except Exception as e:
        await session.rollback()
        logger.error(
            "admin_delete_podcast_error", admin_id=admin.id, podcast_id=podcast_id, error=str(e)
        )
        raise


# ============================================================================
# DUPLICATE OPERATION
# ============================================================================


@router.post(
    "/{podcast_id}/duplicate",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
async def duplicate_podcast(
    podcast_id: int, admin: User = Depends(require_admin), session: AsyncSession = Depends(get_db)
) -> dict:
    """
    Create duplicate podcast with all relations.

    Copies:
    - All podcast fields
    - Content area relations
    - RSS source relations
    - Creates new scheduled tasks
    - Appends ' (Copy)' to title
    """
    logger.info("admin_duplicate_podcast_start", admin_id=admin.id, podcast_id=podcast_id)

    # Load original podcast with relations
    query = (
        select(Podcast)
        .options(selectinload(Podcast.content_areas))
        .where(Podcast.podcast_id == podcast_id)
    )
    result = await session.execute(query)
    original = result.scalar_one_or_none()

    if not original:
        logger.error("admin_duplicate_podcast_not_found", admin_id=admin.id, podcast_id=podcast_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Podcast {podcast_id} not found"
        )

    try:
        # Create duplicate
        duplicate = Podcast(
            user_id=original.user_id,
            title=f"{original.title} (Copy)",
            description=original.description,
            language_code=original.language_code,
            target_duration_minutes=original.target_duration_minutes,
            status=original.status,
            segment_mix=original.segment_mix,
            episode_frequency=original.episode_frequency,
            publication_schedule=original.publication_schedule,
            eligible_host_casters=original.eligible_host_casters,
            eligible_guest_casters=original.eligible_guest_casters,
        )
        session.add(duplicate)
        await session.flush()

        # Copy content area relations
        ca_result = await session.execute(
            select(PodcastContentArea).where(PodcastContentArea.podcast_id == podcast_id)
        )
        content_areas = ca_result.scalars().all()
        for pca in content_areas:
            new_pca = PodcastContentArea(
                podcast_id=duplicate.podcast_id, content_area_id=pca.content_area_id
            )
            session.add(new_pca)

        # Copy RSS source relations
        rss_result = await session.execute(
            select(PodcastRSSSource).where(PodcastRSSSource.podcast_id == podcast_id)
        )
        rss_sources = rss_result.scalars().all()
        for prs in rss_sources:
            new_prs = PodcastRSSSource(podcast_id=duplicate.podcast_id, rss_id=prs.rss_id)
            session.add(new_prs)

        # Create scheduled tasks (if not manual)
        if duplicate.episode_frequency != "manual":
            scheduling_service = EpisodeSchedulingService(session)
            await scheduling_service.create_episode_schedules(
                podcast_id=duplicate.podcast_id,
                episode_frequency=duplicate.episode_frequency,
                publication_schedule=duplicate.publication_schedule,
            )

        # Grant user owner role
        from app.models.associations import UserPodcast

        user_podcast = UserPodcast(
            user_id=duplicate.user_id, podcast_id=duplicate.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create audit log
        audit_log = AuditLog(
            user_id=admin.id,
            action_type="duplicate_podcast",
            resource_type="podcast",
            resource_id=duplicate.podcast_id,
            action_details={
                "original_id": podcast_id,
                "original_title": original.title,
                "duplicate_title": duplicate.title,
            },
            success=1,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(duplicate)

        logger.info(
            "admin_duplicate_podcast_success",
            admin_id=admin.id,
            original_id=podcast_id,
            duplicate_id=duplicate.podcast_id,
        )

        return PodcastAdminResponse.model_validate(duplicate).model_dump(by_alias=True)

    except Exception as e:
        await session.rollback()
        logger.error(
            "admin_duplicate_podcast_error", admin_id=admin.id, podcast_id=podcast_id, error=str(e)
        )
        raise


# ============================================================================
# BULK OPERATIONS
# ============================================================================


@router.delete("", response_model=BulkOperationResponse)
async def bulk_delete_podcasts(
    ids: str = Query(..., description="Comma-separated podcast IDs"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BulkOperationResponse:
    """
    Bulk archive podcasts.

    Archives multiple podcasts and removes their scheduled tasks.
    """
    # Parse IDs
    try:
        podcast_ids = [int(id_str.strip()) for id_str in ids.split(",")]
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid podcast IDs format"
        ) from e

    logger.info(
        "admin_bulk_delete_podcasts_start",
        admin_id=admin.id,
        podcast_ids=podcast_ids,
        count=len(podcast_ids),
    )

    try:
        # Archive podcasts
        result = await session.execute(
            update(Podcast)
            .where(Podcast.podcast_id.in_(podcast_ids))
            .values(archived_at=datetime.now(UTC))
        )

        # Delete scheduled tasks
        await session.execute(
            delete(ScheduledTask).where(
                ScheduledTask.task_type == "episode_generation",
                ScheduledTask.payload_template["podcast_id"].astext.in_(
                    [str(id) for id in podcast_ids]
                ),
            )
        )

        # Create audit logs
        for podcast_id in podcast_ids:
            audit_log = AuditLog(
                user_id=admin.id,
                action_type="bulk_delete_podcast",
                resource_type="podcast",
                resource_id=podcast_id,
                action_details={"bulk_count": len(podcast_ids)},
                success=1,
            )
            session.add(audit_log)

        await session.commit()

        rowcount = cast(CursorResult, result).rowcount
        logger.info("admin_bulk_delete_podcasts_success", admin_id=admin.id, count=rowcount)

        return BulkOperationResponse(
            success=True,
            archived=rowcount,
            message=f"Successfully archived {rowcount} podcasts",
        )

    except Exception as e:
        await session.rollback()
        logger.error("admin_bulk_delete_podcasts_error", admin_id=admin.id, error=str(e))
        raise
