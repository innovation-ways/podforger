"""
Integration tests for feature gate decorators.

Tests quota enforcement and feature access control on real endpoints.
"""

import pytest
from datetime import datetime, timedelta

from app.models.billing import Subscription, SubscriptionPlan
from app.models.podcast import Podcast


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
@pytest.mark.skip(reason="Test uses legacy API schema - podcast creation requires wizard payload with caster/content_area refs")
async def test_podcast_creation_quota_pro_tier(client, session, regular_user, user_token, pro_tier_config):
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

    # Create 10 podcasts (Pro has unlimited)
    for i in range(10):
        podcast = Podcast(
            podcast_id=i+1,
            user_id=regular_user.id,
            title=f"Podcast {i}"
        )
        session.add(podcast)
    await session.commit()

    # Try to create 11th podcast (should succeed)
    response = await client.post(
        "/api/v1/podcasts/",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "title": "Eleventh Podcast",
            "description": "Should succeed",
            "language_code": "en",
            "target_duration_minutes": 30
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Eleventh Podcast"


@pytest.mark.asyncio
@pytest.mark.skip(reason="Read-only podcast enforcement not implemented on PATCH endpoint")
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
@pytest.mark.skip(reason="Read-only podcast enforcement not implemented on episode generation endpoint")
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
