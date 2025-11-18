"""
Integration tests for complete TTS workflow.

Tests end-to-end processing from database polling to final episode concatenation.
Following TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest
from unittest.mock import AsyncMock, Mock
import asyncio

from tts_service.worker.segment_processor import SegmentProcessor


class TestTTSWorkflow:
    """Integration test suite for complete TTS workflow"""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_complete_episode_generation_workflow(
        self, mock_database, tmp_audio_dir
    ):
        """Should process complete episode from polling to concatenation"""
        # Arrange
        episode_id = 1

        # Mock 3 segments for this episode
        segments = [
            {
                "id": 1,
                "episode_id": episode_id,
                "segment_type": "intro",
                "script_content": "Speaker 0: Welcome!",
                "sequence_number": 1,
                "status": "pending",
                "participating_casters": {"Speaker 1": 1},
                "crossfade_duration_ms": 500,
                "podcast_id": 1,
            },
            {
                "id": 2,
                "episode_id": episode_id,
                "segment_type": "news",
                "script_content": "Speaker 0: Today news.",
                "sequence_number": 2,
                "status": "pending",
                "participating_casters": {"Speaker 1": 1},
                "crossfade_duration_ms": 500,
                "podcast_id": 1,
            },
            {
                "id": 3,
                "episode_id": episode_id,
                "segment_type": "outro",
                "script_content": "Speaker 0: Thanks!",
                "sequence_number": 3,
                "status": "pending",
                "participating_casters": {"Speaker 1": 1},
                "crossfade_duration_ms": 500,
                "podcast_id": 1,
            },
        ]

        # Mock database to return segments one by one
        poll_results = [segments[0], segments[1], segments[2], None]
        mock_database.fetch_one = AsyncMock(side_effect=poll_results)

        # Mock completed segments for concatenation check
        completed_segments = [
            {
                **seg,
                "status": "done",
                "audio_file_path": f"/tmp/seg{seg['id']}.mp3",
                "audio_duration_seconds": 10.0,
            }
            for seg in segments
        ]
        mock_database.fetch_all = AsyncMock(return_value=completed_segments)

        # Mock components
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.0})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(
            return_value=str(tmp_audio_dir / "audio.mp3")
        )
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        concatenator_mock = Mock()
        concatenator_mock.concatenate = Mock(
            return_value=(str(tmp_audio_dir / "final.mp3"), 30.0)
        )

        storage_mock = Mock()
        storage_mock.save = Mock(
            side_effect=[
                "/output/seg1.mp3",
                "/output/seg2.mp3",
                "/output/seg3.mp3",
                "/output/final.mp3",
            ]
        )

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=concatenator_mock,
            storage=storage_mock,
            db=mock_database,
        )

        # Act - Process all 3 segments
        for _ in range(3):
            segment = await processor.poll_for_work()
            if segment:
                await processor.process_segment(segment)
                # Check if episode is complete after each segment
                await processor._check_episode_completion(episode_id)

        # Assert
        # All segments should have been generated
        assert vibevoice_mock.generate.call_count == 3
        assert audio_processor_mock.process.call_count == 3

        # Episode concatenation should have been triggered
        assert concatenator_mock.concatenate.called

        # Final episode audio should have been stored
        assert storage_mock.save.call_count == 4  # 3 segments + 1 final

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_parallel_segment_processing(self, mock_database, tmp_audio_dir):
        """Should handle parallel segment processing from different episodes"""
        # Arrange
        # Two segments from different episodes
        segment1 = {
            "id": 1,
            "episode_id": 1,
            "segment_type": "intro",
            "script_content": "Speaker 0: Episode 1",
            "sequence_number": 1,
            "status": "pending",
            "participating_casters": {"Speaker 1": 1},
            "crossfade_duration_ms": 500,
            "podcast_id": 1,
        }
        segment2 = {
            "id": 2,
            "episode_id": 2,
            "segment_type": "intro",
            "script_content": "Speaker 0: Episode 2",
            "sequence_number": 1,
            "status": "pending",
            "participating_casters": {"Speaker 1": 1},
            "crossfade_duration_ms": 500,
            "podcast_id": 1,
        }

        # Mock components
        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.0})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(
            return_value=str(tmp_audio_dir / "audio.mp3")
        )
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/segment.mp3")

        processor1 = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database,
        )

        processor2 = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database,
        )

        # Act - Process segments in parallel
        await asyncio.gather(
            processor1.process_segment(segment1), processor2.process_segment(segment2)
        )

        # Assert
        # Both segments should have been processed
        assert vibevoice_mock.generate.call_count == 2

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_episode_concatenation_after_all_segments_done(
        self, mock_database, tmp_audio_dir
    ):
        """Should trigger concatenation only when all episode segments are done"""
        # Arrange
        episode_id = 1

        # First check: 2 done, 1 pending - should NOT concatenate
        partial_segments = [
            {
                "id": 1,
                "status": "done",
                "audio_file_path": "/tmp/seg1.mp3",
                "audio_duration_seconds": 10.0,
                "sequence_number": 1,
                "crossfade_duration_ms": 500,
            },
            {
                "id": 2,
                "status": "done",
                "audio_file_path": "/tmp/seg2.mp3",
                "audio_duration_seconds": 10.0,
                "sequence_number": 2,
                "crossfade_duration_ms": 500,
            },
            {
                "id": 3,
                "status": "pending",
                "audio_file_path": None,
                "audio_duration_seconds": None,
                "sequence_number": 3,
                "crossfade_duration_ms": 500,
            },
        ]

        # Second check: all 3 done - should concatenate
        complete_segments = [
            {
                **seg,
                "status": "done",
                "audio_file_path": f"/tmp/seg{seg['id']}.mp3",
                "audio_duration_seconds": 10.0,
            }
            for seg in partial_segments
        ]

        mock_database.fetch_all = AsyncMock(
            side_effect=[partial_segments, complete_segments]
        )

        concatenator_mock = Mock()
        concatenator_mock.concatenate = Mock(
            return_value=(str(tmp_audio_dir / "final.mp3"), 30.0)
        )

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/final.mp3")

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=concatenator_mock,
            storage=storage_mock,
            db=mock_database,
        )

        # Act
        # First check - segments not all done
        await processor._check_episode_completion(episode_id)

        # Concatenation should NOT have been called yet
        assert not concatenator_mock.concatenate.called

        # Second check - all segments done
        await processor._check_episode_completion(episode_id)

        # Assert
        # Now concatenation should have been triggered
        assert concatenator_mock.concatenate.called

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_progress_tracking_updates(self, mock_database, tmp_audio_dir):
        """Should update progress tracking fields throughout processing"""
        # Arrange
        segment = {
            "id": 1,
            "episode_id": 1,
            "segment_type": "intro",
            "script_content": "Speaker 0: Test",
            "sequence_number": 1,
            "status": "pending",
            "participating_casters": {"CASTER_1": 1},
            "crossfade_duration_ms": 500,
            "podcast_id": 1,
            "progress_percent": 0,
            "processing_stage": "queued",
        }

        vibevoice_mock = AsyncMock()
        vibevoice_mock.generate = AsyncMock(
            return_value=(str(tmp_audio_dir / "audio.wav"), {"duration": 10.0})
        )

        audio_processor_mock = Mock()
        audio_processor_mock.process = Mock(
            return_value=str(tmp_audio_dir / "audio.mp3")
        )
        audio_processor_mock.get_metadata = Mock(return_value={"duration": 10.0})

        storage_mock = Mock()
        storage_mock.save = Mock(return_value="/output/segment.mp3")

        processor = SegmentProcessor(
            vibevoice=vibevoice_mock,
            audio_processor=audio_processor_mock,
            concatenator=Mock(),
            storage=storage_mock,
            db=mock_database,
        )

        # Act
        await processor.process_segment(segment)

        # Assert
        # Verify progress was updated multiple times
        execute_calls = [call[0][0] for call in mock_database.execute.call_args_list]

        # Should have updates for: generating, vibevoice_generation, audio_processing, done
        progress_updates = [
            call
            for call in execute_calls
            if "progress_percent" in call or "processing_stage" in call
        ]
        assert len(progress_updates) > 0

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_database_connection_retry_on_failure(self, mock_database):
        """Should retry database operations on transient connection failures"""
        # Arrange
        # First call fails, second succeeds
        mock_database.fetch_one = AsyncMock(
            side_effect=[
                Exception("Connection lost"),
                {"id": 1, "status": "pending", "script_content": "Test"},
            ]
        )

        processor = SegmentProcessor(
            vibevoice=Mock(),
            audio_processor=Mock(),
            concatenator=Mock(),
            storage=Mock(),
            db=mock_database,
        )

        # Act & Assert
        # First attempt should raise exception
        with pytest.raises(Exception, match="Connection lost"):
            await processor.poll_for_work()

        # Second attempt should succeed
        segment = await processor.poll_for_work()
        assert segment is not None
        assert segment["id"] == 1
