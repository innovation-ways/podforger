"""Permission dependency functions for RBAC."""
from typing import Annotated
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.auth import current_active_user
from app.services.rbac_service import RBACService, Role


async def require_admin(
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have admin role.

    Args:
        user: Current active user
        session: Database session

    Returns:
        User if they have admin role

    Raises:
        HTTPException: 403 if user is not admin
    """
    import structlog
    logger = structlog.get_logger()

    logger.info(
        "admin_check",
        user_id=user.id,
        user_role=user.role,
        is_superuser=user.is_superuser,
        email=user.email
    )

    rbac = RBACService(session)
    has_admin_role = await rbac.has_role(user.id, Role.SYSTEM_ADMIN)

    logger.info("admin_check_result", has_admin_role=has_admin_role)

    if not has_admin_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return user


async def require_podcast_access(
    podcast_id: int,
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have access to podcast.

    Args:
        podcast_id: Podcast ID to check access for
        user: Current active user
        session: Database session

    Returns:
        User if they have access

    Raises:
        HTTPException: 403 if user doesn't have access
    """
    rbac = RBACService(session)

    if not await rbac.can_manage_podcast(user.user_id, podcast_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have permission to access podcast {podcast_id}"
        )

    return user
