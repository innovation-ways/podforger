"""
Unit tests for Episode Management API endpoints.

Following TDD methodology - these tests define expected API behavior.
Tests use mocks to isolate API layer from service layer.

Coverage:
- GET /api/v1/podcasts/{podcast_id}/episodes - List episodes
- GET /api/v1/episodes/{episode_id} - Get episode detail
- POST /api/v1/episodes/generate - Trigger generation
- GET /api/v1/episodes/{episode_id}/status - Get status
- POST /api/v1/episodes/{episode_id}/retry - Retry failed
- DELETE /api/v1/episodes/{episode_id} - Delete episode
- GET /api/v1/episodes/{episode_id}/download - Download URL
- GET /api/v1/episodes/{episode_id}/statistics - Statistics
- Authentication and authorization checks
- Error handling (404, 403, 401, 400)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from fastapi import status as http_status
from decimal import Decimal
from datetime import datetime

# Import the router and dependencies
from app.api.v1.episodes import (
    router,
    list_episodes,
    get_episode_detail,
    trigger_episode_generation,
    get_episode_status,
    retry_episode,
    delete_episode,
    get_episode_audio_url,
    get_episode_statistics,
)
from app.schemas.episode import (
    EpisodeListResponse,
    EpisodeDetailResponse,
    EpisodeGenerationRequest,
    EpisodeGenerationResponse,
    EpisodeStatusResponse,
    EpisodeRetryResponse,
    EpisodeStatisticsResponse,
)


class TestListEpisodes:
    """Unit tests for GET /podcasts/{podcast_id}/episodes endpoint."""

    @pytest.mark.asyncio
    async def test_list_episodes_success(self):
        """Should return paginated episode list for authenticated user with access."""
        # Arrange
        podcast_id = 1
        user_id = 1
        page = 1
        per_page = 20

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.list_episodes.return_value = {
            "total": 2,
            "page": 1,
            "per_page": 20,
            "items": [
                {
                    "episode_id": 2,
                    "podcast_id": 1,
                    "episode_number": 2,
                    "title": "Episode 2",
                    "status": "completed",
                    "total_cost_usd": 1.5,
                },
                {
                    "episode_id": 1,
                    "podcast_id": 1,
                    "episode_number": 1,
                    "title": "Episode 1",
                    "status": "completed",
                    "total_cost_usd": 1.2,
                },
            ],
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await list_episodes(
                podcast_id=podcast_id,
                page=page,
                per_page=per_page,
                status=None,
                db=mock_db,
                user_id=user_id,
                audit=mock_audit,
            )

        # Assert
        assert result.total == 2
        assert len(result.items) == 2
        assert result.items[0].episode_number == 2
        mock_service.check_podcast_access.assert_called_once_with(user_id, podcast_id, required_role="viewer")
        mock_service.list_episodes.assert_called_once_with(
            podcast_id=podcast_id, page=page, per_page=per_page, status_filter=None
        )
        mock_audit.log_success.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_episodes_with_status_filter(self):
        """Should filter episodes by status."""
        # Arrange
        podcast_id = 1
        user_id = 1
        status_filter = "completed"

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.list_episodes.return_value = {
            "total": 1,
            "page": 1,
            "per_page": 20,
            "items": [
                {
                    "episode_id": 1,
                    "podcast_id": 1,
                    "episode_number": 1,
                    "title": "Episode 1",
                    "status": "completed",
                    "total_cost_usd": 1.2,
                }
            ],
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await list_episodes(
                podcast_id=podcast_id,
                page=1,
                per_page=20,
                status=status_filter,
                db=mock_db,
                user_id=user_id,
                audit=mock_audit,
            )

        # Assert
        assert result.total == 1
        assert result.items[0].status == "completed"
        mock_service.list_episodes.assert_called_once_with(
            podcast_id=podcast_id, page=1, per_page=20, status_filter=status_filter
        )

    @pytest.mark.asyncio
    async def test_list_episodes_access_denied(self):
        """Should return 403 when user doesn't have access to podcast."""
        # Arrange
        podcast_id = 1
        user_id = 2

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await list_episodes(
                    podcast_id=podcast_id,
                    page=1,
                    per_page=20,
                    status=None,
                    db=mock_db,
                    user_id=user_id,
                    audit=mock_audit,
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN
        assert "do not have access" in str(exc_info.value.detail)
        mock_audit.log_access_denied.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_episodes_pagination(self):
        """Should respect pagination parameters."""
        # Arrange
        podcast_id = 1
        user_id = 1
        page = 2
        per_page = 10

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.list_episodes.return_value = {
            "total": 25,
            "page": 2,
            "per_page": 10,
            "items": [],
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await list_episodes(
                podcast_id=podcast_id,
                page=page,
                per_page=per_page,
                status=None,
                db=mock_db,
                user_id=user_id,
                audit=mock_audit,
            )

        # Assert
        assert result.page == 2
        assert result.per_page == 10
        assert result.total == 25
        mock_service.list_episodes.assert_called_once_with(
            podcast_id=podcast_id, page=page, per_page=per_page, status_filter=None
        )


class TestGetEpisodeDetail:
    """Unit tests for GET /episodes/{episode_id} endpoint."""

    @pytest.mark.asyncio
    async def test_get_episode_detail_success(self):
        """Should return detailed episode information for authenticated user."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "podcast_title": "Test Podcast",
            "episode_number": 1,
            "title": "Episode 1",
            "description": "Test description",
            "status": "completed",
            "total_cost_usd": 1.5,
            "segments": [
                {
                    "segment_id": 1,
                    "episode_id": 1,
                    "topic_id": None,
                    "segment_type": "intro",
                    "segment_order": 0,
                    "script_text": "Welcome to the podcast",
                    "participating_casters": [1],
                    "audio_file_path": None,
                    "duration_seconds": None,
                    "status": "completed",
                    "llm_config_id": None,
                    "llm_cost": None,
                    "created_at": datetime.now(),
                    "updated_at": datetime.now(),
                }
            ],
            "articles": [],
        }
        mock_service.check_podcast_access.return_value = True

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await get_episode_detail(
                episode_id=episode_id, db=mock_db, user_id=user_id
            )

        # Assert
        assert result.episode_id == episode_id
        assert result.title == "Episode 1"
        assert len(result.segments) == 1
        mock_service.get_episode_detail.assert_called_once_with(episode_id)
        mock_service.check_podcast_access.assert_called_once_with(user_id, 1, required_role="viewer")

    @pytest.mark.asyncio
    async def test_get_episode_detail_not_found(self):
        """Should return 404 when episode doesn't exist."""
        # Arrange
        episode_id = 999
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.side_effect = ValueError("Episode not found")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_detail(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND
        assert "Episode not found" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_get_episode_detail_access_denied(self):
        """Should return 403 when user doesn't have access to episode's podcast."""
        # Arrange
        episode_id = 1
        user_id = 2

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "title": "Episode 1",
        }
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_detail(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN
        assert "do not have access" in str(exc_info.value.detail)


class TestTriggerEpisodeGeneration:
    """Unit tests for POST /episodes/generate endpoint."""

    @pytest.mark.asyncio
    async def test_trigger_generation_success(self):
        """Should trigger episode generation and return 202 Accepted."""
        # Arrange
        podcast_id = 1
        user_id = 1
        request = EpisodeGenerationRequest(podcast_id=podcast_id)

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.trigger_episode_generation.return_value = {
            "episode_id": 1,
            "podcast_id": podcast_id,
            "episode_number": 1,
            "status": "pending",
        }

        mock_task_queue = AsyncMock()
        mock_task_queue.enqueue.return_value = "task_123"

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with patch("app.services.task_queue_service.TaskQueueService", return_value=mock_task_queue):
                result = await trigger_episode_generation(
                    request=request, db=mock_db, user_id=user_id, audit=mock_audit
                )

        # Assert
        assert result.episode_id == 1
        assert result.status == "pending"
        assert result.podcast_id == podcast_id
        mock_service.check_podcast_access.assert_called_once_with(
            user_id, podcast_id, required_role="editor"
        )
        mock_service.trigger_episode_generation.assert_called_once_with(podcast_id)
        mock_task_queue.enqueue.assert_called_once()
        mock_audit.log_success.assert_called_once()

    @pytest.mark.asyncio
    async def test_trigger_generation_access_denied(self):
        """Should return 403 when user doesn't have editor role."""
        # Arrange
        podcast_id = 1
        user_id = 2
        request = EpisodeGenerationRequest(podcast_id=podcast_id)

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await trigger_episode_generation(
                    request=request, db=mock_db, user_id=user_id, audit=mock_audit
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN
        assert "editor access" in str(exc_info.value.detail)
        mock_audit.log_access_denied.assert_called_once()


class TestGetEpisodeStatus:
    """Unit tests for GET /episodes/{episode_id}/status endpoint."""

    @pytest.mark.asyncio
    async def test_get_status_success(self):
        """Should return episode generation status with progress."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_status_detail.return_value = {
            "episode_id": 1,
            "status": "generating_audio",
            "total_segments": 5,
            "completed_segments": 3,
            "progress_percent": 60,
        }
        mock_service.get_episode_detail.return_value = {"podcast_id": 1}
        mock_service.check_podcast_access.return_value = True

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await get_episode_status(
                episode_id=episode_id, db=mock_db, user_id=user_id
            )

        # Assert
        assert result.episode_id == episode_id
        assert result.status == "generating_audio"
        assert result.progress_percent == 60
        assert result.total_segments == 5
        assert result.completed_segments == 3

    @pytest.mark.asyncio
    async def test_get_status_not_found(self):
        """Should return 404 when episode doesn't exist."""
        # Arrange
        episode_id = 999
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_status_detail.side_effect = ValueError("Episode not found")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_status(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND


class TestRetryEpisode:
    """Unit tests for POST /episodes/{episode_id}/retry endpoint."""

    @pytest.mark.asyncio
    async def test_retry_episode_success(self):
        """Should retry failed episode and return 202 Accepted."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "status": "failed",
        }
        mock_service.check_podcast_access.return_value = True
        mock_service.retry_episode.return_value = {
            "episode_id": 1,
            "status": "pending",
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await retry_episode(
                episode_id=episode_id, db=mock_db, user_id=user_id
            )

        # Assert
        assert result.episode_id == episode_id
        assert result.status == "pending"
        mock_service.retry_episode.assert_called_once_with(episode_id)

    @pytest.mark.asyncio
    async def test_retry_episode_not_failed(self):
        """Should return 400 when episode is not in failed status."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "status": "completed",
        }
        mock_service.check_podcast_access.return_value = True
        mock_service.retry_episode.side_effect = ValueError("Episode must be in failed status")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await retry_episode(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_400_BAD_REQUEST
        assert "failed status" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_retry_episode_access_denied(self):
        """Should return 403 when user doesn't have editor access."""
        # Arrange
        episode_id = 1
        user_id = 2

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "status": "failed",
        }
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await retry_episode(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN


class TestDeleteEpisode:
    """Unit tests for DELETE /episodes/{episode_id} endpoint."""

    @pytest.mark.asyncio
    async def test_delete_episode_success(self):
        """Should delete episode and return 204 No Content."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "title": "Episode to Delete",
            "status": "completed",
        }
        mock_service.check_podcast_access.return_value = True
        mock_service.delete_episode.return_value = None

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await delete_episode(
                episode_id=episode_id, db=mock_db, user_id=user_id, audit=mock_audit
            )

        # Assert
        assert result is None  # 204 No Content
        mock_service.delete_episode.assert_called_once_with(episode_id)
        mock_audit.log_success.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_episode_not_found(self):
        """Should return 404 when episode doesn't exist."""
        # Arrange
        episode_id = 999
        user_id = 1

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.side_effect = ValueError("Episode not found")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await delete_episode(
                    episode_id=episode_id, db=mock_db, user_id=user_id, audit=mock_audit
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND
        mock_audit.log_failure.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_episode_access_denied(self):
        """Should return 403 when user doesn't have editor access."""
        # Arrange
        episode_id = 1
        user_id = 2

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "title": "Episode",
        }
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await delete_episode(
                    episode_id=episode_id, db=mock_db, user_id=user_id, audit=mock_audit
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN
        mock_audit.log_access_denied.assert_called_once()


class TestGetEpisodeAudioURL:
    """Unit tests for GET /episodes/{episode_id}/download endpoint."""

    @pytest.mark.asyncio
    async def test_get_audio_url_success(self):
        """Should generate presigned S3 URL for audio download."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "audio_file_path": "s3://bucket/episode1.mp3",
        }
        mock_service.check_podcast_access.return_value = True

        mock_audio_service = MagicMock()
        mock_audio_service.generate_download_url.return_value = "https://s3.amazonaws.com/signed-url"

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with patch("app.api.v1.episodes.AudioFileService", return_value=mock_audio_service):
                result = await get_episode_audio_url(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        # Assert
        assert result["episode_id"] == episode_id
        assert "download_url" in result
        assert result["expires_in_hours"] == 24
        mock_audio_service.generate_download_url.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_audio_url_no_audio_file(self):
        """Should return 404 when episode has no audio file."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "audio_file_path": None,
        }
        mock_service.check_podcast_access.return_value = True

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_audio_url(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND
        assert "audio file not available" in str(exc_info.value.detail).lower()


class TestGetEpisodeStatistics:
    """Unit tests for GET /episodes/{episode_id}/statistics endpoint."""

    @pytest.mark.asyncio
    async def test_get_statistics_success(self):
        """Should return calculated episode statistics."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
        }
        mock_service.check_podcast_access.return_value = True
        mock_service.calculate_episode_statistics.return_value = {
            "total_segments": 5,
            "total_duration_seconds": 900,
            "total_cost_usd": 2.5,
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await get_episode_statistics(
                episode_id=episode_id, db=mock_db, user_id=user_id
            )

        # Assert
        assert result.total_segments == 5
        assert result.total_duration_seconds == 900
        assert result.total_cost_usd == 2.5
        mock_service.calculate_episode_statistics.assert_called_once_with(episode_id)

    @pytest.mark.asyncio
    async def test_get_statistics_not_found(self):
        """Should return 404 when episode doesn't exist."""
        # Arrange
        episode_id = 999
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.side_effect = ValueError("Episode not found")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_statistics(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_statistics_access_denied(self):
        """Should return 403 when user doesn't have access."""
        # Arrange
        episode_id = 1
        user_id = 2

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
        }
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_statistics(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN


class TestAuthenticationAndAuthorization:
    """Unit tests for authentication and authorization checks."""

    @pytest.mark.asyncio
    async def test_viewer_role_can_list_episodes(self):
        """Should allow viewer role to list episodes."""
        # Arrange
        podcast_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.list_episodes.return_value = {
            "total": 0,
            "page": 1,
            "per_page": 20,
            "items": [],
        }

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            result = await list_episodes(
                podcast_id=podcast_id,
                page=1,
                per_page=20,
                status=None,
                db=mock_db,
                user_id=user_id,
                audit=mock_audit,
            )

        # Assert
        mock_service.check_podcast_access.assert_called_once_with(
            user_id, podcast_id, required_role="viewer"
        )

    @pytest.mark.asyncio
    async def test_editor_role_required_for_generation(self):
        """Should require editor role for episode generation."""
        # Arrange
        podcast_id = 1
        user_id = 1
        request = EpisodeGenerationRequest(podcast_id=podcast_id)

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = True
        mock_service.trigger_episode_generation.return_value = {
            "episode_id": 1,
            "podcast_id": podcast_id,
            "episode_number": 1,
            "status": "pending",
        }

        mock_task_queue = AsyncMock()
        mock_task_queue.enqueue.return_value = "task_123"

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with patch("app.services.task_queue_service.TaskQueueService", return_value=mock_task_queue):
                await trigger_episode_generation(
                    request=request, db=mock_db, user_id=user_id, audit=mock_audit
                )

        # Assert
        mock_service.check_podcast_access.assert_called_once_with(
            user_id, podcast_id, required_role="editor"
        )

    @pytest.mark.asyncio
    async def test_editor_role_required_for_delete(self):
        """Should require editor role for episode deletion."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.return_value = {
            "episode_id": 1,
            "podcast_id": 1,
            "title": "Episode",
        }
        mock_service.check_podcast_access.return_value = True
        mock_service.delete_episode.return_value = None

        # Act
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            await delete_episode(
                episode_id=episode_id, db=mock_db, user_id=user_id, audit=mock_audit
            )

        # Assert
        mock_service.check_podcast_access.assert_called_once_with(
            user_id, 1, required_role="editor"
        )


class TestErrorHandling:
    """Unit tests for error handling across all endpoints."""

    @pytest.mark.asyncio
    async def test_handle_service_exceptions(self):
        """Should handle service layer exceptions gracefully."""
        # Arrange
        episode_id = 1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.side_effect = Exception("Database error")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(Exception) as exc_info:
                await get_episode_detail(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert "Database error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_invalid_episode_id(self):
        """Should handle invalid episode ID."""
        # Arrange
        episode_id = -1
        user_id = 1

        mock_db = AsyncMock()
        mock_service = AsyncMock()
        mock_service.get_episode_detail.side_effect = ValueError("Invalid episode ID")

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await get_episode_detail(
                    episode_id=episode_id, db=mock_db, user_id=user_id
                )

        assert exc_info.value.status_code == http_status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_invalid_podcast_id(self):
        """Should handle invalid podcast ID."""
        # Arrange
        podcast_id = -1
        user_id = 1

        mock_db = AsyncMock()
        mock_audit = AsyncMock()
        mock_service = AsyncMock()
        mock_service.check_podcast_access.return_value = False

        # Act & Assert
        with patch("app.api.v1.episodes.EpisodeService", return_value=mock_service):
            with pytest.raises(HTTPException) as exc_info:
                await list_episodes(
                    podcast_id=podcast_id,
                    page=1,
                    per_page=20,
                    status=None,
                    db=mock_db,
                    user_id=user_id,
                    audit=mock_audit,
                )

        assert exc_info.value.status_code == http_status.HTTP_403_FORBIDDEN
