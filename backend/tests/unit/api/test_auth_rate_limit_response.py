"""
Unit tests for auth endpoint response types with slowapi rate limiting.

Validates that all rate-limited auth endpoints return starlette Response objects
(not Pydantic models), which is required by slowapi's @limiter.limit() decorator.

Bug reference: slowapi middleware crashes with
'parameter response must be an instance of starlette.responses.Response'
when endpoints decorated with @limiter.limit() return Pydantic models instead
of Response objects.
"""

import uuid

import pytest
from starlette.responses import Response
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.user import UserCreate


class TestAuthEndpointResponseTypes:
    """Verify rate-limited auth endpoints return Response objects, not Pydantic models."""

    @pytest.fixture
    def mock_db_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.refresh = AsyncMock()

        # Mock the result for existing user check (no existing user)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        session.execute.return_value = mock_result

        return session

    @pytest.fixture
    def mock_request(self):
        """Create a mock request object."""
        request = MagicMock()
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.headers = {"user-agent": "test-agent"}
        return request

    @pytest.fixture
    def mock_new_user(self):
        """Create a mock User object returned after registration."""
        from datetime import datetime, timezone

        user = MagicMock()
        user.id = 1
        user.email = "newuser@example.com"
        user.first_name = None
        user.last_name = None
        user.role = "user"
        user.is_active = True
        user.is_verified = False
        user.is_superuser = False
        user.timezone = "UTC"
        user.country = None
        user.preferred_language = "en"
        user.full_name = "newuser"
        user.created_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        user.updated_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        return user

    @pytest.mark.asyncio
    async def test_register_returns_response_not_pydantic(
        self, mock_db_session, mock_request, mock_new_user
    ):
        """
        Register endpoint must return a starlette Response object.

        slowapi's @limiter.limit() decorator requires the wrapped function
        to return a Response so it can set rate-limit headers. Returning a
        Pydantic model causes: 'parameter response must be an instance of
        starlette.responses.Response'.
        """
        from app.api.routes.auth import register

        # Access the unwrapped function to bypass rate limiter decorator
        unwrapped_register = register.__wrapped__

        user_data = UserCreate(email="newuser@example.com", password="SecurePass123!")

        # Mock refresh to set user attributes
        async def mock_refresh(obj):
            obj.id = mock_new_user.id
            obj.email = mock_new_user.email
            obj.first_name = mock_new_user.first_name
            obj.last_name = mock_new_user.last_name
            obj.role = mock_new_user.role
            obj.is_active = mock_new_user.is_active
            obj.is_verified = mock_new_user.is_verified
            obj.is_superuser = mock_new_user.is_superuser
            obj.timezone = mock_new_user.timezone
            obj.country = mock_new_user.country
            obj.preferred_language = mock_new_user.preferred_language
            obj.created_date = mock_new_user.created_date
            obj.updated_date = mock_new_user.updated_date

        mock_db_session.refresh = mock_refresh

        with patch("app.api.routes.auth.BrevoEmailService") as mock_email_cls:
            mock_email_service = AsyncMock()
            mock_email_service.send_verification_email = AsyncMock(return_value=True)
            mock_email_cls.return_value = mock_email_service

            with patch("app.auth.password.hash_password", return_value="hashed"):
                result = await unwrapped_register(mock_request, user_data, mock_db_session)

        assert isinstance(result, Response), (
            f"register() must return a starlette Response, got {type(result).__name__}. "
            "slowapi's @limiter.limit() requires Response objects to set rate-limit headers."
        )

    @pytest.mark.asyncio
    async def test_forgot_password_returns_response_not_pydantic(
        self, mock_db_session, mock_request
    ):
        """forgot_password endpoint must return a starlette Response object."""
        from app.api.routes.auth import forgot_password
        from app.schemas.password_reset import ForgotPasswordRequest

        unwrapped = forgot_password.__wrapped__

        request_data = ForgotPasswordRequest(email="anyone@example.com")

        result = await unwrapped(mock_request, request_data, mock_db_session)

        assert isinstance(result, Response), (
            f"forgot_password() must return a starlette Response, got {type(result).__name__}. "
            "slowapi's @limiter.limit() requires Response objects to set rate-limit headers."
        )

    @pytest.mark.asyncio
    async def test_reset_password_returns_response_not_pydantic(
        self, mock_db_session, mock_request
    ):
        """reset_password endpoint must return a starlette Response object."""
        from app.api.routes.auth import reset_password
        from app.schemas.password_reset import ResetPasswordRequest

        unwrapped = reset_password.__wrapped__

        # Use a valid UUID token (32+ chars)
        valid_token = str(uuid.uuid4())
        request_data = ResetPasswordRequest(token=valid_token, new_password="NewSecurePass123!")

        with patch(
            "app.services.password_reset_service.PasswordResetService.reset_password",
            new_callable=AsyncMock,
        ):
            result = await unwrapped(mock_request, request_data, mock_db_session)

        assert isinstance(result, Response), (
            f"reset_password() must return a starlette Response, got {type(result).__name__}. "
            "slowapi's @limiter.limit() requires Response objects to set rate-limit headers."
        )

    @pytest.mark.asyncio
    async def test_google_oauth_returns_response_not_pydantic(
        self, mock_db_session, mock_request, mock_new_user
    ):
        """google_oauth_callback endpoint must return a starlette Response object."""
        from app.api.routes.auth import google_oauth_callback
        from app.schemas.password_reset import GoogleOAuthRequest

        unwrapped = google_oauth_callback.__wrapped__

        request_data = GoogleOAuthRequest(
            email="oauth@example.com",
            name="OAuth User",
            sub="google-sub-id-12345",
        )

        # Mock: user found by google_id
        mock_user = mock_new_user
        mock_user.google_id = "google-sub-id-12345"
        mock_user.is_superuser = False
        mock_user.role = "user"

        # First execute returns user by google_id, second returns subscription
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = mock_user
        mock_sub_result = MagicMock()
        mock_sub_result.scalar_one_or_none.return_value = None  # No subscription
        mock_db_session.execute = AsyncMock(side_effect=[mock_user_result, mock_sub_result])

        with patch("app.auth.jwt_manager.JWTManager") as mock_jwt_cls:
            mock_jwt = MagicMock()
            mock_jwt.create_access_token.return_value = "mock-access-token"
            mock_jwt_cls.return_value = mock_jwt

            result = await unwrapped(mock_request, request_data, mock_db_session)

        assert isinstance(result, Response), (
            f"google_oauth_callback() must return a starlette Response, got {type(result).__name__}. "
            "slowapi's @limiter.limit() requires Response objects to set rate-limit headers."
        )

    @pytest.mark.asyncio
    async def test_login_returns_response_not_pydantic(self, mock_db_session, mock_request):
        """login_for_nextauth endpoint must return a starlette Response (already correct)."""
        from app.api.routes.auth import login_for_nextauth

        unwrapped = login_for_nextauth.__wrapped__

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.email = "test@example.com"
        mock_user.role = "user"
        mock_user.is_superuser = False
        mock_user.is_verified = True
        mock_user.is_active = True
        mock_user.hashed_password = "hashed"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        with (
            patch("app.auth.password.verify_password", return_value=True),
            patch("app.auth.jwt_manager.JWTManager") as mock_jwt_cls,
            patch.object(
                __import__("app.services.login_attempt_service", fromlist=["LoginAttemptService"]),
                "LoginAttemptService",
            ) as mock_login_svc,
        ):
            mock_jwt = MagicMock()
            mock_jwt.create_access_token.return_value = "mock-token"
            mock_jwt_cls.return_value = mock_jwt

            mock_lockout = MagicMock()
            mock_lockout.is_locked = False
            mock_login_svc.is_locked_out.return_value = mock_lockout
            mock_login_svc.clear_attempts = MagicMock()

            result = await unwrapped(mock_request, "test@example.com", "password", mock_db_session)

        assert isinstance(result, Response), (
            f"login_for_nextauth() must return a starlette Response, got {type(result).__name__}."
        )
