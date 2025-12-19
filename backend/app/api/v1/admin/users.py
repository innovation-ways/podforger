"""
Admin API endpoints for User management.
React-Admin CRUD interface for user accounts.
"""

from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.email_verification_event import EmailVerificationEvent
from app.models.podcast import Podcast
from app.models.user import User
from app.schemas.admin_user import AdminUserSummary
from app.schemas.user_deletion import DeletionStatusResponse
from app.services.user_deletion_service import UserDeletionService

logger = structlog.get_logger()

router = APIRouter(
    prefix="/api/v1/admin/users",
    tags=["admin-users"],
    dependencies=[Depends(require_admin)]
)


@router.get("", response_model=dict)
@router.get("/", response_model=dict)
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_field: str = Query("created_date", alias="sortField"),
    sort_order: str = Query("DESC", alias="sortOrder"),
    q: str | None = Query(None, description="Search query"),
    role: str | None = Query(None),
    status: str | None = Query(None, description="Filter by status: 'active' or 'inactive'"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """List users with pagination, sorting, and filtering."""

    # Base query
    query = select(User)

    # Apply search filter
    if q:
        query = query.where(
            or_(
                User.email.ilike(f"%{q}%"),
                User.first_name.ilike(f"%{q}%"),
                User.last_name.ilike(f"%{q}%")
            )
        )

    # Apply role filter
    if role:
        query = query.where(User.role == role)

    # Apply active status filter (converting "status" string to is_active boolean)
    if status is not None:
        is_active = status.lower() == "active"
        query = query.where(User.is_active == is_active)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply sorting
    sort_column = getattr(User, sort_field, User.created_date)
    if sort_order.upper() == "DESC":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    users = result.scalars().all()

    # Get podcast counts for all users
    podcast_count_query = select(
        Podcast.user_id,
        func.count(Podcast.podcast_id).label('podcast_count')
    ).where(
        Podcast.user_id.in_([user.user_id for user in users])
    ).group_by(Podcast.user_id)

    podcast_count_result = await session.execute(podcast_count_query)
    podcast_counts = {row.user_id: row.podcast_count for row in podcast_count_result}

    # Transform users to match React-Admin expected format
    user_data = []
    for user in users:
        # Use AdminUserSummary schema for proper camelCase serialization
        user_summary = AdminUserSummary(
            id=user.user_id,
            email=user.email,
            name=user.full_name or "",
            role=user.role,
            status="active" if user.is_active else "inactive",
            is_verified=user.is_verified,
            podcast_count=podcast_counts.get(user.user_id, 0),
            last_login_at=user.last_login.isoformat() if user.last_login else None,
            created_at=user.created_date.isoformat() if user.created_date else None,
        )
        user_data.append(user_summary.model_dump(by_alias=True))

    return {
        "items": user_data,
        "total": total,
    }


@router.get("/{user_id}", response_model=dict)
async def get_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Get single user by ID."""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    user_summary = AdminUserSummary(
        id=user.user_id,
        email=user.email,
        name=user.full_name or "",
        role=user.role,
        status="active" if user.is_active else "inactive",
        is_verified=user.is_verified,
        podcast_count=0,  # Single user view doesn't need count
        last_login_at=user.last_login.isoformat() if user.last_login else None,
        created_at=user.created_date.isoformat() if user.created_date else None,
    )
    return user_summary.model_dump(by_alias=True)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create new user (admin-initiated)."""
    from app.auth.password import hash_password

    # Check for duplicate email
    existing = await session.execute(
        select(User).where(User.email == data["email"])
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    # Hash password
    hashed_password = hash_password(data.get("password", "changeme123"))

    # Parse name into first_name and last_name
    name = data.get("name", "")
    name_parts = name.split(" ", 1) if name else []
    first_name = name_parts[0] if len(name_parts) > 0 else None
    last_name = name_parts[1] if len(name_parts) > 1 else None

    # Create user
    user = User(
        email=data["email"],
        hashed_password=hashed_password,
        first_name=first_name,
        last_name=last_name,
        role=data.get("role", "user"),
        is_active=data.get("status", "active") == "active",
        is_verified=True,  # Admin-created users are pre-verified
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    logger.info(
        "admin_user_created",
        user_id=user.user_id,
        admin_id=admin.id,
        email=user.email
    )

    user_summary = AdminUserSummary(
        id=user.user_id,
        email=user.email,
        name=user.full_name or "",
        role=user.role,
        status="active" if user.is_active else "inactive",
        is_verified=user.is_verified,
        podcast_count=0,
        last_login_at=None,
        created_at=user.created_date.isoformat() if user.created_date else None,
    )
    return user_summary.model_dump(by_alias=True)


@router.put("/{user_id}", response_model=dict)
async def update_user(
    user_id: int,
    data: dict,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update user."""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    # Update fields
    if "email" in data:
        user.email = data["email"]
    if "name" in data:
        # Parse name into first_name and last_name
        name_parts = data["name"].split(" ", 1) if data["name"] else []
        user.first_name = name_parts[0] if len(name_parts) > 0 else None
        user.last_name = name_parts[1] if len(name_parts) > 1 else None
    if "role" in data:
        user.role = data["role"]
    if "status" in data:
        user.is_active = data["status"] == "active"

    await session.commit()
    await session.refresh(user)

    logger.info(
        "admin_user_updated",
        user_id=user_id,
        admin_id=admin.id
    )

    user_summary = AdminUserSummary(
        id=user.user_id,
        email=user.email,
        name=user.full_name or "",
        role=user.role,
        status="active" if user.is_active else "inactive",
        is_verified=user.is_verified,
        podcast_count=0,
        last_login_at=user.last_login.isoformat() if user.last_login else None,
        created_at=user.created_date.isoformat() if user.created_date else None,
    )
    return user_summary.model_dump(by_alias=True)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete user."""
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    # Prevent deleting yourself
    if user.user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )

    await session.delete(user)
    await session.commit()

    logger.info(
        "admin_user_deleted",
        user_id=user_id,
        admin_id=admin.id
    )


@router.delete("", response_model=dict)
async def delete_many_users(
    ids: list[int] = Query(..., description="User IDs to delete"),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete multiple users (bulk delete)."""
    # Filter out admin's own ID to prevent self-deletion
    user_ids_to_delete = [user_id for user_id in ids if user_id != admin.id]

    if not user_ids_to_delete:
        return {"deletedCount": 0}

    # Get users to delete
    result = await session.execute(
        select(User).where(User.id.in_(user_ids_to_delete))
    )
    users_to_delete = result.scalars().all()

    # Delete users
    for user in users_to_delete:
        await session.delete(user)

    await session.commit()

    deleted_count = len(users_to_delete)

    logger.info(
        "admin_users_bulk_deleted",
        deleted_count=deleted_count,
        admin_id=admin.id
    )

    return {"deletedCount": deleted_count}


@router.put("", response_model=dict)
async def update_many_users(
    ids: list[int] = Query(..., description="User IDs to update"),
    data: dict | None = None,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update multiple users (bulk update)."""
    if data is None:
        data = {}

    # Get users to update
    result = await session.execute(
        select(User).where(User.id.in_(ids))
    )
    users_to_update = result.scalars().all()

    if not users_to_update:
        return {"updatedCount": 0}

    # Update each user
    for user in users_to_update:
        if "name" in data:
            user.full_name = data["name"]
        if "role" in data:
            user.role = data["role"]
        if "status" in data:
            user.is_active = data["status"] == "active"

    await session.commit()

    updated_count = len(users_to_update)

    logger.info(
        "admin_users_bulk_updated",
        updated_count=updated_count,
        admin_id=admin.id
    )

    return {"updatedCount": updated_count}


@router.post("/{user_id}/verify")
async def verify_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Manually verify a user's email address (admin only).

    Args:
        user_id: ID of user to verify
        session: Database session
        admin: Current admin user

    Returns:
        Success message

    Raises:
        HTTPException: If user not found
    """
    # Find the user (note: use User.id instead of User.user_id for consistency)
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    # Check if already verified
    if user.is_verified:
        return {
            "message": "User is already verified",
            "email": user.email,
        }

    # Set user as verified
    user.is_verified = True
    user.updated_date = datetime.now(UTC)

    # Log email verification event
    verification_event = EmailVerificationEvent(
        user_id=user.id,
        email_address=user.email,
        event_type="admin_manual_verification",
        event_status="success",
        source_ip=None,  # Admin action, no IP needed
        user_agent=f"Admin: {admin.email}",  # Track which admin performed the action
    )
    session.add(verification_event)

    await session.commit()

    logger.info(
        "admin_user_manually_verified",
        user_id=user.id,
        user_email=user.email,
        admin_id=admin.id,
        admin_email=admin.email,
    )

    return {
        "message": "User verified successfully",
        "email": user.email,
    }


@router.get("/{user_id}/deletion-status", response_model=DeletionStatusResponse)
async def get_user_deletion_status(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """
    Get deletion status and recovery information for a user (F092).

    Returns detailed information about a deleted user including:
    - Original and current email
    - Deletion timestamp
    - Whether account can be recovered
    - Count of affected podcasts and episodes

    Args:
        user_id: ID of user to check
        session: Database session
        admin: Current admin user

    Returns:
        DeletionStatusResponse with user deletion details

    Raises:
        HTTPException: If user not found
    """
    deletion_service = UserDeletionService(session)

    try:
        status_info = await deletion_service.get_deletion_status(user_id)

        logger.info(
            "admin_viewed_deletion_status",
            user_id=user_id,
            admin_id=admin.id,
            user_status=status_info["status"],
        )

        return DeletionStatusResponse(**status_info)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        ) from e
