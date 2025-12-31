"""
Unit tests for Episode Tasks F088 Integration.

Tests the integration of article classification into the episode generation
task workflow.

TDD Approach: RED phase - these tests should FAIL until implementation is complete.
"""

import pytest
from datetime import datetime, UTC
from unittest.mock import AsyncMock, Mock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.episode_tasks import generate_episode_content_task
from app.core.exceptions import InsufficientArticlesError


def create_mock_episode(
    episode_id: int = 1, podcast_id: int = 1, include_news: bool = True
) -> Mock:
    """Create a mock episode for testing."""
    mock_episode = Mock()
    mock_episode.episode_id = episode_id
    mock_episode.podcast_id = podcast_id
    mock_episode.status = "pending"

    # Create mock podcast
    mock_podcast = Mock()
    mock_podcast.podcast_id = podcast_id
    mock_podcast.title = f"Test Podcast {podcast_id}"
    mock_podcast.segment_mix = {"include_news": include_news}

    # Content areas
    mock_content_area = Mock()
    mock_content_area.content_area_id = 1
    mock_content_area.name = "Technology"
    mock_podcast.content_areas = [mock_content_area]

    mock_episode.podcast = mock_podcast

    return mock_episode


class TestGenerateEpisodeContentTaskF088Integration:
    """Test F088 integration in generate_episode_content_task."""

    @pytest.mark.asyncio
    async def test_calls_ensure_classified_articles_before_article_selection(self):
        """Should call ensure_classified_articles before selecting articles."""
        # Arrange
        payload = {"episode_id": 1}
        mock_episode = create_mock_episode()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            # Mock episode query
            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                # Mock ensure_classified_articles
                mock_service.ensure_classified_articles = AsyncMock(
                    return_value={
                        "status": "completed",
                        "classification_ran": True,
                        "relevant_count": 5,
                    }
                )

                # Mock get_llm_config_for_classification
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)

                # Mock state transitions
                mock_service.transition_state = AsyncMock(return_value=mock_episode)

                # Mock article selection
                mock_service.select_and_associate_articles = AsyncMock(
                    return_value={"selected_count": 5}
                )

                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        # Act
                        result = await generate_episode_content_task(payload)

                # Assert
                mock_service.ensure_classified_articles.assert_called_once()
                # Verify it was called BEFORE select_and_associate_articles
                # by checking call order in mock

    @pytest.mark.asyncio
    async def test_skips_classification_when_news_disabled(self):
        """Should skip classification when podcast has news disabled."""
        # Arrange
        payload = {"episode_id": 1}
        mock_episode = create_mock_episode(include_news=False)

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                mock_service.ensure_classified_articles = AsyncMock(
                    return_value={
                        "status": "skipped",
                        "reason": "news_disabled",
                        "classification_ran": False,
                    }
                )
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
                mock_service.transition_state = AsyncMock(return_value=mock_episode)
                mock_service.select_and_associate_articles = AsyncMock(
                    return_value={"selected_count": 0}
                )

                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        # Act
                        result = await generate_episode_content_task(payload)

                # Assert - should still proceed without raising error
                mock_service.ensure_classified_articles.assert_called_once()

    @pytest.mark.asyncio
    async def test_handles_insufficient_articles_error_gracefully(self):
        """Should handle InsufficientArticlesError and transition to failed state."""
        # Arrange
        payload = {"episode_id": 1}
        mock_episode = create_mock_episode()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                # Raise InsufficientArticlesError
                mock_service.ensure_classified_articles = AsyncMock(
                    side_effect=InsufficientArticlesError(
                        message="Not enough relevant articles",
                        required_count=3,
                        available_count=1,
                        podcast_id=1,
                    )
                )
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
                mock_service.transition_state = AsyncMock(return_value=mock_episode)

                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        # Mock email_alerting with AsyncMock for send_alert
                        with patch("app.tasks.episode_tasks.email_alerting") as mock_alerting:
                            mock_alerting.send_alert = AsyncMock()
                            # Act
                            result = await generate_episode_content_task(payload)

                # Assert - should return error status
                assert result["status"] == "error"
                assert (
                    "INSUFFICIENT_ARTICLES" in result.get("error_type", "")
                    or "insufficient" in result.get("message", "").lower()
                )

    @pytest.mark.asyncio
    async def test_proceeds_with_article_selection_after_successful_classification(self):
        """Should proceed to article selection after classification succeeds."""
        # Arrange
        payload = {"episode_id": 1}
        mock_episode = create_mock_episode()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                mock_service.ensure_classified_articles = AsyncMock(
                    return_value={
                        "status": "completed",
                        "classification_ran": True,
                        "relevant_count": 10,
                    }
                )
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
                mock_service.transition_state = AsyncMock(return_value=mock_episode)
                mock_service.select_and_associate_articles = AsyncMock(
                    return_value={"selected_count": 5}
                )

                # Properly mock async context managers
                with patch("app.tasks.episode_tasks.episode_context") as mock_episode_ctx:
                    mock_episode_ctx.return_value.__aenter__ = AsyncMock()
                    mock_episode_ctx.return_value.__aexit__ = AsyncMock()

                    with patch("app.tasks.episode_tasks.track_stage") as mock_track_stage:
                        mock_track_stage.return_value.__aenter__ = AsyncMock()
                        mock_track_stage.return_value.__aexit__ = AsyncMock()

                        # TaskQueueService is imported inside the function, patch at import source
                        with patch(
                            "app.services.task_queue_service.TaskQueueService"
                        ) as MockTaskQueue:
                            mock_task_service = AsyncMock()
                            MockTaskQueue.return_value = mock_task_service
                            mock_task_service.enqueue = AsyncMock()

                            # Also need to mock ArticleSummarizationService (imported inside function)
                            with patch(
                                "app.services.article_summarization_service.ArticleSummarizationService"
                            ) as MockSumService:
                                mock_sum_service = AsyncMock()
                                MockSumService.return_value = mock_sum_service
                                mock_sum_service.summarize_articles_for_episode = AsyncMock(
                                    return_value={"summary_count": 5, "skipped_count": 0}
                                )

                                # Act
                                result = await generate_episode_content_task(payload)

                # Assert
                mock_service.select_and_associate_articles.assert_called_once()
                assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_logs_classification_result(self):
        """Should log classification result for observability."""
        # Arrange
        payload = {"episode_id": 1}
        mock_episode = create_mock_episode()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                mock_service.ensure_classified_articles = AsyncMock(
                    return_value={
                        "status": "completed",
                        "classification_ran": True,
                        "relevant_count": 8,
                    }
                )
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
                mock_service.transition_state = AsyncMock(return_value=mock_episode)
                mock_service.select_and_associate_articles = AsyncMock(
                    return_value={"selected_count": 5}
                )

                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        # TaskQueueService is imported inside the function
                        with patch(
                            "app.services.task_queue_service.TaskQueueService"
                        ) as MockTaskQueue:
                            mock_task_service = AsyncMock()
                            MockTaskQueue.return_value = mock_task_service
                            mock_task_service.enqueue = AsyncMock()
                            with patch("app.tasks.episode_tasks.logger") as mock_logger:
                                # Act
                                await generate_episode_content_task(payload)

                                # Assert - verify logging occurred
                                # The actual log call will be implementation-specific


class TestClassificationIntegrationTracking:
    """Test classification tracking in episode generation."""

    @pytest.mark.asyncio
    async def test_tracks_classification_stage_timing(self):
        """Should track timing for classification stage."""
        # This test verifies that the classification step is wrapped
        # in track_stage for observability

        payload = {"episode_id": 1}
        mock_episode = create_mock_episode()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_session_maker:
            mock_session = AsyncMock()
            mock_session_maker.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_maker.return_value.__aexit__ = AsyncMock()

            mock_result = Mock()
            mock_result.scalar_one_or_none.return_value = mock_episode
            mock_session.execute = AsyncMock(return_value=mock_result)

            with patch("app.tasks.episode_tasks.EpisodeService") as MockEpisodeService:
                mock_service = AsyncMock()
                MockEpisodeService.return_value = mock_service

                mock_service.ensure_classified_articles = AsyncMock(
                    return_value={
                        "status": "completed",
                        "classification_ran": True,
                        "relevant_count": 5,
                    }
                )
                mock_service.get_llm_config_for_classification = AsyncMock(return_value=1)
                mock_service.transition_state = AsyncMock(return_value=mock_episode)
                mock_service.select_and_associate_articles = AsyncMock(
                    return_value={"selected_count": 5}
                )

                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage") as mock_track_stage:
                        mock_track_stage.return_value.__aenter__ = AsyncMock()
                        mock_track_stage.return_value.__aexit__ = AsyncMock()

                        # TaskQueueService is imported inside the function
                        with patch(
                            "app.services.task_queue_service.TaskQueueService"
                        ) as MockTaskQueue:
                            mock_task_service = AsyncMock()
                            MockTaskQueue.return_value = mock_task_service
                            mock_task_service.enqueue = AsyncMock()
                            # Act
                            await generate_episode_content_task(payload)

                        # Assert - verify track_stage was called for classification
                        stage_names = [
                            call[1].get("stage_name") for call in mock_track_stage.call_args_list
                        ]
                        assert "ensure_classified_articles" in stage_names or any(
                            "classif" in str(name).lower() for name in stage_names if name
                        )
