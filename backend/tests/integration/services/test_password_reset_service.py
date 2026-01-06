"""
Integration tests for PasswordResetService (F070).

Tests password reset token generation, validation, and reset flow.
"""

import pytest
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException

from app.models.password_reset_token import PasswordResetToken
from app.services.password_reset_service import (
    PasswordResetService,
    generate_reset_token,
    get_password_hash,
)

pytestmark = pytest.mark.integration


class TestGenerateResetToken:
    """Tests for token generation function."""

    def test_generate_reset_token_returns_string(self):
        """Test that generate_reset_token returns a string."""
        token = generate_reset_token()

        assert isinstance(token, str)
        assert len(token) > 0

    def test_generate_reset_token_unique(self):
        """Test that generated tokens are unique."""
        tokens = [generate_reset_token() for _ in range(100)]

        assert len(set(tokens)) == 100

    def test_generate_reset_token_url_safe(self):
        """Test that generated tokens are URL-safe."""
        token = generate_reset_token()

        # URL-safe tokens should not contain +, /, or =
        assert "+" not in token
        assert "/" not in token


class TestGetPasswordHash:
    """Tests for password hashing function."""

    def test_get_password_hash_returns_string(self):
        """Test that password hash is returned as string."""
        hashed = get_password_hash("testpassword123")

        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_get_password_hash_different_from_input(self):
        """Test that hashed password is different from input."""
        password = "testpassword123"
        hashed = get_password_hash(password)

        assert hashed != password

    def test_get_password_hash_deterministic(self):
        """Test that hashing same password gives different result (salted)."""
        password = "testpassword123"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)

        # Argon2 uses random salt, so hashes should be different
        assert hash1 != hash2


class TestCreateResetToken:
    """Tests for creating reset tokens."""

    @pytest.mark.asyncio
    async def test_create_reset_token(self, session, test_user):
        """Test creating a password reset token."""
        service = PasswordResetService(session)

        token = await service.create_reset_token(user_id=test_user.user_id)

        assert token.token_id is not None
        assert token.user_id == test_user.user_id
        assert token.token is not None
        assert len(token.token) > 0
        assert token.used_at is None
        assert token.expires_at > datetime.now(timezone.utc)

    @pytest.mark.asyncio
    async def test_create_reset_token_custom_expiry(self, session, test_user):
        """Test creating token with custom expiry."""
        service = PasswordResetService(session)

        token = await service.create_reset_token(user_id=test_user.user_id, expires_in_hours=2)

        # Should expire in approximately 2 hours
        expected_expiry = datetime.now(timezone.utc) + timedelta(hours=2)
        assert abs((token.expires_at - expected_expiry).total_seconds()) < 60

    @pytest.mark.asyncio
    async def test_create_multiple_reset_tokens(self, session, test_user):
        """Test creating multiple tokens for same user."""
        service = PasswordResetService(session)

        token1 = await service.create_reset_token(user_id=test_user.user_id)
        token2 = await service.create_reset_token(user_id=test_user.user_id)

        assert token1.token != token2.token
        assert token1.token_id != token2.token_id


class TestValidateResetToken:
    """Tests for token validation."""

    @pytest.mark.asyncio
    async def test_validate_reset_token_valid(self, session, test_user):
        """Test validating a valid token."""
        service = PasswordResetService(session)

        created = await service.create_reset_token(user_id=test_user.user_id)
        validated = await service.validate_reset_token(created.token)

        assert validated.token_id == created.token_id
        assert validated.user_id == test_user.user_id

    @pytest.mark.asyncio
    async def test_validate_reset_token_not_found(self, session):
        """Test validating non-existent token raises HTTPException."""
        service = PasswordResetService(session)

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token("nonexistent_token")

        assert exc_info.value.status_code == 400
        assert "Invalid or expired" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_validate_reset_token_already_used(self, session, test_user):
        """Test validating already-used token raises HTTPException."""
        service = PasswordResetService(session)

        created = await service.create_reset_token(user_id=test_user.user_id)

        # Mark as used
        await service.mark_token_as_used(created)

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token(created.token)

        assert exc_info.value.status_code == 400
        assert "Invalid or expired" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_validate_reset_token_expired(self, session, test_user):
        """Test validating expired token raises HTTPException."""
        service = PasswordResetService(session)

        # Create token that expires immediately (0 hours)
        token = PasswordResetToken(
            user_id=test_user.user_id,
            token=generate_reset_token(),
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
            used_at=None,
        )
        session.add(token)
        await session.commit()

        with pytest.raises(HTTPException) as exc_info:
            await service.validate_reset_token(token.token)

        assert exc_info.value.status_code == 400
        assert "expired" in exc_info.value.detail.lower()


class TestMarkTokenAsUsed:
    """Tests for marking tokens as used."""

    @pytest.mark.asyncio
    async def test_mark_token_as_used(self, session, test_user):
        """Test marking a token as used."""
        service = PasswordResetService(session)

        created = await service.create_reset_token(user_id=test_user.user_id)
        assert created.used_at is None

        await service.mark_token_as_used(created)

        assert created.used_at is not None
        assert isinstance(created.used_at, datetime)


class TestGetUserById:
    """Tests for getting user by ID."""

    @pytest.mark.asyncio
    async def test_get_user_by_id_exists(self, session, test_user):
        """Test getting existing user."""
        service = PasswordResetService(session)

        user = await service.get_user_by_id(test_user.user_id)

        assert user is not None
        assert user.user_id == test_user.user_id

    @pytest.mark.asyncio
    async def test_get_user_by_id_not_exists(self, session):
        """Test getting non-existent user returns None."""
        service = PasswordResetService(session)

        user = await service.get_user_by_id(99999)

        assert user is None


class TestResetPassword:
    """Tests for complete password reset flow."""

    @pytest.mark.asyncio
    async def test_reset_password_success(self, session, test_user):
        """Test successful password reset."""
        service = PasswordResetService(session)

        # Create token
        created = await service.create_reset_token(user_id=test_user.user_id)

        # Get original password hash
        original_hash = test_user.hashed_password

        # Reset password
        await service.reset_password(token=created.token, new_password="NewSecurePassword123!")

        # Verify password changed
        await session.refresh(test_user)
        assert test_user.hashed_password != original_hash

        # Verify token is marked as used
        await session.refresh(created)
        assert created.used_at is not None

    @pytest.mark.asyncio
    async def test_reset_password_invalid_token(self, session):
        """Test password reset with invalid token raises HTTPException."""
        service = PasswordResetService(session)

        with pytest.raises(HTTPException) as exc_info:
            await service.reset_password(token="invalid_token", new_password="NewPassword123!")

        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_reset_password_token_single_use(self, session, test_user):
        """Test that token can only be used once."""
        service = PasswordResetService(session)

        created = await service.create_reset_token(user_id=test_user.user_id)

        # First reset should work
        await service.reset_password(token=created.token, new_password="FirstNewPassword123!")

        # Second reset with same token should fail
        with pytest.raises(HTTPException) as exc_info:
            await service.reset_password(token=created.token, new_password="SecondNewPassword123!")

        assert exc_info.value.status_code == 400


class TestCleanupExpiredTokens:
    """Tests for token cleanup."""

    @pytest.mark.asyncio
    async def test_cleanup_expired_tokens(self, session, test_user):
        """Test cleanup of expired tokens."""
        service = PasswordResetService(session)

        # Create an expired token
        expired_token = PasswordResetToken(
            user_id=test_user.user_id,
            token=generate_reset_token(),
            expires_at=datetime.now(timezone.utc) - timedelta(hours=2),
            used_at=None,
        )
        session.add(expired_token)
        await session.commit()

        # Create a valid token
        valid_token = await service.create_reset_token(user_id=test_user.user_id)

        # Cleanup
        deleted_count = await service.cleanup_expired_tokens()

        assert deleted_count >= 1

        # Valid token should still be valid
        validated = await service.validate_reset_token(valid_token.token)
        assert validated is not None

    @pytest.mark.asyncio
    async def test_cleanup_expired_tokens_returns_count(self, session):
        """Test cleanup returns count of deleted tokens."""
        service = PasswordResetService(session)

        count = await service.cleanup_expired_tokens()

        assert isinstance(count, int)
        assert count >= 0
