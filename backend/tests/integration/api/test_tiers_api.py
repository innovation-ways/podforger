"""
Integration tests for tier API endpoints.

Tests tier comparison, user tier info, and downgrade preview endpoints.
"""

import pytest
from datetime import datetime, timedelta

from app.models.billing import Subscription, SubscriptionPlan
from app.models.podcast import Podcast


@pytest.mark.asyncio
async def test_get_tier_comparison(client, free_tier_config, pro_tier_config):
    """Test GET /api/v1/tiers returns tier comparison."""
    response = await client.get("/api/v1/tiers")

    assert response.status_code == 200
    data = response.json()

    assert "tiers" in data
    assert len(data["tiers"]) >= 2

    # Verify Free tier
    free_tier = next((t for t in data["tiers"] if t["tier_name"] == "free"), None)
    assert free_tier is not None
    assert free_tier["monthly_minutes_quota"] == 30
    assert free_tier["max_podcasts"] == 3
    assert free_tier["features"]["can_publish_publicly"] is False

    # Verify Pro tier
    pro_tier = next((t for t in data["tiers"] if t["tier_name"] == "pro"), None)
    assert pro_tier is not None
    assert pro_tier["monthly_minutes_quota"] == 240
    assert pro_tier["max_podcasts"] is None  # Unlimited
    assert pro_tier["features"]["can_publish_publicly"] is True


@pytest.mark.asyncio
async def test_get_my_tier_free_user(client, user_token, free_tier_config):
    """Test GET /api/v1/users/me/tier for Free user."""
    response = await client.get(
        "/api/v1/users/me/tier",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["tier"] == "free"
    assert data["tier_display_name"] == "Free Tier"
    assert data["podcasts"]["max"] == 3
    assert data["monthly_minutes"]["quota"] == 30
    assert data["features"]["can_publish_publicly"] is False


@pytest.mark.asyncio
async def test_get_my_tier_pro_user(client, db_session, regular_user, user_token, pro_tier_config):
    """Test GET /api/v1/users/me/tier for Pro user."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)
    await db_session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription for test user
    subscription = Subscription(
        user_id=regular_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_pro",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    response = await client.get(
        "/api/v1/users/me/tier",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["tier"] == "pro"
    assert data["tier_display_name"] == "Pro Tier"
    assert data["podcasts"]["max"] is None  # Unlimited
    assert data["monthly_minutes"]["quota"] == 240
    assert data["features"]["can_publish_publicly"] is True


@pytest.mark.asyncio
async def test_get_downgrade_preview(client, db_session, regular_user, user_token, free_tier_config, pro_tier_config):
    """Test GET /api/v1/users/me/downgrade-preview."""
    # Create Pro subscription plan first
    plan = SubscriptionPlan(
        name="pro_plan",
        display_name="Pro Plan",
        price_cents=1900,
        monthly_minutes=240
    )
    db_session.add(plan)
    await db_session.flush()  # Get auto-generated plan_id

    # Create active Pro subscription
    subscription = Subscription(
        user_id=regular_user.id,
        plan_id=plan.plan_id,
        stripe_customer_id="cus_test_downgrade",
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)

    # Create 5 podcasts (Free tier limit is 3)
    for i in range(5):
        podcast = Podcast(
            podcast_id=i+1,
            user_id=regular_user.id,
            title=f"Podcast {i}",
            is_public=(i < 2),  # First 2 are public
            created_date=datetime.utcnow() - timedelta(days=5-i)  # Oldest first
        )
        db_session.add(podcast)

    await db_session.commit()

    response = await client.get(
        "/api/v1/users/me/downgrade-preview?target_tier=free",
        headers={"Authorization": f"Bearer {user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data["current_tier"] == "pro"
    assert data["target_tier"] == "free"
    assert data["total_affected"] == 2  # 5 - 3 = 2
    assert len(data["affected_podcasts"]) == 2

    # Verify affected podcasts
    affected = data["affected_podcasts"]
    assert all(p["will_be_readonly"] is True for p in affected)
    # First 2 are public, so they'll be unpublished
    assert sum(1 for p in affected if p["will_be_unpublished"]) == 2


@pytest.mark.asyncio
async def test_get_my_tier_unauthenticated(client):
    """Test unauthenticated request returns 401."""
    response = await client.get("/api/v1/users/me/tier")

    assert response.status_code == 401
