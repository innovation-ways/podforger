"""User management API routes."""

from datetime import datetime
from io import BytesIO
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.user_preference import UserPreference
from app.schemas.scheduled_task import UserScheduleListResponse, UserScheduleWithPodcastResponse
from app.schemas.user import (
    AvatarInfoResponse,
    AvatarUploadResponse,
    UserPreferencesRead,
    UserRead,
    UserUpdate,
)
from app.schemas.user_deletion import (
    DeleteAccountRequest,
    DeleteAccountResponse,
)
from app.schemas.user_preference import UserPreferencesReplace
from app.schemas.user_preference import UserPreferencesUpdate as UserPreferencesUpdateValidated
from app.services.email_change_service import EmailChangeService
from app.services.user_deletion_service import UserDeletionService

router = APIRouter(prefix="/users", tags=["Users"])


# ============================================================================
# Custom Endpoints with Preferences Support
# ============================================================================
# NOTE: These must be defined BEFORE including FastAPI-Users routes
# to override the default /users/me endpoint


@router.get("/me", response_model=UserRead)
async def get_current_user_with_preferences(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserRead:
    """
    Get current user with preferences included.

    This endpoint uses NextAuth.js cookie-based authentication.
    """
    # Load user with preferences relationship
    stmt = select(User).options(selectinload(User.preferences)).where(User.id == user.id)
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return UserRead.model_validate(user_with_prefs)


@router.get("/me/profile", response_model=UserRead)
async def get_user_profile(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserRead:
    """
    Get current user profile with all details and preferences.

    This endpoint is used by the settings page to fetch complete user data.
    Uses NextAuth.js cookie-based authentication.
    """
    # Load user with preferences relationship
    stmt = select(User).options(selectinload(User.preferences)).where(User.id == user.id)
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return UserRead.model_validate(user_with_prefs)


@router.patch("/me/profile", response_model=UserRead)
async def update_user_profile(
    updates: UserUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserRead:
    """
    Update current user profile.

    This endpoint is used by the settings page to update user information.
    Uses NextAuth.js cookie-based authentication.
    """
    # Update only provided fields
    update_data = updates.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if hasattr(user, field):
            setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    # Load user with preferences relationship
    stmt = select(User).options(selectinload(User.preferences)).where(User.id == user.id)
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return UserRead.model_validate(user_with_prefs)


# ============================================================================
# Change Password Endpoint
# ============================================================================


class ChangePasswordRequest(BaseModel):
    """Schema for changing password."""

    current_password: str = Field(
        ..., min_length=1, description="Current password for verification"
    )
    new_password: str = Field(..., min_length=12, max_length=128, description="New password")


class ChangePasswordResponse(BaseModel):
    """Response for password change."""

    success: bool
    message: str


@router.post("/me/change-password", response_model=ChangePasswordResponse)
async def change_password(
    password_data: ChangePasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChangePasswordResponse:
    """
    Change the current user's password.

    Requires the current password for verification before allowing the change.
    Uses NextAuth.js cookie-based authentication.

    Args:
        password_data: Current and new password
        request: FastAPI request object
        db: Database session
        user: Current authenticated user

    Returns:
        ChangePasswordResponse: Success message

    Raises:
        HTTPException: 400 if current password is incorrect
        HTTPException: 400 if new password doesn't meet requirements
    """
    from app.auth.password import hash_password, verify_password

    # Verify current password
    if not verify_password(password_data.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Validate new password is different from current
    if password_data.current_password == password_data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    # Hash and update the password
    user.hashed_password = hash_password(password_data.new_password)
    await db.commit()

    return ChangePasswordResponse(
        success=True,
        message="Password changed successfully",
    )


@router.get("/me/preferences", response_model=UserPreferencesRead)
async def get_user_preferences(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """Get current user's preferences. Uses NextAuth.js cookie-based authentication."""
    stmt = select(UserPreference).where(UserPreference.user_id == user.id)
    result = await db.execute(stmt)
    preferences = result.scalar_one_or_none()

    if not preferences:
        # Create default preferences if they don't exist
        preferences = UserPreference(
            user_id=user.id,
            theme="system",
            email_on_episode_complete=True,
            email_on_episode_error=True,
            email_on_podcast_invite=True,
            email_weekly_digest=False,
            email_marketing=False,
        )
        db.add(preferences)
        await db.commit()
        await db.refresh(preferences)

    return UserPreferencesRead.model_validate(preferences)


@router.patch("/me/preferences", response_model=UserPreferencesRead)
async def update_user_preferences(
    updates: UserPreferencesUpdateValidated,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """Update current user's preferences. Uses NextAuth.js cookie-based authentication."""
    stmt = select(UserPreference).where(UserPreference.user_id == user.id)
    result = await db.execute(stmt)
    preferences = result.scalar_one_or_none()

    if not preferences:
        # Create preferences if they don't exist
        preferences = UserPreference(user_id=user.id)
        db.add(preferences)

    # Update only provided fields
    update_data = updates.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(preferences, field, value)

    await db.commit()
    await db.refresh(preferences)

    return UserPreferencesRead.model_validate(preferences)


@router.put("/me/preferences", response_model=UserPreferencesRead)
async def replace_user_preferences(
    preferences_data: UserPreferencesReplace,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserPreferencesRead:
    """
    Replace current user's preferences (full update).

    All fields are required. This replaces the entire preferences object.
    Uses NextAuth.js cookie-based authentication.
    """
    stmt = select(UserPreference).where(UserPreference.user_id == user.id)
    result = await db.execute(stmt)
    preferences = result.scalar_one_or_none()

    if not preferences:
        # Create preferences if they don't exist
        preferences = UserPreference(user_id=user.id)
        db.add(preferences)

    # Replace all fields (not partial update)
    preferences.theme = preferences_data.theme
    preferences.email_on_episode_complete = preferences_data.email_on_episode_complete
    preferences.email_on_episode_error = preferences_data.email_on_episode_error
    preferences.email_on_podcast_invite = preferences_data.email_on_podcast_invite
    preferences.email_weekly_digest = preferences_data.email_weekly_digest
    preferences.email_marketing = preferences_data.email_marketing

    await db.commit()
    await db.refresh(preferences)

    return UserPreferencesRead.model_validate(preferences)


@router.get("/me/activity", response_model_by_alias=True)
async def get_user_activity(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """
    Get current user's activity statistics.

    Returns comprehensive activity metrics for the authenticated user.
    Uses NextAuth.js cookie-based authentication.
    """
    from app.schemas.user_profile import UserActivityStats
    from app.services.user_profile_service import UserProfileService

    service = UserProfileService(db)
    stats = await service.get_user_activity_stats(user_id=user.user_id)
    activity_stats = UserActivityStats.model_validate(stats)
    return activity_stats.model_dump()


# ============================================================================
# User Schedules Endpoint (DD-F060)
# ============================================================================


@router.get("/me/schedules", response_model=UserScheduleListResponse)
async def get_user_schedules(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserScheduleListResponse:
    """
    Get all schedules across all user's podcasts (DD-F060).

    This endpoint eliminates the N+1 query pattern by returning all schedules
    for all podcasts owned by the user in a single efficient query.

    Returns schedules with associated podcast info (title, cover URL).
    Uses NextAuth.js cookie-based authentication.
    """
    from sqlalchemy import select

    from app.models.associations import UserPodcast
    from app.models.podcast import Podcast
    from app.models.scheduled_task import ScheduledTask

    # Get all podcast IDs owned by user
    owned_podcasts_stmt = select(UserPodcast.podcast_id).where(
        UserPodcast.user_id == user.id, UserPodcast.role == "owner"
    )
    owned_result = await db.execute(owned_podcasts_stmt)
    owned_podcast_ids = [row[0] for row in owned_result.fetchall()]

    if not owned_podcast_ids:
        return UserScheduleListResponse(schedules=[], total=0)

    # Get all episode_generation schedules for user's podcasts
    # Schedules store podcast_id in payload_template JSON
    # We need to filter by payload_template->>'podcast_id' IN (owned_podcast_ids)

    schedules_stmt = (
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type == "scheduled_episode_creation",
        )
        .order_by(ScheduledTask.created_date.desc())
    )
    result = await db.execute(schedules_stmt)
    all_schedules = result.scalars().all()

    # Filter schedules that belong to user's podcasts
    # (podcast_id is stored in payload_template)
    user_schedules = []
    for schedule in all_schedules:
        schedule_podcast_id = schedule.payload_template.get("podcast_id")
        if schedule_podcast_id in owned_podcast_ids:
            user_schedules.append((schedule, schedule_podcast_id))

    # Get podcast info for each schedule
    podcast_info = {}
    if user_schedules:
        podcast_ids = list({pid for _, pid in user_schedules})
        podcasts_stmt = select(Podcast).where(Podcast.podcast_id.in_(podcast_ids))
        podcasts_result = await db.execute(podcasts_stmt)
        for podcast in podcasts_result.scalars().all():
            podcast_info[podcast.podcast_id] = {
                "title": podcast.title,
                # Always generate cover URL - the cover endpoint returns default logo if no custom image
                # This ensures consistent display across all podcasts (DD-F060)
                "cover_url": f"/api/v1/podcasts/{podcast.podcast_id}/cover",
            }

    # Build response
    response_schedules = []
    for schedule, podcast_id in user_schedules:
        podcast = podcast_info.get(podcast_id, {"title": "Unknown", "cover_url": None})
        response_schedules.append(
            UserScheduleWithPodcastResponse(
                schedule_id=schedule.schedule_id,
                task_type=schedule.task_type,
                cron_expression=schedule.cron_expression,
                description=schedule.description,
                is_active=schedule.is_active,
                next_run=schedule.next_run,
                last_run=schedule.last_run,
                run_count=schedule.run_count,
                created_at=schedule.created_date,
                pause_reason=schedule.pause_reason,
                last_error_message=schedule.last_error_message,
                consecutive_failures=schedule.consecutive_failures or 0,
                user_timezone=schedule.user_timezone,
                podcast_id=podcast_id,
                podcast_title=podcast["title"],
                podcast_cover_url=podcast["cover_url"],
            )
        )

    return UserScheduleListResponse(schedules=response_schedules, total=len(response_schedules))


# ============================================================================
# Avatar Management Endpoints
# ============================================================================


@router.post("/me/avatar", response_model=AvatarUploadResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    request: Request | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AvatarUploadResponse:
    """
    Upload user avatar image.

    Accepts image files (JPEG, PNG, WebP, GIF) up to 5MB.
    Resizes to 512x512 pixels automatically.
    Uses NextAuth.js cookie-based authentication.
    """
    # Validate file type
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    # Validate file size (5MB max)
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be less than 5MB")

    try:
        # Open and resize image
        image = Image.open(BytesIO(contents))

        # Convert RGBA to RGB if necessary (for JPEG compatibility)
        if image.mode in ("RGBA", "LA", "P"):
            # Create white background
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
            image = background

        # Resize to 512x512 (high quality)
        image = image.resize((512, 512), Image.Resampling.LANCZOS)

        # Save to bytes
        output = BytesIO()
        image.save(output, format="JPEG", quality=90, optimize=True)
        avatar_bytes = output.getvalue()

        # Update user avatar in database
        user.avatar_data = avatar_bytes
        user.avatar_mime_type = "image/jpeg"
        user.avatar_updated_date = datetime.utcnow()

        await db.commit()
        await db.refresh(user)

        return AvatarUploadResponse(
            success=True,
            message="Avatar uploaded successfully",
            has_avatar=True,
            avatar_updated_date=user.avatar_updated_date,
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process image: {str(e)}") from e


@router.get("/me/avatar")
async def get_avatar(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """
    Get user avatar image.

    Returns the avatar image with appropriate MIME type.
    Returns 404 if user has no avatar.
    Uses NextAuth.js cookie-based authentication.
    """
    # Load user with avatar data
    stmt = select(User).where(User.id == user.id)
    result = await db.execute(stmt)
    user_with_avatar = result.scalar_one()

    if not user_with_avatar.avatar_data:
        raise HTTPException(status_code=404, detail="User has no avatar")

    return Response(
        content=user_with_avatar.avatar_data,
        media_type=user_with_avatar.avatar_mime_type or "image/jpeg",
        headers={
            "Cache-Control": "public, max-age=3600",
            "Last-Modified": user_with_avatar.avatar_updated_date.strftime(
                "%a, %d %b %Y %H:%M:%S GMT"
            )
            if user_with_avatar.avatar_updated_date
            else "",
        },
    )


@router.get("/me/avatar/info", response_model=AvatarInfoResponse)
async def get_avatar_info(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AvatarInfoResponse:
    """
    Get avatar metadata without downloading the image.

    Returns has_avatar, avatar_url, and last updated timestamp.
    Uses NextAuth.js cookie-based authentication.
    """
    # Load user
    stmt = select(User).where(User.id == user.id)
    result = await db.execute(stmt)
    user_data = result.scalar_one()

    return AvatarInfoResponse(
        has_avatar=user_data.has_avatar,
        avatar_url="/api/v1/users/me/avatar" if user_data.has_avatar else None,
        avatar_updated_date=user_data.avatar_updated_date,
    )


@router.delete("/me/avatar")
async def delete_avatar(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """
    Delete user avatar.

    Removes the avatar image from the database.
    Uses NextAuth.js cookie-based authentication.
    """
    if not user.avatar_data:
        raise HTTPException(status_code=404, detail="User has no avatar to delete")

    user.avatar_data = None
    user.avatar_mime_type = None
    user.avatar_updated_date = None

    await db.commit()

    return {"success": True, "message": "Avatar deleted successfully"}


# ============================================================================
# Email Change Endpoints
# ============================================================================


class EmailChangeRequest(BaseModel):
    """Schema for requesting email change."""

    new_email: EmailStr


@router.post("/me/change-email")
async def request_email_change(
    email_request: EmailChangeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """
    Request an email change for the current user.

    Args:
        email_request: New email address
        request: FastAPI request object
        db: Database session
        user: Current authenticated user

    Returns:
        Success message with new email address

    Raises:
        HTTPException: If validation fails or rate limit exceeded

    Uses NextAuth.js cookie-based authentication.
    """
    email_service = EmailChangeService(db)

    try:
        await email_service.request_email_change(
            user=user,
            new_email=email_request.new_email,
        )

        return {
            "message": "Verification emails sent",
            "new_email": email_request.new_email,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process email change request: {str(e)}",
        ) from e


@router.get("/email-change/verify/{token}")
async def verify_email_change(
    token: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Verify an email change using the verification token.

    Args:
        token: Verification token from email
        db: Database session

    Returns:
        Success message with new email address

    Raises:
        HTTPException: If token is invalid or expired
    """
    email_service = EmailChangeService(db)

    try:
        updated_user = await email_service.verify_email_change(token)

        return {
            "message": "Email changed successfully",
            "email": updated_user.email,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify email change: {str(e)}",
        ) from e


@router.get("/email-change/cancel/{token}")
async def cancel_email_change(
    token: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Cancel an email change using the cancellation token.

    Args:
        token: Cancellation token from notification email
        db: Database session

    Returns:
        Success message

    Raises:
        HTTPException: If token is invalid
    """
    email_service = EmailChangeService(db)

    try:
        success = await email_service.cancel_email_change(token)

        if success:
            return {
                "message": "Email change cancelled successfully",
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to cancel email change",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel email change: {str(e)}",
        ) from e


# ============================================================================
# Account Deletion Endpoint (F092)
# ============================================================================


@router.delete("/me/account", response_model=DeleteAccountResponse)
async def delete_account(
    deletion_request: DeleteAccountRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DeleteAccountResponse:
    """
    Soft delete the current user's account (F092).

    This endpoint performs a soft delete:
    - User status set to 'deleted'
    - Email modified with _delYYMMDD suffix (allows reuse)
    - Password cleared
    - Podcasts cascade to 'deleted' status
    - Episodes cascade to 'deleted' status
    - Schedules disabled
    - Subscriptions removed

    Requires password confirmation and blocks if active Stripe subscription exists.

    Uses NextAuth.js cookie-based authentication.

    Args:
        deletion_request: Contains password for confirmation
        request: FastAPI request object
        db: Database session
        user: Current authenticated user

    Returns:
        DeleteAccountResponse: Success confirmation with timestamp

    Raises:
        HTTPException: 400 if has active subscription
        HTTPException: 403 if password is incorrect
    """
    deletion_service = UserDeletionService(db)

    try:
        result = await deletion_service.soft_delete_user(
            user_id=user.id,
            password=deletion_request.password,
        )

        return DeleteAccountResponse(
            success=result["success"],
            message=result["message"],
            deleted_at=result["deleted_at"],
        )

    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete account: {str(e)}",
        ) from e
