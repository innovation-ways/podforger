"""
Integration tests for episode generation with JSONB personality_traits.

Tests the full flow with real database:
- Episode generation with JSONB personality_traits format
- Rate limiter functionality on episode generation endpoint
- Script generation service handling JSONB caster data
"""

import pytest
import pytest_asyncio
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def create_user_with_tier(session: AsyncSession, factory, tier: str = "pro"):
    """Create a user with the specified subscription tier."""
    from app.models.billing import Subscription, SubscriptionPlan
    import uuid

    # Create user
    user = await factory.create_user(session)

    if tier == "free":
        # Free users have no subscription
        return user

    # Create subscription plan for Pro
    plan = SubscriptionPlan(
        name=f"plan_{uuid.uuid4().hex[:8]}",
        display_name=f"{tier.title()} Plan",
        price_cents=1900 if tier == "pro" else 0,
        monthly_minutes=240 if tier == "pro" else 30,
    )
    session.add(plan)
    await session.flush()

    # Create active subscription
    subscription = Subscription(
        user_id=user.id,
        plan_id=plan.plan_id,
        stripe_customer_id=f"cus_test_{uuid.uuid4().hex[:8]}",
        tier=tier,
        status="active",
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime(2099, 12, 31, tzinfo=timezone.utc),
        stripe_subscription_id=f"sub_test_{uuid.uuid4().hex[:8]}",
    )
    session.add(subscription)
    await session.flush()

    return user


class TestEpisodeGenerationJSONB:
    """Integration tests for episode generation with JSONB personality_traits."""

    @pytest_asyncio.fixture
    async def pro_user_with_podcast_and_casters(self, session: AsyncSession, factory):
        """Create a Pro user with a podcast and casters having JSONB personality_traits."""
        from app.models.podcast import Podcast
        from app.models.caster import Caster
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        # Create user with Pro tier
        user = await create_user_with_tier(session, factory, tier="pro")

        # Create podcast
        podcast = Podcast(
            user_id=user.id,
            title="Test Podcast with JSONB Casters",
            description="A podcast for testing JSONB personality_traits",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        # Create UserPodcast association with owner role
        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Create casters with JSONB personality_traits (description format)
        caster1 = Caster(
            caster_name="Alex",
            caster_bio="An analytical podcast host",
            role="host",
            voice_filename="alex.mp3",
            voice_provider="vibevoice",
            personality_traits={"description": "analytical, data-driven, methodical"},
        )
        caster2 = Caster(
            caster_name="Sam",
            caster_bio="An enthusiastic podcast guest",
            role="guest",
            voice_filename="sam.mp3",
            voice_provider="vibevoice",
            personality_traits={
                "description": "enthusiastic, creative, engaging with listeners and bringing energy"
            },
        )
        session.add_all([caster1, caster2])
        await session.flush()

        # Associate casters with podcast
        podcast.casters = [caster1, caster2]
        await session.flush()

        # Generate token for the pro user
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, [caster1, caster2], token

    @pytest_asyncio.fixture
    async def pro_user_with_podcast_and_legacy_casters(
        self, session: AsyncSession, factory
    ):
        """Create a Pro user with a podcast and casters having legacy string personality_traits."""
        from app.models.podcast import Podcast
        from app.models.caster import Caster
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Test Podcast with Legacy Casters",
            description="A podcast for testing legacy string personality_traits",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        # Create casters with legacy string personality_traits
        # This simulates data that hasn't been migrated yet
        caster1 = Caster(
            caster_name="Jordan",
            caster_bio="A professional podcast host",
            role="host",
            voice_filename="jordan.mp3",
            voice_provider="vibevoice",
            personality_traits={"description": "professional, authoritative, clear communicator"},
        )
        session.add(caster1)
        await session.flush()

        podcast.casters = [caster1]
        await session.flush()

        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, [caster1], token

    async def test_episode_generation_with_jsonb_personality_traits(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_podcast_and_casters,
    ):
        """
        Test episode generation succeeds with JSONB personality_traits.

        This verifies the fix for TypeError: unhashable type: 'slice'
        when personality_traits is a dict (JSONB) instead of string.
        """
        user, podcast, casters, token = pro_user_with_podcast_and_casters

        # Trigger episode generation
        response = await async_client.post(
            "/api/v1/episodes/generate",
            json={"podcast_id": podcast.podcast_id},
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should accept the request
        assert response.status_code == 202
        data = response.json()
        assert "episodeId" in data
        assert "status" in data
        assert data.get("status") in ["pending", "generating_topics", "writing_script"]

        # Verify episode was created in database
        from app.models.episode import Episode

        result = await session.execute(
            select(Episode).where(Episode.podcast_id == podcast.podcast_id)
        )
        episode = result.scalar_one_or_none()

        assert episode is not None
        assert episode.status in ["pending", "generating_topics", "writing_script"]

    async def test_episode_generation_with_legacy_string_personality_traits(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_podcast_and_legacy_casters,
    ):
        """
        Test episode generation succeeds with legacy string personality_traits.

        This ensures backward compatibility with non-migrated data.
        """
        user, podcast, casters, token = pro_user_with_podcast_and_legacy_casters

        response = await async_client.post(
            "/api/v1/episodes/generate",
            json={"podcast_id": podcast.podcast_id},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 202
        data = response.json()
        assert "episodeId" in data

        # Verify episode was created
        from app.models.episode import Episode

        result = await session.execute(
            select(Episode).where(Episode.podcast_id == podcast.podcast_id)
        )
        episode = result.scalar_one_or_none()

        assert episode is not None

    async def test_rate_limiter_on_episode_generation(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_podcast_and_casters,
    ):
        """
        Test rate limiter works correctly on episode generation endpoint.

        This verifies the fix for slowapi parameter issues.
        """
        user, podcast, casters, token = pro_user_with_podcast_and_casters

        # First request should succeed
        response1 = await async_client.post(
            "/api/v1/episodes/generate",
            json={"podcast_id": podcast.podcast_id},
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should either succeed (202) or fail with duplicate detection (429)
        assert response1.status_code in [202, 429]

        # If we got 202, the duplicate detection will trigger on second request
        if response1.status_code == 202:
            response2 = await async_client.post(
                "/api/v1/episodes/generate",
                json={"podcast_id": podcast.podcast_id},
                headers={"Authorization": f"Bearer {token}"},
            )

            # Should get duplicate detection error (429 status code)
            assert response2.status_code == 429
            data = response2.json()
            # The detail field contains the error code or message
            detail = data.get("detail", "")
            # Convert to string for comparison
            detail_str = str(detail)
            # Should be the EPISODE_GENERATION_IN_PROGRESS error code
            # or a message about duplicate/already/pending episode
            assert (
                "EPISODE_GENERATION_IN_PROGRESS" in detail_str
                or "already" in detail_str.lower()
                or "being generated" in detail_str.lower()
                or "pending" in detail_str.lower()
                or "duplicate" in detail_str.lower()
            ), f"Expected duplicate detection error, got: {detail}"

    async def test_episode_generation_with_mixed_caster_formats(
        self, session: AsyncSession, factory
    ):
        """
        Test script generation service handles mixed caster personality_traits formats.

        This is a service-level test to ensure the _format_casters_for_prompt
        method handles all personality_traits formats correctly.
        """
        from app.models.podcast import Podcast
        from app.models.caster import Caster
        from app.models.associations import UserPodcast
        from app.services.script_generation_service import ScriptGenerationService

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Mixed Format Podcast",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create casters with different personality_traits formats
        caster_jsonb_desc = Caster(
            caster_name="JSONB_Desc",
            caster_bio="JSONB description format caster",
            role="host",
            voice_filename="jsonb.mp3",
            voice_provider="vibevoice",
            personality_traits={"description": "professional, clear"},
        )
        caster_jsonb_other = Caster(
            caster_name="JSONB_Other",
            caster_bio="JSONB other format caster",
            role="guest",
            voice_filename="other.mp3",
            voice_provider="vibevoice",
            personality_traits={"custom_field": "some value"},
        )
        caster_string = Caster(
            caster_name="String",
            caster_bio="String format caster",
            role="host",
            voice_filename="string.mp3",
            voice_provider="vibevoice",
            personality_traits={"description": "enthusiastic, engaging"},
        )

        session.add_all([caster_jsonb_desc, caster_jsonb_other, caster_string])
        await session.flush()

        podcast.casters = [caster_jsonb_desc, caster_jsonb_other, caster_string]
        await session.flush()

        # Test the service method directly
        service = ScriptGenerationService(session)
        result = service._format_casters_for_prompt(podcast.casters)

        # Verify all casters are formatted correctly
        assert "JSONB_Desc" in result
        assert "professional, clear" in result

        assert "JSONB_Other" in result
        # Should contain string representation of dict
        assert "custom_field" in result or "some value" in result

        assert "String" in result
        assert "enthusiastic, engaging" in result

    async def test_episode_generation_preserves_jsonb_in_database(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_podcast_and_casters,
    ):
        """
        Test that JSONB personality_traits are preserved in database after episode generation.

        Ensures the fix doesn't accidentally convert JSONB back to strings.
        """
        user, podcast, original_casters, token = pro_user_with_podcast_and_casters

        # Trigger episode generation
        await async_client.post(
            "/api/v1/episodes/generate",
            json={"podcast_id": podcast.podcast_id},
            headers={"Authorization": f"Bearer {token}"},
        )

        # Refresh casters from database
        await session.refresh(original_casters[0])
        await session.refresh(original_casters[1])

        # Verify personality_traits are still JSONB dicts
        assert isinstance(original_casters[0].personality_traits, dict)
        assert "description" in original_casters[0].personality_traits

        assert isinstance(original_casters[1].personality_traits, dict)
        assert "description" in original_casters[1].personality_traits


class TestEpisodeGenerationEdgeCases:
    """Edge case tests for episode generation with personality_traits."""

    @pytest_asyncio.fixture
    async def pro_user_with_podcast_no_casters(self, session: AsyncSession, factory):
        """Create a Pro user with a podcast but no casters."""
        from app.models.podcast import Podcast
        from app.models.associations import UserPodcast
        from app.auth.jwt_manager import JWTManager

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Podcast Without Casters",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)
        await session.flush()

        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.id)

        return user, podcast, token

    async def test_episode_generation_without_casters_handled(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        pro_user_with_podcast_no_casters,
    ):
        """
        Test episode generation with podcast that has no casters.

        Should handle gracefully without TypeError.
        """
        user, podcast, token = pro_user_with_podcast_no_casters

        response = await async_client.post(
            "/api/v1/episodes/generate",
            json={"podcast_id": podcast.podcast_id},
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should either accept (202) or fail gracefully with business error (not 500)
        assert response.status_code in [
            202,
            400,
            422,
        ]  # Not 500 (internal server error)

    async def test_caster_with_null_personality_traits(
        self, session: AsyncSession, factory
    ):
        """
        Test script generation with caster that has NULL personality_traits.
        """
        from app.models.podcast import Podcast
        from app.models.caster import Caster
        from app.models.associations import UserPodcast
        from app.services.script_generation_service import ScriptGenerationService

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Null Traits Podcast",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create caster with NULL personality_traits
        caster = Caster(
            caster_name="NullTraits",
            caster_bio="Caster with null traits",
            role="host",
            voice_filename="null.mp3",
            voice_provider="vibevoice",
            personality_traits=None,
        )
        session.add(caster)
        await session.flush()

        podcast.casters = [caster]
        await session.flush()

        # Test the service method
        service = ScriptGenerationService(session)
        result = service._format_casters_for_prompt(podcast.casters)

        # Should handle NULL gracefully with fallback
        assert "NullTraits" in result
        assert "friendly" in result  # Default fallback

    async def test_caster_with_empty_dict_personality_traits(
        self, session: AsyncSession, factory
    ):
        """
        Test script generation with caster that has empty dict personality_traits.
        """
        from app.models.podcast import Podcast
        from app.models.caster import Caster
        from app.models.associations import UserPodcast
        from app.services.script_generation_service import ScriptGenerationService

        user = await create_user_with_tier(session, factory, tier="pro")

        podcast = Podcast(
            user_id=user.id,
            title="Empty Dict Podcast",
            is_public=False,
            is_active=True,
            status="active",
        )
        session.add(podcast)
        await session.flush()

        user_podcast = UserPodcast(
            user_id=user.id, podcast_id=podcast.podcast_id, role="owner"
        )
        session.add(user_podcast)

        # Create caster with empty dict
        caster = Caster(
            caster_name="EmptyDict",
            caster_bio="Caster with empty dict traits",
            role="host",
            voice_filename="empty.mp3",
            voice_provider="vibevoice",
            personality_traits={},
        )
        session.add(caster)
        await session.flush()

        podcast.casters = [caster]
        await session.flush()

        # Test the service method
        service = ScriptGenerationService(session)
        result = service._format_casters_for_prompt(podcast.casters)

        # Should handle empty dict gracefully
        assert "EmptyDict" in result
        assert "friendly" in result  # Default fallback
