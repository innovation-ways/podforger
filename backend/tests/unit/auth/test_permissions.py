"""
Unit tests for auth/permissions.py - Permission dependency functions.

Tests FastAPI dependency functions for RBAC enforcement,
including admin checks and podcast access verification.

Following TDD best practices:
- Test require_admin dependency
- Test require_podcast_access dependency
- Test HTTP exception raising
- Test logging of permission checks
- Target: 90%+ coverage
"""

import pytest
from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock, patch

from app.auth.permissions import require_admin, require_podcast_access
from app.models.user import User
from app.services.rbac_service import RBACService, Role


class TestRequireAdminDependency:
    """Test require_admin() dependency function."""

    @pytest.mark.asyncio
    async def test_require_admin_allows_admin_user(self):
        """Test require_admin allows user with admin role."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1  # Added for compatibility
        mock_user.role = "admin"
        mock_user.is_superuser = True
        mock_user.email = "admin@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                mock_has_role.return_value = True

                # Call require_admin
                result = await require_admin(request=mock_request, session=session)

                # Should return the user
                assert result is mock_user
                mock_get_user.assert_called_once_with(mock_request, session)
                mock_has_role.assert_called_once_with(mock_user.id, Role.SYSTEM_ADMIN)

    @pytest.mark.asyncio
    async def test_require_admin_denies_non_admin(self):
        """Test require_admin raises 403 for non-admin users."""
        # Mock non-admin user
        mock_user = MagicMock(spec=User)
        mock_user.id = 2
        mock_user.user_id = 2
        mock_user.role = "user"
        mock_user.is_superuser = False
        mock_user.email = "user@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                mock_has_role.return_value = False

                # Call require_admin - should raise HTTPException
                with pytest.raises(HTTPException) as exc_info:
                    await require_admin(request=mock_request, session=session)

                # Check exception details
                assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
                assert "Admin access required" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_admin_logs_permission_check(self):
        """Test require_admin logs permission check attempts."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True
        mock_user.email = "admin@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock logging
            with patch("structlog.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                # Mock RBACService
                with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                    mock_has_role.return_value = True

                    # Call require_admin
                    await require_admin(request=mock_request, session=session)

                    # Verify logging occurred
                    assert mock_logger.info.call_count >= 1
                    # Check first log call (admin_check)
                    first_call = mock_logger.info.call_args_list[0]
                    assert "admin_check" in first_call[0]

    @pytest.mark.asyncio
    async def test_require_admin_logs_success_result(self):
        """Test require_admin logs successful admin check."""
        # Mock admin user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True
        mock_user.email = "admin@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock logging
            with patch("structlog.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                # Mock RBACService
                with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                    mock_has_role.return_value = True

                    # Call require_admin
                    await require_admin(request=mock_request, session=session)

                    # Verify result logging
                    call_args_list = [call[0][0] for call in mock_logger.info.call_args_list]
                    assert "admin_check_result" in call_args_list

    @pytest.mark.asyncio
    async def test_require_admin_logs_failure_result(self):
        """Test require_admin logs failed admin check."""
        # Mock non-admin user
        mock_user = MagicMock(spec=User)
        mock_user.id = 2
        mock_user.user_id = 2
        mock_user.role = "user"
        mock_user.is_superuser = False
        mock_user.email = "user@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock logging
            with patch("structlog.get_logger") as mock_get_logger:
                mock_logger = MagicMock()
                mock_get_logger.return_value = mock_logger

                # Mock RBACService
                with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                    mock_has_role.return_value = False

                    # Call require_admin - should raise
                    with pytest.raises(HTTPException):
                        await require_admin(request=mock_request, session=session)

                    # Verify result logging occurred before exception
                    call_args_list = [call[0][0] for call in mock_logger.info.call_args_list]
                    assert "admin_check_result" in call_args_list

    @pytest.mark.asyncio
    async def test_require_admin_uses_rbac_service(self):
        """Test require_admin uses RBACService for permission check."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.id = 1
        mock_user.user_id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True
        mock_user.email = "admin@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch("app.auth.permissions.RBACService") as mock_rbac_class:
                mock_rbac_instance = MagicMock(spec=RBACService)
                mock_rbac_instance.has_role = AsyncMock(return_value=True)
                mock_rbac_class.return_value = mock_rbac_instance

                # Call require_admin
                await require_admin(request=mock_request, session=session)

                # Verify RBACService was instantiated with session
                mock_rbac_class.assert_called_once_with(session)

                # Verify has_role was called
                mock_rbac_instance.has_role.assert_called_once_with(mock_user.id, Role.SYSTEM_ADMIN)


class TestRequirePodcastAccessDependency:
    """Test require_podcast_access() dependency function."""

    @pytest.mark.asyncio
    async def test_require_podcast_access_allows_owner(self):
        """Test require_podcast_access allows podcast owner."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.role = "user"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = True

                # Call require_podcast_access
                result = await require_podcast_access(
                    podcast_id=5, request=mock_request, session=session
                )

                # Should return the user
                assert result is mock_user
                mock_get_user.assert_called_once_with(mock_request, session)
                mock_can_manage.assert_called_once_with(mock_user.user_id, 5)

    @pytest.mark.asyncio
    async def test_require_podcast_access_allows_admin(self):
        """Test require_podcast_access allows admin users."""
        # Mock admin user
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.role = "admin"
        mock_user.is_superuser = True

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                # Admin should always have access
                mock_can_manage.return_value = True

                # Call require_podcast_access
                result = await require_podcast_access(
                    podcast_id=999,  # Podcast owned by someone else
                    request=mock_request,
                    session=session,
                )

                # Should return the user
                assert result is mock_user

    @pytest.mark.asyncio
    async def test_require_podcast_access_denies_unauthorized(self):
        """Test require_podcast_access raises 403 for unauthorized users."""
        # Mock user without access
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 2
        mock_user.role = "user"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = False

                # Call require_podcast_access - should raise HTTPException
                with pytest.raises(HTTPException) as exc_info:
                    await require_podcast_access(
                        podcast_id=999, request=mock_request, session=session
                    )

                # Check exception details
                assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
                assert "permission" in exc_info.value.detail.lower()
                assert "999" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_podcast_access_includes_podcast_id_in_error(self):
        """Test require_podcast_access error message includes podcast ID."""
        # Mock user without access
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 2
        mock_user.role = "user"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = False

                # Test with specific podcast ID
                podcast_id = 123
                with pytest.raises(HTTPException) as exc_info:
                    await require_podcast_access(
                        podcast_id=podcast_id, request=mock_request, session=session
                    )

                # Error message should include the podcast ID
                assert str(podcast_id) in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_require_podcast_access_uses_rbac_service(self):
        """Test require_podcast_access uses RBACService for permission check."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.role = "user"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            # Mock RBACService
            with patch("app.auth.permissions.RBACService") as mock_rbac_class:
                mock_rbac_instance = MagicMock(spec=RBACService)
                mock_rbac_instance.can_manage_podcast = AsyncMock(return_value=True)
                mock_rbac_class.return_value = mock_rbac_instance

                # Call require_podcast_access
                await require_podcast_access(podcast_id=5, request=mock_request, session=session)

                # Verify RBACService was instantiated with session
                mock_rbac_class.assert_called_once_with(session)

                # Verify can_manage_podcast was called
                mock_rbac_instance.can_manage_podcast.assert_called_once_with(mock_user.user_id, 5)

    @pytest.mark.asyncio
    async def test_require_podcast_access_different_podcasts(self):
        """Test require_podcast_access with different podcast IDs."""
        # Mock user
        mock_user = MagicMock(spec=User)
        mock_user.user_id = 1
        mock_user.role = "user"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock RBACService to allow podcast 5 but not 10
        def mock_can_manage_impl(user_id, podcast_id):
            return podcast_id == 5

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = mock_user

            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.side_effect = mock_can_manage_impl

                # Test with allowed podcast
                result = await require_podcast_access(
                    podcast_id=5, request=mock_request, session=session
                )
                assert result is mock_user

                # Test with denied podcast
                with pytest.raises(HTTPException):
                    await require_podcast_access(
                        podcast_id=10, request=mock_request, session=session
                    )


class TestPermissionDependenciesIntegration:
    """Test permission dependencies integration scenarios."""

    @pytest.mark.asyncio
    async def test_admin_has_universal_access(self):
        """Test admin users bypass all permission checks."""
        # Mock admin user
        admin_user = MagicMock(spec=User)
        admin_user.id = 1
        admin_user.user_id = 1
        admin_user.role = "admin"
        admin_user.is_superuser = True
        admin_user.email = "admin@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Mock get_current_user
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = admin_user

            with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                mock_has_role.return_value = True

                # Admin should pass admin check
                admin_result = await require_admin(request=mock_request, session=session)
                assert admin_result is admin_user

        # Mock get_current_user again for second test
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = admin_user

            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = True

                # Admin should pass podcast access check
                podcast_result = await require_podcast_access(
                    podcast_id=999, request=mock_request, session=session
                )
                assert podcast_result is admin_user

    @pytest.mark.asyncio
    async def test_regular_user_limited_access(self):
        """Test regular users have limited access."""
        # Mock regular user
        regular_user = MagicMock(spec=User)
        regular_user.id = 2
        regular_user.user_id = 2
        regular_user.role = "user"
        regular_user.is_superuser = False
        regular_user.email = "user@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Regular user should fail admin check
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = regular_user

            with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                mock_has_role.return_value = False

                with pytest.raises(HTTPException) as exc_info:
                    await require_admin(request=mock_request, session=session)

                assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

        # Regular user should fail podcast access for other's podcasts
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = regular_user

            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = False

                with pytest.raises(HTTPException) as exc_info:
                    await require_podcast_access(
                        podcast_id=999, request=mock_request, session=session
                    )

                assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.asyncio
    async def test_permission_checks_are_independent(self):
        """Test admin and podcast permissions are checked independently."""
        # Mock user who is not admin but owns podcast
        owner_user = MagicMock(spec=User)
        owner_user.id = 2
        owner_user.user_id = 2
        owner_user.role = "user"
        owner_user.is_superuser = False
        owner_user.email = "owner@test.com"

        # Mock request
        mock_request = MagicMock(spec=Request)

        # Mock session
        session = AsyncMock(spec=AsyncSession)

        # Owner should fail admin check
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = owner_user

            with patch.object(RBACService, "has_role", new_callable=AsyncMock) as mock_has_role:
                mock_has_role.return_value = False

                with pytest.raises(HTTPException):
                    await require_admin(request=mock_request, session=session)

        # But owner should pass podcast access check for their podcast
        with patch(
            "app.api.dependencies.get_current_user", new_callable=AsyncMock
        ) as mock_get_user:
            mock_get_user.return_value = owner_user

            with patch.object(
                RBACService, "can_manage_podcast", new_callable=AsyncMock
            ) as mock_can_manage:
                mock_can_manage.return_value = True

                result = await require_podcast_access(
                    podcast_id=5,  # Their podcast
                    request=mock_request,
                    session=session,
                )

                assert result is owner_user
