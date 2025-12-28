"""
Integration tests for Audio API endpoints.

Tests audio generation, concatenation, and streaming endpoints.
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.episode import Episode, EpisodeSegment

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAudioAPI:
    """Tests for Audio API endpoints."""

    @pytest.fixture
    async def episode(self, session, factory) -> Episode:
        """Create a test episode."""
        user = await factory.create_user(session, email="audiotest@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Audio Test Podcast")

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            title="Test Episode for Audio",
            status="pending",
            is_active=True,
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)
        return episode

    @pytest.fixture
    async def segment_with_script(self, session, episode: Episode) -> EpisodeSegment:
        """Create a segment with script text."""
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="intro",
            segment_order=1,
            script_text="Welcome to our podcast. Today we discuss exciting topics.",
            status="pending",
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)
        return segment

    @pytest.fixture
    async def segment_without_script(self, session, episode: Episode) -> EpisodeSegment:
        """Create a segment without script text."""
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="outro",
            segment_order=2,
            script_text="",  # Empty string instead of None
            status="pending",
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)
        return segment

    @pytest.fixture
    async def completed_segments(self, session, episode: Episode) -> list[EpisodeSegment]:
        """Create completed segments for concatenation."""
        segments = []
        for i, seg_type in enumerate(["intro", "news", "outro"]):
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_type=seg_type,
                segment_order=i + 1,
                script_text=f"Script for {seg_type} segment.",
                status="completed",
                audio_file_path=f"/output/segment_{i + 1}.mp3",
                audio_duration_seconds=60,
            )
            session.add(segment)
            segments.append(segment)
        await session.commit()
        for s in segments:
            await session.refresh(s)
        return segments

    # =========================================================================
    # POST /audio/segments/{segment_id}/generate Tests
    # =========================================================================

    async def test_generate_segment_audio_success(
        self, client: AsyncClient, session, segment_with_script: EpisodeSegment
    ):
        """Test successful segment audio generation queuing."""
        with patch("app.api.v1.audio.execute_segment_audio_generation"):
            response = await client.post(
                f"/api/v1/audio/segments/{segment_with_script.segment_id}/generate"
            )

        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert data["segment_id"] == segment_with_script.segment_id
        assert data["status"] == "queued"
        assert "job_id" in data
        assert data["job_id"].startswith("gen_seg_")

    async def test_generate_segment_audio_not_found(self, client: AsyncClient, session):
        """Test generation fails for non-existent segment."""
        response = await client.post("/api/v1/audio/segments/999999/generate")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_generate_segment_audio_no_script(
        self, client: AsyncClient, session, segment_without_script: EpisodeSegment
    ):
        """Test generation fails when segment has no script."""
        response = await client.post(
            f"/api/v1/audio/segments/{segment_without_script.segment_id}/generate"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no script" in response.json()["detail"].lower()

    # =========================================================================
    # POST /audio/episodes/{episode_id}/generate Tests
    # =========================================================================

    async def test_generate_episode_audio_success(
        self, client: AsyncClient, session, episode: Episode, segment_with_script: EpisodeSegment
    ):
        """Test successful episode audio generation queuing."""
        with patch("app.api.v1.audio.execute_episode_audio_generation"):
            response = await client.post(f"/api/v1/audio/episodes/{episode.episode_id}/generate")

        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert data["episode_id"] == episode.episode_id
        assert data["status"] == "queued"
        assert "job_id" in data
        assert data["job_id"].startswith("gen_ep_")

    async def test_generate_episode_audio_not_found(self, client: AsyncClient, session):
        """Test generation fails for non-existent episode."""
        response = await client.post("/api/v1/audio/episodes/999999/generate")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_generate_episode_audio_no_segments(
        self, client: AsyncClient, session, episode: Episode
    ):
        """Test generation fails when episode has no segments."""
        response = await client.post(f"/api/v1/audio/episodes/{episode.episode_id}/generate")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no segments" in response.json()["detail"].lower()

    # =========================================================================
    # POST /audio/episodes/{episode_id}/concatenate Tests
    # =========================================================================

    async def test_concatenate_episode_success(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test successful episode concatenation queuing."""
        with patch("app.api.v1.audio.execute_episode_concatenation"):
            response = await client.post(
                f"/api/v1/audio/episodes/{episode.episode_id}/concatenate",
                json={"crossfade_ms": 500},
            )

        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert data["episode_id"] == episode.episode_id
        assert data["status"] == "queued"
        assert "job_id" in data
        assert data["job_id"].startswith("concat_")

    async def test_concatenate_episode_default_crossfade(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test concatenation with default crossfade value."""
        with patch("app.api.v1.audio.execute_episode_concatenation"):
            response = await client.post(
                f"/api/v1/audio/episodes/{episode.episode_id}/concatenate",
                json={},  # Empty body to use defaults
            )

        assert response.status_code == status.HTTP_202_ACCEPTED

    async def test_concatenate_episode_not_found(self, client: AsyncClient, session):
        """Test concatenation fails for non-existent episode."""
        response = await client.post(
            "/api/v1/audio/episodes/999999/concatenate", json={"crossfade_ms": 500}
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_concatenate_episode_no_segments(
        self, client: AsyncClient, session, episode: Episode
    ):
        """Test concatenation fails when episode has no segments."""
        response = await client.post(
            f"/api/v1/audio/episodes/{episode.episode_id}/concatenate", json={"crossfade_ms": 500}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "no segments" in response.json()["detail"].lower()

    async def test_concatenate_episode_incomplete_segments(
        self, client: AsyncClient, session, episode: Episode, segment_with_script: EpisodeSegment
    ):
        """Test concatenation fails when not all segments are completed."""
        # segment_with_script is in pending status
        response = await client.post(
            f"/api/v1/audio/episodes/{episode.episode_id}/concatenate", json={"crossfade_ms": 500}
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "not all segments completed" in response.json()["detail"].lower()

    async def test_concatenate_episode_invalid_crossfade(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test concatenation fails with invalid crossfade value."""
        # Crossfade over 2000ms should fail validation
        response = await client.post(
            f"/api/v1/audio/episodes/{episode.episode_id}/concatenate", json={"crossfade_ms": 5000}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # =========================================================================
    # GET /audio/episodes/{episode_id}/status Tests
    # =========================================================================

    async def test_get_episode_audio_status_success(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test getting episode audio status."""
        # Update episode with audio info
        episode.status = "completed"
        episode.audio_file_path = "/output/episode_1.mp3"
        episode.audio_duration_seconds = 180
        await session.commit()

        response = await client.get(f"/api/v1/audio/episodes/{episode.episode_id}/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["episode_id"] == episode.episode_id
        assert data["status"] == "completed"
        assert data["audio_file_path"] == "/output/episode_1.mp3"
        assert data["total_duration_seconds"] == 180
        assert data["final_audio_url"] is None  # Not yet implemented
        assert len(data["segments"]) == 3

    async def test_get_episode_audio_status_with_segments(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test that segment details are included in status."""
        response = await client.get(f"/api/v1/audio/episodes/{episode.episode_id}/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        segments = data["segments"]

        # Verify segment details
        assert len(segments) == 3
        for seg in segments:
            assert "segment_id" in seg
            assert "segment_type" in seg
            assert "segment_order" in seg
            assert "status" in seg
            assert "audio_file_path" in seg
            assert "duration_seconds" in seg

        # Verify ordering
        assert segments[0]["segment_order"] < segments[1]["segment_order"]
        assert segments[1]["segment_order"] < segments[2]["segment_order"]

    async def test_get_episode_audio_status_not_found(self, client: AsyncClient, session):
        """Test status for non-existent episode."""
        response = await client.get("/api/v1/audio/episodes/999999/status")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    async def test_get_episode_audio_status_no_segments(
        self, client: AsyncClient, session, episode: Episode
    ):
        """Test status when episode has no segments."""
        response = await client.get(f"/api/v1/audio/episodes/{episode.episode_id}/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["segments"] == []

    # =========================================================================
    # GET /audio/stream/{file_path} Tests
    # =========================================================================

    async def test_stream_audio_file_success(self, client: AsyncClient, session, tmp_path):
        """Test successful audio file streaming."""
        # Create a test audio file
        test_audio = tmp_path / "test.mp3"
        test_audio.write_bytes(b"ID3" + b"\x00" * 1000)  # Fake MP3 header

        with patch("app.api.v1.audio.settings") as mock_settings:
            mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)

            with patch("app.api.v1.audio.AudioStreamingService") as mock_service_class:
                mock_service = MagicMock()
                mock_response = MagicMock()
                mock_service.stream_audio_file = AsyncMock(return_value=mock_response)
                mock_service_class.return_value = mock_service

                response = await client.get("/api/v1/audio/stream/test.mp3")

        # Service was called with correct URI
        mock_service.stream_audio_file.assert_called_once()
        call_args = mock_service.stream_audio_file.call_args
        assert "test.mp3" in call_args[0][0]

    async def test_stream_audio_file_with_range_header(
        self, client: AsyncClient, session, tmp_path
    ):
        """Test audio streaming with range request."""
        with patch("app.api.v1.audio.settings") as mock_settings:
            mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)

            with patch("app.api.v1.audio.AudioStreamingService") as mock_service_class:
                mock_service = MagicMock()
                mock_response = MagicMock()
                mock_service.stream_audio_file = AsyncMock(return_value=mock_response)
                mock_service_class.return_value = mock_service

                response = await client.get(
                    "/api/v1/audio/stream/podcast_1/episode_1.mp3",
                    headers={"Range": "bytes=0-1000"},
                )

        # Service received the request with Range header
        mock_service.stream_audio_file.assert_called_once()

    async def test_stream_audio_file_nested_path(self, client: AsyncClient, session, tmp_path):
        """Test streaming with nested file path."""
        with patch("app.api.v1.audio.settings") as mock_settings:
            mock_settings.LOCAL_STORAGE_PATH = str(tmp_path)

            with patch("app.api.v1.audio.AudioStreamingService") as mock_service_class:
                mock_service = MagicMock()
                mock_response = MagicMock()
                mock_service.stream_audio_file = AsyncMock(return_value=mock_response)
                mock_service_class.return_value = mock_service

                response = await client.get(
                    "/api/v1/audio/stream/podcast_5/episode_9/Episode_9.mp3"
                )

        # Service was called with full nested path
        call_args = mock_service.stream_audio_file.call_args
        assert "podcast_5/episode_9/Episode_9.mp3" in call_args[0][0]

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_segment_generation_job_id_unique(
        self, client: AsyncClient, session, segment_with_script: EpisodeSegment
    ):
        """Test that job IDs contain timestamps and can be unique across seconds."""
        import asyncio

        job_ids = []

        with patch("app.api.v1.audio.execute_segment_audio_generation"):
            for i in range(2):
                response = await client.post(
                    f"/api/v1/audio/segments/{segment_with_script.segment_id}/generate"
                )
                job_ids.append(response.json()["job_id"])
                if i == 0:
                    await asyncio.sleep(1.1)  # Wait >1 second for different timestamp

        # Job IDs from different seconds should be unique
        assert len(set(job_ids)) == 2
        # Job IDs should contain segment_id and timestamp
        for job_id in job_ids:
            assert f"gen_seg_{segment_with_script.segment_id}_" in job_id

    async def test_episode_with_error_segment(self, client: AsyncClient, session, episode: Episode):
        """Test status includes segment error messages."""
        # Create a failed segment
        failed_segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="news",
            segment_order=1,
            script_text="Test script",
            status="failed",
            error_message="TTS generation failed: GPU timeout",
        )
        session.add(failed_segment)
        await session.commit()

        response = await client.get(f"/api/v1/audio/episodes/{episode.episode_id}/status")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["segments"]) == 1
        assert data["segments"][0]["status"] == "failed"
        assert "GPU timeout" in data["segments"][0]["error_message"]

    async def test_concatenate_crossfade_boundary_values(
        self,
        client: AsyncClient,
        session,
        episode: Episode,
        completed_segments: list[EpisodeSegment],
    ):
        """Test concatenation with boundary crossfade values."""
        with patch("app.api.v1.audio.execute_episode_concatenation"):
            # Test minimum (0ms)
            response = await client.post(
                f"/api/v1/audio/episodes/{episode.episode_id}/concatenate", json={"crossfade_ms": 0}
            )
            assert response.status_code == status.HTTP_202_ACCEPTED

            # Test maximum (2000ms)
            response = await client.post(
                f"/api/v1/audio/episodes/{episode.episode_id}/concatenate",
                json={"crossfade_ms": 2000},
            )
            assert response.status_code == status.HTTP_202_ACCEPTED
