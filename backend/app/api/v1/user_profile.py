"""
User Profile Management API endpoints (DD-17 Phase 9).

Authenticated endpoints for user profile viewing and updating.
Enhanced with user details, preferences, and avatar support.
"""


import structlog
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user_preference import (
    AvatarInfoResponse,
    AvatarUploadResponse,
    UserPreferencesRead,
    UserPreferencesReplace,
    UserPreferencesUpdate,
)
from app.schemas.user_profile import (
    UserActivityStats,
    UserProfile,
    UserProfileUpdate,
)
from app.services.user_profile_service import UserProfileService

logger = structlog.get_logger()

router = APIRouter(prefix="/users/me", tags=["user-profile"])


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
            first_name=updates.first_name,
            last_name=updates.last_name,
            timezone=updates.timezone,
            country=updates.country,
            preferred_language=updates.preferred_language,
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
    response_model_by_alias=True,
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
    response_model=UserPreferencesRead,
    response_model_by_alias=True,
    summary="Get user preferences",
    description="Get all user preferences (theme + notifications)",
)
async def get_user_preferences(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """Get user preferences."""
    service = UserProfileService(session)

    prefs = await service.get_user_preferences(user_id=current_user.user_id)
    if not prefs:
        raise HTTPException(status_code=404, detail="User not found")

    return UserPreferencesRead.model_validate(prefs)


@router.patch(
    "/preferences",
    response_model=UserPreferencesRead,
    response_model_by_alias=True,
    summary="Update user preferences (partial)",
    description="Partially update user preferences (only provided fields)",
)
async def update_user_preferences(
    updates: UserPreferencesUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """Update user preferences (partial update)."""
    # Debug logging to see what values are received
    logger.info(
        "update_preferences_received",
        user_id=current_user.user_id,
        updates_dict=updates.model_dump(),
        theme=updates.theme,
        email_on_episode_complete=updates.email_on_episode_complete,
        email_on_episode_error=updates.email_on_episode_error,
        email_on_podcast_invite=updates.email_on_podcast_invite,
        email_weekly_digest=updates.email_weekly_digest,
        email_marketing=updates.email_marketing,
    )

    service = UserProfileService(session)

    try:
        updated = await service.update_user_preferences(
            user_id=current_user.user_id,
            theme=updates.theme,
            email_on_episode_complete=updates.email_on_episode_complete,
            email_on_episode_error=updates.email_on_episode_error,
            email_on_podcast_invite=updates.email_on_podcast_invite,
            email_weekly_digest=updates.email_weekly_digest,
            email_marketing=updates.email_marketing,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="User not found")

        return UserPreferencesRead.model_validate(updated)
    except Exception as e:
        logger.error("update_preferences_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update preferences")


@router.put(
    "/preferences",
    response_model=UserPreferencesRead,
    response_model_by_alias=True,
    summary="Replace user preferences (full)",
    description="Replace all user preferences with new values",
)
async def replace_user_preferences(
    preferences: UserPreferencesReplace,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """Replace user preferences (full update)."""
    service = UserProfileService(session)

    try:
        updated = await service.update_user_preferences(
            user_id=current_user.user_id,
            theme=preferences.theme,
            email_on_episode_complete=preferences.email_on_episode_complete,
            email_on_episode_error=preferences.email_on_episode_error,
            email_on_podcast_invite=preferences.email_on_podcast_invite,
            email_weekly_digest=preferences.email_weekly_digest,
            email_marketing=preferences.email_marketing,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="User not found")

        return UserPreferencesRead.model_validate(updated)
    except Exception as e:
        logger.error("replace_preferences_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to replace preferences")


# Avatar endpoints
@router.post(
    "/avatar",
    response_model=AvatarUploadResponse,
    response_model_by_alias=True,
    summary="Upload avatar",
    description="Upload user avatar image (max 5MB, JPEG/PNG/WebP)",
)
async def upload_avatar(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AvatarUploadResponse:
    """Upload user avatar."""
    service = UserProfileService(session)

    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    try:
        # Read file content
        avatar_data = await file.read()

        # Upload and process avatar
        result = await service.upload_avatar(
            user_id=current_user.user_id,
            avatar_data=avatar_data,
            mime_type=file.content_type,
        )

        logger.info("avatar_uploaded", user_id=current_user.user_id, size=len(avatar_data))
        return AvatarUploadResponse.model_validate(result)

    except ValueError as e:
        logger.warning("avatar_upload_failed", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("avatar_upload_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to upload avatar")


@router.get(
    "/avatar",
    summary="Get avatar",
    description="Get user avatar image",
    responses={
        200: {"content": {"image/jpeg": {}}},
        404: {"description": "Avatar not found"},
    },
)
async def get_avatar(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Get user avatar image."""
    service = UserProfileService(session)

    avatar_result = await service.get_avatar(user_id=current_user.user_id)

    if not avatar_result:
        raise HTTPException(status_code=404, detail="Avatar not found")

    avatar_data, mime_type = avatar_result

    return Response(content=avatar_data, media_type=mime_type)


@router.get(
    "/avatar/info",
    response_model=AvatarInfoResponse,
    response_model_by_alias=True,
    summary="Get avatar info",
    description="Get avatar metadata without downloading image",
)
async def get_avatar_info(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AvatarInfoResponse:
    """Get avatar info."""
    # Get user to check avatar status
    profile = await UserProfileService(session).get_user_profile(current_user.user_id)

    if not profile:
        raise HTTPException(status_code=404, detail="User not found")

    return AvatarInfoResponse(
        has_avatar=profile["has_avatar"],
        avatar_url="/api/v1/users/me/avatar" if profile["has_avatar"] else None,
        avatar_updated_date=profile["avatar_updated_date"],
    )


@router.delete(
    "/avatar",
    summary="Delete avatar",
    description="Delete user avatar image",
)
async def delete_avatar(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Delete user avatar."""
    service = UserProfileService(session)

    try:
        success = await service.delete_avatar(user_id=current_user.user_id)

        if not success:
            raise HTTPException(status_code=404, detail="User not found")

        logger.info("avatar_deleted", user_id=current_user.user_id)
        return {"success": True, "message": "Avatar deleted successfully"}

    except Exception as e:
        logger.error("avatar_delete_error", user_id=current_user.user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete avatar")
