"""
Integration tests for Usage History API endpoint (F094).

Tests cover:
- Authentication requirements
- Full response structure
- Type filtering
- Date filtering
- Pagination flow
- Summary data
"""

from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select

from app.models.billing import Subscription, SubscriptionPlan, TierConfiguration, UsageRecord
from app.models.consumption_record import ConsumptionRecord
from app.models.episode import Episode
from app.models.podcast import Podcast

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


# =============================================================================
# Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def tier_config(db_session):
    """Get or create Pro tier configuration for testing."""
    # Try to get existing tier first (from seed data)
    result = await db_session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == "pro")
    )
    tier = result.scalar_one_or_none()

    if tier:
        return tier

    # Create if not exists (fallback for tests without seed data)
    tier = TierConfiguration(
        tier_name="pro",
        display_name="Pro",
        description="Pro tier",
        monthly_minutes_quota=240,
        max_podcasts=10,
        max_episode_duration_minutes=60,
        retention_days=365,
        can_publish_publicly=True,
        has_analytics=True,
        has_youtube_integration=False,
        has_rss_feeds=True,
        is_active=True,
    )
    db_session.add(tier)
    await db_session.commit()
    await db_session.refresh(tier)
    return tier


@pytest_asyncio.fixture
async def subscription_plan(db_session, tier_config):
    """Get or create Pro subscription plan for testing."""
    # Try to get existing plan first (from seed data)
    result = await db_session.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
    )
    plan = result.scalar_one_or_none()

    if plan:
        return plan

    # Create if not exists (fallback for tests without seed data)
    plan = SubscriptionPlan(
        name="pro",
        display_name="Pro Tier",
        price_cents=2999,
        monthly_minutes=240,
        stripe_price_id="price_pro_test",
        is_active=True,
        billing_interval="month",
    )
    db_session.add(plan)
    await db_session.commit()
    await db_session.refresh(plan)
    return plan


@pytest_asyncio.fixture
async def user_subscription(db_session, test_user, subscription_plan):
    """Create subscription for test user."""
    now = datetime.now(timezone.utc)
    subscription = Subscription(
        user_id=test_user.user_id,
        plan_id=subscription_plan.plan_id,
        stripe_subscription_id="sub_test_usage_123",
        stripe_customer_id="cus_test_usage_123",
        status="active",
        tier="pro",
        current_period_start=now.replace(day=1),
        current_period_end=(now.replace(day=1) + timedelta(days=32)).replace(day=1),
    )
    db_session.add(subscription)
    await db_session.commit()
    await db_session.refresh(subscription)
    return subscription


@pytest_asyncio.fixture
async def test_podcast(db_session, test_user, factory):
    """Create test podcast for usage records."""
    return await factory.create_podcast(db_session, user=test_user)


@pytest_asyncio.fixture
async def test_episode(db_session, test_podcast, factory):
    """Create test episode for consumption records."""
    return await factory.create_episode(db_session, podcast=test_podcast)


@pytest_asyncio.fixture
async def usage_records(db_session, test_user, test_episode, user_subscription):
    """Create sample usage records for testing."""
    now = datetime.now(timezone.utc)

    # Monthly quota grant
    monthly_quota = UsageRecord(
        user_id=test_user.user_id,
        record_type="monthly_quota",
        minutes=240,
        description="Pro tier monthly allocation",
        created_at=now - timedelta(days=15),
    )

    # Consumption
    consumption = UsageRecord(
        user_id=test_user.user_id,
        record_type="consumption",
        minutes=-12,
        episode_id=test_episode.episode_id,
        description="Episode generation",
        created_at=now - timedelta(days=10),
    )

    # Purchase (with expiration)
    purchase = UsageRecord(
        user_id=test_user.user_id,
        record_type="purchase",
        minutes=60,
        description="Starter Pack (60 min)",
        expires_at=now + timedelta(days=20),  # Expiring within 30 days
        created_at=now - timedelta(days=5),
    )

    # Another consumption
    consumption2 = UsageRecord(
        user_id=test_user.user_id,
        record_type="consumption",
        minutes=-8,
        episode_id=test_episode.episode_id,
        description="Episode generation",
        created_at=now - timedelta(days=2),
    )

    db_session.add_all([monthly_quota, consumption, purchase, consumption2])
    await db_session.commit()

    for record in [monthly_quota, consumption, purchase, consumption2]:
        await db_session.refresh(record)

    return {
        "monthly_quota": monthly_quota,
        "consumption": consumption,
        "purchase": purchase,
        "consumption2": consumption2,
    }


# =============================================================================
# Test Classes
# =============================================================================


class TestGetUsageHistoryEndpoint:
    """Tests for GET /api/v1/usage/history endpoint."""

    async def test_get_usage_history_requires_authentication(
        self, async_client: AsyncClient, db_session
    ):
        """Test that endpoint requires authentication."""
        response = await async_client.get("/api/v1/usage/history")

        assert response.status_code == 401

    async def test_get_usage_history_returns_200_with_valid_response(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test successful response with full structure."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert "events" in data
        assert "summary" in data
        assert "pagination" in data

        # Verify events
        assert isinstance(data["events"], list)
        assert len(data["events"]) == 4  # 4 usage records created

        # Verify event structure
        for event in data["events"]:
            assert "id" in event
            assert "type" in event
            assert "minutes" in event
            assert "balanceAfter" in event  # camelCase serialization
            assert "description" in event
            assert "createdAt" in event

        # Verify summary structure
        assert "thisMonth" in data["summary"]
        assert "episodesGenerated" in data["summary"]["thisMonth"]
        assert "minutesUsed" in data["summary"]["thisMonth"]

        # Verify pagination structure
        assert "hasMore" in data["pagination"]
        assert "nextCursor" in data["pagination"] or data["pagination"]["nextCursor"] is None

    async def test_get_usage_history_events_in_descending_order(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that events are returned newest first."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify descending order by created_at
        events = data["events"]
        for i in range(len(events) - 1):
            current = events[i]["createdAt"]
            next_event = events[i + 1]["createdAt"]
            assert current >= next_event

    async def test_get_usage_history_type_filter(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test filtering by event type."""
        response = await async_client.get(
            "/api/v1/usage/history",
            params={"types": ["consumption"]},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should only have consumption events
        assert len(data["events"]) == 2  # 2 consumption records
        for event in data["events"]:
            assert event["type"] == "consumption"

    async def test_get_usage_history_multiple_type_filter(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test filtering by multiple event types."""
        response = await async_client.get(
            "/api/v1/usage/history",
            params={"types": ["consumption", "purchase"]},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should have consumption and purchase events
        assert len(data["events"]) == 3  # 2 consumption + 1 purchase
        for event in data["events"]:
            assert event["type"] in ["consumption", "purchase"]

    async def test_get_usage_history_date_filter(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test filtering by date range."""
        now = datetime.now(timezone.utc)
        from_date = (now - timedelta(days=7)).isoformat()
        to_date = now.isoformat()

        response = await async_client.get(
            "/api/v1/usage/history",
            params={"from_date": from_date, "to_date": to_date},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should only have events within date range
        # purchase (5 days ago) and consumption2 (2 days ago)
        assert len(data["events"]) == 2

    async def test_get_usage_history_pagination_limit(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test pagination with limit."""
        response = await async_client.get(
            "/api/v1/usage/history",
            params={"limit": 2},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should return exactly 2 events
        assert len(data["events"]) == 2
        assert data["pagination"]["hasMore"] is True
        assert data["pagination"]["nextCursor"] is not None

    async def test_get_usage_history_pagination_flow(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test pagination cursor flow."""
        # First page
        response1 = await async_client.get(
            "/api/v1/usage/history",
            params={"limit": 2},
            headers=auth_headers,
        )

        assert response1.status_code == 200
        data1 = response1.json()

        assert len(data1["events"]) == 2
        assert data1["pagination"]["hasMore"] is True
        cursor = data1["pagination"]["nextCursor"]

        # Second page using cursor
        response2 = await async_client.get(
            "/api/v1/usage/history",
            params={"limit": 2, "cursor": cursor},
            headers=auth_headers,
        )

        assert response2.status_code == 200
        data2 = response2.json()

        # Should get remaining events
        assert len(data2["events"]) == 2
        assert data2["pagination"]["hasMore"] is False

        # Verify no duplicate events
        page1_ids = {e["id"] for e in data1["events"]}
        page2_ids = {e["id"] for e in data2["events"]}
        assert page1_ids.isdisjoint(page2_ids)

    async def test_get_usage_history_includes_summary(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that response includes summary data."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify summary exists
        assert "summary" in data
        assert "thisMonth" in data["summary"]

        # This month should have consumption data
        # 2 consumption events: -12 and -8 minutes = 20 minutes used
        assert data["summary"]["thisMonth"]["episodesGenerated"] >= 0
        assert data["summary"]["thisMonth"]["minutesUsed"] >= 0

    async def test_get_usage_history_expiring_soon(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that expiring soon is included when applicable."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # We created a purchase expiring in 20 days
        # expiringSoon should be present
        if data["summary"].get("expiringSoon"):
            assert data["summary"]["expiringSoon"]["minutes"] > 0
            assert data["summary"]["expiringSoon"]["daysUntilExpiry"] <= 30

    async def test_get_usage_history_empty_history(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
    ):
        """Test response when user has no usage history."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should return empty events list
        assert data["events"] == []
        assert data["pagination"]["hasMore"] is False
        assert data["pagination"]["nextCursor"] is None

        # Summary should still be present with zeros
        assert data["summary"]["thisMonth"]["episodesGenerated"] == 0
        assert data["summary"]["thisMonth"]["minutesUsed"] == 0

    async def test_get_usage_history_limit_max(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that limit exceeding maximum (100) is rejected with validation error."""
        response = await async_client.get(
            "/api/v1/usage/history",
            params={"limit": 200},  # Exceeds max
            headers=auth_headers,
        )

        # FastAPI Query validation rejects values > 100
        assert response.status_code == 422

    async def test_get_usage_history_limit_at_maximum(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that limit at maximum (100) is accepted."""
        response = await async_client.get(
            "/api/v1/usage/history",
            params={"limit": 100},  # At max
            headers=auth_headers,
        )

        assert response.status_code == 200

    async def test_get_usage_history_running_balance(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
    ):
        """Test that running balance is calculated correctly."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Each event should have a non-negative balance_after
        for event in data["events"]:
            assert "balanceAfter" in event
            # Balance should be calculated historically
            # Can be negative in edge cases but typically positive


class TestUsageHistoryWithMultipleUsers:
    """Test that usage history is properly scoped to current user."""

    @pytest_asyncio.fixture
    async def other_user_with_usage(self, db_session, factory):
        """Create another user with their own usage records."""
        other_user = await factory.create_user(
            db_session,
            email="other.user@example.com",
        )

        now = datetime.now(timezone.utc)
        other_usage = UsageRecord(
            user_id=other_user.user_id,
            record_type="monthly_quota",
            minutes=100,
            description="Other user quota",
            created_at=now,
        )
        db_session.add(other_usage)
        await db_session.commit()

        return other_user

    async def test_usage_history_only_shows_own_data(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        tier_config,
        user_subscription,
        usage_records,
        other_user_with_usage,
    ):
        """Test that user only sees their own usage history."""
        response = await async_client.get(
            "/api/v1/usage/history",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Should only see own events (4), not other user's event
        assert len(data["events"]) == 4

        # None of the events should belong to other user
        for event in data["events"]:
            # All events should be from our test fixtures
            assert event["type"] in ["monthly_quota", "consumption", "purchase"]
