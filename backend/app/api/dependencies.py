"""
API dependencies for authentication and authorization.
"""

from typing import Callable
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import current_active_user
from app.core.database import get_db
from app.models.user import User
from app.services.user_podcast_service import UserPodcastService


async def get_current_user(user: User = Depends(current_active_user)) -> User:
    """
    Dependency to get current authenticated user.

    Args:
        user: Current active user from fastapi-users

    Returns:
        User object

    Raises:
        HTTPException: If user is not authenticated
    """
    return user


def require_role(allowed_roles: list[str]) -> Callable:
    """
    Dependency factory for role-based access control.

    Args:
        allowed_roles: List of allowed role names

    Returns:
        Dependency function that checks user role

    Example:
        @router.post("/admin", dependencies=[Depends(require_role(["system_admin"]))])
    """

    async def check_role(user: User = Depends(get_current_user)) -> User:
        # For DD-09, we'll use a simple check - if user is superuser, allow all roles
        # In production, this would check user.roles against allowed_roles
        if user.is_superuser:
            return user

        # For now, allow podcast_owner role for non-superusers
        # This should be replaced with proper RBAC when user roles are implemented
        if "podcast_owner" in allowed_roles:
            return user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this operation",
        )

    return check_role


# Convenience dependency for admin or owner access
require_admin_or_owner = require_role(["system_admin", "podcast_owner"])


async def check_podcast_access(
    podcast_id: int,
    required_role: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Check if user has required role for a podcast.

    Args:
        podcast_id: Podcast ID to check access for
        required_role: Minimum required role (owner, editor, viewer)
        user: Current authenticated user
        db: Database session

    Returns:
        User object if access is granted

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if no access
    """
    # Superusers always have access
    if user.is_superuser:
        return user

    service = UserPodcastService(db)

    try:
        user_role = await service.get_user_role(user.user_id, podcast_id)

        if user_role is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Podcast {podcast_id} not found or access denied",
            )

        # Check role hierarchy
        role_hierarchy = {"owner": 3, "editor": 2, "viewer": 1}
        user_level = role_hierarchy.get(user_role, 0)
        required_level = role_hierarchy.get(required_role, 0)

        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions: {required_role} role required",
            )

        return user

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        ) from e


def require_podcast_role(required_role: str) -> Callable:
    """
    Dependency factory for podcast-specific RBAC.

    Args:
        required_role: Required role level (owner, editor, viewer)

    Returns:
        Dependency function that checks podcast access

    Example:
        @router.put("/podcasts/{podcast_id}", dependencies=[Depends(require_podcast_role("owner"))])
    """

    async def check_access(
        podcast_id: int,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        return await check_podcast_access(podcast_id, required_role, user, db)

    return check_access


# Convenience dependencies for common podcast access levels
require_podcast_owner = require_podcast_role("owner")
require_podcast_editor = require_podcast_role("editor")
require_podcast_viewer = require_podcast_role("viewer")
