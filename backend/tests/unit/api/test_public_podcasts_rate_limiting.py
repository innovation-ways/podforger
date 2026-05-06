"""
Unit tests for Public Podcasts API rate limiting fix.

Tests that the list_public_podcasts endpoint correctly handles the Response
parameter required by slowapi when rate limiting is enabled.

Bug Fix: The endpoint was missing the Response parameter, causing a 500 error
when rate limiting middleware tried to inject rate limit headers.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.public_podcasts import list_public_podcasts
from app.schemas.public_podcast import PublicPodcastListResponse


class TestPublicPodcastsRateLimiting:
    """Test that public podcasts endpoints work with rate limiting enabled."""

    @pytest.mark.asyncio
    async def test_list_public_podcasts_accepts_response_parameter(self):
        """
        Test that list_public_podcasts function accepts Response parameter.

        This test verifies the fix for the bug where the endpoint was missing
        the Response parameter required by slowapi rate limiting middleware.

        When rate limiting is enabled, slowapi expects endpoints decorated with
        @limiter.limit() to have a 'response: Response' parameter so it can
        inject rate limit headers (X-RateLimit-Limit, X-RateLimit-Remaining, etc).

        Without this parameter, slowapi raises:
        Exception: parameter `response` must be an instance of starlette.responses.Response
        """
        # Create mock objects
        mock_request = MagicMock(spec=Request)
        mock_response = MagicMock(spec=Response)
        mock_session = AsyncMock(spec=AsyncSession)
        mock_user = None  # No authentication required for public endpoint

        # Mock the PublicPodcastService to avoid database calls
        with patch("app.api.v1.public_podcasts.PublicPodcastService") as mock_service_class:
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service

            # Mock the service response
            mock_service.get_public_podcasts.return_value = {
                "podcasts": [],
                "total": 0,
            }

            # Call the endpoint function with all required parameters including Response
            result = await list_public_podcasts(
                request=mock_request,
                response=mock_response,  # This is the critical parameter for rate limiting
                search=None,
                language=None,
                topic=None,
                order_by="created_at",
                order_direction="desc",
                limit=20,
                offset=0,
                exclude_own=True,
                session=mock_session,
                current_user=mock_user,
            )

            # Verify the function completed successfully
            assert isinstance(result, PublicPodcastListResponse)
            assert result.total == 0
            assert result.items == []
            assert result.limit == 20
            assert result.offset == 0

            # Verify the service was called correctly
            mock_service.get_public_podcasts.assert_called_once()
            call_kwargs = mock_service.get_public_podcasts.call_args.kwargs
            assert call_kwargs["limit"] == 20
            assert call_kwargs["offset"] == 0
            assert call_kwargs["order_by"] == "created_at"
            assert call_kwargs["order_direction"] == "desc"
            assert call_kwargs["exclude_user_id"] is None

    @pytest.mark.asyncio
    async def test_list_public_podcasts_with_authenticated_user(self):
        """
        Test that list_public_podcasts correctly handles authenticated users.

        When a user is authenticated and exclude_own=True, the endpoint should
        pass the user's ID to the service to exclude their own podcasts from results.
        """
        # Create mock objects
        mock_request = MagicMock(spec=Request)
        mock_response = MagicMock(spec=Response)
        mock_session = AsyncMock(spec=AsyncSession)

        # Create mock user
        mock_user = MagicMock()
        mock_user.id = 123

        # Mock the PublicPodcastService
        with patch("app.api.v1.public_podcasts.PublicPodcastService") as mock_service_class:
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service

            # Mock the service response
            mock_service.get_public_podcasts.return_value = {
                "podcasts": [],
                "total": 0,
            }

            # Call the endpoint with authenticated user
            result = await list_public_podcasts(
                request=mock_request,
                response=mock_response,
                search=None,
                language=None,
                topic=None,
                order_by="created_at",
                order_direction="desc",
                limit=20,
                offset=0,
                exclude_own=True,
                session=mock_session,
                current_user=mock_user,
            )

            # Verify the service was called with the user's ID for exclusion
            call_kwargs = mock_service.get_public_podcasts.call_args.kwargs
            assert call_kwargs["exclude_user_id"] == 123

    @pytest.mark.asyncio
    async def test_list_public_podcasts_exclude_own_false(self):
        """
        Test that list_public_podcasts respects exclude_own=False parameter.

        When exclude_own is False, even authenticated users should see all podcasts
        including their own.
        """
        # Create mock objects
        mock_request = MagicMock(spec=Request)
        mock_response = MagicMock(spec=Response)
        mock_session = AsyncMock(spec=AsyncSession)

        # Create mock user
        mock_user = MagicMock()
        mock_user.id = 123

        # Mock the PublicPodcastService
        with patch("app.api.v1.public_podcasts.PublicPodcastService") as mock_service_class:
            mock_service = AsyncMock()
            mock_service_class.return_value = mock_service

            # Mock the service response
            mock_service.get_public_podcasts.return_value = {
                "podcasts": [],
                "total": 0,
            }

            # Call the endpoint with exclude_own=False
            result = await list_public_podcasts(
                request=mock_request,
                response=mock_response,
                search=None,
                language=None,
                topic=None,
                order_by="created_at",
                order_direction="desc",
                limit=20,
                offset=0,
                exclude_own=False,  # Don't exclude user's own podcasts
                session=mock_session,
                current_user=mock_user,
            )

            # Verify the service was called with exclude_user_id=None
            call_kwargs = mock_service.get_public_podcasts.call_args.kwargs
            assert call_kwargs["exclude_user_id"] is None
