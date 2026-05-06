"""
Unit tests for auth/permissions.py - F071 Updated Tests.

Tests demonstrate the new pattern for testing permissions with Request objects.

F071 Update: Tests updated for cookie-based authentication.
"""

import pytest
from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import AsyncMock, MagicMock, patch

from app.auth.permissions import require_admin, require_podcast_access
from app.models.user import User
from app.services.rbac_service import RBACService, Role


class TestRequireAdminF071:
    """Test require_admin() with F071 cookie-based auth."""

    @pytest.mark.asyncio
    async def test_require_admin_allows_admin_user(self):
        """Test require_admin allows user with admin role."""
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

        # Mock get_current_user to return mock_user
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


class TestRequirePodcastAccessF071:
    """Test require_podcast_access() with F071 cookie-based auth."""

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
