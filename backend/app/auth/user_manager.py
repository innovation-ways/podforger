"""FastAPI-Users User Manager implementation."""
from typing import Optional
from datetime import datetime
from fastapi import Request
from fastapi_users import BaseUserManager, IntegerIDMixin
from fastapi_users.password import PasswordHelper
import structlog

from app.models.user import User
from app.models.user_preference import UserPreference
from app.core.config import settings
from app.auth.password import pwd_context

logger = structlog.get_logger(__name__)


class UserManager(IntegerIDMixin, BaseUserManager[User, int]):
    """
    User manager for FastAPI-Users.

    Handles user lifecycle events and password resets.
    Uses bcrypt for password hashing (configured via pwd_context).
    """

    reset_password_token_secret = settings.SECRET_KEY
    verification_token_secret = settings.SECRET_KEY

    # Override password helper to use our bcrypt context
    def __init__(self, user_db):
        super().__init__(user_db)
        self.password_helper = PasswordHelper(pwd_context)

    async def on_after_register(
        self, user: User, request: Optional[Request] = None
    ) -> None:
        """
        Called after successful user registration.

        Creates default user preferences and logs the event.
        Idempotent - checks if preferences already exist.

        Args:
            user: Newly registered user
            request: HTTP request (if available)
        """
        from sqlalchemy import select
        from app.models.user_preference import UserPreference as UserPreferenceModel

        # Check if preferences already exist (idempotent)
        stmt = select(UserPreferenceModel).where(UserPreferenceModel.user_id == user.id)
        result = await self.user_db.session.execute(stmt)
        existing_preferences = result.scalar_one_or_none()

        if not existing_preferences:
            # Create default user preferences only if they don't exist
            preferences = UserPreference(
                user_id=user.id,
                theme="system",
                email_on_episode_complete=True,
                email_on_episode_error=True,
                email_on_podcast_invite=True,
                email_weekly_digest=False,
                email_marketing=False,
            )
            self.user_db.session.add(preferences)
            await self.user_db.session.commit()

            # Refresh user to load the preferences relationship
            await self.user_db.session.refresh(user, ["preferences"])

        logger.info(
            "user_registered",
            user_id=user.user_id,
            email=user.email
        )

    async def on_after_login(
        self,
        user: User,
        request: Optional[Request] = None,
        response = None
    ) -> None:
        """
        Called after successful login.

        Updates last_login timestamp and logs the event.

        Args:
            user: Logged in user
            request: HTTP request (if available)
            response: HTTP response (if available)
        """
        # Update last_login timestamp
        await self.user_db.update(user, {"last_login": datetime.utcnow()})

        logger.info(
            "user_login_success",
            user_id=user.user_id,
            email=user.email
        )

    async def on_after_forgot_password(
        self, user: User, token: str, request: Optional[Request] = None
    ) -> None:
        """
        Called after password reset is requested.

        Args:
            user: User requesting password reset
            token: Reset token
            request: HTTP request (if available)
        """
        logger.info(
            "password_reset_requested",
            user_id=user.user_id,
            email=user.email
        )
        # TODO: Send email with reset token
        # In production, integrate with email service

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ) -> None:
        """
        Called after email verification is requested.

        Args:
            user: User requesting verification
            token: Verification token
            request: HTTP request (if available)
        """
        logger.info(
            "email_verification_requested",
            user_id=user.user_id,
            email=user.email
        )
        # TODO: Send email with verification token
        # In production, integrate with email service

    async def on_after_reset_password(
        self, user: User, request: Optional[Request] = None
    ) -> None:
        """
        Called after successful password reset.

        Args:
            user: User whose password was reset
            request: HTTP request (if available)
        """
        logger.info(
            "password_reset_completed",
            user_id=user.user_id,
            email=user.email
        )

    async def forgot_password(
        self, user: User, request: Optional[Request] = None
    ) -> str:
        """
        Generate a password reset token for a user.

        Overrides base class to return the token (base class returns None).
        This allows tests and other code to access the generated token.

        Args:
            user: User requesting password reset
            request: HTTP request (if available)

        Returns:
            str: JWT reset token
        """
        # Generate token using parent class token generation
        from fastapi_users.jwt import generate_jwt
        from datetime import timedelta

        token_data = {
            "sub": str(user.id),
            "password_fgpt": self.password_helper.hash(user.hashed_password),
            "aud": self.reset_password_token_audience,
        }

        token = generate_jwt(
            token_data,
            self.reset_password_token_secret,
            self.reset_password_token_lifetime_seconds,
        )

        # Call the after hook
        await self.on_after_forgot_password(user, token, request)

        return token

    async def authenticate(self, credentials) -> Optional[User]:
        """
        Authenticate user with username (email) and password.

        Args:
            credentials: Dictionary with 'username' and 'password' keys or OAuth2PasswordRequestForm

        Returns:
            User object if authentication successful, None otherwise
        """
        try:
            # Handle both dict and OAuth2PasswordRequestForm
            if hasattr(credentials, "username"):
                # OAuth2PasswordRequestForm or similar object
                username = credentials.username
                password = credentials.password
            else:
                # Dictionary
                username = credentials.get("username")
                password = credentials.get("password")

            if not username or not password:
                return None

            # Get user by email (case-insensitive)
            user = await self.get_by_email(username)
            if not user:
                # User doesn't exist
                return None

            # Verify password
            verified, updated_password_hash = self.password_helper.verify_and_update(
                password, user.hashed_password
            )
            if not verified:
                # Wrong password
                return None

            # Update password hash if needed (e.g., bcrypt rounds changed)
            if updated_password_hash is not None:
                await self.user_db.update(user, {"hashed_password": updated_password_hash})

            # Check if user is active
            if not user.is_active:
                # Inactive users cannot authenticate
                return None

            return user

        except Exception as e:
            logger.error("authentication_failed", error=str(e))
            return None
