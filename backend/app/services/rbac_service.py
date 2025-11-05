"""Role-Based Access Control (RBAC) service."""
from enum import Enum
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole as UserRoleEnum


class Role(str, Enum):
    """RBAC roles for the system."""

    SYSTEM_ADMIN = "admin"
    PODCAST_OWNER = "user"  # Regular users are podcast owners
    PODCAST_EDITOR = "editor"
    VIEWER = "viewer"


class RBACService:
    """Service for role-based access control operations."""

    def __init__(self, session: AsyncSession):
        """
        Initialize RBAC service.

        Args:
            session: Database session
        """
        self.session = session

    async def has_role(self, user_id: int, role: Role) -> bool:
        """
        Check if user has specific role.

        Args:
            user_id: User ID to check
            role: Role to verify

        Returns:
            True if user has the role

        Example:
            >>> rbac = RBACService(session)
            >>> is_admin = await rbac.has_role(user_id=1, role=Role.SYSTEM_ADMIN)
        """
        import structlog
        logger = structlog.get_logger()

        # Use User.id (mapped to user_id column) for FastAPI-Users compatibility
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()

        logger.info(
            "rbac_has_role_check",
            user_id=user_id,
            role_requested=role.value,
            user_found=user is not None,
            user_role=user.role if user else None,
            user_is_superuser=user.is_superuser if user else None
        )

        if not user:
            return False

        # Check if user is superuser (admin)
        if role == Role.SYSTEM_ADMIN:
            result = user.is_superuser or user.role == "admin"
            logger.info("admin_role_check", result=result, is_superuser=user.is_superuser, role=user.role)
            return result

        # Check regular role
        result = user.role == role.value
        logger.info("regular_role_check", result=result, user_role=user.role, expected_role=role.value)
        return result

    async def can_manage_podcast(self, user_id: int, podcast_id: int) -> bool:
        """
        Check if user can manage (edit/delete) a podcast.

        Args:
            user_id: User ID
            podcast_id: Podcast ID

        Returns:
            True if user can manage the podcast

        Example:
            >>> rbac = RBACService(session)
            >>> can_edit = await rbac.can_manage_podcast(user_id=1, podcast_id=5)
        """
        # Check if user is admin (can manage everything)
        if await self.has_role(user_id, Role.SYSTEM_ADMIN):
            return True

        # Check if user owns the podcast
        from app.models.podcast import Podcast

        result = await self.session.execute(
            select(Podcast).where(
                Podcast.podcast_id == podcast_id,
                Podcast.user_id == user_id
            )
        )
        podcast = result.scalar_one_or_none()

        return podcast is not None

    async def assign_podcast_role(
        self,
        user_id: int,
        podcast_id: int,
        role: Role
    ) -> None:
        """
        Assign a role to user for specific podcast.

        Args:
            user_id: User ID
            podcast_id: Podcast ID
            role: Role to assign

        Note:
            For Phase 1, this is a simplified implementation.
            Full podcast-level roles will be in future phases.
        """
        # For Phase 1, this is a placeholder
        # Will be implemented with podcast_users junction table later
        pass
