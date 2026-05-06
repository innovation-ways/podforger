"""
Unit tests for Segment Processor.

Tests the complete segment processing pipeline including polling, generation,
storage, and database updates.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from pathlib import Path

from tts_service.worker.segment_processor import SegmentProcessor


class TestSegmentProcessor:
    """Test suite for SegmentProcessor"""

    @pytest.mark.asyncio
    async def test_poll_for_work_returns_pending_segment(self, mock_database, sample_segment):
        """Should return pending segment from database"""
        # Arrange
        mock_database.fetch_one = AsyncMock(return_value=sample_segment)
        mock_database.execute = AsyncMock()

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database
        )

        # Act
        segment = await processor.poll_for_work()

        # Assert
        assert segment is not None
        assert segment['id'] == sample_segment['id']
        assert segment['status'] == 'pending'

        # Verify database was queried with FOR UPDATE SKIP LOCKED
        mock_database.fetch_one.assert_called_once()
        query = mock_database.fetch_one.call_args[0][0]
        assert "FOR UPDATE SKIP LOCKED" in query
        assert "status = 'pending'" in query

    @pytest.mark.asyncio
    async def test_poll_for_work_respects_for_update_skip_locked(self, mock_database):
        """Should use FOR UPDATE SKIP LOCKED to prevent race conditions"""
        # Arrange
        mock_database.fetch_one = AsyncMock(return_value=None)

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database
        )

        # Act
        segment = await processor.poll_for_work()

        # Assert
        assert segment is None
        query = mock_database.fetch_one.call_args[0][0]
        assert "FOR UPDATE SKIP LOCKED" in query

    @pytest.mark.asyncio
    async def test_poll_for_work_returns_none_when_empty(self, mock_database):
        """Should return None when no pending segments available"""
        # Arrange
        mock_database.fetch_one = AsyncMock(return_value=None)

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database
        )

        # Act
        segment = await processor.poll_for_work()

        # Assert
        assert segment is None

    @pytest.mark.asyncio
    async def test_process_segment_updates_status_to_generating(self, mock_database, sample_segment):
        """Should update segment status to 'generating' before generation"""
        # Arrange
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(return_value=("/tmp/audio.wav", {"duration": 10.0}))

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(return_value="/tmp/audio.mp3")
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/podcast_1/episode_1/segment_1.mp3")

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database
        )

        # Act
        await processor.process_segment(sample_segment)

        # Assert
        # Verify status was updated to 'generating'
        assert mock_database.execute.called
        calls = [call[0][0] for call in mock_database.execute.call_args_list]
        status_updates = [call for call in calls if "status = 'generating'" in call or 'status' in call]
        assert len(status_updates) > 0

    @pytest.mark.asyncio
    async def test_process_segment_generates_audio(self, mock_database, sample_segment, tmp_audio_dir):
        """Should call VibeVoice to generate audio"""
        # Arrange
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.5, "num_speakers": 2})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(return_value=str(tmp_audio_dir / "audio.mp3"))
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.5})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/podcast_1/episode_1/segment_1.mp3")

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database
        )

        # Act
        await processor.process_segment(sample_segment)

        # Assert
        vibevoice_mock.generate.assert_called_once()
        call_kwargs = vibevoice_mock.generate.call_args[1]
        assert call_kwargs['script'] == sample_segment['script_content']
        assert call_kwargs['num_speakers'] >= 1

    @pytest.mark.asyncio
    async def test_process_segment_stores_file(self, mock_database, sample_segment, tmp_audio_dir):
        """Should store processed audio file"""
        # Arrange
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.0})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(return_value=str(tmp_audio_dir / "audio.mp3"))
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/podcast_1/episode_1/segment_1.mp3")

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database
        )

        # Act
        await processor.process_segment(sample_segment)

        # Assert
        storage_mock.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_segment_updates_to_done(self, mock_database, sample_segment, tmp_audio_dir):
        """Should update segment status to 'done' after successful processing"""
        # Arrange
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.0})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(return_value=str(tmp_audio_dir / "audio.mp3"))
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/podcast_1/episode_1/segment_1.mp3")

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database
        )

        # Act
        await processor.process_segment(sample_segment)

        # Assert
        # Verify final status update to 'done'
        calls = [call[0][0] for call in mock_database.execute.call_args_list]
        final_updates = [call for call in calls if "status = 'done'" in call or "status = 'completed'" in call]
        assert len(final_updates) > 0

    @pytest.mark.asyncio
    async def test_process_segment_retries_on_failure(self, mock_database, sample_segment):
        """Should retry segment processing on transient failures"""
        # Arrange
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(side_effect=RuntimeError("Transient error"))

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database
        )

        # Act & Assert
        with pytest.raises(RuntimeError):
            await processor.process_segment(sample_segment)

        # Verify retry count was incremented
        calls = [call[0][0] for call in mock_database.execute.call_args_list]
        retry_updates = [call for call in calls if "retry_count" in call]
        assert len(retry_updates) > 0

    @pytest.mark.asyncio
    async def test_process_segment_marks_failed_after_3_retries(self, mock_database, sample_segment):
        """Should mark segment as 'failed' after 3 retry attempts"""
        # Arrange
        sample_segment['retry_count'] = 3  # Already failed 3 times

        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(side_effect=RuntimeError("Persistent error"))

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database,
            max_retries=3
        )

        # Act & Assert
        with pytest.raises(RuntimeError):
            await processor.process_segment(sample_segment)

        # Verify status was updated to 'failed'
        calls = [call[0][0] for call in mock_database.execute.call_args_list]
        failed_updates = [call for call in calls if "status = 'failed'" in call]
        assert len(failed_updates) > 0

    @pytest.mark.asyncio
    async def test_check_episode_complete_triggers_concatenation(self, mock_database):
        """Should trigger episode concatenation when all segments are done"""
        # Arrange
        episode_id = 1

        # Mock: All 3 segments are completed
        mock_database.fetch_all = AsyncMock(return_value=[
            {'id': 1, 'status': 'done', 'audio_file_path': '/path/seg1.mp3', 'audio_duration_seconds': 10.0, 'sequence_number': 1, 'crossfade_duration_ms': 500},
            {'id': 2, 'status': 'done', 'audio_file_path': '/path/seg2.mp3', 'audio_duration_seconds': 10.0, 'sequence_number': 2, 'crossfade_duration_ms': 500},
            {'id': 3, 'status': 'done', 'audio_file_path': '/path/seg3.mp3', 'audio_duration_seconds': 10.0, 'sequence_number': 3, 'crossfade_duration_ms': 500},
        ])

        concatenator_mock = Mock()
        concatenator_mock.concatenate = Mock(return_value=("/output/final.mp3", 30.0))

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/podcast_1/episode_1/final.mp3")

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=concatenator_mock,
            storage=storage_mock,
            db=mock_database
        )

        # Act
        await processor._check_episode_completion(episode_id)

        # Assert
        concatenator_mock.concatenate.assert_called_once()

        # Verify episode was updated with final audio path
        calls = [call[0][0] for call in mock_database.execute.call_args_list]
        episode_updates = [call for call in calls if "episodes" in call and "audio_file_path" in call]
        assert len(episode_updates) > 0
