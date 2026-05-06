"""JWT token generation and verification.

Handles access and refresh token creation with expiration.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, cast

from jose import JWTError, jwt

from app.core.config import settings


class JWTManager:
    """Manages JWT token generation and verification."""

    ALGORITHM = "HS256"
    # Access token TTL matches NextAuth session lifetime (30 days)
    # This prevents token expiry while user session is still valid
    ACCESS_TOKEN_EXPIRE_DAYS = 30
    REFRESH_TOKEN_EXPIRE_DAYS = 30  # 30 days

    def __init__(self) -> None:
        """Initialize JWT manager with secret key from settings."""
        self.secret_key = settings.secret_key

    def create_access_token(self, user_id: int) -> str:
        """
        Create JWT access token for user.

        Args:
            user_id: User ID to encode in token

        Returns:
            JWT token string

        Example:
            >>> jwt_manager = JWTManager()
            >>> token = jwt_manager.create_access_token(user_id=123)
            >>> len(token) > 0
            True
        """
        expires_delta = timedelta(days=self.ACCESS_TOKEN_EXPIRE_DAYS)
        return self._create_token(user_id=user_id, expires_delta=expires_delta)

    def create_refresh_token(self, user_id: int) -> str:
        """
        Create JWT refresh token for user.

        Args:
            user_id: User ID to encode in token

        Returns:
            JWT token string with longer expiration

        Example:
            >>> jwt_manager = JWTManager()
            >>> token = jwt_manager.create_refresh_token(user_id=123)
            >>> len(token) > 0
            True
        """
        expires_delta = timedelta(days=self.REFRESH_TOKEN_EXPIRE_DAYS)
        return self._create_token(user_id=user_id, expires_delta=expires_delta)

    def _create_token(self, user_id: int, expires_delta: timedelta) -> str:
        """
        Create JWT token with expiration.

        Args:
            user_id: User ID to encode
            expires_delta: Time until expiration

        Returns:
            Encoded JWT token
        """
        now = datetime.now(UTC)
        expire = now + expires_delta

        payload = {"sub": str(user_id), "exp": expire, "iat": now}

        token = jwt.encode(payload, self.secret_key, algorithm=self.ALGORITHM)
        return cast(str, token)

    def verify_token(self, token: str) -> dict[str, Any]:
        """
        Verify and decode JWT token.

        Args:
            token: JWT token string

        Returns:
            Decoded token payload

        Raises:
            JWTError: If token is invalid or expired

        Example:
            >>> jwt_manager = JWTManager()
            >>> token = jwt_manager.create_access_token(user_id=123)
            >>> payload = jwt_manager.verify_token(token)
            >>> payload["sub"] == "123"
            True
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.ALGORITHM])
            return cast(dict[str, Any], payload)
        except JWTError as e:
            raise JWTError(f"Invalid token: {str(e)}") from e
