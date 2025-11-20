"""
Unit tests for Episode Publishing Control (F025).

Tests publish and unpublish endpoints with mocked dependencies to verify
business logic in isolation.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from fastapi import HTTPException, status

from app.api.v1.episodes import publish_episode, unpublish_episode
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User


class TestPublishEndpointBusinessLogic:
    """Test suite for publish_episode endpoint business logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def mock_request(self):
        """Create mock FastAPI request."""
        request = Mock()
        request.client = Mock()
        request.client.host = "192.168.1.1"
        request.headers = {"user-agent": "Mozilla/5.0"}
        return request

    @pytest.fixture
    def mock_current_user(self):
        """Create mock current user."""
        user = Mock(spec=User)
        user.user_id = 123
        user.email = "test@example.com"
        return user

    @pytest.fixture
    def mock_tier_service(self):
        """Create mock tier service."""
        service = AsyncMock()
        service.check_feature_access = AsyncMock(return_value=True)
        service.get_user_tier = AsyncMock(return_value="pro")
        return service

    @pytest.fixture
    def mock_audit_logger(self):
        """Create mock audit logger."""
        audit = AsyncMock()
        audit.log_success = AsyncMock(return_value=1)
        audit.log_failure = AsyncMock(return_value=2)
        return audit

    @pytest.fixture
    def mock_rate_limiter(self):
        """Create mock rate limiter."""
        limiter = AsyncMock()
        limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
        return limiter

    @pytest.fixture
    def mock_episode(self, mock_current_user):
        """Create mock episode with podcast."""
        episode = Mock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 10
        episode.title = "Test Episode"
        episode.status = "completed"
        episode.is_public = False
        episode.published_at = None

        # Mock podcast relationship
        podcast = Mock(spec=Podcast)
        podcast.user_id = mock_current_user.user_id
        episode.podcast = podcast

        return episode

    @pytest.mark.asyncio
    async def test_publish_rate_limit_exceeded(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_tier_service,
        mock_audit_logger,
    ):
        """Test publish endpoint returns 429 when rate limit exceeded."""
        episode_id = 1

        # Mock rate limiter to return False (rate limit exceeded)
        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=False)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 429 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await publish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    tier_service=mock_tier_service,
                    audit=mock_audit_logger,
                )

            # Verify exception details
            assert exc_info.value.status_code == status.HTTP_429_TOO_MANY_REQUESTS
            assert "rate limit exceeded" in str(exc_info.value.detail).lower()

            # Verify rate limiter was called with correct params
            mock_limiter.check_publishing_rate_limit.assert_called_once_with(
                user_id=mock_current_user.user_id,
                ip_address=mock_request.client.host,
                user_agent=mock_request.headers.get("user-agent"),
            )

    @pytest.mark.asyncio
    async def test_publish_episode_not_found(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_tier_service,
        mock_audit_logger,
    ):
        """Test publish endpoint returns 404 when episode not found."""
        episode_id = 999

        # Mock database query to return None
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=None)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 404 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await publish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    tier_service=mock_tier_service,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
            assert "not found" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_publish_not_owner(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_tier_service,
        mock_audit_logger,
        mock_episode,
    ):
        """Test publish endpoint returns 403 when user is not owner."""
        episode_id = 1

        # Set podcast owner to different user
        mock_episode.podcast.user_id = 999  # Different from current_user.user_id

        # Mock database query to return episode
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_episode)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 403 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await publish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    tier_service=mock_tier_service,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
            assert "permission" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_publish_tier_restriction(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_tier_service,
        mock_audit_logger,
        mock_episode,
    ):
        """Test publish endpoint returns 403 when user has free tier."""
        episode_id = 1

        # Mock tier service to deny access
        mock_tier_service.check_feature_access = AsyncMock(return_value=False)
        mock_tier_service.get_user_tier = AsyncMock(return_value="free")

        # Mock database query to return episode
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_episode)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 403 HTTPException with tier restriction details
            with pytest.raises(HTTPException) as exc_info:
                await publish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    tier_service=mock_tier_service,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
            detail = exc_info.value.detail
            assert detail["error_code"] == "TIER_RESTRICTION"
            assert detail["current_tier"] == "free"
            assert detail["required_tier"] == "pro"
            assert "/pricing" in detail["upgrade_url"]

    @pytest.mark.asyncio
    async def test_publish_invalid_status(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_tier_service,
        mock_audit_logger,
        mock_episode,
    ):
        """Test publish endpoint returns 400 when episode not completed."""
        episode_id = 1

        # Set episode status to non-completed
        mock_episode.status = "generating_content"

        # Mock database query to return episode
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_episode)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 400 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await publish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    tier_service=mock_tier_service,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
            detail = exc_info.value.detail
            assert detail["error_code"] == "INVALID_STATUS"
            assert detail["current_status"] == "generating_content"


class TestUnpublishEndpointBusinessLogic:
    """Test suite for unpublish_episode endpoint business logic."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def mock_request(self):
        """Create mock FastAPI request."""
        request = Mock()
        request.client = Mock()
        request.client.host = "192.168.1.1"
        request.headers = {"user-agent": "Mozilla/5.0"}
        return request

    @pytest.fixture
    def mock_current_user(self):
        """Create mock current user."""
        user = Mock(spec=User)
        user.user_id = 123
        user.email = "test@example.com"
        user.is_superuser = False
        return user

    @pytest.fixture
    def mock_admin_user(self):
        """Create mock admin user."""
        user = Mock(spec=User)
        user.user_id = 999
        user.email = "admin@example.com"
        user.is_superuser = True
        return user

    @pytest.fixture
    def mock_audit_logger(self):
        """Create mock audit logger."""
        audit = AsyncMock()
        audit.log_success = AsyncMock(return_value=1)
        return audit

    @pytest.fixture
    def mock_public_episode(self, mock_current_user):
        """Create mock public episode."""
        episode = Mock(spec=Episode)
        episode.episode_id = 1
        episode.podcast_id = 10
        episode.title = "Test Episode"
        episode.status = "completed"
        episode.is_public = True
        episode.published_at = datetime.utcnow()

        # Mock podcast relationship
        podcast = Mock(spec=Podcast)
        podcast.user_id = mock_current_user.user_id
        episode.podcast = podcast

        return episode

    @pytest.mark.asyncio
    async def test_unpublish_rate_limit_exceeded(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_audit_logger,
    ):
        """Test unpublish endpoint returns 429 when rate limit exceeded."""
        episode_id = 1

        # Mock rate limiter to return False (rate limit exceeded)
        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=False)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 429 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await unpublish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    @pytest.mark.asyncio
    async def test_unpublish_not_owner_not_admin(
        self,
        mock_db,
        mock_request,
        mock_current_user,
        mock_audit_logger,
        mock_public_episode,
    ):
        """Test unpublish endpoint returns 403 when user is neither owner nor admin."""
        episode_id = 1

        # Set podcast owner to different user
        mock_public_episode.podcast.user_id = 999  # Different from current_user.user_id
        mock_current_user.is_superuser = False

        # Mock database query to return episode
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_public_episode)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should raise 403 HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await unpublish_episode(
                    episode_id=episode_id,
                    request=mock_request,
                    db=mock_db,
                    current_user=mock_current_user,
                    audit=mock_audit_logger,
                )

            assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
            assert "permission" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_unpublish_admin_can_unpublish_others_episode(
        self,
        mock_db,
        mock_request,
        mock_admin_user,
        mock_audit_logger,
        mock_public_episode,
    ):
        """Test admin can unpublish episodes they don't own."""
        episode_id = 1

        # Set podcast owner to different user, but current user is admin
        mock_public_episode.podcast.user_id = 123  # Different from admin user
        original_owner_id = mock_public_episode.podcast.user_id

        # Mock database query to return episode
        mock_result = AsyncMock()
        mock_result.scalar_one_or_none = Mock(return_value=mock_public_episode)
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("app.api.v1.episodes.EpisodePublishingRateLimiter") as MockRateLimiter:
            mock_limiter = AsyncMock()
            mock_limiter.check_publishing_rate_limit = AsyncMock(return_value=True)
            MockRateLimiter.return_value = mock_limiter

            # Should succeed
            response = await unpublish_episode(
                episode_id=episode_id,
                request=mock_request,
                db=mock_db,
                current_user=mock_admin_user,
                audit=mock_audit_logger,
            )

            # Verify response
            assert response.episode_id == episode_id
            assert response.is_public is False
            assert response.published_at is None

            # Verify audit log was called with admin_action=True
            audit_call = mock_audit_logger.log_success.call_args
            assert audit_call is not None
            action_details = audit_call.kwargs["action_details"]
            assert action_details["admin_action"] is True
            assert action_details["original_owner_id"] == original_owner_id


class TestRateLimiterService:
    """Test suite for EpisodePublishingRateLimiter service."""

    @pytest.mark.asyncio
    async def test_rate_limiter_tracks_publish_and_unpublish(self):
        """Test rate limiter counts both publish and unpublish actions."""
        from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter

        # Mock database session
        mock_db = AsyncMock()
        mock_result = AsyncMock()
        mock_result.scalar = Mock(return_value=5)  # 5 actions in last minute
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.commit = AsyncMock()

        # Create rate limiter
        limiter = EpisodePublishingRateLimiter(mock_db)

        # Check rate limit (should pass with 5 actions)
        result = await limiter.check_publishing_rate_limit(
            user_id=123,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_when_limit_exceeded(self):
        """Test rate limiter blocks when 10+ actions in last minute."""
        from app.services.episode_publishing_rate_limiter import EpisodePublishingRateLimiter

        # Mock database session
        mock_db = AsyncMock()
        mock_result = AsyncMock()
        mock_result.scalar = Mock(return_value=10)  # 10 actions in last minute (at limit)
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.add = Mock()
        mock_db.commit = AsyncMock()

        # Create rate limiter
        limiter = EpisodePublishingRateLimiter(mock_db)

        # Check rate limit (should fail with 10 actions)
        result = await limiter.check_publishing_rate_limit(
            user_id=123,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
        )

        assert result is False

        # Verify security incident was logged
        assert mock_db.add.called
        incident = mock_db.add.call_args[0][0]
        assert incident.incident_type == "episode_publishing_rate_limit_exceeded"
        assert incident.severity == "medium"
        assert incident.user_id == 123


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
