"""
Unit tests for EmailChangeService.

Tests email change request, verification, and cancellation workflows.
Target: 80%+ coverage.
"""

import pytest
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.email_change_service import EmailChangeService


class TestEmailChangeServiceValidation:
    """Tests for email validation methods."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_change_service.EmailVerificationRateLimiter"):
            with patch("app.services.email_change_service.BrevoEmailService"):
                return EmailChangeService(mock_session)

    def test_validate_email_format_valid(self, service):
        """Test valid email format."""
        assert service._validate_email_format("user@example.com") is True
        assert service._validate_email_format("test.name@domain.org") is True
        assert service._validate_email_format("user+tag@gmail.com") is True

    def test_validate_email_format_invalid(self, service):
        """Test invalid email format."""
        assert service._validate_email_format("invalid") is False
        assert service._validate_email_format("@domain.com") is False
        assert service._validate_email_format("user@") is False
        assert service._validate_email_format("user@domain") is False
        assert service._validate_email_format("") is False


class TestEmailChangeServiceRequest:
    """Tests for email change request creation."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.add = MagicMock()
        return session

    @pytest.fixture
    def mock_user(self):
        """Create a mock user."""
        user = MagicMock(spec=User)
        user.user_id = 1
        user.email = "old@example.com"
        user.is_verified = True
        return user

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch(
            "app.services.email_change_service.EmailVerificationRateLimiter"
        ) as mock_limiter_cls:
            with patch("app.services.email_change_service.BrevoEmailService") as mock_email_cls:
                mock_limiter = AsyncMock()
                mock_limiter.check_email_change_rate_limit = AsyncMock(return_value=True)
                mock_limiter_cls.return_value = mock_limiter

                mock_email = AsyncMock()
                mock_email.send_email_change_verification = AsyncMock(return_value=True)
                mock_email.send_email_change_notification = AsyncMock(return_value=True)
                mock_email_cls.return_value = mock_email

                svc = EmailChangeService(mock_session)
                svc.rate_limiter = mock_limiter
                svc.email_service = mock_email
                return svc

    @pytest.mark.asyncio
    async def test_request_email_change_invalid_format(self, service, mock_user):
        """Test request fails with invalid email format."""
        with pytest.raises(HTTPException) as exc_info:
            await service.request_email_change(mock_user, "invalid-email")
        assert exc_info.value.status_code == 400
        assert "Invalid email format" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_request_email_change_same_email(self, service, mock_user):
        """Test request fails when new email is same as current."""
        with pytest.raises(HTTPException) as exc_info:
            await service.request_email_change(mock_user, "old@example.com")
        assert exc_info.value.status_code == 400
        assert "must be different" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_request_email_change_email_exists(self, service, mock_session, mock_user):
        """Test request fails when email already exists."""
        # Arrange - email already exists
        existing_user = MagicMock()
        existing_user.user_id = 2
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_user
        mock_session.execute.return_value = mock_result

        # Mock SecurityIncident to avoid attribute errors
        with patch("app.services.email_change_service.SecurityIncident") as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Act & Assert
            with pytest.raises(HTTPException) as exc_info:
                await service.request_email_change(mock_user, "existing@example.com")
            assert exc_info.value.status_code == 400
            assert "already in use" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_request_email_change_rate_limit_exceeded(self, service, mock_session, mock_user):
        """Test request fails when rate limit is exceeded."""
        # Arrange - no existing user with that email
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Rate limiter returns False
        service.rate_limiter.check_email_change_rate_limit.return_value = False

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.request_email_change(mock_user, "new@example.com")
        assert exc_info.value.status_code == 429
        assert "rate limit exceeded" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_request_email_change_success(self, service, mock_session, mock_user):
        """Test successful email change request."""
        # Arrange - no existing user, rate limit OK
        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = None

        mock_result_requests = MagicMock()
        mock_result_requests.scalars.return_value.all.return_value = []

        mock_session.execute.side_effect = [mock_result_user, mock_result_requests]

        # Mock the refresh to set values
        async def mock_refresh(obj):
            if hasattr(obj, "request_id"):
                obj.request_id = 1

        mock_session.refresh = mock_refresh

        # Act
        result = await service.request_email_change(mock_user, "new@example.com")

        # Assert
        mock_session.add.assert_called()
        mock_session.commit.assert_called()
        assert mock_user.is_verified is False

    @pytest.mark.asyncio
    async def test_request_email_change_cancels_pending(self, service, mock_session, mock_user):
        """Test that pending requests are cancelled when new request made."""
        # Arrange - existing pending request
        existing_request = MagicMock()
        existing_request.status = "pending"

        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = None

        mock_result_requests = MagicMock()
        mock_result_requests.scalars.return_value.all.return_value = [existing_request]

        mock_session.execute.side_effect = [mock_result_user, mock_result_requests]

        async def mock_refresh(obj):
            if hasattr(obj, "request_id"):
                obj.request_id = 1

        mock_session.refresh = mock_refresh

        # Act
        await service.request_email_change(mock_user, "new@example.com")

        # Assert
        assert existing_request.status == "expired"


class TestEmailChangeServiceVerify:
    """Tests for email change verification."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_change_service.EmailVerificationRateLimiter"):
            with patch("app.services.email_change_service.BrevoEmailService"):
                return EmailChangeService(mock_session)

    @pytest.mark.asyncio
    async def test_verify_email_change_invalid_token(self, service, mock_session):
        """Test verification fails with invalid token."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.verify_email_change("invalid-token")
        assert exc_info.value.status_code == 404
        assert "Invalid verification token" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verify_email_change_not_pending(self, service, mock_session):
        """Test verification fails when request not pending."""
        # Arrange
        request = MagicMock()
        request.status = "verified"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = request
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.verify_email_change("some-token")
        assert exc_info.value.status_code == 400
        assert "verified" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verify_email_change_expired(self, service, mock_session):
        """Test verification fails when token expired."""
        # Arrange
        request = MagicMock()
        request.status = "pending"
        request.expires_at = datetime.now(UTC) - timedelta(hours=1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = request
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.verify_email_change("some-token")
        assert exc_info.value.status_code == 400
        assert "expired" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_verify_email_change_user_not_found(self, service, mock_session):
        """Test verification fails when user not found."""
        # Arrange
        request = MagicMock()
        request.status = "pending"
        request.expires_at = datetime.now(UTC) + timedelta(hours=1)
        request.user_id = 1

        mock_result_request = MagicMock()
        mock_result_request.scalar_one_or_none.return_value = request

        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [mock_result_request, mock_result_user]

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.verify_email_change("some-token")
        assert exc_info.value.status_code == 404
        assert "User not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_verify_email_change_success(self, service, mock_session):
        """Test successful email change verification."""
        # Arrange
        request = MagicMock()
        request.status = "pending"
        request.expires_at = datetime.now(UTC) + timedelta(hours=1)
        request.user_id = 1
        request.new_email = "new@example.com"
        request.old_email = "old@example.com"
        request.request_id = 1

        user = MagicMock(spec=User)
        user.user_id = 1
        user.email = "old@example.com"

        mock_result_request = MagicMock()
        mock_result_request.scalar_one_or_none.return_value = request

        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = user

        mock_session.execute.side_effect = [mock_result_request, mock_result_user]

        async def mock_refresh(obj):
            pass

        mock_session.refresh = mock_refresh

        # Act
        result = await service.verify_email_change("valid-token")

        # Assert
        assert user.email == "new@example.com"
        assert user.is_verified is True
        assert request.status == "verified"
        mock_session.add.assert_called()
        mock_session.commit.assert_called()


class TestEmailChangeServiceCancel:
    """Tests for email change cancellation."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_change_service.EmailVerificationRateLimiter"):
            with patch("app.services.email_change_service.BrevoEmailService"):
                return EmailChangeService(mock_session)

    @pytest.mark.asyncio
    async def test_cancel_email_change_invalid_token(self, service, mock_session):
        """Test cancellation fails with invalid token."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.cancel_email_change("invalid-token")
        assert exc_info.value.status_code == 404
        assert "Invalid cancellation token" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_cancel_email_change_not_pending(self, service, mock_session):
        """Test cancellation fails when request not pending."""
        # Arrange
        request = MagicMock()
        request.status = "verified"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = request
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.cancel_email_change("some-token")
        assert exc_info.value.status_code == 400
        assert "already" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_cancel_email_change_user_not_found(self, service, mock_session):
        """Test cancellation fails when user not found."""
        # Arrange
        request = MagicMock()
        request.status = "pending"
        request.user_id = 1

        mock_result_request = MagicMock()
        mock_result_request.scalar_one_or_none.return_value = request

        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [mock_result_request, mock_result_user]

        # Act & Assert
        with pytest.raises(HTTPException) as exc_info:
            await service.cancel_email_change("some-token")
        assert exc_info.value.status_code == 404
        assert "User not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_cancel_email_change_success(self, service, mock_session):
        """Test successful email change cancellation."""
        # Arrange
        request = MagicMock()
        request.status = "pending"
        request.user_id = 1
        request.old_email = "old@example.com"
        request.new_email = "new@example.com"
        request.request_id = 1

        user = MagicMock()
        user.user_id = 1

        mock_result_request = MagicMock()
        mock_result_request.scalar_one_or_none.return_value = request

        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = user

        mock_session.execute.side_effect = [mock_result_request, mock_result_user]

        # Mock SecurityIncident to avoid attribute errors
        with patch("app.services.email_change_service.SecurityIncident") as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Act
            result = await service.cancel_email_change("valid-token")

            # Assert
            assert result is True
            assert request.status == "cancelled"
            assert user.is_verified is True
            mock_session.add.assert_called()
            mock_session.commit.assert_called()
