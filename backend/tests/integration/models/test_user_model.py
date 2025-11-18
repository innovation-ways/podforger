"""
Unit tests for User model.

Tests user authentication, roles, and validation.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestUserModel:
    """Test User model functionality."""

    async def test_user_creation_with_required_fields(self, session):
        """Test creating user with required fields."""
        from app.models.user import User

        user = User(
            email="test@example.com",
            hashed_password="hashed_password_here"
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        assert user.user_id is not None
        assert user.email == "test@example.com"
        assert user.is_active is True  # Default
        assert user.is_verified is False  # Default
        assert user.created_date is not None

    async def test_user_email_unique(self, session):
        """Test user email must be unique."""
        from app.models.user import User

        user1 = User(email="test@example.com", hashed_password="hash1")
        session.add(user1)
        await session.commit()

        user2 = User(email="test@example.com", hashed_password="hash2")
        session.add(user2)

        with pytest.raises(IntegrityError):
            await session.commit()

    async def test_user_email_required(self, session):
        """Test user email is required."""
        from app.models.user import User

        user = User(hashed_password="hash")

        with pytest.raises(IntegrityError):
            session.add(user)
            await session.commit()

    async def test_user_role_defaults(self, session):
        """Test user role defaults to 'user'."""
        from app.models.user import User

        user = User(email="test@example.com", hashed_password="hash")
        session.add(user)
        await session.commit()
        await session.refresh(user)

        assert user.role == "user"

    async def test_user_admin_role(self, session):
        """Test creating admin user."""
        from app.models.user import User

        admin = User(
            email="admin@example.com",
            hashed_password="hash",
            role="admin"
        )
        session.add(admin)
        await session.commit()
        await session.refresh(admin)

        assert admin.role == "admin"
