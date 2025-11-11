"""User management API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.auth import fastapi_users, current_active_user
from app.schemas.user import UserRead, UserUpdate, UserPreferencesRead
from app.models.user import User
from app.models.user_preference import UserPreference
from app.core.database import get_db
from pydantic import BaseModel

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


# ============================================================================
# FastAPI-Users Default Routes
# ============================================================================
# Include remaining FastAPI-Users routes (except /me which we overrode above)
router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
)
