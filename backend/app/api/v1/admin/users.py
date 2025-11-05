"""
Admin API endpoints for User management.
React-Admin CRUD interface for user accounts.
"""

from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.models.user import User
from app.auth.permissions import require_admin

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
    sort_field: str = Query("created_date"),
    sort_order: str = Query("DESC"),
    q: Optional[str] = Query(None, description="Search query"),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None, alias="status"),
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
                User.full_name.ilike(f"%{q}%")
            )
        )

    # Apply role filter
    if role:
        query = query.where(User.role == role)

    # Apply active status filter (converting "status" to is_active boolean)
    if is_active is not None:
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

    # Transform users to match React-Admin expected format
    user_data = []
    for user in users:
        user_data.append({
            "id": user.user_id,
            "email": user.email,
            "name": user.full_name or "",
            "role": user.role,
            "status": "active" if user.is_active else "inactive",
            "is_verified": user.is_verified,
            "last_login_at": user.last_login.isoformat() if user.last_login else None,
            "created_at": user.created_date.isoformat() if user.created_date else None,
        })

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
        select(User).where(User.user_id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found"
        )

    return {
        "id": user.user_id,
        "email": user.email,
        "name": user.full_name or "",
        "role": user.role,
        "status": "active" if user.is_active else "inactive",
        "is_verified": user.is_verified,
        "last_login_at": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_date.isoformat() if user.created_date else None,
    }


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_user(
    data: dict,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create new user (admin-initiated)."""
    from passlib.context import CryptContext

    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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
    hashed_password = pwd_context.hash(data.get("password", "changeme123"))

    # Create user
    user = User(
        email=data["email"],
        hashed_password=hashed_password,
        full_name=data.get("name", ""),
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

    return {
        "id": user.user_id,
        "email": user.email,
        "name": user.full_name or "",
        "role": user.role,
        "status": "active" if user.is_active else "inactive",
        "is_verified": user.is_verified,
    }


@router.put("/{user_id}", response_model=dict)
async def update_user(
    user_id: int,
    data: dict,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update user."""
    result = await session.execute(
        select(User).where(User.user_id == user_id)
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
        user.full_name = data["name"]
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

    return {
        "id": user.user_id,
        "email": user.email,
        "name": user.full_name or "",
        "role": user.role,
        "status": "active" if user.is_active else "inactive",
        "is_verified": user.is_verified,
    }


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete user."""
    result = await session.execute(
        select(User).where(User.user_id == user_id)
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
