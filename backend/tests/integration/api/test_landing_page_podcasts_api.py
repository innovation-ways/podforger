"""
Integration tests for landing page podcasts API (F091).

Tests the /api/v1/podcasts/public/landing-page endpoint to ensure:
- Endpoint returns expected response format
- personality_traits JSONB is correctly returned as a dict
- Response matches Pydantic schema expectations
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.episode import Episode
from app.models.podcast import Podcast
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
async def test_landing_page_podcasts_endpoint(
    client: AsyncClient,
    session: AsyncSession,
):
    """
    Test the landing page podcasts endpoint returns properly formatted data.

    This is a regression test for the bug where personality_traits JSONB
    caused the endpoint to fail with a 500 error.
    """
    factory = TestDataFactory()

    # Create test user
    user = await factory.create_user(
        session=session,
        email="testuser@example.com",
        first_name="Test",
        last_name="User",
    )

    # Create a public podcast eligible for landing page
    podcast = await factory.create_podcast(
        session=session,
        user=user,
        title="Landing Page Test Podcast",
        description="A test podcast for the landing page",
        is_public=True,
        landing_page_eligible=True,
        status="active",
    )

    # Create casters with JSONB personality_traits
    caster1 = await factory.create_caster(
        session=session,
        podcast=podcast,
        caster_name="Alex Test",
        caster_bio="Test bio",
        role="host",
        personality_traits={  # JSONB field
            "description": "Enthusiastic and curious",
            "tone": "conversational",
            "quirks": ["asks probing questions", "uses analogies"],
        },
    )

    caster2 = await factory.create_caster(
        session=session,
        podcast=podcast,
        caster_name="Jordan Test",
        caster_bio="Test bio 2",
        role="host",
        personality_traits=None,  # Test NULL case
    )

    # Update podcast with casters
    podcast.eligible_host_casters = [caster1.caster_id, caster2.caster_id]
    await session.flush()

    # Create a completed, public episode
    episode = await factory.create_episode(
        session=session,
        podcast=podcast,
        episode_number=1,
        title="Test Episode",
        description="Test episode description",
        status="completed",
        is_public=True,
        audio_duration_seconds=1800,
    )
    await session.commit()

    # Call the endpoint
    response = await client.get("/api/v1/podcasts/public/landing-page")

    # Assertions
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

    data = response.json()
    assert "podcasts" in data
    assert "total" in data
    assert data["total"] >= 1

    # Find our test podcast
    test_podcast = None
    for p in data["podcasts"]:
        if p["podcastId"] == podcast.podcast_id:
            test_podcast = p
            break

    assert test_podcast is not None, "Test podcast not found in response"

    # Verify podcast structure
    assert test_podcast["title"] == "Landing Page Test Podcast"
    assert test_podcast["description"] == "A test podcast for the landing page"
    assert test_podcast["subscriberCount"] == 0
    assert test_podcast["totalPlayCount"] == 0

    # Verify latest episode
    assert test_podcast["latestEpisode"] is not None
    assert test_podcast["latestEpisode"]["episodeId"] == episode.episode_id
    assert test_podcast["latestEpisode"]["title"] == "Test Episode"
    assert test_podcast["latestEpisode"]["durationSeconds"] == 1800

    # CRITICAL: Verify casters and personality_traits format
    assert "casters" in test_podcast
    assert len(test_podcast["casters"]) == 2

    # Find caster with personality_traits
    caster_with_traits = None
    caster_with_null_traits = None

    for c in test_podcast["casters"]:
        if c["casterId"] == caster1.caster_id:
            caster_with_traits = c
        elif c["casterId"] == caster2.caster_id:
            caster_with_null_traits = c

    assert caster_with_traits is not None
    assert caster_with_null_traits is not None

    # CRITICAL: Verify personality_traits is a dict (JSONB deserialized)
    # After the security migration (2025_12_31_1506_security_personality_traits_jsonb.py),
    # personality_traits is stored as JSONB and returned as a dict, not a JSON string.
    # The frontend utility getPersonalityTraitsText() handles both formats.
    assert isinstance(caster_with_traits["personalityTraits"], dict), (
        f"personalityTraits must be a dict (JSONB), got {type(caster_with_traits['personalityTraits'])}"
    )

    # Verify the dict structure directly
    traits = caster_with_traits["personalityTraits"]
    assert traits["description"] == "Enthusiastic and curious"
    assert traits["tone"] == "conversational"
    assert "quirks" in traits

    # Verify NULL personality_traits
    assert caster_with_null_traits["personalityTraits"] is None


@pytest.mark.asyncio
async def test_landing_page_podcasts_empty_state(
    client: AsyncClient,
    session: AsyncSession,
):
    """Test endpoint when no podcasts are eligible for landing page."""
    # Don't create any podcasts with landing_page_eligible=True

    response = await client.get("/api/v1/podcasts/public/landing-page")

    assert response.status_code == 200
    data = response.json()

    # Could be empty or have only pre-existing podcasts
    assert "podcasts" in data
    assert "total" in data
    assert isinstance(data["podcasts"], list)


@pytest.mark.asyncio
async def test_landing_page_podcasts_filters_inactive(
    client: AsyncClient,
    session: AsyncSession,
):
    """Test that inactive/non-public podcasts are excluded."""
    factory = TestDataFactory()

    user = await factory.create_user(
        session=session,
        email="filter@example.com",
        first_name="Filter",
        last_name="Test",
    )

    # Create inactive podcast (should be excluded)
    inactive_podcast = await factory.create_podcast(
        session=session,
        user=user,
        title="Inactive Podcast",
        is_public=True,
        landing_page_eligible=True,
        status="inactive",  # Should be filtered out
    )

    # Create non-public podcast (should be excluded)
    private_podcast = await factory.create_podcast(
        session=session,
        user=user,
        title="Private Podcast",
        is_public=False,  # Should be filtered out
        landing_page_eligible=True,
        status="active",
    )

    # Create eligible podcast (should be included)
    active_podcast = await factory.create_podcast(
        session=session,
        user=user,
        title="Active Public Podcast",
        is_public=True,
        landing_page_eligible=True,
        status="active",
    )

    await session.commit()

    response = await client.get("/api/v1/podcasts/public/landing-page")
    assert response.status_code == 200

    data = response.json()
    podcast_ids = [p["podcastId"] for p in data["podcasts"]]

    # Inactive and private should not be in results
    assert inactive_podcast.podcast_id not in podcast_ids
    assert private_podcast.podcast_id not in podcast_ids

    # Active public should be in results
    assert active_podcast.podcast_id in podcast_ids
