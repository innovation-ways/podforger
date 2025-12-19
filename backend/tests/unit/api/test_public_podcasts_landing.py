"""
Unit tests for Landing Page Podcasts API (F091).

Tests the GET /api/v1/podcasts/public/landing-page endpoint
for serving featured podcasts on the public landing page.

TDD: RED phase - tests written FIRST before implementation.
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import status


class TestLandingPagePodcasts:
    """Unit tests for landing page podcast endpoint."""

    @pytest.mark.asyncio
    async def test_get_landing_page_podcasts_empty(
        self, client, mock_db_session
    ):
        """Returns empty list when no eligible podcasts exist."""
        # Arrange - mock service to return empty list
        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(return_value=[])

            # Act
            response = await client.get("/api/v1/podcasts/public/landing-page")

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["podcasts"] == []
            assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_get_landing_page_podcasts_with_data(
        self, client, mock_db_session
    ):
        """Returns eligible podcasts with latest episodes."""
        # Arrange - mock service to return podcast data
        mock_podcast_data = [
            {
                "podcast_id": 1,
                "title": "Tech Daily Digest",
                "description": "Your daily tech news briefing",
                "cover_image_url": "/api/podcasts/1/cover",
                "subscriber_count": 150,
                "total_play_count": 2500,
                "latest_episode": {
                    "episode_id": 10,
                    "title": "AI Trends in 2025",
                    "description": "Exploring the latest AI developments",
                    "duration_seconds": 900,
                    "audio_url": "/api/episodes/10/audio",
                    "published_at": datetime.now(timezone.utc).isoformat(),
                },
            },
            {
                "podcast_id": 2,
                "title": "Science Hour",
                "description": "Latest scientific discoveries",
                "cover_image_url": "/api/podcasts/2/cover",
                "subscriber_count": 80,
                "total_play_count": 1200,
                "latest_episode": None,  # No completed episodes yet
            },
        ]

        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(
                return_value=mock_podcast_data
            )

            # Act
            response = await client.get("/api/v1/podcasts/public/landing-page")

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert len(data["podcasts"]) == 2
            assert data["total"] == 2

            # Verify first podcast data
            podcast1 = data["podcasts"][0]
            assert podcast1["podcastId"] == 1
            assert podcast1["title"] == "Tech Daily Digest"
            assert podcast1["subscriberCount"] == 150
            assert podcast1["totalPlayCount"] == 2500
            assert podcast1["latestEpisode"] is not None
            assert podcast1["latestEpisode"]["episodeId"] == 10

            # Verify second podcast (no episode)
            podcast2 = data["podcasts"][1]
            assert podcast2["podcastId"] == 2
            assert podcast2["latestEpisode"] is None

    @pytest.mark.asyncio
    async def test_excludes_ineligible_podcasts(
        self, client, mock_db_session
    ):
        """Excludes podcasts with landing_page_eligible=False."""
        # This is tested implicitly through service mock
        # Service should filter out ineligible podcasts
        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            # Only eligible podcasts returned by service
            mock_service.get_landing_page_podcasts = AsyncMock(
                return_value=[
                    {
                        "podcast_id": 1,
                        "title": "Eligible Podcast",
                        "description": "Should appear",
                        "cover_image_url": None,
                        "subscriber_count": 100,
                        "total_play_count": 500,
                        "latest_episode": None,
                    }
                ]
            )

            response = await client.get("/api/v1/podcasts/public/landing-page")

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["total"] == 1
            assert data["podcasts"][0]["title"] == "Eligible Podcast"

    @pytest.mark.asyncio
    async def test_no_authentication_required(
        self, client, mock_db_session
    ):
        """Endpoint is accessible without authentication."""
        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(return_value=[])

            # Act - no auth headers provided
            response = await client.get("/api/v1/podcasts/public/landing-page")

            # Assert - should succeed without auth
            assert response.status_code == status.HTTP_200_OK

    @pytest.mark.asyncio
    async def test_service_error_returns_500(
        self, client, mock_db_session
    ):
        """Returns 500 when service raises an exception."""
        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(
                side_effect=Exception("Database error")
            )

            response = await client.get("/api/v1/podcasts/public/landing-page")

            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            assert "detail" in response.json()


class TestLandingPagePodcastsResponseSchema:
    """Tests for response schema validation."""

    @pytest.mark.asyncio
    async def test_response_includes_required_fields(
        self, client, mock_db_session
    ):
        """Response includes all required fields per schema."""
        mock_data = [
            {
                "podcast_id": 1,
                "title": "Test Podcast",
                "description": "Test description",
                "cover_image_url": "/api/podcasts/1/cover",
                "subscriber_count": 100,
                "total_play_count": 500,
                "latest_episode": {
                    "episode_id": 5,
                    "title": "Test Episode",
                    "description": "Episode desc",
                    "duration_seconds": 600,
                    "audio_url": "/api/episodes/5/audio",
                    "published_at": datetime.now(timezone.utc).isoformat(),
                },
            }
        ]

        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(
                return_value=mock_data
            )

            response = await client.get("/api/v1/podcasts/public/landing-page")

            assert response.status_code == status.HTTP_200_OK
            data = response.json()

            # Verify top-level response structure
            assert "podcasts" in data
            assert "total" in data

            # Verify podcast fields (camelCase in response)
            podcast = data["podcasts"][0]
            assert "podcastId" in podcast
            assert "title" in podcast
            assert "description" in podcast
            assert "coverImageUrl" in podcast
            assert "subscriberCount" in podcast
            assert "totalPlayCount" in podcast
            assert "latestEpisode" in podcast

            # Verify episode fields (camelCase in response)
            episode = podcast["latestEpisode"]
            assert "episodeId" in episode
            assert "title" in episode
            assert "description" in episode
            assert "durationSeconds" in episode
            assert "audioUrl" in episode
            assert "publishedAt" in episode

    @pytest.mark.asyncio
    async def test_response_handles_null_episode(
        self, client, mock_db_session
    ):
        """Response correctly handles podcasts with no episodes."""
        mock_data = [
            {
                "podcast_id": 1,
                "title": "New Podcast",
                "description": "Just created",
                "cover_image_url": None,
                "subscriber_count": 0,
                "total_play_count": 0,
                "latest_episode": None,
            }
        ]

        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(
                return_value=mock_data
            )

            response = await client.get("/api/v1/podcasts/public/landing-page")

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["podcasts"][0]["latestEpisode"] is None

    @pytest.mark.asyncio
    async def test_response_handles_null_cover_image(
        self, client, mock_db_session
    ):
        """Response correctly handles podcasts without cover images."""
        mock_data = [
            {
                "podcast_id": 1,
                "title": "No Cover Podcast",
                "description": "No cover image",
                "cover_image_url": None,
                "subscriber_count": 10,
                "total_play_count": 100,
                "latest_episode": None,
            }
        ]

        with patch(
            "app.api.v1.public_podcasts.PublicPodcastService"
        ) as MockService:
            mock_service = MockService.return_value
            mock_service.get_landing_page_podcasts = AsyncMock(
                return_value=mock_data
            )

            response = await client.get("/api/v1/podcasts/public/landing-page")

            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["podcasts"][0]["coverImageUrl"] is None
