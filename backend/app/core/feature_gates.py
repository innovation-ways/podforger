"""
Feature gate decorators for tier-based access control.

Provides decorators to protect API endpoints with tier requirements,
feature requirements, and quota checks.
"""

from functools import wraps
from typing import Callable, Any
from fastapi import HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.services.tier_service import TierService
from app.services.quota_service import QuotaService


def require_tier(minimum_tier: str):
    """
    Decorator to require minimum tier for endpoint access.

    Tier hierarchy: free < pro < creator

    Usage:
        @router.post("/podcasts/{id}/publish")
        @require_tier("pro")
        async def publish_podcast(...):
            ...

    Returns 403 if user's tier is below minimum.

    Args:
        minimum_tier: Minimum required tier ('free', 'pro', 'creator')
    """
    tier_hierarchy = {"free": 0, "pro": 1, "creator": 2}

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract dependencies from kwargs
            current_user: User = kwargs.get("current_user")
            db: AsyncSession = kwargs.get("db")

            if not current_user or not db:
                raise HTTPException(
                    status_code=500,
                    detail="Missing required dependencies (current_user, db)"
                )

            tier_service = TierService(db)
            user_tier = await tier_service.get_user_tier(current_user.id)

            user_tier_level = tier_hierarchy.get(user_tier, 0)
            required_tier_level = tier_hierarchy.get(minimum_tier, 0)

            if user_tier_level < required_tier_level:
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "TIER_UPGRADE_REQUIRED",
                        "message": f"This feature requires {minimum_tier.capitalize()} tier or higher.",
                        "current_tier": user_tier,
                        "required_tier": minimum_tier,
                        "upgrade_required": True
                    }
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def require_feature(feature_name: str):
    """
    Decorator to require specific feature access for endpoint.

    Usage:
        @router.get("/podcasts/{id}/analytics")
        @require_feature("has_analytics")
        async def get_analytics(...):
            ...

    Returns 403 if user doesn't have feature access.

    Args:
        feature_name: Feature name (e.g., 'can_publish_publicly', 'has_analytics')
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract dependencies from kwargs
            current_user: User = kwargs.get("current_user")
            db: AsyncSession = kwargs.get("db")

            if not current_user or not db:
                raise HTTPException(
                    status_code=500,
                    detail="Missing required dependencies (current_user, db)"
                )

            tier_service = TierService(db)
            has_access = await tier_service.check_feature_access(
                user_id=current_user.id,
                feature=feature_name
            )

            if not has_access:
                user_tier = await tier_service.get_user_tier(current_user.id)
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "FEATURE_NOT_AVAILABLE",
                        "message": f"This feature is not available on your current tier ({user_tier}).",
                        "feature": feature_name,
                        "current_tier": user_tier,
                        "upgrade_required": True
                    }
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def check_quota(quota_type: str):
    """
    Decorator to check quota before allowing operation.

    Usage:
        @router.post("/podcasts")
        @check_quota("podcast_creation")
        async def create_podcast(...):
            ...

    Returns 403 if quota exceeded.

    Args:
        quota_type: Type of quota to check ('podcast_creation', 'episode_generation')
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract dependencies from kwargs
            current_user: User = kwargs.get("current_user")
            db: AsyncSession = kwargs.get("db")

            if not current_user or not db:
                raise HTTPException(
                    status_code=500,
                    detail="Missing required dependencies (current_user, db)"
                )

            tier_service = TierService(db)
            quota_service = QuotaService(db, tier_service)

            if quota_type == "podcast_creation":
                quota_check = await quota_service.can_create_podcast(current_user.id)

                if not quota_check["allowed"]:
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "error": "QUOTA_EXCEEDED",
                            "message": quota_check["reason"],
                            "quota_type": "podcasts",
                            "current": quota_check["current_count"],
                            "max": quota_check["max_allowed"],
                            "upgrade_required": True
                        }
                    )

            # Add other quota types as needed
            # elif quota_type == "episode_generation":
            #     ... handle episode generation quota

            return await func(*args, **kwargs)

        return wrapper

    return decorator


async def check_episode_quota(
    user_id: int,
    requested_duration_minutes: int,
    db: AsyncSession
) -> dict:
    """
    Helper function to check episode generation quota.

    This is a standalone function (not a decorator) for use in episode endpoints
    where we need to check quota based on request body parameters.

    Args:
        user_id: User ID
        requested_duration_minutes: Requested episode duration
        db: Database session

    Returns:
        Quota check result dict

    Raises:
        HTTPException: If quota exceeded
    """
    tier_service = TierService(db)
    quota_service = QuotaService(db, tier_service)

    quota_check = await quota_service.can_generate_episode(
        user_id=user_id,
        requested_duration_minutes=requested_duration_minutes
    )

    if not quota_check["allowed"]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "QUOTA_EXCEEDED",
                "message": quota_check["reason"],
                "quota_type": "episode_minutes",
                "will_use_alacarte": quota_check.get("will_use_alacarte", False),
                "remaining_monthly_minutes": quota_check.get("remaining_monthly_minutes", 0),
                "remaining_alacarte_minutes": quota_check.get("remaining_alacarte_minutes", 0),
                "upgrade_required": True
            }
        )

    return quota_check
