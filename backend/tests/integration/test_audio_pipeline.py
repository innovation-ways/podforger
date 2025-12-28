"""
Integration tests for complete audio generation pipeline

Tests the full workflow: Generation → Processing → Concatenation
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from pathlib import Path

from app.services.audio_generation_service import AudioGenerationService
from app.services.audio_processing_service import AudioProcessingService
from app.services.audio_concatenation_service import AudioConcatenationService
from app.services.vibevoice_client import VibeVoiceClient
from app.services.audio_storage_service import AudioStorageService
from app.models.episode import Episode, EpisodeSegment
from app.models.caster import Caster


class TestAudioPipeline:
    """Integration tests for complete audio pipeline"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        db = AsyncMock()
        return db

    @pytest.fixture
    def mock_tts_client(self):
        """Create mock TTS client"""
        client = AsyncMock(spec=VibeVoiceClient)
        client.generate_audio = AsyncMock(return_value=b"fake_tts_audio_data")
        return client

    @pytest.fixture
    def mock_storage(self):
        """Create mock storage service"""
        storage = AsyncMock(spec=AudioStorageService)
        storage.upload_audio = AsyncMock(return_value="s3://bucket/audio.wav")
        storage.download_audio = AsyncMock(return_value=b"fake_audio_data")
        storage.get_audio_duration = AsyncMock(return_value=30)
        storage.generate_public_url = Mock(return_value="https://cdn.example.com/episode.wav")
        return storage

    @pytest.fixture
    def mock_segment(self):
        """Create mock episode segment"""
        segment = Mock(
            segment_id=1,
            episode_id=1,
            script_text="Speaker 1: Hello everyone!",
            participating_casters=[1],
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            error_message=None,
        )
        return segment

    @pytest.fixture
    def mock_caster(self, tmp_path):
        """Create mock caster with voice file"""
        voice_file = tmp_path / "caster_voice.wav"
        voice_file.write_bytes(b"fake voice data")

        caster = Mock(caster_id=1, voice_file=str(voice_file), language_code="en")
        return caster

    @pytest.mark.asyncio
    async def test_full_pipeline_single_segment(
        self, mock_db, mock_tts_client, mock_storage, mock_segment, mock_caster
    ):
        """Test complete pipeline for single segment: Generate → Process → Verify"""
        # Setup database mocks
        mock_db.get = AsyncMock(
            side_effect=lambda model, id: {EpisodeSegment: mock_segment, Caster: mock_caster}.get(
                model
            )
        )
        mock_db.commit = AsyncMock()

        with patch("subprocess.run") as mock_run:
            # Mock FFmpeg validation and processing
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nloudnorm\nafftdn\nacompressor\nacrossfade\nastats",
                returncode=0,
            )

            # Step 1: Generate audio
            gen_service = AudioGenerationService(
                db_session=mock_db, tts_client=mock_tts_client, storage_service=mock_storage
            )

            with (
                patch("pathlib.Path.write_bytes"),
                patch("pathlib.Path.read_bytes", return_value=b"merged_audio"),
                patch("pathlib.Path.exists", return_value=True),
                patch("shutil.rmtree"),
            ):
                s3_uri = await gen_service.generate_segment_audio(segment_id=1)

                assert s3_uri is not None
                assert mock_segment.status == "completed"
                assert mock_segment.audio_file_path == "s3://bucket/audio.wav"

            # Step 2: Process audio
            proc_service = AudioProcessingService(storage_service=mock_storage)

            with (
                patch("pathlib.Path.write_bytes"),
                patch("pathlib.Path.read_bytes", return_value=b"processed_audio"),
                patch("pathlib.Path.exists", return_value=True),
                patch("pathlib.Path.unlink"),
            ):
                processed_uri = await proc_service.process_audio(
                    input_s3_uri=s3_uri, normalize=True, reduce_noise=True, compress=True
                )

                assert processed_uri == "s3://bucket/audio.wav"

    @pytest.mark.asyncio
    async def test_full_pipeline_multiple_segments(
        self, mock_db, mock_tts_client, mock_storage, mock_caster, tmp_path
    ):
        """Test complete pipeline for multiple segments with concatenation"""
        # Create mock segments
        segments = [
            Mock(
                segment_id=i,
                episode_id=1,
                segment_type=seg_type,
                segment_order=i,
                script_text=f"Speaker 1: Segment {i}",
                participating_casters=[1],
                status="pending",
                audio_file_path=None,
                processed_audio_file_path=None,
                audio_duration_seconds=None,
                error_message=None,
            )
            for i, seg_type in enumerate([("intro", 1), ("news", 2), ("outro", 3)])
        ]

        mock_episode = Mock(
            episode_id=1,
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            public_url=None,
        )

        # Setup database mocks
        def mock_get(model, id):
            if model == Episode:
                return mock_episode
            elif model == EpisodeSegment:
                return next((s for s in segments if s.segment_id == id), None)
            elif model == Caster:
                return mock_caster
            return None

        mock_db.get = AsyncMock(side_effect=mock_get)
        mock_db.commit = AsyncMock()

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = segments
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nloudnorm\nafftdn\nacompressor\nacrossfade\nastats",
                returncode=0,
            )

            with (
                patch("pathlib.Path.write_bytes"),
                patch("pathlib.Path.read_bytes", return_value=b"audio_data"),
                patch("pathlib.Path.exists", return_value=True),
                patch("pathlib.Path.unlink"),
                patch("shutil.rmtree"),
            ):
                # Step 1: Generate all segments
                gen_service = AudioGenerationService(
                    db_session=mock_db, tts_client=mock_tts_client, storage_service=mock_storage
                )

                s3_uris = await gen_service.generate_all_segments(episode_id=1)

                assert len(s3_uris) == 3
                assert all(s.status == "completed" for s in segments)

                # Step 2: Process all segments
                proc_service = AudioProcessingService(storage_service=mock_storage)

                processed_uris = await proc_service.process_all_segments(s3_uris)

                assert len(processed_uris) == 3

                # Update segments with processed URIs
                for seg, proc_uri in zip(segments, processed_uris):
                    seg.processed_audio_file_path = proc_uri

                # Step 3: Concatenate into final episode
                concat_service = AudioConcatenationService(
                    db_session=mock_db, storage_service=mock_storage
                )

                episode_uri = await concat_service.concatenate_episode(episode_id=1)

                assert episode_uri == "s3://bucket/audio.wav"
                assert mock_episode.audio_file_path == "s3://bucket/audio.wav"
                assert mock_episode.public_url == "https://cdn.example.com/episode.wav"

    @pytest.mark.asyncio
    async def test_pipeline_error_recovery(
        self, mock_db, mock_tts_client, mock_storage, mock_segment, mock_caster
    ):
        """Test error handling and status updates throughout pipeline"""
        mock_db.get = AsyncMock(
            side_effect=lambda model, id: {EpisodeSegment: mock_segment, Caster: mock_caster}.get(
                model
            )
        )
        mock_db.commit = AsyncMock()

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nloudnorm\nafftdn\nacompressor\nacrossfade\nastats",
                returncode=0,
            )

            gen_service = AudioGenerationService(
                db_session=mock_db, tts_client=mock_tts_client, storage_service=mock_storage
            )

            # Simulate TTS failure
            mock_tts_client.generate_audio.side_effect = Exception("TTS API error")

            with pytest.raises(RuntimeError, match="Audio generation failed"):
                await gen_service.generate_segment_audio(segment_id=1)

            # Verify segment marked as failed
            assert mock_segment.status == "failed"
            assert "TTS API error" in mock_segment.error_message

    @pytest.mark.asyncio
    async def test_pipeline_multi_speaker_generation(
        self, mock_db, mock_tts_client, mock_storage, mock_caster, tmp_path
    ):
        """Test pipeline with multi-speaker segments"""
        # Create segment with multiple speakers
        multi_speaker_segment = Mock(
            segment_id=1,
            episode_id=1,
            script_text="Speaker 1: Hello!\\nSpeaker 2: Hi there!",
            participating_casters=[1, 2],
            status="pending",
            audio_file_path=None,
            audio_duration_seconds=None,
            error_message=None,
        )

        # Create second caster
        voice_file_2 = tmp_path / "caster2_voice.wav"
        voice_file_2.write_bytes(b"fake voice data 2")
        caster_2 = Mock(caster_id=2, voice_file=str(voice_file_2), language_code="en")

        def mock_get(model, id):
            if model == EpisodeSegment:
                return multi_speaker_segment
            elif model == Caster and id == 1:
                return mock_caster
            elif model == Caster and id == 2:
                return caster_2
            return None

        mock_db.get = AsyncMock(side_effect=mock_get)
        mock_db.commit = AsyncMock()

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout="ffmpeg version 5.0\nacrossfade", returncode=0)

            with (
                patch("pathlib.Path.write_bytes"),
                patch("pathlib.Path.read_bytes", return_value=b"merged_audio"),
                patch("pathlib.Path.exists", return_value=True),
                patch("shutil.rmtree"),
            ):
                gen_service = AudioGenerationService(
                    db_session=mock_db, tts_client=mock_tts_client, storage_service=mock_storage
                )

                s3_uri = await gen_service.generate_segment_audio(segment_id=1)

                assert s3_uri is not None
                # Verify TTS was called for both casters
                assert mock_tts_client.generate_audio.call_count == 2
                # Verify audio was merged (FFmpeg was called)
                assert mock_run.call_count >= 1

    @pytest.mark.asyncio
    async def test_pipeline_progress_tracking(
        self, mock_db, mock_tts_client, mock_storage, mock_segment, mock_caster
    ):
        """Test progress tracking throughout pipeline"""
        mock_db.get = AsyncMock(
            side_effect=lambda model, id: {EpisodeSegment: mock_segment, Caster: mock_caster}.get(
                model
            )
        )
        mock_db.commit = AsyncMock()

        progress_updates = []

        def progress_callback(segment_id, progress):
            progress_updates.append((segment_id, progress))

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                stdout="ffmpeg version 5.0\nloudnorm\nafftdn\nacompressor\nacrossfade\nastats",
                returncode=0,
            )

            with (
                patch("pathlib.Path.write_bytes"),
                patch("pathlib.Path.read_bytes", return_value=b"audio_data"),
                patch("pathlib.Path.exists", return_value=True),
                patch("shutil.rmtree"),
            ):
                gen_service = AudioGenerationService(
                    db_session=mock_db, tts_client=mock_tts_client, storage_service=mock_storage
                )

                await gen_service.generate_segment_audio(
                    segment_id=1, progress_callback=progress_callback
                )

                # Verify progress callbacks were made
                assert len(progress_updates) >= 2  # At least start and end
                assert progress_updates[0] == (1, 0)
                assert progress_updates[-1] == (1, 100)
