"""
Unit tests for EmailVerificationRateLimiter.

Tests rate limiting for email verification and email change requests.
Target: 80%+ coverage.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.email_verification_rate_limiter import EmailVerificationRateLimiter


class TestEmailVerificationRateLimiterVerification:
    """Tests for email verification rate limiting."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_verification_rate_limiter.ConfigService") as mock_config_cls:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(return_value=5)
            mock_config_cls.return_value = mock_config

            svc = EmailVerificationRateLimiter(mock_session)
            svc.config_service = mock_config
            return svc

    @pytest.mark.asyncio
    async def test_check_verification_rate_limit_under_limit(self, service, mock_session):
        """Test rate limit check when under limit."""
        # Arrange - 3 attempts, limit is 5
        mock_result = MagicMock()
        mock_result.scalar.return_value = 3
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_verification_rate_limit(user_id=1)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_check_verification_rate_limit_at_limit(self, service, mock_session):
        """Test rate limit check when at limit."""
        # Arrange - 5 attempts, limit is 5
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5
        mock_session.execute.return_value = mock_result

        # Mock SecurityIncident to avoid attribute errors
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Act
            result = await service.check_verification_rate_limit(user_id=1)

            # Assert
            assert result is False
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_check_verification_rate_limit_over_limit(self, service, mock_session):
        """Test rate limit check when over limit."""
        # Arrange - 10 attempts, limit is 5
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result

        # Mock SecurityIncident to avoid attribute errors
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Act
            result = await service.check_verification_rate_limit(user_id=1)

            # Assert
            assert result is False
            mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_check_verification_rate_limit_zero_attempts(self, service, mock_session):
        """Test rate limit check with zero attempts."""
        # Arrange - 0 attempts
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_verification_rate_limit(user_id=1)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_check_verification_rate_limit_null_result(self, service, mock_session):
        """Test rate limit check with null result (no records)."""
        # Arrange - None returned (no events)
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_verification_rate_limit(user_id=1)

        # Assert
        assert result is True


class TestEmailVerificationRateLimiterEmailChange:
    """Tests for email change rate limiting."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_verification_rate_limiter.ConfigService") as mock_config_cls:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(return_value=3)
            mock_config_cls.return_value = mock_config

            svc = EmailVerificationRateLimiter(mock_session)
            svc.config_service = mock_config
            return svc

    @pytest.mark.asyncio
    async def test_check_email_change_rate_limit_under_limit(self, service, mock_session):
        """Test email change rate limit when under limit."""
        # Arrange - 1 request, limit is 3
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_email_change_rate_limit(user_id=1)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_check_email_change_rate_limit_at_limit(self, service, mock_session):
        """Test email change rate limit when at limit."""
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Arrange - 3 requests, limit is 3
            mock_result = MagicMock()
            mock_result.scalar.return_value = 3
            mock_session.execute.return_value = mock_result

            # Act
            result = await service.check_email_change_rate_limit(user_id=1)

            # Assert
            assert result is False
            mock_session.add.assert_called_once()
            mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_check_email_change_rate_limit_over_limit(self, service, mock_session):
        """Test email change rate limit when over limit."""
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident_cls.return_value = mock_incident

            # Arrange - 5 requests, limit is 3
            mock_result = MagicMock()
            mock_result.scalar.return_value = 5
            mock_session.execute.return_value = mock_result

            # Act
            result = await service.check_email_change_rate_limit(user_id=1)

            # Assert
            assert result is False

    @pytest.mark.asyncio
    async def test_check_email_change_rate_limit_zero_requests(self, service, mock_session):
        """Test email change rate limit with zero requests."""
        # Arrange - 0 requests
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_email_change_rate_limit(user_id=1)

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_check_email_change_rate_limit_null_result(self, service, mock_session):
        """Test email change rate limit with null result (no records)."""
        # Arrange - None returned (no requests)
        mock_result = MagicMock()
        mock_result.scalar.return_value = None
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.check_email_change_rate_limit(user_id=1)

        # Assert
        assert result is True


class TestEmailVerificationRateLimiterConfig:
    """Tests for config service integration."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.mark.asyncio
    async def test_uses_config_service_for_verification_limit(self, mock_session):
        """Test that verification limit is fetched from config service."""
        with patch("app.services.email_verification_rate_limiter.ConfigService") as mock_config_cls:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(return_value=10)
            mock_config_cls.return_value = mock_config

            service = EmailVerificationRateLimiter(mock_session)
            service.config_service = mock_config

            # Arrange - under limit
            mock_result = MagicMock()
            mock_result.scalar.return_value = 9
            mock_session.execute.return_value = mock_result

            # Act
            result = await service.check_verification_rate_limit(user_id=1)

            # Assert
            assert result is True
            mock_config.get_config_value.assert_called_with(
                module="email_verification",
                config_key="email_verification_rate_limit_per_day",
                default=5,
            )

    @pytest.mark.asyncio
    async def test_uses_config_service_for_email_change_limit(self, mock_session):
        """Test that email change limit is fetched from config service."""
        with patch("app.services.email_verification_rate_limiter.ConfigService") as mock_config_cls:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(return_value=5)
            mock_config_cls.return_value = mock_config

            service = EmailVerificationRateLimiter(mock_session)
            service.config_service = mock_config

            # Arrange - under limit
            mock_result = MagicMock()
            mock_result.scalar.return_value = 4
            mock_session.execute.return_value = mock_result

            # Act
            result = await service.check_email_change_rate_limit(user_id=1)

            # Assert
            assert result is True
            mock_config.get_config_value.assert_called_with(
                module="email_verification",
                config_key="email_change_rate_limit_per_week",
                default=3,
            )


class TestEmailVerificationRateLimiterSecurityIncident:
    """Tests for security incident logging."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        with patch("app.services.email_verification_rate_limiter.ConfigService") as mock_config_cls:
            mock_config = AsyncMock()
            mock_config.get_config_value = AsyncMock(return_value=5)
            mock_config_cls.return_value = mock_config

            svc = EmailVerificationRateLimiter(mock_session)
            svc.config_service = mock_config
            return svc

    @pytest.mark.asyncio
    async def test_logs_security_incident_on_verification_exceeded(self, service, mock_session):
        """Test that security incident is logged when verification limit exceeded."""
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident.incident_type = "email_verification_rate_limit_exceeded"
            mock_incident.severity = "medium"
            mock_incident.user_id = 1
            mock_incident_cls.return_value = mock_incident

            # Arrange - 5 attempts, limit is 5
            mock_result = MagicMock()
            mock_result.scalar.return_value = 5
            mock_session.execute.return_value = mock_result

            # Act
            await service.check_verification_rate_limit(user_id=1)

            # Assert - verify SecurityIncident was created
            mock_incident_cls.assert_called_once()
            mock_session.add.assert_called_once_with(mock_incident)

    @pytest.mark.asyncio
    async def test_logs_security_incident_on_email_change_exceeded(self, service, mock_session):
        """Test that security incident is logged when email change limit exceeded."""
        with patch(
            "app.services.email_verification_rate_limiter.SecurityIncident"
        ) as mock_incident_cls:
            mock_incident = MagicMock()
            mock_incident.incident_type = "email_change_rate_limit_exceeded"
            mock_incident.severity = "medium"
            mock_incident.user_id = 1
            mock_incident_cls.return_value = mock_incident

            # Arrange - 5 attempts, limit is 5
            mock_result = MagicMock()
            mock_result.scalar.return_value = 5
            mock_session.execute.return_value = mock_result

            # Act
            await service.check_email_change_rate_limit(user_id=1)

            # Assert - verify SecurityIncident was created
            mock_incident_cls.assert_called_once()
            mock_session.add.assert_called_once_with(mock_incident)
