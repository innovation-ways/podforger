"""FastAPI-Users authentication backend configuration."""
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy
)
from app.core.config import settings


def get_jwt_strategy() -> JWTStrategy:
    """
    Create JWT authentication strategy.

    Returns:
        JWT strategy with 1-hour lifetime
    """
    return JWTStrategy(
        secret=settings.SECRET_KEY,
        lifetime_seconds=3600,  # 1 hour
        algorithm=settings.JWT_ALGORITHM
    )


# Bearer token transport (Authorization: Bearer <token>)
bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")

# JWT authentication backend
auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy
)
