"""
Integration tests for feature gate decorators.

Tests quota enforcement and feature access control on real endpoints.
"""

import pytest
from datetime import datetime, timedelta

from app.models.billing import Subscription, SubscriptionPlan
from app.models.podcast import Podcast
from app.models.content_area import ContentArea
from app.models.caster_ref import CasterRef
from app.models.associations import UserPodcast
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def content_area(session: AsyncSession) -> ContentArea:
    """Create a test content area."""
    area = ContentArea(
        name="Technology",
        slug="technology",
        description="Tech news and updates",
        is_active=True,
        display_order=1
    )
    session.add(area)
    await session.commit()
    await session.refresh(area)
    return area


@pytest.fixture
async def caster_ref(session: AsyncSession, content_area: ContentArea) -> CasterRef:
    """Create a test caster reference."""
    caster = CasterRef(
        caster_name="Test Host",
        caster_bio="A test host bio",
        personality_traits="friendly, informative",
        expertise_areas=["technology"],
        voice_filename="test_voice.wav",
        language_code="en",
        content_area_slug=content_area.slug,
        is_active=True
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)
    return caster


@pytest.mark.asyncio
async def test_podcast_creation_quota_free_tier(client, session, regular_user, user_token, free_tier_config):
    """Test podcast creation quota for Free tier (max 3 podcasts)."""
    # Create 3 podcasts (at limit)
    for i in range(3):
        podcast = Podcast(
            podcast_id=i+1,
            user_id=regular_user.id,
            title=f"Podcast {i}"
        )
        session.add(podcast)
    await session.commit()

    # Try to create 4th podcast (should fail)
    response = await client.post(
        "/api/v1/podcasts/",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "title": "Fourth Podcast",
            "description": "Should fail",
            "language_code": "en",
            "target_duration_minutes": 15
        }
    )

    assert response.status_code == 403
    data = response.json()

    assert "detail" in data
    detail = data["detail"]
    assert detail["error"] == "QUOTA_EXCEEDED"
    assert "maximum of 3 podcasts" in detail["message"]
    assert detail["upgradeRequired"] is True


@pytest.mark.asyncio
async def test_podcast_creation_quota_pro_tier(client, session, regular_user, user_token, pro_tier_config, content_area, caster_ref):
    """Test podcast creation quota for Pro tier (unlimited)."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    session.add(plan)
    await session.flush()  # Get auto-generated plan_id

    # Create Pro subscription
    subscription = Subscription(
        user_id=regular_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_unlimited",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    session.add(subscription)

    # Create 10 podcasts (Pro has unlimited) - let podcast_id auto-generate
    for i in range(10):
        podcast = Podcast(
            user_id=regular_user.id,
            title=f"Podcast {i}"
        )
        session.add(podcast)
    await session.commit()
    await session.flush()  # Ensure all podcasts are created before API call

    # Try to create 11th podcast (should succeed) - using wizard API schema
    response = await client.post(
        "/api/v1/podcasts",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "title": "Eleventh Podcast",
            "description": "Should succeed with Pro tier unlimited quota",
            "language": "en",
            "hostCasterId": caster_ref.caster_ref_id,
            "guestCasterIds": [],
            "contentAreaIds": [content_area.content_area_id],
            "targetDurationMinutes": 30,
            "segmentMix": {
                "totalDurationMinutes": 30,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 10},
                    "topics": {"included": True, "targetMinutes": 12},
                    "outro": {"included": True, "estimatedMinutes": 1}
                }
            },
            "episodeFrequency": "manual"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Eleventh Podcast"


@pytest.mark.asyncio
async def test_readonly_podcast_update_blocked(client, session, regular_user, user_token, free_tier_config):
    """Test that read-only podcasts cannot be updated."""
    # Create read-only podcast
    podcast = Podcast(
        podcast_id=1,
        user_id=regular_user.id,
        title="Readonly Podcast",
        read_only=True  # F048: marked as readonly
    )
    session.add(podcast)
    await session.flush()

    # Grant user access to the podcast
    user_podcast = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="owner"
    )
    session.add(user_podcast)
    await session.commit()

    # Try to update readonly podcast (should fail)
    response = await client.patch(
        "/api/v1/podcasts/1",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "title": "Updated Title"
        }
    )

    assert response.status_code == 403
    data = response.json()

    assert "detail" in data
    detail = data["detail"]
    assert detail["error"] == "PODCAST_READONLY"
    assert "read-only" in detail["message"].lower()
    assert detail["upgradeRequired"] is True


@pytest.mark.asyncio
async def test_readonly_podcast_episode_generation_blocked(client, session, regular_user, user_token, free_tier_config):
    """Test that episodes cannot be generated for read-only podcasts."""
    # Create read-only podcast
    podcast = Podcast(
        podcast_id=1,
        user_id=regular_user.id,
        title="Readonly Podcast",
        target_duration_minutes=15,
        read_only=True  # F048: marked as readonly
    )
    session.add(podcast)
    await session.flush()

    # Grant user access to the podcast
    user_podcast = UserPodcast(
        user_id=regular_user.id,
        podcast_id=podcast.podcast_id,
        role="editor"
    )
    session.add(user_podcast)
    await session.commit()

    # Try to generate episode (should fail)
    response = await client.post(
        "/api/v1/episodes/generate",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "podcast_id": 1
        }
    )

    assert response.status_code == 403
    data = response.json()

    assert "detail" in data
    detail = data["detail"]
    assert detail["error"] == "PODCAST_READONLY"
    assert "read-only" in detail["message"].lower()
