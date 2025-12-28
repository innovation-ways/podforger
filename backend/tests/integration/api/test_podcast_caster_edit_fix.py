"""
Integration tests for Podcast Caster Edit Fix.

These tests verify that the caster reference fix works correctly.
The issue was that saving a podcast without changes to casters
would fail with "Caster reference X not found or inactive" error.

Root cause: The API returned caster_id values but the update endpoint
expected caster_ref_id values.

Fix: Backend now handles both caster_id (existing casters) and
caster_ref_id (new caster selections) values.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.associations import UserPodcast
from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.podcast import Podcast
from app.models.user import User


@pytest.fixture
async def setup_podcast_with_casters(
    async_session: AsyncSession, test_user: User
) -> tuple[Podcast, list[Caster]]:
    """Create a podcast with casters for testing."""
    # First, get or create a caster reference
    caster_ref_result = await async_session.execute(
        select(CasterRef).where(CasterRef.is_active == True).limit(2)
    )
    caster_refs = caster_ref_result.scalars().all()

    if len(caster_refs) < 2:
        pytest.skip("Not enough caster references in test database")

    host_ref = caster_refs[0]
    guest_ref = caster_refs[1]

    # Create a podcast
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Test Podcast with Casters",
        description="Test podcast for caster fix",
        language_code="en",
        target_duration_minutes=30,
        eligible_host_casters=[],
        eligible_guest_casters=[],
        is_active=True,
    )
    async_session.add(podcast)
    await async_session.flush()

    # Create casters from references
    host_caster = Caster(
        podcast_id=podcast.podcast_id,
        caster_ref_id=host_ref.caster_ref_id,
        caster_name=host_ref.caster_name,
        caster_bio=host_ref.caster_bio,
        role="host",
        voice_provider="vibevoice",
        voice_filename=host_ref.voice_filename,
        language_code=host_ref.language_code,
        is_active=True,
    )
    async_session.add(host_caster)

    guest_caster = Caster(
        podcast_id=podcast.podcast_id,
        caster_ref_id=guest_ref.caster_ref_id,
        caster_name=guest_ref.caster_name,
        caster_bio=guest_ref.caster_bio,
        role="guest",
        voice_provider="vibevoice",
        voice_filename=guest_ref.voice_filename,
        language_code=guest_ref.language_code,
        is_active=True,
    )
    async_session.add(guest_caster)
    await async_session.flush()

    # Update podcast with caster IDs
    podcast.eligible_host_casters = [host_caster.caster_id]
    podcast.eligible_guest_casters = [guest_caster.caster_id]

    # Create ownership entry
    user_podcast = UserPodcast(
        user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    async_session.add(user_podcast)

    await async_session.commit()
    await async_session.refresh(podcast)
    await async_session.refresh(host_caster)
    await async_session.refresh(guest_caster)

    return podcast, [host_caster, guest_caster]


class TestPodcastCasterEditFix:
    """Tests for the podcast caster edit fix."""

    @pytest.mark.asyncio
    async def test_api_returns_caster_ref_ids(
        self,
        async_client: AsyncClient,
        setup_podcast_with_casters: tuple[Podcast, list[Caster]],
        auth_headers: dict,
    ):
        """Verify API returns caster_ref_ids instead of caster_ids."""
        podcast, casters = setup_podcast_with_casters
        host_caster = casters[0]
        guest_caster = casters[1]

        response = await async_client.get(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers=auth_headers,
        )
        assert response.status_code == 200

        data = response.json()

        # The API should return caster_ref_id values (not caster_id values)
        assert data["hostCasterId"] == host_caster.caster_ref_id
        assert (
            host_caster.caster_ref_id in data["guestCasterIds"]
            or guest_caster.caster_ref_id in data["guestCasterIds"]
        )

    @pytest.mark.asyncio
    async def test_update_with_existing_caster_ids_succeeds(
        self,
        async_client: AsyncClient,
        setup_podcast_with_casters: tuple[Podcast, list[Caster]],
        auth_headers: dict,
    ):
        """
        Verify that updating with existing caster_id values works.

        This tests the fix: when the frontend sends back caster_ids
        (from the podcast's eligible_host_casters/eligible_guest_casters),
        the update should succeed.
        """
        podcast, casters = setup_podcast_with_casters
        host_caster = casters[0]
        guest_caster = casters[1]

        # Try to update with existing caster_id values
        update_data = {
            "title": "Updated Title",
            "hostCasterId": host_caster.caster_id,  # Using caster_id
            "guestCasterIds": [guest_caster.caster_id],  # Using caster_ids
        }

        response = await async_client.patch(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers=auth_headers,
            json=update_data,
        )

        # Should succeed without "Caster reference not found" error
        assert response.status_code == 200, f"Update failed: {response.text}"
        data = response.json()
        assert data["title"] == "Updated Title"

    @pytest.mark.asyncio
    async def test_update_with_caster_ref_ids_succeeds(
        self,
        async_client: AsyncClient,
        setup_podcast_with_casters: tuple[Podcast, list[Caster]],
        auth_headers: dict,
        async_session: AsyncSession,
    ):
        """
        Verify that updating with new caster_ref_id values works.

        This tests the normal flow: when the user selects new casters
        from the dialog, they send caster_ref_ids.
        """
        podcast, casters = setup_podcast_with_casters

        # Get different caster references for selection
        caster_ref_result = await async_session.execute(
            select(CasterRef)
            .where(
                CasterRef.is_active == True,
                ~CasterRef.caster_ref_id.in_([c.caster_ref_id for c in casters]),
            )
            .limit(2)
        )
        new_refs = caster_ref_result.scalars().all()

        if len(new_refs) < 2:
            pytest.skip("Not enough different caster references in test database")

        # Try to update with new caster_ref_id values
        update_data = {
            "title": "Updated with New Casters",
            "hostCasterId": new_refs[0].caster_ref_id,
            "guestCasterIds": [new_refs[1].caster_ref_id],
        }

        response = await async_client.patch(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers=auth_headers,
            json=update_data,
        )

        # Should succeed
        assert response.status_code == 200, f"Update failed: {response.text}"
        data = response.json()
        assert data["title"] == "Updated with New Casters"

    @pytest.mark.asyncio
    async def test_update_with_invalid_id_fails(
        self,
        async_client: AsyncClient,
        setup_podcast_with_casters: tuple[Podcast, list[Caster]],
        auth_headers: dict,
    ):
        """Verify that updating with invalid IDs fails appropriately."""
        podcast, _ = setup_podcast_with_casters

        # Try to update with an invalid ID that doesn't exist anywhere
        update_data = {
            "hostCasterId": 999999,  # Non-existent ID
        }

        response = await async_client.patch(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers=auth_headers,
            json=update_data,
        )

        # Should fail with a clear error
        assert response.status_code == 400 or response.status_code == 422
        assert "not found" in response.text.lower() or "caster" in response.text.lower()

    @pytest.mark.asyncio
    async def test_update_without_caster_changes_succeeds(
        self,
        async_client: AsyncClient,
        setup_podcast_with_casters: tuple[Podcast, list[Caster]],
        auth_headers: dict,
    ):
        """
        Verify that updating other fields without caster changes succeeds.

        This ensures the fix doesn't break normal updates.
        """
        podcast, _ = setup_podcast_with_casters

        # Update only the title, no caster changes
        update_data = {
            "title": "Only Title Updated",
        }

        response = await async_client.patch(
            f"/api/v1/podcasts/{podcast.podcast_id}",
            headers=auth_headers,
            json=update_data,
        )

        assert response.status_code == 200, f"Update failed: {response.text}"
        data = response.json()
        assert data["title"] == "Only Title Updated"
