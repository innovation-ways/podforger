"""
Unit tests for Episode Publishing Control (F025).

Tests publish and unpublish endpoints with mocked dependencies to verify
business logic in isolation.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch

from app.models.user import User


class TestIsPublicFilter:
    """Test suite for is_public filter in list_episodes endpoint."""

    @pytest.mark.asyncio
    async def test_list_episodes_includes_is_public_filter_in_service_call(self):
        """Test list_episodes passes is_public filter to service."""
        from app.api.v1.episodes import list_episodes

        # Mock dependencies
        mock_db = AsyncMock()
        mock_current_user = Mock(spec=User)
        mock_current_user.user_id = 123
        mock_audit_logger = AsyncMock()
        mock_audit_logger.log_success = AsyncMock()

        # Mock service
        mock_service_result = {
            "total": 5,
            "page": 1,
            "per_page": 20,
            "items": [],
        }

        with patch("app.api.v1.episodes.EpisodeService") as MockService:
            mock_service_instance = AsyncMock()
            mock_service_instance.check_podcast_access = AsyncMock(return_value=True)
            mock_service_instance.list_episodes = AsyncMock(return_value=mock_service_result)
            MockService.return_value = mock_service_instance

            # Call endpoint with is_public filter
            await list_episodes(
                podcast_id=1,
                page=1,
                per_page=20,
                status=None,
                is_public=True,  # Filter for public episodes only
                db=mock_db,
                current_user=mock_current_user,
                audit=mock_audit_logger,
            )

            # Verify service was called with is_public_filter
            service_call = mock_service_instance.list_episodes.call_args
            assert service_call.kwargs["is_public_filter"] is True
