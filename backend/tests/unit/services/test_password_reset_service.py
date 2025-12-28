"""
Unit tests for password reset service.

Tests for secure token generation, validation, and password reset functionality.
Part of F070: NextAuth.js Migration.

Usage:
    pytest backend/tests/unit/services/test_password_reset_service.py -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException


class TestGenerateResetToken:
    """Tests for password reset token generation."""

    def test_generate_reset_token_returns_secure_token(self):
        """Test that generated token is secure and URL-safe."""
        from app.services.password_reset_service import generate_reset_token

        token = generate_reset_token()

        # Token should be at least 32 characters
        assert len(token) >= 32
        # Token should be URL-safe (alphanumeric, underscores, hyphens)
        assert all(c.isalnum() or c in "_-" for c in token)

    def test_generate_reset_token_returns_unique_tokens(self):
        """Test that each generated token is unique."""
        from app.services.password_reset_service import generate_reset_token

        tokens = [generate_reset_token() for _ in range(100)]

        # All tokens should be unique
        assert len(set(tokens)) == 100

    def test_generate_reset_token_length(self):
        """Test token length is consistent."""
        from app.services.password_reset_service import generate_reset_token

        tokens = [generate_reset_token() for _ in range(10)]

        # All tokens should have consistent length
        lengths = [len(t) for t in tokens]
        assert min(lengths) == max(lengths)


class TestCreatePasswordResetToken:
    """Tests for creating password reset tokens in database."""

    @pytest.mark.asyncio
    async def test_creates_token_for_user(self):
        """Test creating a new password reset token for a user."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken

        # Mock database session
        mock_db = AsyncMock()
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        service = PasswordResetService(mock_db)
        token = await service.create_reset_token(user_id=123)

        # Verify token was added to session
        mock_db.add.assert_called_once()
        added_token = mock_db.add.call_args[0][0]

        assert isinstance(added_token, PasswordResetToken)
        assert added_token.user_id == 123
        assert added_token.token is not None
        assert added_token.expires_at is not None

    @pytest.mark.asyncio
    async def test_token_expires_in_one_hour(self):
        """Test that token expires 1 hour after creation."""
        from app.services.password_reset_service import PasswordResetService

        mock_db = AsyncMock()
        mock_db.add = MagicMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()

        service = PasswordResetService(mock_db)
        await service.create_reset_token(user_id=123)

        added_token = mock_db.add.call_args[0][0]

        # Token should expire roughly 1 hour from now (allow 1 minute tolerance)
        now = datetime.now(timezone.utc)
        expected_expiry = now + timedelta(hours=1)

        time_diff = abs((added_token.expires_at - expected_expiry).total_seconds())
        assert time_diff < 60  # Within 1 minute


class TestValidateResetToken:
    """Tests for validating password reset tokens."""

    @pytest.mark.asyncio
    async def test_validates_valid_token(self):
        """Test validation of a valid, unused, unexpired token."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken

        # Create mock token
        mock_token = PasswordResetToken(
            token_id=1,
            user_id=123,
            token="valid-token-123",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            used_at=None,
        )

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_token
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = PasswordResetService(mock_db)
        result = await service.validate_reset_token("valid-token-123")

        assert result.user_id == 123
        assert result.token_id == 1

    @pytest.mark.asyncio
    async def test_rejects_expired_token(self):
        """Test that expired tokens are rejected."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken

        # Create expired mock token
        mock_token = PasswordResetToken(
            token_id=1,
            user_id=123,
            token="expired-token-123",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),  # Expired
            used_at=None,
        )

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_token
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = PasswordResetService(mock_db)

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token("expired-token-123")

        assert exc_info.value.status_code == 400
        assert "expired" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_rejects_used_token(self):
        """Test that already-used tokens are rejected."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken

        # Create used mock token
        mock_token = PasswordResetToken(
            token_id=1,
            user_id=123,
            token="used-token-123",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            used_at=datetime.now(timezone.utc) - timedelta(minutes=30),  # Used
        )

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_token
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = PasswordResetService(mock_db)

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token("used-token-123")

        assert exc_info.value.status_code == 400
        assert "invalid" in exc_info.value.detail.lower() or "used" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_rejects_nonexistent_token(self):
        """Test that non-existent tokens are rejected."""
        from app.services.password_reset_service import PasswordResetService

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None  # Token not found
        mock_db.execute = AsyncMock(return_value=mock_result)

        service = PasswordResetService(mock_db)

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token("nonexistent-token")

        assert exc_info.value.status_code == 400
        assert "invalid" in exc_info.value.detail.lower()


class TestMarkTokenAsUsed:
    """Tests for marking tokens as used."""

    @pytest.mark.asyncio
    async def test_marks_token_as_used(self):
        """Test that marking a token as used sets used_at timestamp."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken

        # Create mock token
        mock_token = PasswordResetToken(
            token_id=1,
            user_id=123,
            token="valid-token",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            used_at=None,
        )

        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()

        service = PasswordResetService(mock_db)
        await service.mark_token_as_used(mock_token)

        # Verify used_at was set
        assert mock_token.used_at is not None
        assert isinstance(mock_token.used_at, datetime)
        mock_db.commit.assert_called_once()


class TestResetPassword:
    """Tests for complete password reset flow."""

    @pytest.mark.asyncio
    async def test_resets_password_successfully(self):
        """Test successful password reset."""
        from app.services.password_reset_service import PasswordResetService
        from app.models.password_reset_token import PasswordResetToken
        from app.models.user import User

        # Create mock token and user
        mock_token = PasswordResetToken(
            token_id=1,
            user_id=123,
            token="valid-token",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            used_at=None,
        )

        mock_user = MagicMock(spec=User)
        mock_user.id = 123
        mock_user.email = "user@example.com"
        mock_user.hashed_password = "old-hash"

        mock_db = AsyncMock()
        mock_db.commit = AsyncMock()

        # Setup mock for token lookup
        mock_token_result = MagicMock()
        mock_token_result.scalar_one_or_none.return_value = mock_token

        # Setup mock for user lookup
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = mock_user

        # Return different results for different queries
        mock_db.execute = AsyncMock(side_effect=[mock_token_result, mock_user_result])

        service = PasswordResetService(mock_db)

        with patch("app.services.password_reset_service.get_password_hash") as mock_hash:
            mock_hash.return_value = "new-hashed-password"
            await service.reset_password("valid-token", "NewSecurePassword123!")

        # Verify password was updated
        assert mock_user.hashed_password == "new-hashed-password"
        # Verify token was marked as used
        assert mock_token.used_at is not None


class TestCleanupExpiredTokens:
    """Tests for cleaning up expired tokens."""

    @pytest.mark.asyncio
    async def test_deletes_expired_tokens(self):
        """Test that expired tokens are deleted."""
        from app.services.password_reset_service import PasswordResetService

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.rowcount = 5  # 5 tokens deleted
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.commit = AsyncMock()

        service = PasswordResetService(mock_db)
        deleted_count = await service.cleanup_expired_tokens()

        assert deleted_count == 5
        mock_db.execute.assert_called_once()
        mock_db.commit.assert_called_once()
