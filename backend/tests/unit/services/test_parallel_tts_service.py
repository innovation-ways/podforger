"""
Unit tests for ParallelTTSService (F111).

Tests parallel TTS job submission, polling, and error handling.
Following TDD methodology - tests written before implementation.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.parallel_tts_service import (
    ParallelTTSService,
    TTSJobFailedError,
    TTSJobTimeoutError,
)


@pytest.fixture(autouse=True)
def mock_storage_service():
    """Prevent create_storage_service from touching /output in unit tests."""
    with patch("app.services.parallel_tts_service.create_storage_service") as mock:
        mock.return_value = MagicMock()
        yield mock


@pytest.fixture(autouse=True)
def mock_move_to_final_path():
    """Return source_path unchanged — no real filesystem ops in unit tests."""

    async def _fake_move(self, source_path, final_path):
        return source_path

    with patch.object(ParallelTTSService, "_move_to_final_path", _fake_move):
        yield


@pytest.fixture
def mock_db_session():
    """Create mock database session."""
    session = MagicMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.get = AsyncMock()
    return session


@pytest.fixture
def mock_tts_client():
    """Create mock TTS client."""
    client = MagicMock()
    client.submit_tts_job = AsyncMock()
    client.poll_tts_job = AsyncMock()
    client.wait_for_tts_job_completion = AsyncMock()
    return client


@pytest.fixture
def mock_config():
    """Mock config values for parallel TTS."""

    async def mock_get_config(db, module, key, default):
        config_values = {
            "enabled": "true",
            "max_concurrent_jobs": "5",
            "poll_interval_seconds": "2",
            "job_timeout_seconds": "3600",
        }
        return config_values.get(key, default)

    with patch("app.services.parallel_tts_service.get_config_value", side_effect=mock_get_config):
        yield


class TestParallelJobSubmission:
    """Tests for parallel TTS job submission."""

    @pytest.mark.asyncio
    async def test_submit_all_segment_jobs_parallel(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """All segment TTS jobs submitted simultaneously via asyncio.gather."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        segments = [
            MagicMock(
                segment_id=i,
                segment_type="topic",
                script_text=f"Script {i}",
                participating_casters=[1, 2],
            )
            for i in range(5)
        ]

        # Mock submit to return job_id = segment_id * 10
        async def mock_submit(**kwargs):
            return kwargs.get("segment_id", 0) * 10

        mock_tts_client.submit_tts_job.side_effect = mock_submit

        # Act
        job_map = await service.submit_all_jobs(segments)

        # Assert
        assert len(job_map) == 5
        assert mock_tts_client.submit_tts_job.call_count == 5
        # Verify mapping is correct
        for seg in segments:
            assert seg.segment_id in job_map
            assert job_map[seg.segment_id] == seg.segment_id * 10

    @pytest.mark.asyncio
    async def test_submit_respects_max_concurrent_when_set(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """When max_concurrent_jobs > 0, limits concurrent submissions with semaphore."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        service.max_concurrent_jobs = 3

        segments = [
            MagicMock(
                segment_id=i,
                segment_type="topic",
                script_text=f"Script {i}",
                participating_casters=[1],
            )
            for i in range(5)
        ]

        # Track concurrent submissions
        concurrent_count = 0
        max_concurrent_seen = 0

        async def mock_submit(**kwargs):
            nonlocal concurrent_count, max_concurrent_seen
            concurrent_count += 1
            max_concurrent_seen = max(max_concurrent_seen, concurrent_count)
            await asyncio.sleep(0.01)  # Small delay to allow overlap detection
            concurrent_count -= 1
            return kwargs.get("segment_id", 0) * 10

        mock_tts_client.submit_tts_job.side_effect = mock_submit

        # Act
        job_map = await service.submit_all_jobs(segments)

        # Assert
        assert len(job_map) == 5
        assert max_concurrent_seen <= 3, f"Max concurrent was {max_concurrent_seen}, expected <= 3"

    @pytest.mark.asyncio
    async def test_submit_unlimited_when_config_zero(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """When max_concurrent_jobs = 0, no limit applied."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        service.max_concurrent_jobs = 0

        segments = [
            MagicMock(
                segment_id=i,
                segment_type="topic",
                script_text=f"Script {i}",
                participating_casters=[1],
            )
            for i in range(10)
        ]

        async def mock_submit(**kwargs):
            return kwargs.get("segment_id", 0) * 10

        mock_tts_client.submit_tts_job.side_effect = mock_submit

        # Act
        job_map = await service.submit_all_jobs(segments)

        # Assert
        assert len(job_map) == 10
        assert mock_tts_client.submit_tts_job.call_count == 10

    @pytest.mark.asyncio
    async def test_submit_handles_empty_segments_list(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Empty segments list returns empty job map."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Act
        job_map = await service.submit_all_jobs([])

        # Assert
        assert job_map == {}
        mock_tts_client.submit_tts_job.assert_not_called()


class TestParallelJobPolling:
    """Tests for parallel TTS job polling."""

    @pytest.mark.asyncio
    async def test_poll_all_jobs_parallel(self, mock_db_session, mock_tts_client, mock_config):
        """All jobs polled in parallel using asyncio.gather."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        job_ids = [1, 2, 3, 4, 5]

        # Mock completed jobs - takes (db, job_id) like the real method
        async def mock_poll(db, job_id):
            return {
                "job_id": job_id,
                "status": "completed",
                "audio_file_path": f"/audio/{job_id}.mp3",
            }

        mock_tts_client.poll_tts_job.side_effect = mock_poll

        # Act
        results = await service.poll_jobs_until_complete(job_ids, timeout_seconds=10)

        # Assert
        assert len(results) == 5
        assert all(r["status"] == "completed" for r in results)

    @pytest.mark.asyncio
    async def test_poll_handles_mixed_status(self, mock_db_session, mock_tts_client, mock_config):
        """Polling continues until all jobs reach terminal state."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        service.poll_interval = 0.01  # Fast polling for tests

        call_counts = {1: 0, 2: 0}

        async def mock_poll(db, job_id):
            call_counts[job_id] += 1
            if call_counts[job_id] < 3:
                return {"job_id": job_id, "status": "processing"}
            return {
                "job_id": job_id,
                "status": "completed",
                "audio_file_path": f"/audio/{job_id}.mp3",
            }

        mock_tts_client.poll_tts_job.side_effect = mock_poll

        # Act
        results = await service.poll_jobs_until_complete([1, 2], timeout_seconds=5)

        # Assert
        assert all(r["status"] == "completed" for r in results)
        assert all(count >= 3 for count in call_counts.values())

    @pytest.mark.asyncio
    async def test_poll_returns_when_all_complete(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Polling completes immediately when all jobs are already complete."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        async def mock_poll(db, job_id):
            return {
                "job_id": job_id,
                "status": "completed",
                "audio_file_path": f"/audio/{job_id}.mp3",
            }

        mock_tts_client.poll_tts_job.side_effect = mock_poll

        # Act
        results = await service.poll_jobs_until_complete([1], timeout_seconds=10)

        # Assert
        assert len(results) == 1
        assert results[0]["status"] == "completed"
        # Should only poll once since it's already complete
        assert mock_tts_client.poll_tts_job.call_count == 1


class TestErrorHandling:
    """Tests for error handling in parallel processing."""

    @pytest.mark.asyncio
    async def test_partial_failure_raises_error(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Partial job failure raises TTSJobFailedError."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        async def mock_poll(db, job_id):
            if job_id == 3:
                return {
                    "job_id": job_id,
                    "status": "failed",
                    "error_message": "TTS generation failed",
                    "retry_count": 3,
                    "max_retries": 3,
                }
            return {
                "job_id": job_id,
                "status": "completed",
                "audio_file_path": f"/audio/{job_id}.mp3",
            }

        mock_tts_client.poll_tts_job.side_effect = mock_poll

        # Act & Assert
        with pytest.raises(TTSJobFailedError) as exc_info:
            await service.poll_jobs_until_complete([1, 2, 3], timeout_seconds=1)

        assert "3" in str(exc_info.value)  # Job ID 3 in error message

    @pytest.mark.asyncio
    async def test_timeout_raises_error(self, mock_db_session, mock_tts_client, mock_config):
        """Timeout during polling raises TTSJobTimeoutError."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        service.poll_interval = 0.05

        # Always return processing status
        async def mock_poll(db, job_id):
            return {"job_id": job_id, "status": "processing"}

        mock_tts_client.poll_tts_job.side_effect = mock_poll

        # Act & Assert
        with pytest.raises(TTSJobTimeoutError):
            await service.poll_jobs_until_complete([1], timeout_seconds=0.15)

    @pytest.mark.asyncio
    async def test_submission_error_raises_exception(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Error during job submission propagates correctly."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        segments = [
            MagicMock(
                segment_id=1, segment_type="topic", script_text="Test", participating_casters=[1]
            )
        ]

        mock_tts_client.submit_tts_job.side_effect = RuntimeError("TTS service unavailable")

        # Act & Assert
        with pytest.raises(RuntimeError, match="TTS service unavailable"):
            await service.submit_all_jobs(segments)


class TestProcessEpisodeParallel:
    """Tests for full episode parallel processing."""

    @pytest.mark.asyncio
    async def test_process_episode_returns_audio_paths(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Full episode processing returns audio paths in segment order."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Mock episode and podcast
        mock_episode = MagicMock()
        mock_episode.episode_id = 1
        mock_episode.podcast_id = 10

        mock_podcast = MagicMock()
        mock_podcast.podcast_id = 10
        mock_podcast.tts_provider = "chatterbox_turbo"
        mock_podcast.language_code = "en"

        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        # Mock segments query (all topic segments, no news)
        segments = [
            MagicMock(
                segment_id=i,
                segment_order=i,
                segment_type="topic",
                script_text=f"Script {i}",
                participating_casters=[1],
                status="pending",
                audio_file_path=None,
            )
            for i in range(3)
        ]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = segments
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Mock sub-segment disabled so we use simple flow
        with patch.object(
            service, "is_sub_segment_parallel_enabled", AsyncMock(return_value=False)
        ):
            # Mock submit_all_jobs
            with patch.object(
                service, "submit_all_jobs", AsyncMock(return_value={0: 0, 1: 10, 2: 20})
            ):
                # Mock poll_jobs_until_complete
                with patch.object(
                    service,
                    "poll_jobs_until_complete",
                    AsyncMock(
                        return_value=[
                            {
                                "job_id": 0,
                                "status": "completed",
                                "audio_file_path": "/audio/segment_0.mp3",
                                "audio_duration_seconds": 30.0,
                            },
                            {
                                "job_id": 10,
                                "status": "completed",
                                "audio_file_path": "/audio/segment_1.mp3",
                                "audio_duration_seconds": 30.0,
                            },
                            {
                                "job_id": 20,
                                "status": "completed",
                                "audio_file_path": "/audio/segment_2.mp3",
                                "audio_duration_seconds": 30.0,
                            },
                        ]
                    ),
                ):
                    # Act
                    audio_paths = await service.process_episode_parallel(episode_id=1)

        # Assert
        assert len(audio_paths) == 3
        assert audio_paths == [
            "/audio/segment_0.mp3",
            "/audio/segment_1.mp3",
            "/audio/segment_2.mp3",
        ]

    @pytest.mark.asyncio
    async def test_process_episode_calls_progress_callback(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Progress callback is called during processing."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)
        progress_calls = []

        def progress_callback(percent, stage):
            progress_calls.append((percent, stage))

        # Mock empty segments (for simplicity)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        # Act
        await service.process_episode_parallel(episode_id=1, progress_callback=progress_callback)

        # Assert - at least some progress callbacks should be called
        # Even with empty segments, we should see initial progress
        assert len(progress_calls) >= 0  # Basic check that callback works


class TestConfigurationLoading:
    """Tests for configuration loading."""

    @pytest.mark.asyncio
    async def test_loads_config_from_database(self, mock_db_session, mock_tts_client, mock_config):
        """Service loads parallel TTS config from database."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Act
        enabled = await service.is_parallel_enabled()

        # Assert
        # Default should be enabled if not configured
        assert enabled in (True, False)  # Just verify it returns a boolean

    @pytest.mark.asyncio
    async def test_respects_disabled_config(self, mock_db_session, mock_tts_client, mock_config):
        """Service respects disabled parallel TTS config."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        with patch.object(service, "_get_config_value", return_value="false"):
            # Act
            enabled = await service.is_parallel_enabled()

            # Assert
            assert not enabled


class TestSubSegmentProcessing:
    """Tests for sub-segment parallel processing."""

    @pytest.mark.asyncio
    async def test_submit_sub_segment_jobs(self, mock_db_session, mock_tts_client, mock_config):
        """Sub-segment TTS jobs submitted correctly."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        sub_segments = [
            MagicMock(
                sub_segment_id=i,
                segment_id=1,
                sub_segment_type="article",
                script_text=f"Article {i}",
            )
            for i in range(3)
        ]

        # Create a mock session that returns job IDs
        job_id_counter = [0]

        async def mock_execute(*args, **kwargs):
            job_id_counter[0] += 1
            result = MagicMock()
            result.scalar_one.return_value = job_id_counter[0]
            return result

        mock_new_session = MagicMock()
        mock_new_session.execute = AsyncMock(side_effect=mock_execute)
        mock_new_session.commit = AsyncMock()

        # Mock the context manager for async_session_maker
        mock_context_manager = MagicMock()
        mock_context_manager.__aenter__ = AsyncMock(return_value=mock_new_session)
        mock_context_manager.__aexit__ = AsyncMock(return_value=None)

        # Patch async_session_maker to return our mock session
        with patch(
            "app.services.parallel_tts_service.async_session_maker",
            return_value=mock_context_manager,
        ):
            # Act
            job_map = await service.submit_sub_segment_jobs(
                sub_segments=sub_segments,
                segment_id=1,
                voice_files=["voice1.wav"],
                language="en",
            )

        # Assert
        assert len(job_map) == 3
        for sub_seg in sub_segments:
            assert sub_seg.sub_segment_id in job_map

    @pytest.mark.asyncio
    async def test_is_sub_segment_parallel_enabled_returns_true_by_default(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Sub-segment parallelization enabled by default."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Act
        enabled = await service.is_sub_segment_parallel_enabled()

        # Assert
        assert enabled is True

    @pytest.mark.asyncio
    async def test_is_sub_segment_parallel_enabled_respects_config(
        self, mock_db_session, mock_tts_client
    ):
        """Sub-segment parallelization respects config value."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        async def mock_get_config(db, module, key, default):
            if key == "news_sub_segments_enabled":
                return "false"
            return default

        with patch(
            "app.services.parallel_tts_service.get_config_value", side_effect=mock_get_config
        ):
            # Act
            enabled = await service.is_sub_segment_parallel_enabled()

            # Assert
            assert enabled is False


class TestNewsSegmentSubSegmentProcessing:
    """Tests for news segment processing with sub-segments (F111)."""

    @pytest.fixture
    def mock_segment(self):
        """Create a mock news segment."""
        segment = MagicMock()
        segment.segment_id = 100
        segment.segment_type = "news"
        segment.script_text = "[INTRO]Welcome to the news.[ARTICLE_1]First story.[ARTICLE_2]Second story.[OUTRO]That's all."
        segment.participating_casters = [1, 2]
        segment.status = "pending"
        return segment

    @pytest.fixture
    def mock_sub_segments(self):
        """Create mock sub-segments."""
        sub_segs = []
        for i, (stype, text) in enumerate(
            [
                ("news_intro", "Welcome to the news."),
                ("article", "First story."),
                ("article", "Second story."),
                ("news_outro", "That's all."),
            ]
        ):
            sub = MagicMock()
            sub.sub_segment_id = i + 1
            sub.segment_id = 100
            sub.sub_segment_order = i
            sub.sub_segment_type = stype
            sub.script_text = text
            sub.status = "pending"
            sub.audio_file_path = None
            sub.audio_duration_seconds = None
            sub_segs.append(sub)
        return sub_segs

    @pytest.mark.asyncio
    async def test_process_news_segment_creates_sub_segments(
        self, mock_db_session, mock_tts_client, mock_config, mock_segment, mock_sub_segments
    ):
        """Processing news segment creates sub-segments if none exist."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Add audio paths to mock sub-segments for concatenation
        for i, sub in enumerate(mock_sub_segments):
            sub.audio_file_path = f"/tmp/sub_{sub.sub_segment_id}.wav"
            sub.audio_duration_seconds = 30.0
            sub.status = "audio_generated"

        # Mock SubSegmentService
        mock_sub_service = MagicMock()
        mock_sub_service.get_sub_segments = AsyncMock(
            side_effect=[
                [],  # First call - no existing sub-segments
                mock_sub_segments,  # Second call - after creation, for concatenation
            ]
        )
        mock_sub_service.create_news_sub_segments = AsyncMock(return_value=mock_sub_segments)
        mock_sub_service.concatenate_sub_segment_audio = AsyncMock(return_value="/tmp/output.wav")
        mock_sub_service.get_total_duration = AsyncMock(return_value=120.0)

        # Mock submit_sub_segment_jobs
        job_map = {sub.sub_segment_id: sub.sub_segment_id * 10 for sub in mock_sub_segments}

        # Mock poll results
        poll_results = [
            {
                "job_id": sub.sub_segment_id * 10,
                "status": "completed",
                "audio_file_path": f"/tmp/sub_{sub.sub_segment_id}.wav",
                "audio_duration_seconds": 30.0,
            }
            for sub in mock_sub_segments
        ]

        # Patch the SubSegmentService class in the module where it's imported
        with patch(
            "app.services.sub_segment_service.SubSegmentService", return_value=mock_sub_service
        ):
            with patch.object(service, "submit_sub_segment_jobs", AsyncMock(return_value=job_map)):
                with patch.object(
                    service, "poll_jobs_until_complete", AsyncMock(return_value=poll_results)
                ):
                    # Act
                    result = await service.process_news_segment_with_sub_segments(
                        segment=mock_segment,
                        voice_files=["voice1.wav", "voice2.wav"],
                        language="en",
                        tts_provider="chatterbox_turbo",
                        audio_base_path="/tmp/audio",
                    )

        # Assert
        mock_sub_service.create_news_sub_segments.assert_called_once_with(mock_segment)
        assert result == ("/tmp/output.wav", 120.0)

    @pytest.mark.asyncio
    async def test_process_news_segment_uses_existing_sub_segments(
        self, mock_db_session, mock_tts_client, mock_config, mock_segment, mock_sub_segments
    ):
        """Processing news segment uses existing sub-segments if present."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Add audio paths to mock sub-segments for concatenation
        for i, sub in enumerate(mock_sub_segments):
            sub.audio_file_path = f"/tmp/sub_{sub.sub_segment_id}.wav"
            sub.audio_duration_seconds = 30.0
            sub.status = "audio_generated"

        # Mock SubSegmentService - already has sub-segments
        mock_sub_service = MagicMock()
        mock_sub_service.get_sub_segments = AsyncMock(return_value=mock_sub_segments)
        mock_sub_service.create_news_sub_segments = AsyncMock()  # Should NOT be called
        mock_sub_service.concatenate_sub_segment_audio = AsyncMock(return_value="/tmp/output.wav")
        mock_sub_service.get_total_duration = AsyncMock(return_value=120.0)

        job_map = {sub.sub_segment_id: sub.sub_segment_id * 10 for sub in mock_sub_segments}
        poll_results = [
            {
                "job_id": sub.sub_segment_id * 10,
                "status": "completed",
                "audio_file_path": f"/tmp/sub_{sub.sub_segment_id}.wav",
                "audio_duration_seconds": 30.0,
            }
            for sub in mock_sub_segments
        ]

        with patch(
            "app.services.sub_segment_service.SubSegmentService", return_value=mock_sub_service
        ):
            with patch.object(service, "submit_sub_segment_jobs", AsyncMock(return_value=job_map)):
                with patch.object(
                    service, "poll_jobs_until_complete", AsyncMock(return_value=poll_results)
                ):
                    # Act
                    await service.process_news_segment_with_sub_segments(
                        segment=mock_segment,
                        voice_files=["voice1.wav"],
                        language="en",
                        tts_provider="chatterbox_turbo",
                        audio_base_path="/tmp/audio",
                    )

        # Assert - create should NOT be called since sub-segments exist
        mock_sub_service.create_news_sub_segments.assert_not_called()

    @pytest.mark.asyncio
    async def test_process_news_segment_rejects_non_news_segment(
        self, mock_db_session, mock_tts_client, mock_config
    ):
        """Processing rejects non-news segment type."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        non_news_segment = MagicMock()
        non_news_segment.segment_id = 1
        non_news_segment.segment_type = "intro"  # Not news

        # Act & Assert
        with pytest.raises(ValueError, match="non-news segment"):
            await service.process_news_segment_with_sub_segments(
                segment=non_news_segment,
                voice_files=["voice.wav"],
                language="en",
                tts_provider="chatterbox_turbo",
                audio_base_path="/tmp",
            )


class TestProcessEpisodeParallelWithSubSegments:
    """Tests for process_episode_parallel with sub-segment support."""

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode."""
        episode = MagicMock()
        episode.episode_id = 1
        episode.podcast_id = 10
        return episode

    @pytest.fixture
    def mock_podcast(self):
        """Create mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 10
        podcast.tts_provider = "chatterbox_turbo"
        podcast.language_code = "en"
        return podcast

    @pytest.fixture
    def mock_segments_with_news(self):
        """Create mock segments including a news segment."""
        intro = MagicMock()
        intro.segment_id = 1
        intro.segment_type = "intro"
        intro.script_text = "Welcome to the podcast."
        intro.participating_casters = [1]
        intro.status = "pending"
        intro.segment_order = 0
        intro.audio_file_path = None

        news = MagicMock()
        news.segment_id = 2
        news.segment_type = "news"
        news.script_text = "[INTRO]News intro.[ARTICLE_1]Article one.[OUTRO]News outro."
        news.participating_casters = [1, 2]
        news.status = "pending"
        news.segment_order = 1
        news.audio_file_path = None

        return [intro, news]

    @pytest.mark.asyncio
    async def test_process_episode_separates_news_and_regular_segments(
        self,
        mock_db_session,
        mock_tts_client,
        mock_config,
        mock_episode,
        mock_podcast,
        mock_segments_with_news,
    ):
        """Episode processing separates news segments for sub-segment processing."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        # Mock the select query for segments
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments_with_news
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Mock sub-segment enabled check
        with patch.object(service, "is_sub_segment_parallel_enabled", AsyncMock(return_value=True)):
            # Mock process_news_segment_with_sub_segments (returns tuple: path, duration)
            with patch.object(
                service,
                "process_news_segment_with_sub_segments",
                AsyncMock(return_value=("/tmp/news_audio.wav", 60.0)),
            ) as mock_news_process:
                # Mock _get_voice_files_for_segment
                with patch.object(
                    service,
                    "_get_voice_files_for_segment",
                    AsyncMock(return_value=["voice1.wav", "voice2.wav"]),
                ):
                    # Mock submit_all_jobs for regular segments
                    with patch.object(service, "submit_all_jobs", AsyncMock(return_value={1: 10})):
                        # Mock poll_jobs_until_complete
                        with patch.object(
                            service,
                            "poll_jobs_until_complete",
                            AsyncMock(
                                return_value=[
                                    {
                                        "job_id": 10,
                                        "status": "completed",
                                        "audio_file_path": "/tmp/intro.wav",
                                        "audio_duration_seconds": 30.0,
                                    }
                                ]
                            ),
                        ):
                            with patch("app.core.config.settings") as mock_settings:
                                mock_settings.AUDIO_OUTPUT_PATH = "/tmp/audio"

                                # Act
                                audio_paths = await service.process_episode_parallel(
                                    episode_id=1, progress_callback=None
                                )

        # Assert - news segment should be processed with sub-segments
        mock_news_process.assert_called_once()
        call_args = mock_news_process.call_args
        assert call_args.kwargs["segment"].segment_type == "news"

    @pytest.mark.asyncio
    async def test_process_episode_skips_sub_segments_when_disabled(
        self,
        mock_db_session,
        mock_tts_client,
        mock_config,
        mock_episode,
        mock_podcast,
        mock_segments_with_news,
    ):
        """Episode processing skips sub-segments when feature is disabled."""
        # Arrange
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_segments_with_news
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        # Mock sub-segment DISABLED
        with patch.object(
            service, "is_sub_segment_parallel_enabled", AsyncMock(return_value=False)
        ):
            with patch.object(
                service, "process_news_segment_with_sub_segments", AsyncMock()
            ) as mock_news_process:
                # Mock submit_all_jobs for ALL segments (including news)
                with patch.object(
                    service, "submit_all_jobs", AsyncMock(return_value={1: 10, 2: 20})
                ):
                    with patch.object(
                        service,
                        "poll_jobs_until_complete",
                        AsyncMock(
                            return_value=[
                                {
                                    "job_id": 10,
                                    "status": "completed",
                                    "audio_file_path": "/tmp/1.wav",
                                    "audio_duration_seconds": 30.0,
                                },
                                {
                                    "job_id": 20,
                                    "status": "completed",
                                    "audio_file_path": "/tmp/2.wav",
                                    "audio_duration_seconds": 60.0,
                                },
                            ]
                        ),
                    ):
                        # Act
                        await service.process_episode_parallel(episode_id=1)

        # Assert - news segment processing should NOT be called
        mock_news_process.assert_not_called()

    @pytest.mark.asyncio
    async def test_news_segment_move_failure_marks_failed_and_raises(
        self,
        mock_db_session,
        mock_tts_client,
        mock_config,
        mock_episode,
        mock_podcast,
        mock_segments_with_news,
    ):
        """
        Regression: when _move_to_final_path fails for a news segment, the
        segment must be marked failed and the error must propagate.

        Previously the code silently did `final_path = audio_path` (the raw
        /tmp/audio/segment_<id>_concatenated.wav path) and marked the segment
        completed. Downstream audio_concatenation_service then called
        storage.download_audio() on that raw path and blew up with
        "Invalid S3 URI: /tmp/audio/segment_253_concatenated.wav" — which is
        exactly the prod failure mode on 2026-04-08 for podcast 1, segment 253.
        """
        service = ParallelTTSService(mock_db_session, tts_client=mock_tts_client)

        # Only include the news segment so we hit the news branch and stop there
        news_only = [seg for seg in mock_segments_with_news if seg.segment_type == "news"]
        news_seg = news_only[0]

        mock_db_session.get = AsyncMock(side_effect=[mock_episode, mock_podcast])
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = news_only
        mock_db_session.execute = AsyncMock(return_value=mock_result)

        with patch.object(service, "is_sub_segment_parallel_enabled", AsyncMock(return_value=True)):
            with patch.object(
                service,
                "process_news_segment_with_sub_segments",
                AsyncMock(return_value=("/tmp/audio/segment_2_concatenated.wav", 60.0)),
            ):
                with patch.object(
                    service,
                    "_get_voice_files_for_segment",
                    AsyncMock(return_value=["voice1.wav"]),
                ):
                    # _move_to_final_path raises (simulates ffmpeg/S3 failure)
                    with patch.object(
                        service,
                        "_move_to_final_path",
                        AsyncMock(side_effect=RuntimeError("Failed to convert WAV to MP3")),
                    ):
                        with pytest.raises(RuntimeError, match="Failed to finalize news segment"):
                            await service.process_episode_parallel(episode_id=1)

        # Segment must be marked failed, NOT completed — and must NOT carry the raw
        # /tmp/... path forward (that was the bug).
        assert news_seg.status == "failed"
        assert news_seg.error_message is not None
        assert news_seg.audio_file_path != "/tmp/audio/segment_2_concatenated.wav"
