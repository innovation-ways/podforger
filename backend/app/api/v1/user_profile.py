"""
User Profile Management API endpoints (DD-17 Phase 9).

Authenticated endpoints for user profile viewing and updating.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user_profile import (
    NotificationPreferences,
    NotificationPreferencesUpdate,
    UserActivityStats,
    UserProfile,
    UserProfileUpdate,
)
from app.services.user_profile_service import UserProfileService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/users/me", tags=["user-profile"])


@router.get(
    "/profile",
    response_model=UserProfile,
    summary="Get user profile",
    description="Get authenticated user's profile information",
)
async def get_user_profile(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfile:
    """Get authenticated user's profile."""
    service = UserProfileService(session)

    profile = await service.get_user_profile(user_id=current_user.user_id)

    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")

    return UserProfile.model_validate(profile)


@router.patch(
    "/profile",
    response_model=UserProfile,
    summary="Update user profile",
    description="Update authenticated user's profile information",
)
async def update_user_profile(
    updates: UserProfileUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfile:
    """Update authenticated user's profile."""
    service = UserProfileService(session)

    try:
        updated = await service.update_user_profile(
            user_id=current_user.user_id,
            email=updates.email,
            full_name=updates.full_name,
        )

        if not updated:
            raise HTTPException(status_code=404, detail="User not found")

        return UserProfile.model_validate(updated)
    except Exception as e:
        logger.error("update_user_profile_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update profile")


@router.get(
    "/activity",
    response_model=UserActivityStats,
    summary="Get user activity stats",
    description="Get activity statistics for authenticated user",
)
async def get_user_activity(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserActivityStats:
    """Get user activity statistics."""
    service = UserProfileService(session)

    try:
        stats = await service.get_user_activity_stats(user_id=current_user.user_id)
        return UserActivityStats.model_validate(stats)
    except Exception as e:
        logger.error("get_user_activity_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get activity stats")


@router.get(
    "/preferences",
    response_model=NotificationPreferences,
    summary="Get notification preferences",
    description="Get notification preferences for authenticated user",
)
async def get_notification_preferences(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationPreferences:
    """Get user notification preferences."""
    service = UserProfileService(session)

    prefs = await service.get_notification_preferences(user_id=current_user.user_id)
    return NotificationPreferences.model_validate(prefs)


@router.patch(
    "/preferences",
    response_model=NotificationPreferences,
    summary="Update notification preferences",
    description="Update notification preferences for authenticated user",
)
async def update_notification_preferences(
    updates: NotificationPreferencesUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationPreferences:
    """Update user notification preferences."""
    service = UserProfileService(session)

    try:
        updated = await service.update_notification_preferences(
            user_id=current_user.user_id,
            email_on_episode_complete=updates.email_on_episode_complete,
            email_on_podcast_invite=updates.email_on_podcast_invite,
            email_on_system_updates=updates.email_on_system_updates,
        )
        return NotificationPreferences.model_validate(updated)
    except Exception as e:
        logger.error("update_preferences_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update preferences")
