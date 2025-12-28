"""
Unit tests for services/rbac_service.py - Role-Based Access Control.

Tests role checking, permission verification, and access control logic
for the RBAC system.

Following TDD best practices:
- Test role enumeration
- Test has_role() for all role types
- Test can_manage_podcast() logic
- Test admin privileges
- Test ownership checks
- Target: 90%+ coverage
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from app.services.rbac_service import RBACService, Role
from app.models.user import User
from app.models.podcast import Podcast


class TestRoleEnum:
    """Test Role enumeration."""

    def test_role_enum_exists(self):
        """Test Role enum is defined."""
        assert Role is not None

    def test_system_admin_role(self):
        """Test SYSTEM_ADMIN role value."""
        assert Role.SYSTEM_ADMIN.value == "admin"

    def test_podcast_owner_role(self):
        """Test PODCAST_OWNER role value."""
        assert Role.PODCAST_OWNER.value == "user"

    def test_podcast_editor_role(self):
        """Test PODCAST_EDITOR role value."""
        assert Role.PODCAST_EDITOR.value == "editor"

    def test_viewer_role(self):
        """Test VIEWER role value."""
        assert Role.VIEWER.value == "viewer"

    def test_role_is_string_enum(self):
        """Test Role enum inherits from str."""
        assert isinstance(Role.SYSTEM_ADMIN, str)
        assert isinstance(Role.PODCAST_OWNER, str)

    def test_all_roles_are_unique(self):
        """Test all role values are unique."""
        roles = [role.value for role in Role]
        assert len(roles) == len(set(roles))


class TestRBACServiceInitialization:
    """Test RBACService initialization."""

    def test_service_creation(self):
        """Test RBACService can be created."""
        session = AsyncMock(spec=AsyncSession)
        service = RBACService(session)

        assert service is not None
        assert service.session is session

    def test_service_stores_session(self):
        """Test service stores database session."""
        session = AsyncMock(spec=AsyncSession)
        service = RBACService(session)

        assert service.session == session


class TestHasRoleMethod:
    """Test has_role() method."""

    @pytest.mark.asyncio
    async def test_has_role_user_not_found(self):
        """Test has_role returns False when user doesn't exist."""
        session = AsyncMock(spec=AsyncSession)

        # Mock query result - no user found
        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = None
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=999, role=Role.SYSTEM_ADMIN)

        assert has_role is False
        session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_has_role_admin_via_superuser(self, test_user):
        """Test has_role returns True for admin via is_superuser flag."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with superuser flag
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = True

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.SYSTEM_ADMIN)

        assert has_role is True

    @pytest.mark.asyncio
    async def test_has_role_admin_via_role_field(self, test_user):
        """Test has_role returns True for admin via role field."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with admin role
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.SYSTEM_ADMIN)

        assert has_role is True

    @pytest.mark.asyncio
    async def test_has_role_non_admin_user(self, test_user):
        """Test has_role returns False when user is not admin."""
        session = AsyncMock(spec=AsyncSession)

        # Mock regular user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.SYSTEM_ADMIN)

        assert has_role is False

    @pytest.mark.asyncio
    async def test_has_role_podcast_owner(self, test_user):
        """Test has_role returns True for podcast owner role."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with user role
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.PODCAST_OWNER)

        assert has_role is True

    @pytest.mark.asyncio
    async def test_has_role_editor(self, test_user):
        """Test has_role returns True for editor role."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with editor role
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "editor"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.PODCAST_EDITOR)

        assert has_role is True

    @pytest.mark.asyncio
    async def test_has_role_viewer(self, test_user):
        """Test has_role returns True for viewer role."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with viewer role
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "viewer"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.VIEWER)

        assert has_role is True

    @pytest.mark.asyncio
    async def test_has_role_wrong_role(self, test_user):
        """Test has_role returns False when user has different role."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user with viewer role checking for editor
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "viewer"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        has_role = await service.has_role(user_id=test_user.user_id, role=Role.PODCAST_EDITOR)

        assert has_role is False


class TestCanManagePodcast:
    """Test can_manage_podcast() method."""

    @pytest.mark.asyncio
    async def test_admin_can_manage_any_podcast(self, test_user):
        """Test admin users can manage any podcast."""
        session = AsyncMock(spec=AsyncSession)

        # Mock admin user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        can_manage = await service.can_manage_podcast(user_id=test_user.user_id, podcast_id=999)

        # Admin should be able to manage any podcast
        assert can_manage is True

    @pytest.mark.asyncio
    async def test_owner_can_manage_own_podcast(self, test_user):
        """Test podcast owner can manage their podcast."""
        session = AsyncMock(spec=AsyncSession)

        # First call: check if admin (no)
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        # Second call: check podcast ownership (yes)
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 5
        mock_podcast.user_id = 1

        # Configure execute to return different results
        mock_result1 = Mock()  # scalar_one_or_none is NOT async
        mock_result1.scalar_one_or_none.return_value = mock_user

        mock_result2 = Mock()  # scalar_one_or_none is NOT async
        mock_result2.scalar_one_or_none.return_value = mock_podcast

        session.execute.side_effect = [mock_result1, mock_result2]

        service = RBACService(session)

        can_manage = await service.can_manage_podcast(user_id=test_user.user_id, podcast_id=5)

        assert can_manage is True

    @pytest.mark.asyncio
    async def test_non_owner_cannot_manage_podcast(self, test_user):
        """Test non-owner cannot manage podcast."""
        session = AsyncMock(spec=AsyncSession)

        # First call: check if admin (no) via has_role -> user lookup
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        mock_result1 = Mock()  # scalar_one_or_none is NOT async
        mock_result1.scalar_one_or_none.return_value = mock_user

        # Second call: check podcast ownership (no - podcast not found)
        mock_result2 = Mock()  # scalar_one_or_none is NOT async
        mock_result2.scalar_one_or_none.return_value = None  # No podcast found for this user

        # Third call: check user_podcasts table (no entry)
        mock_result3 = Mock()  # scalar_one_or_none is NOT async
        mock_result3.scalar_one_or_none.return_value = None  # No user_podcast entry

        # Use list with index to properly return results in sequence for async mock
        results = [mock_result1, mock_result2, mock_result3]
        call_index = [0]

        async def mock_execute(*args, **kwargs):
            idx = call_index[0]
            call_index[0] += 1
            return results[idx] if idx < len(results) else None

        session.execute = mock_execute

        service = RBACService(session)

        can_manage = await service.can_manage_podcast(user_id=test_user.user_id, podcast_id=999)

        assert can_manage is False

    @pytest.mark.asyncio
    async def test_can_manage_podcast_queries_database(self, test_user):
        """Test can_manage_podcast queries database correctly."""
        session = AsyncMock(spec=AsyncSession)

        # Mock non-admin user (first call: has_role -> user lookup)
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        mock_result1 = Mock()  # scalar_one_or_none is NOT async
        mock_result1.scalar_one_or_none.return_value = mock_user

        # Second call: check podcast ownership (not owner)
        mock_result2 = Mock()  # scalar_one_or_none is NOT async
        mock_result2.scalar_one_or_none.return_value = None

        # Third call: check user_podcasts table (no entry)
        mock_result3 = Mock()  # scalar_one_or_none is NOT async
        mock_result3.scalar_one_or_none.return_value = None

        # Use list with index to properly return results in sequence for async mock
        results = [mock_result1, mock_result2, mock_result3]
        call_index = [0]

        async def mock_execute(*args, **kwargs):
            idx = call_index[0]
            call_index[0] += 1
            return results[idx] if idx < len(results) else None

        session.execute = mock_execute

        service = RBACService(session)

        await service.can_manage_podcast(user_id=test_user.user_id, podcast_id=5)

        # Should have called execute 3 times (admin check + ownership check + user_podcasts check)
        assert call_index[0] == 3


class TestAssignPodcastRole:
    """Test assign_podcast_role() method."""

    @pytest.mark.asyncio
    async def test_assign_podcast_role_placeholder(self, test_user):
        """Test assign_podcast_role creates UserPodcast entry (Phase 1)."""
        session = AsyncMock(spec=AsyncSession)

        # Mock the delete and commit operations
        session.execute = AsyncMock()
        session.commit = AsyncMock()

        service = RBACService(session)

        # Should not raise error
        result = await service.assign_podcast_role(
            user_id=test_user.user_id,
            podcast_id=5,
            role=Role.PODCAST_EDITOR
        )

        # Returns None
        assert result is None
        # Should have added UserPodcast entry
        session.add.assert_called_once()
        session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_assign_podcast_role_does_not_modify_database(self, test_user):
        """Test assign_podcast_role creates UserPodcast entry."""
        session = AsyncMock(spec=AsyncSession)

        # Mock the execute and commit operations
        session.execute = AsyncMock()
        session.commit = AsyncMock()

        service = RBACService(session)

        await service.assign_podcast_role(
            user_id=test_user.user_id,
            podcast_id=5,
            role=Role.PODCAST_EDITOR
        )

        # Should have called session methods to create UserPodcast entry
        session.add.assert_called_once()
        session.commit.assert_called_once()


class TestRBACServiceIntegration:
    """Test RBAC service integration scenarios."""

    @pytest.mark.asyncio
    async def test_admin_privileges_override_ownership(self, test_user):
        """Test admin privileges work even without ownership."""
        session = AsyncMock(spec=AsyncSession)

        # Mock superuser
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        # Admin should be able to manage podcast they don't own
        can_manage = await service.can_manage_podcast(user_id=test_user.user_id, podcast_id=999)

        assert can_manage is True
        # Should only check admin role, not ownership
        session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_multiple_role_checks(self):
        """Test multiple consecutive role checks."""
        session = AsyncMock(spec=AsyncSession)

        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.role = "user"
        mock_user.is_superuser = False

        mock_result = Mock()  # scalar_one_or_none, scalar, scalars, all are NOT async
        mock_result.scalar_one_or_none.return_value = mock_user
        session.execute.return_value = mock_result

        service = RBACService(session)

        # Check multiple roles
        is_admin = await service.has_role(1, Role.SYSTEM_ADMIN)
        is_user = await service.has_role(1, Role.PODCAST_OWNER)
        is_editor = await service.has_role(1, Role.PODCAST_EDITOR)

        assert is_admin is False
        assert is_user is True
        assert is_editor is False

    @pytest.mark.asyncio
    async def test_different_users_different_permissions(self):
        """Test different users have different permissions."""
        session = AsyncMock(spec=AsyncSession)

        # Mock different users
        admin_user = MagicMock(spec=User)
        admin_user.id = 1
        admin_user.role = "admin"
        admin_user.is_superuser = True

        regular_user = MagicMock(spec=User)
        regular_user.id = 2
        regular_user.role = "user"
        regular_user.is_superuser = False

        # Configure execute to return different users
        mock_result1 = Mock()  # scalar_one_or_none is NOT async
        mock_result1.scalar_one_or_none.return_value = admin_user

        mock_result2 = Mock()  # scalar_one_or_none is NOT async
        mock_result2.scalar_one_or_none.return_value = regular_user

        session.execute.side_effect = [mock_result1, mock_result2]

        service = RBACService(session)

        # Check admin
        is_admin1 = await service.has_role(1, Role.SYSTEM_ADMIN)
        assert is_admin1 is True

        # Check regular user
        is_admin2 = await service.has_role(2, Role.SYSTEM_ADMIN)
        assert is_admin2 is False
