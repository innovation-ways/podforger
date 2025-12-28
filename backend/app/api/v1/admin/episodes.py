"""
Episodes CRUD API endpoints for admin panel.

Provides RESTful API for episode management with state machine enforcement,
manual transitions, retry logic, and bulk operations.

All endpoints require admin authentication via require_admin dependency.
All operations are logged to audit_logs table.
"""

import time
from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.admin.metrics import (
    episode_bulk_operations_total,
    episode_list_duration_seconds,
    episode_list_operations_total,
    episode_operations_duration_seconds,
    episode_retries_total,
    episode_state_transitions_total,
    episodes_created_total,
    episodes_deleted_total,
    episodes_updated_total,
)
from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.scheduled_task import ScheduledTask
from app.models.user import User
from app.schemas.admin.episodes import (
    BulkDeleteRequest,
    BulkOperationResponse,
    BulkStateUpdateRequest,
    EpisodeCreateRequest,
    EpisodeResponse,
    EpisodeUpdateRequest,
    StateTransitionRequest,
    StateTransitionResponse,
)
from app.services.episode_state_service import EpisodeStateService

logger = structlog.get_logger(__name__)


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


router = APIRouter(
    prefix="/api/v1/admin/episodes", tags=["admin-episodes"], dependencies=[Depends(require_admin)]
)


def _episode_to_response(episode: Episode) -> EpisodeResponse:
    """Convert Episode model to EpisodeResponse schema"""
    return EpisodeResponse.model_validate(episode, from_attributes=True)


# ========================================================================
# 1. CREATE EPISODE
# ========================================================================


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EpisodeResponse,
    summary="Create new episode",
    description="""
    Create a new episode for specified podcast and date.

    **Initial State**:
    - Defaults to 'pending' (awaiting processing)
    - Can specify 'generating_content' to start immediately

    **Validation**:
    - Podcast must exist
    - Date must be valid YYYY-MM-DD format
    - Unique constraint on (podcast_id, episode_date)

    **Audit**: Creates audit log entry with episode_id
    """,
)
async def create_episode(
    request: EpisodeCreateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """Create new episode for podcast"""
    start_time = time.time()
    success = False

    try:
        # Validate podcast exists
        stmt = select(Podcast).where(Podcast.podcast_id == request.podcast_id)
        result = await session.execute(stmt)
        podcast = result.scalar_one_or_none()

        if not podcast:
            logger.warning(
                "episode_create_failed_podcast_not_found",
                podcast_id=request.podcast_id,
                admin_id=admin.user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Podcast with ID {request.podcast_id} not found",
            )

        # Auto-assign episode number if not provided
        episode_number = request.episode_number
        if episode_number is None:
            # Get max episode number for this podcast and increment
            max_stmt = select(func.max(Episode.episode_number)).where(
                Episode.podcast_id == request.podcast_id
            )
            max_result = await session.execute(max_stmt)
            max_number = max_result.scalar()
            episode_number = (max_number or 0) + 1

        # Check for duplicate (podcast_id, episode_number)
        stmt = select(Episode).where(
            and_(Episode.podcast_id == request.podcast_id, Episode.episode_number == episode_number)
        )
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            logger.warning(
                "episode_create_failed_duplicate",
                podcast_id=request.podcast_id,
                episode_number=episode_number,
                existing_episode_id=existing.episode_id,
                admin_id=admin.user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Episode #{episode_number} already exists for podcast {request.podcast_id}",
            )

        # Create episode
        episode = Episode(
            podcast_id=request.podcast_id,
            episode_number=episode_number,
            title=request.title,
            status=request.status,
        )

        session.add(episode)
        await session.flush()  # Get ID before commit

        # Audit log
        audit_log = AuditLog(
            user_id=admin.user_id,
            action_type="create_episode",
            resource_type="episode",
            resource_id=episode.episode_id,
            action_details={
                "podcast_id": request.podcast_id,
                "episode_number": episode_number,
                "title": request.title,
                "initial_status": request.status,
            },
            success=True,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(episode)

        logger.info(
            "episode_created",
            episode_id=episode.episode_id,
            podcast_id=request.podcast_id,
            episode_number=episode_number,
            status=request.status,
            admin_id=admin.user_id,
        )

        success = True
        # Track metrics
        episodes_created_total.labels(
            podcast_id=str(request.podcast_id), status=request.status
        ).inc()

        return _episode_to_response(episode)
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="create", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 2. LIST EPISODES (with filters and pagination)
# ========================================================================


@router.get(
    "",
    response_model=dict,
    summary="List episodes with filters",
    description="""
    Retrieve paginated list of episodes with optional filters.

    **Filters**:
    - podcast_id: Filter by podcast
    - status: Filter by episode status
    - user_id: Filter by user ID
    - user_email: Filter by user email (partial match)

    **Pagination**:
    - page: One-indexed page number (default: 1)
    - limit: Items per page (default: 25, max: 100)

    **Sorting**: By episode_number DESC (newest first)

    **Response includes**: userId, userEmail, scheduleFrequency for each episode
    """,
)
async def list_episodes(
    podcast_id: int | None = Query(None, description="Filter by podcast ID"),
    status: str | None = Query(None, description="Filter by status"),
    user_id: int | None = Query(None, description="Filter by user ID"),
    user_email: str | None = Query(None, description="Filter by user email (partial match)"),
    schedule_frequency: str | None = Query(None, description="Filter by schedule frequency"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(25, ge=1, le=100, description="Items per page"),
    sort_field: str = Query("episode_number", description="Field to sort by"),
    sort_order: str = Query("DESC", regex="^(ASC|DESC)$", description="Sort order"),
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """List episodes with filters and pagination"""
    start_time = time.time()
    has_filters = podcast_id is not None or status is not None or user_id is not None

    try:
        # Map frontend field names to backend column names
        field_mapping = {
            "episodeNumber": "episode_number",
            "podcastId": "podcast_id",
            "createdAt": "created_date",
            "updatedAt": "updated_at",
            "durationSeconds": "audio_duration_seconds",
        }

        # Convert camelCase to snake_case if needed
        actual_sort_field = field_mapping.get(sort_field, sort_field)

        # Build query with join to get podcast info
        stmt = select(Episode).join(Podcast, Episode.podcast_id == Podcast.podcast_id)

        # Apply filters
        if podcast_id is not None:
            stmt = stmt.where(Episode.podcast_id == podcast_id)

        if status is not None:
            stmt = stmt.where(Episode.status == status)

        if user_id is not None:
            stmt = stmt.where(Podcast.user_id == user_id)

        if user_email is not None:
            # Join with User table for email filter
            stmt = stmt.join(User, Podcast.user_id == User.id).where(
                User.email.ilike(f"%{user_email}%")
            )

        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        count_result = await session.execute(count_stmt)
        total = count_result.scalar()

        # Apply sorting
        sort_column = getattr(Episode, actual_sort_field, Episode.episode_number)
        if sort_order.upper() == "DESC":
            stmt = stmt.order_by(sort_column.desc())
        else:
            stmt = stmt.order_by(sort_column.asc())

        # Apply pagination (convert 1-indexed to 0-indexed)
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        # Execute query
        result = await session.execute(stmt)
        episodes = result.scalars().all()

        # Collect all podcast IDs and user IDs for batch queries
        podcast_ids = list({ep.podcast_id for ep in episodes})

        # Batch fetch podcasts to get user_ids
        podcasts_result = await session.execute(
            select(Podcast).where(Podcast.podcast_id.in_(podcast_ids))
        )
        podcasts_by_id = {p.podcast_id: p for p in podcasts_result.scalars().all()}

        # Get unique user IDs
        user_ids = list({p.user_id for p in podcasts_by_id.values()})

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

        logger.info(
            "episodes_listed",
            podcast_id=podcast_id,
            status=status,
            page=page,
            limit=limit,
            total=total,
            returned=len(episodes),
            admin_id=admin.user_id,
        )

        # Track metrics
        episode_list_operations_total.labels(has_filters="true" if has_filters else "false").inc()

        # Build response with user info and schedule frequency
        items = []
        for ep in episodes:
            # Get podcast and user info
            podcast = podcasts_by_id.get(ep.podcast_id)
            user = users_by_id.get(podcast.user_id) if podcast else None

            # Determine schedule frequency
            podcast_schedules = schedules_by_podcast.get(ep.podcast_id, [])
            active_schedules = [s for s in podcast_schedules if s.is_active]

            if not active_schedules:
                frequency = "N/A"
            elif len(active_schedules) > 1:
                frequency = "Multiple"
            else:
                frequency = derive_frequency_from_cron(active_schedules[0].cron_expression)

            # Build response item
            episode_data = _episode_to_response(ep).model_dump(by_alias=True, mode="json")
            episode_data["userId"] = podcast.user_id if podcast else None
            episode_data["userEmail"] = user.email if user else None
            episode_data["scheduleFrequency"] = frequency
            items.append(episode_data)

        # Filter by schedule frequency if specified (post-query filter)
        if schedule_frequency is not None:
            items = [item for item in items if item.get("scheduleFrequency") == schedule_frequency]

        return {
            "data": items,
            "total": total,
        }
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_list_duration_seconds.observe(duration)


# ========================================================================
# 3. GET EPISODE BY ID
# ========================================================================


@router.get(
    "/{episode_id}",
    response_model=dict,
    summary="Get episode details",
    description="Retrieve detailed information for specific episode by ID",
)
async def get_episode(
    episode_id: int, admin: User = Depends(require_admin), session: AsyncSession = Depends(get_db)
) -> dict:
    """Get episode by ID"""
    start_time = time.time()
    success = False

    try:
        stmt = select(Episode).where(Episode.episode_id == episode_id)
        result = await session.execute(stmt)
        episode = result.scalar_one_or_none()

        if not episode:
            logger.warning("episode_not_found", episode_id=episode_id, admin_id=admin.user_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episode with ID {episode_id} not found",
            )

        logger.info(
            "episode_retrieved",
            episode_id=episode_id,
            status=episode.status,
            admin_id=admin.user_id,
        )

        success = True
        # Format response using schema (note: schema may not include all fields like script_content)
        response_dict = _episode_to_response(episode).model_dump(by_alias=True, mode="json")
        # Add extra fields not in basic EpisodeResponse schema
        response_dict["script_content"] = episode.script_content
        response_dict["total_cost_usd"] = (
            float(episode.total_cost_usd) if episode.total_cost_usd else 0.0
        )
        response_dict["completed_at"] = (
            episode.completed_date.isoformat() if episode.completed_date else None
        )
        response_dict["published_at"] = (
            episode.published_date.isoformat() if episode.published_date else None
        )
        return response_dict
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="get", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 4. UPDATE EPISODE
# ========================================================================


@router.put(
    "/{episode_id}",
    response_model=EpisodeResponse,
    summary="Update episode metadata",
    description="""
    Update episode metadata (date, status, error message).

    **Note**: For state transitions in workflow, use the state transition
    endpoint instead for proper validation and audit logging.

    **Audit**: Creates audit log entry with changed fields
    """,
)
async def update_episode(
    episode_id: int,
    request: EpisodeUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """Update episode metadata"""
    start_time = time.time()
    success = False
    podcast_id = None

    try:
        # Get existing episode
        stmt = select(Episode).where(Episode.episode_id == episode_id)
        result = await session.execute(stmt)
        episode = result.scalar_one_or_none()

        if not episode:
            logger.warning(
                "episode_update_failed_not_found", episode_id=episode_id, admin_id=admin.user_id
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episode with ID {episode_id} not found",
            )

        podcast_id = episode.podcast_id

        # Track changes for audit log
        changes = {}

        # Update fields if provided
        if request.title is not None:
            changes["title"] = {"old": episode.title, "new": request.title}
            episode.title = request.title

        if request.description is not None:
            changes["description"] = {"old": episode.description, "new": request.description}
            episode.description = request.description

        if request.status is not None:
            changes["status"] = {"old": episode.status, "new": request.status}
            episode.status = request.status

        episode.updated_at = datetime.utcnow()

        # Audit log
        audit_log = AuditLog(
            user_id=admin.user_id,
            action_type="update_episode",
            resource_type="episode",
            resource_id=episode.episode_id,
            action_details={"changes": changes},
            success=True,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(episode)

        logger.info(
            "episode_updated",
            episode_id=episode_id,
            changes=list(changes.keys()),
            admin_id=admin.user_id,
        )

        success = True
        # Track update
        episodes_updated_total.labels(podcast_id=str(podcast_id)).inc()

        return _episode_to_response(episode)
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="update", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 5. MANUAL STATE TRANSITION
# ========================================================================


@router.put(
    "/{episode_id}/state",
    response_model=StateTransitionResponse,
    summary="Manual state transition",
    description="""
    Manually transition episode to new state with reason tracking.

    **State Machine Rules**:
    - pending: Can transition to any state (admin override)
    - failed: Can only transition to pending (via retry)
    - completed: Can only transition to archived
    - cancelled/archived: Terminal states (no transitions)

    **Validation**: Enforces valid state transitions

    **Audit**: Logs old state, new state, and reason
    """,
)
async def transition_state(
    episode_id: int,
    request: StateTransitionRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> StateTransitionResponse:
    """Manually transition episode state with validation"""
    start_time = time.time()
    success = False

    try:
        # Get episode
        stmt = select(Episode).where(Episode.episode_id == episode_id)
        result = await session.execute(stmt)
        episode = result.scalar_one_or_none()

        if not episode:
            logger.warning(
                "state_transition_failed_not_found", episode_id=episode_id, admin_id=admin.user_id
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episode with ID {episode_id} not found",
            )

        old_state = episode.status

        # Validate transition using service
        try:
            EpisodeStateService.validate_transition(old_state, request.new_state)
        except ValueError as e:
            logger.warning(
                "state_transition_invalid",
                episode_id=episode_id,
                old_state=old_state,
                new_state=request.new_state,
                error=str(e),
                admin_id=admin.user_id,
            )
            # Track failed transition
            episode_state_transitions_total.labels(
                from_state=old_state, to_state=request.new_state, success="false"
            ).inc()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

        # Perform transition
        episode.status = request.new_state
        episode.updated_at = datetime.utcnow()

        # Clear error message if transitioning away from failed
        if old_state == "failed" and request.new_state != "failed":
            episode.error_message = None

        # Audit log with detailed transition info
        audit_log = AuditLog(
            user_id=admin.user_id,
            action_type="episode_state_transition",
            resource_type="episode",
            resource_id=episode.episode_id,
            action_details={
                "old_state": old_state,
                "new_state": request.new_state,
                "reason": request.reason,
                "manual_transition": True,
            },
            success=True,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(episode)

        logger.info(
            "episode_state_transitioned",
            episode_id=episode_id,
            old_state=old_state,
            new_state=request.new_state,
            reason=request.reason,
            admin_id=admin.user_id,
        )

        success = True
        # Track successful transition
        episode_state_transitions_total.labels(
            from_state=old_state, to_state=request.new_state, success="true"
        ).inc()

        return StateTransitionResponse(
            episode=_episode_to_response(episode),
            previous_state=old_state,
            transition_reason=request.reason,
        )
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="state_transition", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 6. RETRY FAILED EPISODE
# ========================================================================


@router.post(
    "/{episode_id}/retry",
    response_model=StateTransitionResponse,
    summary="Retry failed episode",
    description="""
    Retry failed episode by resetting to pending state.

    **Requirements**:
    - Episode must be in 'failed' status
    - Clears error_message
    - Resets to 'pending' for reprocessing

    **Side Effects**:
    - May trigger episode generation workflow (if auto-processing enabled)
    - Can be enqueued to task queue for background processing

    **Audit**: Logs retry action with previous error details
    """,
)
async def retry_episode(
    episode_id: int, admin: User = Depends(require_admin), session: AsyncSession = Depends(get_db)
) -> StateTransitionResponse:
    """Retry failed episode generation"""
    start_time = time.time()
    success = False
    podcast_id = None

    try:
        # Get episode
        stmt = select(Episode).where(Episode.episode_id == episode_id)
        result = await session.execute(stmt)
        episode = result.scalar_one_or_none()

        if not episode:
            logger.warning("retry_failed_not_found", episode_id=episode_id, admin_id=admin.user_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episode with ID {episode_id} not found",
            )

        podcast_id = episode.podcast_id

        # Validate current state
        if episode.status != "failed":
            logger.warning(
                "retry_invalid_state",
                episode_id=episode_id,
                current_status=episode.status,
                admin_id=admin.user_id,
            )
            episode_retries_total.labels(podcast_id=str(podcast_id), success="false").inc()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only failed episodes can be retried (current status: {episode.status})",
            )

        old_state = episode.status
        # Note: error_message field doesn't exist on Episode model
        old_error = None

        # Reset to pending
        episode.status = "pending"
        # episode.error_message = None  # Field doesn't exist on Episode model
        episode.updated_at = datetime.utcnow()

        # Audit log
        audit_log = AuditLog(
            user_id=admin.user_id,
            action_type="episode_retry",
            resource_type="episode",
            resource_id=episode.episode_id,
            action_details={
                "old_state": old_state,
                "new_state": "pending",
                "previous_error": old_error,
                "retry_action": True,
            },
            success=True,
        )
        session.add(audit_log)

        await session.commit()
        await session.refresh(episode)

        logger.info(
            "episode_retried",
            episode_id=episode_id,
            previous_error=old_error,
            admin_id=admin.user_id,
        )

        success = True
        # Track successful retry
        episode_retries_total.labels(podcast_id=str(podcast_id), success="true").inc()

        return StateTransitionResponse(
            episode=_episode_to_response(episode),
            previous_state=old_state,
            transition_reason="Admin-initiated retry from failed state",
        )
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="retry", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 7. DELETE EPISODE
# ========================================================================


@router.delete(
    "/{episode_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete episode",
    description="""
    Delete episode by ID (hard delete).

    **Cascade Effects**:
    - Deletes associated episode_segments
    - Deletes associated episode_topics
    - Audio files NOT automatically deleted (manual cleanup required)

    **Warning**: This is a hard delete. Consider using state transition
    to 'archived' for soft delete instead.

    **Audit**: Creates audit log entry with episode details
    """,
)
async def delete_episode(
    episode_id: int, admin: User = Depends(require_admin), session: AsyncSession = Depends(get_db)
) -> None:
    """Delete episode by ID"""
    start_time = time.time()
    success = False
    podcast_id = None

    try:
        # Get episode for audit log before deletion
        stmt = select(Episode).where(Episode.episode_id == episode_id)
        result = await session.execute(stmt)
        episode = result.scalar_one_or_none()

        if not episode:
            logger.warning("delete_failed_not_found", episode_id=episode_id, admin_id=admin.user_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episode with ID {episode_id} not found",
            )

        podcast_id = episode.podcast_id

        # Capture details for audit log
        episode_details = {
            "podcast_id": episode.podcast_id,
            "episode_number": episode.episode_number,
            "title": episode.title,
            "status": episode.status,
            "audio_file_path": episode.audio_file_path,
        }

        # Delete episode (cascade deletes segments and topics)
        await session.delete(episode)

        # Audit log
        audit_log = AuditLog(
            user_id=admin.user_id,
            action_type="delete_episode",
            resource_type="episode",
            resource_id=episode_id,
            action_details=episode_details,
            success=True,
        )
        session.add(audit_log)

        await session.commit()

        logger.info(
            "episode_deleted",
            episode_id=episode_id,
            podcast_id=episode_details["podcast_id"],
            admin_id=admin.user_id,
        )

        success = True
        # Track delete
        episodes_deleted_total.labels(podcast_id=str(podcast_id)).inc()
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="delete", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 8. BULK DELETE EPISODES
# ========================================================================


@router.post(
    "/bulk-delete",
    response_model=BulkOperationResponse,
    summary="Bulk delete episodes",
    description="""
    Delete multiple episodes in single operation.

    **Limits**: Maximum 100 episodes per request

    **Validation**:
    - All episode IDs must exist
    - Fails if any episode not found

    **Audit**: Creates separate audit log entry for each deleted episode
    """,
)
async def bulk_delete_episodes(
    request: BulkDeleteRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BulkOperationResponse:
    """Bulk delete multiple episodes"""
    start_time = time.time()
    success = False

    try:
        episode_ids = request.episode_ids

        # Verify all episodes exist
        stmt = select(Episode.episode_id).where(Episode.episode_id.in_(episode_ids))
        result = await session.execute(stmt)
        existing_ids = {row[0] for row in result.all()}

        missing_ids = set(episode_ids) - existing_ids
        if missing_ids:
            logger.warning(
                "bulk_delete_failed_missing_episodes",
                missing_ids=list(missing_ids),
                admin_id=admin.user_id,
            )
            episode_bulk_operations_total.labels(operation_type="delete", success="false").inc()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episodes not found: {list(missing_ids)}",
            )

        # Delete episodes
        delete_stmt = delete(Episode).where(Episode.episode_id.in_(episode_ids))
        result = await session.execute(delete_stmt)
        deleted_count = result.rowcount

        # Create audit log for each deletion
        for episode_id in episode_ids:
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="bulk_delete_episode",
                resource_type="episode",
                resource_id=episode_id,
                action_details={"bulk_operation": True, "total_deleted": deleted_count},
                success=True,
            )
            session.add(audit_log)

        await session.commit()

        logger.info(
            "episodes_bulk_deleted",
            count=deleted_count,
            episode_ids=episode_ids,
            admin_id=admin.user_id,
        )

        success = True
        # Track bulk delete
        episode_bulk_operations_total.labels(operation_type="delete", success="true").inc()

        return BulkOperationResponse(
            success=True, affected_count=deleted_count, episode_ids=episode_ids
        )
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="bulk_delete", status="success" if success else "failure"
        ).observe(duration)


# ========================================================================
# 9. BULK STATE UPDATE
# ========================================================================


@router.post(
    "/bulk-state",
    response_model=BulkOperationResponse,
    summary="Bulk update episode states",
    description="""
    Update state for multiple episodes in single operation.

    **Allowed States**:
    - cancelled (safe for bulk)
    - archived (safe for bulk)
    - pending (reset operations)
    - failed (mark as failed)

    **Validation**:
    - All episodes must exist
    - State must be in allowed list for bulk operations

    **Audit**: Creates audit log entry for each updated episode with reason
    """,
)
async def bulk_state_update(
    request: BulkStateUpdateRequest,
    admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_db),
) -> BulkOperationResponse:
    """Bulk update episode states"""
    start_time = time.time()
    success = False

    try:
        episode_ids = request.episode_ids

        # Verify all episodes exist
        stmt = select(Episode.episode_id).where(Episode.episode_id.in_(episode_ids))
        result = await session.execute(stmt)
        existing_ids = {row[0] for row in result.all()}

        missing_ids = set(episode_ids) - existing_ids
        if missing_ids:
            logger.warning(
                "bulk_state_update_failed_missing_episodes",
                missing_ids=list(missing_ids),
                admin_id=admin.user_id,
            )
            episode_bulk_operations_total.labels(
                operation_type="state_update", success="false"
            ).inc()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Episodes not found: {list(missing_ids)}",
            )

        # Update states
        update_stmt = (
            update(Episode)
            .where(Episode.episode_id.in_(episode_ids))
            .values(status=request.new_state, updated_at=datetime.utcnow())
        )
        result = await session.execute(update_stmt)
        updated_count = result.rowcount

        # Create audit logs
        for episode_id in episode_ids:
            audit_log = AuditLog(
                user_id=admin.user_id,
                action_type="bulk_state_update",
                resource_type="episode",
                resource_id=episode_id,
                action_details={
                    "new_state": request.new_state,
                    "reason": request.reason,
                    "bulk_operation": True,
                    "total_updated": updated_count,
                },
                success=True,
            )
            session.add(audit_log)

        await session.commit()

        logger.info(
            "episodes_bulk_state_updated",
            count=updated_count,
            new_state=request.new_state,
            reason=request.reason,
            episode_ids=episode_ids,
            admin_id=admin.user_id,
        )

        success = True
        # Track bulk state update
        episode_bulk_operations_total.labels(operation_type="state_update", success="true").inc()

        return BulkOperationResponse(
            success=True, affected_count=updated_count, episode_ids=episode_ids
        )
    finally:
        # Record operation duration
        duration = time.time() - start_time
        episode_operations_duration_seconds.labels(
            operation="bulk_state_update", status="success" if success else "failure"
        ).observe(duration)
