"""User management API routes."""
from fastapi import APIRouter

from app.auth import fastapi_users, current_active_user
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])

# Include user management routes
router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
)
