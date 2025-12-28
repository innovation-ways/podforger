"""
Unit tests for RBACService.

Tests role-based access control operations.
Target: 80%+ coverage.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.rbac_service import RBACService, Role
from app.models.user import User


class TestRoleEnum:
    """Tests for Role enum."""

    def test_role_values(self):
        """Test role enum values."""
        assert Role.SYSTEM_ADMIN.value == "admin"
        assert Role.PODCAST_OWNER.value == "user"
        assert Role.PODCAST_EDITOR.value == "editor"
        assert Role.VIEWER.value == "viewer"

    def test_role_is_string_enum(self):
        """Test role enum is string enum."""
        assert isinstance(Role.SYSTEM_ADMIN, str)
        assert Role.SYSTEM_ADMIN == "admin"


class TestRBACServiceInit:
    """Tests for service initialization."""

    def test_init_stores_session(self):
        """Test that initialization stores the database session."""
        mock_session = MagicMock()
        service = RBACService(mock_session)

        assert service.session is mock_session


class TestRBACServiceHasRole:
    """Tests for has_role method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return RBACService(mock_session)

    @pytest.mark.asyncio
    async def test_has_role_user_not_found(self, service, mock_session):
        """Test has_role returns False when user not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=999, role=Role.SYSTEM_ADMIN)

        assert result is False

    @pytest.mark.asyncio
    async def test_has_role_admin_via_superuser(self, service, mock_session):
        """Test has_role returns True for admin check when user is superuser."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = True
        mock_user.role = "user"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.SYSTEM_ADMIN)

        assert result is True

    @pytest.mark.asyncio
    async def test_has_role_admin_via_role(self, service, mock_session):
        """Test has_role returns True for admin check when user has admin role."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "admin"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.SYSTEM_ADMIN)

        assert result is True

    @pytest.mark.asyncio
    async def test_has_role_admin_not_admin(self, service, mock_session):
        """Test has_role returns False for admin check when user is not admin."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "user"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.SYSTEM_ADMIN)

        assert result is False

    @pytest.mark.asyncio
    async def test_has_role_regular_role_match(self, service, mock_session):
        """Test has_role returns True for matching regular role."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "user"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.PODCAST_OWNER)

        assert result is True

    @pytest.mark.asyncio
    async def test_has_role_regular_role_no_match(self, service, mock_session):
        """Test has_role returns False for non-matching regular role."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "viewer"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.PODCAST_EDITOR)

        assert result is False

    @pytest.mark.asyncio
    async def test_has_role_editor_role(self, service, mock_session):
        """Test has_role for editor role."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "editor"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.PODCAST_EDITOR)

        assert result is True

    @pytest.mark.asyncio
    async def test_has_role_viewer_role(self, service, mock_session):
        """Test has_role for viewer role."""
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "viewer"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.has_role(user_id=1, role=Role.VIEWER)

        assert result is True


class TestRBACServiceCanManagePodcast:
    """Tests for can_manage_podcast method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return RBACService(mock_session)

    @pytest.mark.asyncio
    async def test_can_manage_podcast_as_admin(self, service, mock_session):
        """Test admin can manage any podcast."""
        # First call for has_role (admin check)
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = True
        mock_user.role = "admin"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_user
        mock_session.execute.return_value = mock_result

        result = await service.can_manage_podcast(user_id=1, podcast_id=100)

        assert result is True

    @pytest.mark.asyncio
    async def test_can_manage_podcast_as_owner(self, service, mock_session):
        """Test owner can manage their podcast."""
        # First call - has_role returns False (not admin)
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "user"
        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = mock_user

        # Second call - podcast ownership check returns the podcast
        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 100
        mock_podcast.user_id = 1
        mock_result_podcast = MagicMock()
        mock_result_podcast.scalar_one_or_none.return_value = mock_podcast

        mock_session.execute.side_effect = [mock_result_user, mock_result_podcast]

        result = await service.can_manage_podcast(user_id=1, podcast_id=100)

        assert result is True

    @pytest.mark.asyncio
    async def test_can_manage_podcast_not_owner(self, service, mock_session):
        """Test non-owner cannot manage podcast."""
        # First call - has_role returns False (not admin)
        mock_user = MagicMock(spec=User)
        mock_user.is_superuser = False
        mock_user.role = "user"
        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = mock_user

        # Second call - podcast ownership check returns None (not owner)
        mock_result_podcast = MagicMock()
        mock_result_podcast.scalar_one_or_none.return_value = None

        # Third call - UserPodcast role check returns None (no role assignment)
        mock_result_user_podcast = MagicMock()
        mock_result_user_podcast.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [
            mock_result_user,
            mock_result_podcast,
            mock_result_user_podcast,
        ]

        result = await service.can_manage_podcast(user_id=1, podcast_id=100)

        assert result is False

    @pytest.mark.asyncio
    async def test_can_manage_podcast_user_not_found(self, service, mock_session):
        """Test returns False when user not found."""
        # First call - user not found
        mock_result_user = MagicMock()
        mock_result_user.scalar_one_or_none.return_value = None

        # Second call - no podcast found either
        mock_result_podcast = MagicMock()
        mock_result_podcast.scalar_one_or_none.return_value = None

        # Third call - UserPodcast role check returns None (no role assignment)
        mock_result_user_podcast = MagicMock()
        mock_result_user_podcast.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [
            mock_result_user,
            mock_result_podcast,
            mock_result_user_podcast,
        ]

        result = await service.can_manage_podcast(user_id=999, podcast_id=100)

        assert result is False


class TestRBACServiceAssignPodcastRole:
    """Tests for assign_podcast_role method."""

    @pytest.fixture
    def mock_session(self):
        """Create a mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self, mock_session):
        """Create service instance with mock session."""
        return RBACService(mock_session)

    @pytest.mark.asyncio
    async def test_assign_podcast_role_placeholder(self, service):
        """Test assign_podcast_role is placeholder (no-op)."""
        # This is a placeholder method for Phase 1
        # Should not raise any errors
        await service.assign_podcast_role(user_id=1, podcast_id=100, role=Role.PODCAST_EDITOR)
        # No assertions needed - just verify it doesn't raise
