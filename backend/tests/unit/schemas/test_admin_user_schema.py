"""Unit tests for Admin User Management schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.admin_user import (
    AdminUserSummary,
    AdminUserCreate,
    AdminUserUpdate,
)


class TestAdminUserSummary:
    """Tests for AdminUserSummary schema."""

    def test_valid_summary(self):
        """Test creating valid user summary."""
        summary = AdminUserSummary(
            id=1,
            email="admin@example.com",
            name="Admin User",
            role="admin",
            status="active",
            is_verified=True,
            podcast_count=5,
            last_login_at="2025-11-01T10:00:00Z",
            created_at="2025-01-01T00:00:00Z",
        )
        assert summary.id == 1
        assert summary.email == "admin@example.com"
        assert summary.role == "admin"
        assert summary.is_verified is True
        assert summary.podcast_count == 5

    def test_default_podcast_count(self):
        """Test default podcast count is 0."""
        summary = AdminUserSummary(
            id=1,
            email="user@example.com",
            name="User",
            role="user",
            status="active",
            is_verified=False,
        )
        assert summary.podcast_count == 0

    def test_nullable_timestamps(self):
        """Test nullable timestamp fields."""
        summary = AdminUserSummary(
            id=1,
            email="user@example.com",
            name="User",
            role="user",
            status="active",
            is_verified=True,
            last_login_at=None,
            created_at=None,
        )
        assert summary.last_login_at is None
        assert summary.created_at is None

    def test_serialization_to_camel_case(self):
        """Test serialization uses camelCase aliases."""
        summary = AdminUserSummary(
            id=1,
            email="test@example.com",
            name="Test",
            role="user",
            status="active",
            is_verified=True,
        )
        data = summary.model_dump(by_alias=True)
        assert "isVerified" in data
        assert "podcastCount" in data
        assert "lastLoginAt" in data
        assert "createdAt" in data

    def test_camelcase_input(self):
        """Test camelCase input is accepted."""
        summary = AdminUserSummary(
            id=1,
            email="test@example.com",
            name="Test",
            role="user",
            status="active",
            isVerified=True,
            podcastCount=10,
            lastLoginAt="2025-11-01T00:00:00Z",
            createdAt="2025-01-01T00:00:00Z",
        )
        assert summary.is_verified is True
        assert summary.podcast_count == 10


class TestAdminUserCreate:
    """Tests for AdminUserCreate schema."""

    def test_valid_create_minimal(self):
        """Test creating user with minimal fields."""
        create = AdminUserCreate(email="newuser@example.com")
        assert create.email == "newuser@example.com"
        assert create.name is None
        assert create.role == "user"
        assert create.status == "active"
        assert create.password is None

    def test_valid_create_full(self):
        """Test creating user with all fields."""
        create = AdminUserCreate(
            email="newuser@example.com",
            name="New User",
            role="admin",
            status="pending",
            password="SecurePassword123",
        )
        assert create.email == "newuser@example.com"
        assert create.name == "New User"
        assert create.role == "admin"
        assert create.status == "pending"
        assert create.password == "SecurePassword123"

    def test_invalid_email_rejected(self):
        """Test invalid email is rejected."""
        with pytest.raises(ValidationError):
            AdminUserCreate(email="invalid-email")

    def test_password_min_length(self):
        """Test password minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            AdminUserCreate(
                email="test@example.com",
                password="short",
            )
        errors = exc_info.value.errors()
        assert any("12" in str(err) or "min_length" in str(err) for err in errors)

    def test_password_null_allowed(self):
        """Test password can be null."""
        create = AdminUserCreate(
            email="test@example.com",
            password=None,
        )
        assert create.password is None


class TestAdminUserUpdate:
    """Tests for AdminUserUpdate schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        update = AdminUserUpdate()
        assert update.email is None
        assert update.name is None
        assert update.role is None
        assert update.status is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        update = AdminUserUpdate(
            name="Updated Name",
            role="editor",
        )
        assert update.name == "Updated Name"
        assert update.role == "editor"
        assert update.email is None
        assert update.status is None

    def test_valid_email_update(self):
        """Test valid email update."""
        update = AdminUserUpdate(email="newemail@example.com")
        assert update.email == "newemail@example.com"

    def test_invalid_email_rejected(self):
        """Test invalid email is rejected."""
        with pytest.raises(ValidationError):
            AdminUserUpdate(email="not-valid-email")

    def test_update_all_fields(self):
        """Test updating all fields."""
        update = AdminUserUpdate(
            email="updated@example.com",
            name="Updated User",
            role="admin",
            status="inactive",
        )
        assert update.email == "updated@example.com"
        assert update.name == "Updated User"
        assert update.role == "admin"
        assert update.status == "inactive"
