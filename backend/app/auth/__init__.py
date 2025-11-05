"""Authentication and authorization module."""
from fastapi_users import FastAPIUsers

from app.models.user import User
from app.auth.backend import auth_backend
from app.auth.dependencies import get_user_manager

# FastAPI-Users instance
fastapi_users = FastAPIUsers[User, int](
    get_user_manager,
    [auth_backend]
)

# Current user dependencies
current_active_user = fastapi_users.current_user(active=True)
current_verified_user = fastapi_users.current_user(active=True, verified=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)

__all__ = [
    "fastapi_users",
    "auth_backend",
    "current_active_user",
    "current_verified_user",
    "current_superuser"
]
