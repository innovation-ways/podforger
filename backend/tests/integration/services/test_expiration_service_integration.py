"""
Integration tests for Expiration Service.

Tests token and data expiration management using real database.
Note: Email verification uses a token field on User model, not a separate token model.
These tests focus on PasswordResetToken which has proper expiration tracking.
"""

from datetime import datetime, timedelta, UTC

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset_token import PasswordResetToken

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestPasswordResetTokenExpiration:
    """Tests for password reset token expiration."""

    @pytest_asyncio.fixture
    async def valid_reset_token(self, session: AsyncSession, factory):
        """Create a valid password reset token."""
        user = await factory.create_user(session)

        token = PasswordResetToken(
            user_id=user.user_id,
            token="reset_valid_123",
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        session.add(token)
        await session.commit()
        await session.refresh(token)

        return token

    @pytest_asyncio.fixture
    async def expired_reset_token(self, session: AsyncSession, factory):
        """Create an expired password reset token."""
        user = await factory.create_user(session)

        token = PasswordResetToken(
            user_id=user.user_id,
            token="reset_expired_456",
            expires_at=datetime.now(UTC) - timedelta(minutes=30),
        )
        session.add(token)
        await session.commit()
        await session.refresh(token)

        return token

    async def test_valid_reset_token_not_expired(
        self, session: AsyncSession, valid_reset_token
    ):
        """Test that valid reset token is not expired."""
        assert valid_reset_token.is_expired is False

    async def test_expired_reset_token(
        self, session: AsyncSession, expired_reset_token
    ):
        """Test that expired reset token is identified."""
        assert expired_reset_token.is_expired is True

    async def test_token_is_used_property(
        self, session: AsyncSession, valid_reset_token
    ):
        """Test is_used property on token."""
        # Initially not used
        assert valid_reset_token.is_used is False

        # Mark as used
        valid_reset_token.used_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(valid_reset_token)

        assert valid_reset_token.is_used is True


class TestExpiredTokenCleanup:
    """Tests for cleaning up expired tokens."""

    @pytest_asyncio.fixture
    async def mixed_tokens(self, session: AsyncSession, factory):
        """Create a mix of valid and expired tokens."""
        user = await factory.create_user(session)

        valid_tokens = []
        expired_tokens = []

        # Create valid tokens
        for i in range(3):
            token = PasswordResetToken(
                user_id=user.user_id,
                token=f"valid_{i}",
                expires_at=datetime.now(UTC) + timedelta(hours=24),
            )
            session.add(token)
            valid_tokens.append(token)

        # Create expired tokens
        for i in range(5):
            token = PasswordResetToken(
                user_id=user.user_id,
                token=f"expired_{i}",
                expires_at=datetime.now(UTC) - timedelta(hours=48),
            )
            session.add(token)
            expired_tokens.append(token)

        await session.commit()

        return valid_tokens, expired_tokens

    async def test_find_expired_tokens(
        self, session: AsyncSession, mixed_tokens
    ):
        """Test finding all expired tokens."""
        valid_tokens, expired_tokens = mixed_tokens
        now = datetime.now(UTC)

        result = await session.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.expires_at < now
            )
        )
        found_expired = list(result.scalars().all())

        assert len(found_expired) == len(expired_tokens)

    async def test_delete_expired_tokens(
        self, session: AsyncSession, mixed_tokens
    ):
        """Test deleting expired tokens."""
        valid_tokens, expired_tokens = mixed_tokens
        now = datetime.now(UTC)

        # Find and delete expired tokens
        result = await session.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.expires_at < now
            )
        )
        tokens_to_delete = list(result.scalars().all())

        for token in tokens_to_delete:
            await session.delete(token)
        await session.commit()

        # Verify only valid tokens remain
        result = await session.execute(
            select(PasswordResetToken)
        )
        remaining = list(result.scalars().all())

        assert len(remaining) == len(valid_tokens)


class TestTokenExtension:
    """Tests for extending token expiration."""

    async def test_extend_password_reset_token(
        self, session: AsyncSession, factory
    ):
        """Test extending a password reset token's expiration."""
        user = await factory.create_user(session)

        # Create token
        token = PasswordResetToken(
            user_id=user.user_id,
            token="extend_reset",
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        session.add(token)
        await session.commit()

        old_expiry = token.expires_at

        # Extend by 30 minutes
        token.expires_at = token.expires_at + timedelta(minutes=30)
        await session.commit()

        assert token.expires_at > old_expiry


class TestBulkExpirationOperations:
    """Tests for bulk expiration operations."""

    @pytest_asyncio.fixture
    async def many_tokens(self, session: AsyncSession, factory):
        """Create many tokens for bulk operations."""
        users = []
        for i in range(5):
            user = await factory.create_user(
                session,
                email=f"bulk_user_{i}@test.com"
            )
            users.append(user)

        # Create tokens for each user
        for user in users:
            for j in range(3):
                hours_offset = -48 if j == 0 else 24  # First one expired
                token = PasswordResetToken(
                    user_id=user.user_id,
                    token=f"bulk_{user.user_id}_{j}",
                    expires_at=datetime.now(UTC) + timedelta(hours=hours_offset),
                )
                session.add(token)

        await session.commit()

        return users

    async def test_count_expired_tokens(
        self, session: AsyncSession, many_tokens
    ):
        """Test counting expired tokens."""
        now = datetime.now(UTC)

        result = await session.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.expires_at < now
            )
        )
        expired = list(result.scalars().all())

        # Should have 5 expired tokens (one per user)
        assert len(expired) == 5

    async def test_bulk_delete_expired(
        self, session: AsyncSession, many_tokens
    ):
        """Test bulk deleting expired tokens."""
        now = datetime.now(UTC)

        # Delete all expired
        result = await session.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.expires_at < now
            )
        )
        expired = list(result.scalars().all())

        for token in expired:
            await session.delete(token)
        await session.commit()

        # Verify remaining are all valid
        result = await session.execute(
            select(PasswordResetToken)
        )
        remaining = list(result.scalars().all())

        for token in remaining:
            assert token.expires_at > now


class TestExpirationEdgeCases:
    """Tests for expiration edge cases."""

    async def test_token_expiring_exactly_now(
        self, session: AsyncSession, factory
    ):
        """Test token that expires exactly now."""
        user = await factory.create_user(session)
        now = datetime.now(UTC)

        token = PasswordResetToken(
            user_id=user.user_id,
            token="expiring_now",
            expires_at=now,
        )
        session.add(token)
        await session.commit()

        # Token expiring exactly now should be considered expired
        assert token.is_expired is True
