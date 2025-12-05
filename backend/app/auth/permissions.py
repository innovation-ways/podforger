"""Permission dependency functions for RBAC."""
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.services.rbac_service import RBACService, Role


async def require_admin(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have admin role.

    Uses NextAuth.js cookie-based authentication (F071).

    Args:
        request: FastAPI request object (to access cookies)
        session: Database session

    Returns:
        User if they have admin role

    Raises:
        HTTPException: 401 if not authenticated, 403 if user is not admin
    """
    import structlog

    from app.api.dependencies import get_current_user
    logger = structlog.get_logger()

    # Get user from NextAuth cookie
    user = await get_current_user(request, session)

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
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """
    Require user to have access to podcast.

    Uses NextAuth.js cookie-based authentication (F071).

    Args:
        podcast_id: Podcast ID to check access for
        request: FastAPI request object (to access cookies)
        session: Database session

    Returns:
        User if they have access

    Raises:
        HTTPException: 401 if not authenticated, 403 if user doesn't have access
    """
    from app.api.dependencies import get_current_user

    # Get user from NextAuth cookie
    user = await get_current_user(request, session)

    rbac = RBACService(session)

    if not await rbac.can_manage_podcast(user.user_id, podcast_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You don't have permission to access podcast {podcast_id}"
        )

    return user
