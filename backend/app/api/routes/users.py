"""User management API routes."""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import datetime
from io import BytesIO
from PIL import Image

from app.auth import fastapi_users, current_active_user
from app.schemas.user import UserRead, UserUpdate, UserPreferencesRead, AvatarUploadResponse, AvatarInfoResponse
from app.models.user import User
from app.models.user_preference import UserPreference
from app.core.database import get_db
from app.services.email_change_service import EmailChangeService
from pydantic import BaseModel, EmailStr

router = APIRouter(prefix="/users", tags=["Users"])


# ============================================================================
# Custom Endpoints with Preferences Support
# ============================================================================
# NOTE: These must be defined BEFORE including FastAPI-Users routes
# to override the default /users/me endpoint

@router.get("/me", response_model=UserRead)
async def get_current_user_with_preferences(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user with preferences included.

    This endpoint overrides the FastAPI-Users default /users/me
    to include user preferences in the response.
    """
    # Load user with preferences relationship
    stmt = (
        select(User)
        .options(selectinload(User.preferences))
        .where(User.id == user.id)
    )
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return user_with_prefs


@router.get("/me/profile", response_model=UserRead)
async def get_user_profile(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user profile with all details and preferences.

    This endpoint is used by the settings page to fetch complete user data.
    """
    # Load user with preferences relationship
    stmt = (
        select(User)
        .options(selectinload(User.preferences))
        .where(User.id == user.id)
    )
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return user_with_prefs


@router.patch("/me/profile", response_model=UserRead)
async def update_user_profile(
    updates: UserUpdate,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user profile.

    This endpoint is used by the settings page to update user information.
    """
    # Update only provided fields
    update_data = updates.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if hasattr(user, field):
            setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    # Load user with preferences relationship
    stmt = (
        select(User)
        .options(selectinload(User.preferences))
        .where(User.id == user.id)
    )
    result = await db.execute(stmt)
    user_with_prefs = result.scalar_one()

    return user_with_prefs


class UserPreferencesUpdate(BaseModel):
    """Schema for updating user preferences."""
    theme: str | None = None
    email_on_episode_complete: bool | None = None
    email_on_episode_error: bool | None = None
    email_on_podcast_invite: bool | None = None
    email_weekly_digest: bool | None = None
    email_marketing: bool | None = None


@router.get("/me/preferences", response_model=UserPreferencesRead)
async def get_user_preferences(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's preferences."""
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

    return preferences


@router.patch("/me/preferences", response_model=UserPreferencesRead)
async def update_user_preferences(
    updates: UserPreferencesUpdate,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user's preferences."""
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

    return preferences


@router.get("/me/activity")
async def get_user_activity(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's activity statistics.

    Returns basic activity metrics for the authenticated user.
    """
    from sqlalchemy import select, func
    from app.models.podcast import Podcast
    from app.models.episode import Episode

    # Get podcast count
    podcast_count_stmt = select(func.count(Podcast.podcast_id)).where(Podcast.user_id == user.id)
    podcast_count = await db.scalar(podcast_count_stmt) or 0

    # Get episode count across all user's podcasts
    episode_count_stmt = (
        select(func.count(Episode.episode_id))
        .select_from(Episode)
        .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
        .where(Podcast.user_id == user.id)
    )
    episode_count = await db.scalar(episode_count_stmt) or 0

    return {
        "user_id": str(user.id),
        "podcast_count": podcast_count,
        "episode_count": episode_count,
        "account_created": user.created_at.isoformat() if hasattr(user, 'created_at') and user.created_at else None,
    }


# ============================================================================
# User Schedules Endpoint (DD-F060)
# ============================================================================

from app.schemas.scheduled_task import UserScheduleListResponse, UserScheduleWithPodcastResponse


@router.get("/me/schedules", response_model=UserScheduleListResponse)
async def get_user_schedules(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all schedules across all user's podcasts (DD-F060).

    This endpoint eliminates the N+1 query pattern by returning all schedules
    for all podcasts owned by the user in a single efficient query.

    Returns schedules with associated podcast info (title, cover URL).
    """
    from sqlalchemy import select
    from app.models.podcast import Podcast
    from app.models.scheduled_task import ScheduledTask
    from app.models.associations import UserPodcast

    # Get all podcast IDs owned by user
    owned_podcasts_stmt = (
        select(UserPodcast.podcast_id)
        .where(
            UserPodcast.user_id == user.id,
            UserPodcast.role == "owner"
        )
    )
    owned_result = await db.execute(owned_podcasts_stmt)
    owned_podcast_ids = [row[0] for row in owned_result.fetchall()]

    if not owned_podcast_ids:
        return UserScheduleListResponse(schedules=[], total=0)

    # Get all episode_generation schedules for user's podcasts
    # Schedules store podcast_id in payload_template JSON
    # We need to filter by payload_template->>'podcast_id' IN (owned_podcast_ids)
    from sqlalchemy import cast, String
    from sqlalchemy.dialects.postgresql import JSONB

    schedules_stmt = (
        select(ScheduledTask)
        .where(
            ScheduledTask.task_type == "episode_generation",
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
        podcast_ids = list(set(pid for _, pid in user_schedules))
        podcasts_stmt = (
            select(Podcast)
            .where(Podcast.podcast_id.in_(podcast_ids))
        )
        podcasts_result = await db.execute(podcasts_stmt)
        for podcast in podcasts_result.scalars().all():
            podcast_info[podcast.podcast_id] = {
                "title": podcast.title,
                # Generate cover URL dynamically - cover_image is binary, URL is dynamic endpoint
                "cover_url": f"/api/v1/podcasts/{podcast.podcast_id}/cover" if podcast.cover_image else None,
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
                created_date=schedule.created_date,
                pause_reason=schedule.pause_reason,
                last_error_message=schedule.last_error_message,
                consecutive_failures=schedule.consecutive_failures or 0,
                user_timezone=schedule.user_timezone,
                podcast_id=podcast_id,
                podcast_title=podcast["title"],
                podcast_cover_url=podcast["cover_url"],
            )
        )

    return UserScheduleListResponse(
        schedules=response_schedules,
        total=len(response_schedules)
    )


# ============================================================================
# Avatar Management Endpoints
# ============================================================================

@router.post("/me/avatar", response_model=AvatarUploadResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload user avatar image.

    Accepts image files (JPEG, PNG, WebP, GIF) up to 5MB.
    Resizes to 512x512 pixels automatically.
    """
    # Validate file type
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File must be an image")

    # Validate file size (5MB max)
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be less than 5MB")

    try:
        # Open and resize image
        image = Image.open(BytesIO(contents))

        # Convert RGBA to RGB if necessary (for JPEG compatibility)
        if image.mode in ('RGBA', 'LA', 'P'):
            # Create white background
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
            image = background

        # Resize to 512x512 (high quality)
        image = image.resize((512, 512), Image.Resampling.LANCZOS)

        # Save to bytes
        output = BytesIO()
        image.save(output, format='JPEG', quality=90, optimize=True)
        avatar_bytes = output.getvalue()

        # Update user avatar in database
        user.avatar_data = avatar_bytes
        user.avatar_mime_type = 'image/jpeg'
        user.avatar_updated_date = datetime.utcnow()

        await db.commit()
        await db.refresh(user)

        return AvatarUploadResponse(
            success=True,
            message="Avatar uploaded successfully",
            has_avatar=True,
            avatar_updated_date=user.avatar_updated_date
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to process image: {str(e)}")


@router.get("/me/avatar")
async def get_avatar(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user avatar image.

    Returns the avatar image with appropriate MIME type.
    Returns 404 if user has no avatar.
    """
    # Load user with avatar data
    stmt = select(User).where(User.id == user.id)
    result = await db.execute(stmt)
    user_with_avatar = result.scalar_one()

    if not user_with_avatar.avatar_data:
        raise HTTPException(status_code=404, detail="User has no avatar")

    return Response(
        content=user_with_avatar.avatar_data,
        media_type=user_with_avatar.avatar_mime_type or 'image/jpeg',
        headers={
            'Cache-Control': 'public, max-age=3600',
            'Last-Modified': user_with_avatar.avatar_updated_date.strftime('%a, %d %b %Y %H:%M:%S GMT') if user_with_avatar.avatar_updated_date else ''
        }
    )


@router.get("/me/avatar/info", response_model=AvatarInfoResponse)
async def get_avatar_info(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get avatar metadata without downloading the image.

    Returns has_avatar, avatar_url, and last updated timestamp.
    """
    # Load user
    stmt = select(User).where(User.id == user.id)
    result = await db.execute(stmt)
    user_data = result.scalar_one()

    return AvatarInfoResponse(
        has_avatar=user_data.has_avatar,
        avatar_url=f"/api/v1/users/me/avatar" if user_data.has_avatar else None,
        avatar_updated_date=user_data.avatar_updated_date
    )


@router.delete("/me/avatar")
async def delete_avatar(
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete user avatar.

    Removes the avatar image from the database.
    """
    if not user.avatar_data:
        raise HTTPException(status_code=404, detail="User has no avatar to delete")

    user.avatar_data = None
    user.avatar_mime_type = None
    user.avatar_updated_date = None

    await db.commit()

    return {
        "success": True,
        "message": "Avatar deleted successfully"
    }


# ============================================================================
# Email Change Endpoints
# ============================================================================

class EmailChangeRequest(BaseModel):
    """Schema for requesting email change."""
    new_email: EmailStr


@router.post("/me/change-email")
async def request_email_change(
    request: EmailChangeRequest,
    user: User = Depends(current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Request an email change for the current user.

    Args:
        request: New email address
        user: Current authenticated user
        db: Database session

    Returns:
        Success message with new email address

    Raises:
        HTTPException: If validation fails or rate limit exceeded
    """
    email_service = EmailChangeService(db)

    try:
        email_request = await email_service.request_email_change(
            user=user,
            new_email=request.new_email,
        )

        return {
            "message": "Verification emails sent",
            "new_email": request.new_email,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process email change request: {str(e)}",
        )


@router.get("/email-change/verify/{token}")
async def verify_email_change(
    token: str,
    db: AsyncSession = Depends(get_db),
):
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
        )


@router.get("/email-change/cancel/{token}")
async def cancel_email_change(
    token: str,
    db: AsyncSession = Depends(get_db),
):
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
        )


# ============================================================================
# FastAPI-Users Default Routes
# ============================================================================
# Include remaining FastAPI-Users routes (except /me which we overrode above)
router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
)
