"""
API dependencies for authentication and authorization.

F070 Update: Added NextAuth.js cookie-based authentication support.
The get_current_user_nextauth and get_optional_current_user_nextauth
dependencies read JWT from httpOnly cookies instead of Authorization headers.
"""

from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.services.tier_service import TierService
from app.services.user_podcast_service import UserPodcastService

# =============================================================================
# NextAuth.js Cookie-Based Authentication (F071)
# =============================================================================

async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Get current user from Bearer token or NextAuth.js session cookie.

    F071 FIX: Support BOTH authentication methods:
    1. Bearer token (FastAPI JWT access_token) - for API calls from frontend
    2. Session cookie (NextAuth JWT) - for server-side rendering

    Args:
        request: FastAPI request object
        db: Database session

    Returns:
        User: Authenticated user object

    Raises:
        HTTPException: 401 if not authenticated or token invalid
        HTTPException: 403 if user is inactive
    """
    from app.auth.jwt_manager import JWTManager
    from app.core.nextauth import get_session_cookie, validate_session_cookie
    from jose import JWTError

    user_id = None

    # Try Bearer token first (FastAPI JWT from API calls)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.replace("Bearer ", "")
        try:
            jwt_manager = JWTManager()
            payload = jwt_manager.verify_token(token)
            user_id = payload.get("sub")
        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid Bearer token: {str(e)}"
            )

    # Fallback to session cookie (NextAuth JWT for SSR)
    if not user_id:
        cookie = get_session_cookie(request)
        if cookie:
            try:
                payload = validate_session_cookie(cookie)
                user_id = payload.get("sub")
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Invalid session cookie: {str(e)}"
                )

    # No valid authentication found
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Provide Bearer token or session cookie."
        )

    # Fetch user from database
    result = await db.execute(
        select(User).where(User.id == int(user_id))
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive or disabled"
        )

    return user


async def get_optional_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Get current user from NextAuth.js session cookie if present, None otherwise.

    Uses cookie-only authentication (F071).
    Useful for endpoints that can work with or without authentication.
    Does NOT raise exceptions for missing/invalid tokens.

    Args:
        request: FastAPI request object
        db: Database session

    Returns:
        User object if authenticated, None otherwise
    """
    try:
        return await get_current_user(request, db)
    except HTTPException:
        return None
    except Exception:
        return None


async def require_verified_email(
    user: User = Depends(get_current_user)
) -> User:
    """
    Require verified email to access endpoint.

    Args:
        user: Current authenticated user

    Returns:
        User object if email is verified

    Raises:
        HTTPException: If user's email is not verified
    """
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "email_not_verified",
                "message": "Please verify your email address before creating content",
                "action": "resend_verification",
                "user_email": user.email,
            }
        )
    return user


def require_role(allowed_roles: list[str]) -> Callable:
    """
    Dependency factory for role-based access control.

    Args:
        allowed_roles: List of allowed role names (system_admin, podcast_owner, etc.)

    Returns:
        Dependency function that checks user role

    Example:
        @router.post("/admin", dependencies=[Depends(require_role(["system_admin"]))])
    """

    async def check_role(
        user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_db)
    ) -> User:
        from app.services.rbac_service import RBACService, Role

        rbac = RBACService(session)

        # Map role strings to Role enum values
        role_mapping = {
            "system_admin": Role.SYSTEM_ADMIN,
            "podcast_owner": Role.PODCAST_OWNER,
            "podcast_editor": Role.PODCAST_EDITOR,
            "viewer": Role.VIEWER,
        }

        # Check if user has any of the allowed roles
        for role_str in allowed_roles:
            role = role_mapping.get(role_str)
            if role and await rbac.has_role(user.user_id, role):
                return user

        # If no matching role found, raise 403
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


async def check_episode_access(
    episode_id: int,
    required_role: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Check if user has required role for an episode (via podcast ownership).

    Args:
        episode_id: Episode ID to check access for
        required_role: Minimum required role (owner, editor, viewer)
        user: Current authenticated user
        db: Database session

    Returns:
        User object if access is granted

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if no access
    """
    from sqlalchemy import select

    from app.models.episode import Episode

    # Superusers always have access
    if user.is_superuser:
        return user

    # Get episode to find podcast_id
    result = await db.execute(
        select(Episode).where(Episode.episode_id == episode_id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found",
        )

    # Check podcast access
    return await check_podcast_access(episode.podcast_id, required_role, user, db)


async def check_caster_access(
    caster_id: int,
    required_role: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Check if user has required role for a caster (via podcast ownership).

    Args:
        caster_id: Caster ID to check access for
        required_role: Minimum required role (owner, editor, viewer)
        user: Current authenticated user
        db: Database session

    Returns:
        User object if access is granted

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if no access
    """
    from sqlalchemy import select

    from app.models.caster import Caster

    # Superusers always have access
    if user.is_superuser:
        return user

    # Get caster to find podcast_id
    result = await db.execute(
        select(Caster).where(Caster.caster_id == caster_id)
    )
    caster = result.scalar_one_or_none()

    if not caster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster {caster_id} not found",
        )

    # Check podcast access
    return await check_podcast_access(caster.podcast_id, required_role, user, db)


async def check_segment_access(
    segment_id: int,
    required_role: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Check if user has required role for a segment (via episode → podcast ownership).

    Args:
        segment_id: Segment ID to check access for
        required_role: Minimum required role (owner, editor, viewer)
        user: Current authenticated user
        db: Database session

    Returns:
        User object if access is granted

    Raises:
        HTTPException: 403 if insufficient permissions, 404 if no access
    """
    from sqlalchemy import select

    from app.models.episode import Episode
    from app.models.episode_segment import EpisodeSegment

    # Superusers always have access
    if user.is_superuser:
        return user

    # Get segment to find episode_id
    result = await db.execute(
        select(EpisodeSegment).where(EpisodeSegment.segment_id == segment_id)
    )
    segment = result.scalar_one_or_none()

    if not segment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Segment {segment_id} not found",
        )

    # Get episode to find podcast_id
    result = await db.execute(
        select(Episode).where(Episode.episode_id == segment.episode_id)
    )
    episode = result.scalar_one_or_none()

    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode for segment {segment_id} not found",
        )

    # Check podcast access
    return await check_podcast_access(episode.podcast_id, required_role, user, db)


def require_episode_role(required_role: str) -> Callable:
    """
    Dependency factory for episode-specific RBAC (via podcast ownership).

    Args:
        required_role: Required role level (owner, editor, viewer)

    Returns:
        Dependency function that checks episode access

    Example:
        @router.delete("/episodes/{episode_id}", dependencies=[Depends(require_episode_role("owner"))])
    """

    async def check_access(
        episode_id: int,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        return await check_episode_access(episode_id, required_role, user, db)

    return check_access


def require_caster_role(required_role: str) -> Callable:
    """
    Dependency factory for caster-specific RBAC (via podcast ownership).

    Args:
        required_role: Required role level (owner, editor, viewer)

    Returns:
        Dependency function that checks caster access

    Example:
        @router.get("/casters/{caster_id}/voice-sample", dependencies=[Depends(require_caster_role("viewer"))])
    """

    async def check_access(
        caster_id: int,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        return await check_caster_access(caster_id, required_role, user, db)

    return check_access


def require_segment_role(required_role: str) -> Callable:
    """
    Dependency factory for segment-specific RBAC (via episode → podcast ownership).

    Args:
        required_role: Required role level (owner, editor, viewer)

    Returns:
        Dependency function that checks segment access

    Example:
        @router.get("/segments/{segment_id}/audio", dependencies=[Depends(require_segment_role("viewer"))])
    """

    async def check_access(
        segment_id: int,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        return await check_segment_access(segment_id, required_role, user, db)

    return check_access


# Convenience dependencies for episode access
require_episode_owner = require_episode_role("owner")
require_episode_editor = require_episode_role("editor")
require_episode_viewer = require_episode_role("viewer")

# Convenience dependencies for caster access
require_caster_owner = require_caster_role("owner")
require_caster_editor = require_caster_role("editor")
require_caster_viewer = require_caster_role("viewer")

# Convenience dependencies for segment access
require_segment_owner = require_segment_role("owner")
require_segment_editor = require_segment_role("editor")
require_segment_viewer = require_segment_role("viewer")


async def get_tier_service(db: AsyncSession = Depends(get_db)) -> TierService:
    """
    FastAPI dependency for TierService.

    Provides TierService instance for tier determination and feature access checking.

    Usage:
        @router.post("/resource")
        async def create_resource(
            tier_service: TierService = Depends(get_tier_service),
            user: User = Depends(get_current_user),
        ):
            has_access = await tier_service.check_feature_access(
                user_id=user.user_id,
                feature='can_publish_publicly'
            )

    Returns:
        TierService: Configured tier service instance
    """
    return TierService(db)
