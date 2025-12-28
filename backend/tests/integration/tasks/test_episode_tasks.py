"""
Unit tests for tasks/episode_tasks.py - Episode Generation Tasks.

Tests background tasks for episode lifecycle automation including:
- Episode content generation
- State transitions
- Topic discovery
- Script generation

Target: 90%+ coverage (complex async task module)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime

from app.tasks.episode_tasks import (
    generate_episode_content_task,
    transition_episode_state_task,
    discover_topics_task,
    generate_episode_scripts_task,
)
from app.services.episode_state_machine import InvalidTransitionError
from app.models import Episode
from app.models.podcast import Podcast


# =============================================================================
# Test: generate_episode_content_task
# =============================================================================


class TestGenerateEpisodeContentTask:
    """Tests for generate_episode_content_task - episode content generation."""

    @pytest.mark.asyncio
    async def test_successful_content_generation(self):
        """Test successful episode content generation workflow."""
        # Arrange
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode
        mock_service.select_and_associate_articles.return_value = {"selected_count": 10}

        mock_task_service = AsyncMock()
        mock_task_service.enqueue = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            result = await generate_episode_content_task(payload)

        # Assert
        assert result["status"] == "success"
        assert result["episode_id"] == 123
        assert result["article_count"] == 10
        mock_service.transition_state.assert_any_call(
            episode_id=123, new_state="generating_content"
        )
        mock_service.transition_state.assert_any_call(episode_id=123, new_state="generating_topics")
        mock_task_service.enqueue.assert_called_once()

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id in payload raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="episode_id is required"):
            await generate_episode_content_task(payload)

    @pytest.mark.asyncio
    async def test_episode_not_found_returns_error(self):
        """Test episode not found returns error response."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        payload = {"episode_id": 999}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            # Act
            result = await generate_episode_content_task(payload)

        # Assert
        assert result["status"] == "error"
        assert "not found" in result["message"].lower()

    @pytest.mark.asyncio
    async def test_invalid_transition_error_handled(self):
        """Test InvalidTransitionError is caught and episode marked as failed."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = InvalidTransitionError("Invalid transition")

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        # Act
                        result = await generate_episode_content_task(payload)

        # Assert
        assert result["status"] == "error"
        assert "Invalid transition" in result["message"]

    @pytest.mark.asyncio
    async def test_general_exception_sends_email_alert(self):
        """Test general exception triggers email alert."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.select_and_associate_articles.side_effect = Exception("Database error")

        mock_email_alerting = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch("app.tasks.episode_tasks.email_alerting", mock_email_alerting):
                            # Act
                            result = await generate_episode_content_task(payload)

        # Assert
        assert result["status"] == "error"
        mock_email_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_episode_context_used(self):
        """Test episode_context is properly used."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode
        mock_service.select_and_associate_articles.return_value = {"selected_count": 5}

        mock_task_service = AsyncMock()
        mock_context = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch(
                    "app.tasks.episode_tasks.episode_context", return_value=mock_context
                ) as mock_ctx:
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_content_task(payload)

        # Assert
        mock_ctx.assert_called_once_with(episode_id=123)

    @pytest.mark.asyncio
    async def test_track_stage_called_for_all_stages(self):
        """Test track_stage is called for each workflow stage."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode
        mock_service.select_and_associate_articles.return_value = {"selected_count": 5}

        mock_task_service = AsyncMock()
        mock_track = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch(
                        "app.tasks.episode_tasks.track_stage", return_value=mock_track
                    ) as mock_tracker:
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_content_task(payload)

        # Assert - verify all stage names were tracked
        stage_names = [call[1]["stage_name"] for call in mock_tracker.call_args_list]
        assert "transition_generating_content" in stage_names
        assert "select_articles" in stage_names
        assert "transition_generating_topics" in stage_names
        assert "queue_topic_discovery" in stage_names

    @pytest.mark.asyncio
    async def test_task_queuing_with_correct_payload(self):
        """Test topic discovery task is queued with correct payload."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"
        mock_podcast.content_areas = []

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 456
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode
        mock_service.select_and_associate_articles.return_value = {"selected_count": 5}

        mock_task_service = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_content_task(payload)

        # Assert
        mock_task_service.enqueue.assert_called_once_with(
            task_type="topic_discovery",
            payload={"podcast_id": 456, "episode_id": 123, "target_count": 3},
            priority=1,
        )


# =============================================================================
# Test: transition_episode_state_task
# =============================================================================


class TestTransitionEpisodeStateTask:
    """Tests for transition_episode_state_task - generic state transition."""

    @pytest.mark.asyncio
    async def test_successful_state_transition(self):
        """Test successful episode state transition."""
        mock_session = AsyncMock()
        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.status = "generating_audio"

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                # Act
                result = await transition_episode_state_task(
                    episode_id=123, new_state="generating_audio"
                )

        # Assert
        assert result["status"] == "success"
        assert result["episode_id"] == 123
        assert result["current_state"] == "generating_audio"
        mock_service.transition_state.assert_called_once_with(
            episode_id=123, new_state="generating_audio"
        )

    @pytest.mark.asyncio
    async def test_invalid_transition_returns_error(self):
        """Test invalid state transition returns error."""
        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = InvalidTransitionError("Cannot transition")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                # Act
                result = await transition_episode_state_task(
                    episode_id=123, new_state="invalid_state"
                )

        # Assert
        assert result["status"] == "error"
        assert "Cannot transition" in result["message"]

    @pytest.mark.asyncio
    async def test_general_exception_returns_error(self):
        """Test general exception returns error response."""
        mock_session = AsyncMock()
        mock_service = AsyncMock()
        mock_service.transition_state.side_effect = Exception("Database error")

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                # Act
                result = await transition_episode_state_task(
                    episode_id=123, new_state="generating_audio"
                )

        # Assert
        assert result["status"] == "error"
        assert "Database error" in result["message"]

    @pytest.mark.asyncio
    async def test_logging_on_success(self):
        """Test success logging includes episode ID and state."""
        mock_session = AsyncMock()
        mock_episode = MagicMock(spec=Episode)
        mock_episode.status = "completed"

        mock_service = AsyncMock()
        mock_service.transition_state.return_value = mock_episode

        mock_logger = MagicMock()

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch("app.tasks.episode_tasks.EpisodeService", return_value=mock_service):
                with patch("app.tasks.episode_tasks.logger", mock_logger):
                    # Act
                    await transition_episode_state_task(episode_id=123, new_state="completed")

        # Assert
        mock_logger.info.assert_called_once()


# =============================================================================
# Test: discover_topics_task
# =============================================================================


class TestDiscoverTopicsTask:
    """Tests for discover_topics_task - topic discovery from articles."""

    @pytest.mark.asyncio
    async def test_successful_topic_discovery_with_existing_topics(self):
        """Test successful topic discovery using existing topics."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.created_date = datetime(2025, 1, 1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        # Mock services
        mock_article_service = AsyncMock()
        mock_article_service.select_articles.return_value = []

        mock_topic_service = AsyncMock()
        mock_existing_topics = [
            MagicMock(topic_id=1),
            MagicMock(topic_id=2),
            MagicMock(topic_id=3),
        ]
        mock_topic_service.select_topics_for_episode.return_value = mock_existing_topics

        mock_episode_service = AsyncMock()
        mock_episode_service.transition_state.return_value = mock_episode

        mock_task_service = AsyncMock()

        payload = {"podcast_id": 1, "episode_id": 123, "target_count": 3}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.article_selection_service.ArticleSelectionService",
                return_value=mock_article_service,
            ):
                with patch(
                    "app.services.topic_discovery_service.TopicDiscoveryService",
                    return_value=mock_topic_service,
                ):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.episode_context"):
                            with patch("app.tasks.episode_tasks.track_stage"):
                                with patch(
                                    "app.services.task_queue_service.TaskQueueService",
                                    return_value=mock_task_service,
                                ):
                                    # Act
                                    await discover_topics_task(payload)

        # Assert
        mock_topic_service.select_topics_for_episode.assert_called_once()
        mock_topic_service.discover_topics.assert_not_called()  # Existing topics were enough
        mock_session.commit.assert_called()

    @pytest.mark.asyncio
    async def test_topic_discovery_with_new_topics(self):
        """Test topic discovery when new topics need to be discovered."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.created_date = datetime(2025, 1, 1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        # Mock services
        mock_article_service = AsyncMock()
        mock_classification = MagicMock(article_id=1)
        mock_article_service.select_articles.return_value = [mock_classification]

        mock_article = MagicMock(article_id=1)
        mock_session.get.side_effect = [mock_article]

        mock_topic_service = AsyncMock()
        mock_topic_service.select_topics_for_episode.return_value = []  # No existing
        mock_discovered_topics = [
            MagicMock(topic_id=1),
            MagicMock(topic_id=2),
            MagicMock(topic_id=3),
        ]
        mock_topic_service.discover_topics.return_value = mock_discovered_topics

        mock_episode_service = AsyncMock()
        mock_episode_service.transition_state.return_value = mock_episode

        mock_task_service = AsyncMock()

        payload = {"podcast_id": 1, "episode_id": 123, "target_count": 3}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.article_selection_service.ArticleSelectionService",
                return_value=mock_article_service,
            ):
                with patch(
                    "app.services.topic_discovery_service.TopicDiscoveryService",
                    return_value=mock_topic_service,
                ):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.episode_context"):
                            with patch("app.tasks.episode_tasks.track_stage"):
                                with patch(
                                    "app.services.task_queue_service.TaskQueueService",
                                    return_value=mock_task_service,
                                ):
                                    # Act
                                    await discover_topics_task(payload)

        # Assert
        mock_topic_service.discover_topics.assert_called_once()

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id raises ValueError."""
        payload = {"episode_id": 123}

        with pytest.raises(ValueError, match="podcast_id and episode_id are required"):
            await discover_topics_task(payload)

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        payload = {"podcast_id": 1}

        with pytest.raises(ValueError, match="podcast_id and episode_id are required"):
            await discover_topics_task(payload)

    @pytest.mark.asyncio
    async def test_episode_not_found_raises_error(self):
        """Test episode not found raises ValueError."""
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        payload = {"podcast_id": 1, "episode_id": 999}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session

            with pytest.raises(ValueError, match="Episode 999 not found"):
                await discover_topics_task(payload)

    @pytest.mark.asyncio
    async def test_exception_sends_email_alert_and_fails_episode(self):
        """Test exception triggers email alert and fails episode."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.created_date = datetime(2025, 1, 1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_article_service = AsyncMock()
        mock_article_service.select_articles.side_effect = Exception("Selection failed")

        mock_email_alerting = AsyncMock()
        mock_episode_service = AsyncMock()

        payload = {"podcast_id": 1, "episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.article_selection_service.ArticleSelectionService",
                return_value=mock_article_service,
            ):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch("app.tasks.episode_tasks.email_alerting", mock_email_alerting):
                            with patch(
                                "app.tasks.episode_tasks.EpisodeService",
                                return_value=mock_episode_service,
                            ):
                                with pytest.raises(Exception, match="Selection failed"):
                                    await discover_topics_task(payload)

        # Assert
        mock_email_alerting.send_alert.assert_called_once()
        mock_episode_service.transition_state.assert_called_with(episode_id=123, new_state="failed")

    @pytest.mark.asyncio
    async def test_topics_assigned_to_episode_in_order(self):
        """Test topics are assigned to episode in correct order."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.created_date = datetime(2025, 1, 1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        # Mock services
        mock_article_service = AsyncMock()
        mock_article_service.select_articles.return_value = []

        mock_topic_service = AsyncMock()
        mock_topics = [
            MagicMock(topic_id=1),
            MagicMock(topic_id=2),
            MagicMock(topic_id=3),
        ]
        mock_topic_service.select_topics_for_episode.return_value = mock_topics

        mock_episode_service = AsyncMock()
        mock_task_service = AsyncMock()

        payload = {"podcast_id": 1, "episode_id": 123, "target_count": 3}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.article_selection_service.ArticleSelectionService",
                return_value=mock_article_service,
            ):
                with patch(
                    "app.services.topic_discovery_service.TopicDiscoveryService",
                    return_value=mock_topic_service,
                ):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.episode_context"):
                            with patch("app.tasks.episode_tasks.track_stage"):
                                with patch(
                                    "app.services.task_queue_service.TaskQueueService",
                                    return_value=mock_task_service,
                                ):
                                    # Act
                                    await discover_topics_task(payload)

        # Assert - check session.add was called 3 times for EpisodeTopic
        assert mock_session.add.call_count == 3

    @pytest.mark.asyncio
    async def test_script_generation_task_queued_after_success(self):
        """Test script generation task is queued after successful topic discovery."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.created_date = datetime(2025, 1, 1)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_article_service = AsyncMock()
        mock_article_service.select_articles.return_value = []

        mock_topic_service = AsyncMock()
        mock_topic_service.select_topics_for_episode.return_value = [
            MagicMock(topic_id=1),
            MagicMock(topic_id=2),
            MagicMock(topic_id=3),
        ]

        mock_episode_service = AsyncMock()
        mock_task_service = AsyncMock()

        payload = {"podcast_id": 1, "episode_id": 123, "target_count": 3}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.article_selection_service.ArticleSelectionService",
                return_value=mock_article_service,
            ):
                with patch(
                    "app.services.topic_discovery_service.TopicDiscoveryService",
                    return_value=mock_topic_service,
                ):
                    with patch(
                        "app.tasks.episode_tasks.EpisodeService", return_value=mock_episode_service
                    ):
                        with patch("app.tasks.episode_tasks.episode_context"):
                            with patch("app.tasks.episode_tasks.track_stage"):
                                with patch(
                                    "app.services.task_queue_service.TaskQueueService",
                                    return_value=mock_task_service,
                                ):
                                    # Act
                                    await discover_topics_task(payload)

        # Assert
        mock_task_service.enqueue.assert_called_once_with(
            task_type="generate_episode_scripts", payload={"episode_id": 123}, priority=1
        )


# =============================================================================
# Test: generate_episode_scripts_task
# =============================================================================


class TestGenerateEpisodeScriptsTask:
    """Tests for generate_episode_scripts_task - script generation."""

    @pytest.mark.asyncio
    async def test_successful_script_generation(self):
        """Test successful episode script generation."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast
        mock_episode.status = "generating_audio"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_workflow_service = AsyncMock()
        mock_workflow_service.generate_scripts_for_existing_episode.return_value = mock_episode

        mock_task_service = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.episode_workflow_service.EpisodeWorkflowService",
                return_value=mock_workflow_service,
            ):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_scripts_task(payload)

        # Assert
        mock_workflow_service.generate_scripts_for_existing_episode.assert_called_once_with(
            episode_id=123
        )
        mock_task_service.enqueue.assert_called_once()

    @pytest.mark.asyncio
    async def test_missing_episode_id_raises_error(self):
        """Test missing episode_id raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="episode_id is required"):
            await generate_episode_scripts_task(payload)

    @pytest.mark.asyncio
    async def test_exception_sends_email_alert(self):
        """Test exception triggers email alert."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_workflow_service = AsyncMock()
        mock_workflow_service.generate_scripts_for_existing_episode.side_effect = Exception(
            "Script error"
        )

        mock_email_alerting = AsyncMock()
        mock_episode_service = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.episode_workflow_service.EpisodeWorkflowService",
                return_value=mock_workflow_service,
            ):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch("app.tasks.episode_tasks.email_alerting", mock_email_alerting):
                            with patch(
                                "app.tasks.episode_tasks.EpisodeService",
                                return_value=mock_episode_service,
                            ):
                                with pytest.raises(Exception, match="Script error"):
                                    await generate_episode_scripts_task(payload)

        # Assert
        mock_email_alerting.send_alert.assert_called_once()

    @pytest.mark.asyncio
    async def test_audio_generation_task_queued_after_success(self):
        """Test audio generation task is queued after script generation."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_workflow_service = AsyncMock()
        mock_workflow_service.generate_scripts_for_existing_episode.return_value = mock_episode

        mock_task_service = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.episode_workflow_service.EpisodeWorkflowService",
                return_value=mock_workflow_service,
            ):
                with patch("app.tasks.episode_tasks.episode_context"):
                    with patch("app.tasks.episode_tasks.track_stage"):
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_scripts_task(payload)

        # Assert
        mock_task_service.enqueue.assert_called_once_with(
            task_type="generate_episode_audio", payload={"episode_id": 123}, priority=1
        )

    @pytest.mark.asyncio
    async def test_episode_context_and_stage_tracking_used(self):
        """Test episode_context and track_stage are properly used."""
        mock_session = AsyncMock()
        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.title = "Tech Podcast"

        mock_episode = MagicMock(spec=Episode)
        mock_episode.episode_id = 123
        mock_episode.podcast_id = 1
        mock_episode.podcast = mock_podcast

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_episode
        mock_session.execute.return_value = mock_result

        mock_workflow_service = AsyncMock()
        mock_workflow_service.generate_scripts_for_existing_episode.return_value = mock_episode

        mock_task_service = AsyncMock()
        mock_context = AsyncMock()
        mock_track = AsyncMock()

        payload = {"episode_id": 123}

        with patch("app.tasks.episode_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.services.episode_workflow_service.EpisodeWorkflowService",
                return_value=mock_workflow_service,
            ):
                with patch(
                    "app.tasks.episode_tasks.episode_context", return_value=mock_context
                ) as mock_ctx:
                    with patch(
                        "app.tasks.episode_tasks.track_stage", return_value=mock_track
                    ) as mock_tracker:
                        with patch(
                            "app.services.task_queue_service.TaskQueueService",
                            return_value=mock_task_service,
                        ):
                            # Act
                            await generate_episode_scripts_task(payload)

        # Assert
        mock_ctx.assert_called_once_with(episode_id=123)
        assert mock_tracker.call_count == 2  # generate_episode_scripts, queue_audio_generation
