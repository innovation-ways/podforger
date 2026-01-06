"""
Unit tests for landing page podcasts service (F091).

Tests the get_landing_page_podcasts service method to ensure:
- personality_traits JSONB is correctly converted to JSON string
- Response matches expected schema format
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.public_podcast_service import PublicPodcastService


@pytest.fixture
def mock_session():
    """Create a mock AsyncSession."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def mock_podcast():
    """Create a mock podcast object."""
    podcast = MagicMock()
    podcast.podcast_id = 1
    podcast.title = "Test Podcast"
    podcast.description = "Test Description"
    podcast.cover_image = b"test_image_data"
    podcast.subscriber_count = 100
    podcast.total_play_count = 500
    podcast.landing_page_eligible = True
    podcast.is_public = True
    podcast.status = "active"
    podcast.eligible_host_casters = [1, 2]
    podcast.eligible_guest_casters = [3]
    return podcast


@pytest.fixture
def mock_episode():
    """Create a mock episode object."""
    episode = MagicMock()
    episode.episode_id = 10
    episode.title = "Test Episode"
    episode.description = "Test Episode Description"
    episode.audio_duration_seconds = 1800
    episode.public_published_date = "2024-01-01T12:00:00"
    episode.status = "completed"
    episode.is_public = True
    return episode


@pytest.fixture
def mock_caster_with_jsonb_traits():
    """Create a mock caster with JSONB personality_traits."""
    caster = MagicMock()
    caster.caster_id = 1
    caster.caster_name = "Test Caster"
    # This is a JSONB field - stored as dict in Python
    caster.personality_traits = {
        "description": "Enthusiastic, curious, optimistic",
        "tone": "conversational"
    }
    # F105: profile_pic replaces binary avatar
    caster.profile_pic = "test_caster.png"
    return caster


@pytest.fixture
def mock_caster_with_null_traits():
    """Create a mock caster with NULL personality_traits."""
    caster = MagicMock()
    caster.caster_id = 2
    caster.caster_name = "Test Caster 2"
    caster.personality_traits = None
    # F105: profile_pic replaces binary avatar
    caster.profile_pic = None
    return caster


@pytest.mark.asyncio
async def test_personality_traits_jsonb_to_string_conversion(
    mock_session,
    mock_podcast,
    mock_episode,
    mock_caster_with_jsonb_traits,
    mock_caster_with_null_traits
):
    """
    Test that personality_traits JSONB field is correctly handled as dict.

    This is a regression test for the bug where JSONB personality_traits
    caused Pydantic validation failures in the landing page endpoint.
    The fix was to accept dict[str, Any] instead of str.
    """
    # Setup mock query results
    podcast_result = MagicMock()
    podcast_result.scalars.return_value.all.return_value = [mock_podcast]

    episode_result = MagicMock()
    episode_result.scalar_one_or_none.return_value = mock_episode

    casters_result = MagicMock()
    casters_result.scalars.return_value.all.return_value = [
        mock_caster_with_jsonb_traits,
        mock_caster_with_null_traits
    ]

    # Configure session.execute to return appropriate results
    mock_session.execute.side_effect = [
        podcast_result,  # Podcast query
        episode_result,  # Episode query
        casters_result,  # Casters query
    ]

    # Create service and call method
    service = PublicPodcastService(mock_session)
    result = await service.get_landing_page_podcasts(limit=10)

    # Assertions
    assert len(result) == 1
    podcast_data = result[0]

    # Verify podcast data structure
    assert podcast_data["podcast_id"] == 1
    assert podcast_data["title"] == "Test Podcast"
    assert podcast_data["description"] == "Test Description"

    # Verify latest episode data
    assert podcast_data["latest_episode"] is not None
    assert podcast_data["latest_episode"]["episode_id"] == 10
    assert podcast_data["latest_episode"]["title"] == "Test Episode"

    # Verify casters data
    assert len(podcast_data["casters"]) == 2

    # CRITICAL: Verify personality_traits is a dict (JSONB), not a string
    caster1 = podcast_data["casters"][0]
    assert caster1["caster_id"] == 1
    assert caster1["caster_name"] == "Test Caster"
    assert isinstance(caster1["personality_traits"], dict), \
        "personality_traits must be a dict (JSONB), not a string"

    # Verify the dict structure matches expected JSONB format
    assert caster1["personality_traits"] == {
        "description": "Enthusiastic, curious, optimistic",
        "tone": "conversational"
    }

    # Verify NULL personality_traits is handled correctly
    caster2 = podcast_data["casters"][1]
    assert caster2["caster_id"] == 2
    assert caster2["personality_traits"] is None


@pytest.mark.asyncio
async def test_landing_page_podcasts_empty_result(mock_session):
    """Test handling of empty podcast list."""
    # Setup empty result
    podcast_result = MagicMock()
    podcast_result.scalars.return_value.all.return_value = []

    mock_session.execute.return_value = podcast_result

    # Create service and call method
    service = PublicPodcastService(mock_session)
    result = await service.get_landing_page_podcasts(limit=10)

    # Should return empty list
    assert result == []


@pytest.mark.asyncio
async def test_landing_page_podcasts_no_episodes(
    mock_session,
    mock_podcast,
    mock_caster_with_jsonb_traits
):
    """Test podcast without any completed episodes."""
    # Setup mock query results
    podcast_result = MagicMock()
    podcast_result.scalars.return_value.all.return_value = [mock_podcast]

    # No episodes
    episode_result = MagicMock()
    episode_result.scalar_one_or_none.return_value = None

    casters_result = MagicMock()
    casters_result.scalars.return_value.all.return_value = [mock_caster_with_jsonb_traits]

    mock_session.execute.side_effect = [
        podcast_result,
        episode_result,
        casters_result,
    ]

    # Create service and call method
    service = PublicPodcastService(mock_session)
    result = await service.get_landing_page_podcasts(limit=10)

    # Verify latest_episode is None
    assert result[0]["latest_episode"] is None
    assert result[0]["casters"][0]["personality_traits"] is not None


@pytest.mark.asyncio
async def test_landing_page_podcasts_no_casters(
    mock_session,
    mock_podcast,
    mock_episode
):
    """Test podcast without casters."""
    # Podcast has no casters
    mock_podcast.eligible_host_casters = None
    mock_podcast.eligible_guest_casters = None

    # Setup mock query results
    podcast_result = MagicMock()
    podcast_result.scalars.return_value.all.return_value = [mock_podcast]

    episode_result = MagicMock()
    episode_result.scalar_one_or_none.return_value = mock_episode

    mock_session.execute.side_effect = [
        podcast_result,
        episode_result,
    ]

    # Create service and call method
    service = PublicPodcastService(mock_session)
    result = await service.get_landing_page_podcasts(limit=10)

    # Verify casters list is empty
    assert result[0]["casters"] == []
