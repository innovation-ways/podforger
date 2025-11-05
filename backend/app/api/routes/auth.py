"""Authentication API routes."""
from fastapi import APIRouter

from app.auth import fastapi_users, auth_backend
from app.schemas.user import UserRead, UserCreate, UserUpdate

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Include FastAPI-Users authentication routes
router.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/jwt"
)

# Include registration routes
router.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
)

# Include verification routes
router.include_router(
    fastapi_users.get_verify_router(UserRead),
)

# Include password reset routes
router.include_router(
    fastapi_users.get_reset_password_router(),
)
