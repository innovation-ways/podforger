"""
Password Reset Service.

Handles secure password reset token generation, validation, and password updates.
Part of F070: NextAuth.js Migration.

Security Features:
- Tokens are single-use (invalidated after first use)
- Tokens expire after 1 hour
- Tokens are cryptographically secure (32 bytes, URL-safe base64)
"""

import secrets
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset_token import PasswordResetToken
from app.models.user import User


def generate_reset_token() -> str:
    """
    Generate a cryptographically secure URL-safe reset token.

    Returns:
        str: 43-character URL-safe base64 token (32 bytes of entropy)
    """
    return secrets.token_urlsafe(32)


def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        str: Bcrypt hashed password
    """
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    return pwd_context.hash(password)


class PasswordResetService:
    """
    Service for managing password reset tokens and password updates.

    Handles the complete password reset flow:
    1. Generate and store reset token
    2. Validate token (unused, unexpired)
    3. Reset password and invalidate token
    4. Clean up expired tokens
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize service with database session.

        Args:
            db: Async SQLAlchemy database session
        """
        self.db = db

    async def create_reset_token(
        self,
        user_id: int,
        expires_in_hours: int = 1
    ) -> PasswordResetToken:
        """
        Create a new password reset token for a user.

        Args:
            user_id: ID of the user requesting password reset
            expires_in_hours: Token validity period (default: 1 hour)

        Returns:
            PasswordResetToken: The created token object
        """
        token = PasswordResetToken(
            user_id=user_id,
            token=generate_reset_token(),
            expires_at=datetime.now(UTC) + timedelta(hours=expires_in_hours),
            used_at=None
        )

        self.db.add(token)
        await self.db.commit()
        await self.db.refresh(token)

        return token

    async def validate_reset_token(self, token: str) -> PasswordResetToken:
        """
        Validate a password reset token.

        Args:
            token: The token string to validate

        Returns:
            PasswordResetToken: The valid token object

        Raises:
            HTTPException: 400 if token is invalid, expired, or already used
        """
        # Find token in database
        result = await self.db.execute(
            select(PasswordResetToken).where(PasswordResetToken.token == token)
        )
        db_token = result.scalar_one_or_none()

        # Token not found
        if db_token is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset token"
            )

        # Token already used
        if db_token.used_at is not None:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset token"
            )

        # Token expired
        if datetime.now(UTC) > db_token.expires_at:
            raise HTTPException(
                status_code=400,
                detail="Reset token has expired. Please request a new one."
            )

        return db_token

    async def mark_token_as_used(self, token: PasswordResetToken) -> None:
        """
        Mark a token as used (single-use enforcement).

        Args:
            token: The token object to mark as used
        """
        token.used_at = datetime.now(UTC)
        await self.db.commit()

    async def get_user_by_id(self, user_id: int) -> User | None:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User object or None if not found
        """
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def reset_password(self, token: str, new_password: str) -> None:
        """
        Reset user's password using a valid reset token.

        This method:
        1. Validates the token
        2. Fetches the associated user
        3. Updates the password hash
        4. Marks the token as used

        Args:
            token: Password reset token string
            new_password: New plain text password

        Raises:
            HTTPException: 400 if token is invalid or user not found
        """
        # Validate token
        db_token = await self.validate_reset_token(token)

        # Get user
        user = await self.get_user_by_id(db_token.user_id)
        if user is None:
            raise HTTPException(
                status_code=400,
                detail="User not found"
            )

        # Update password
        user.hashed_password = get_password_hash(new_password)

        # Mark token as used
        await self.mark_token_as_used(db_token)

        await self.db.commit()

    async def cleanup_expired_tokens(self) -> int:
        """
        Delete all expired password reset tokens.

        Should be called periodically (e.g., daily) to clean up the database.

        Returns:
            int: Number of tokens deleted
        """
        result = await self.db.execute(
            delete(PasswordResetToken).where(
                PasswordResetToken.expires_at < datetime.now(UTC)
            )
        )
        await self.db.commit()
        return result.rowcount
