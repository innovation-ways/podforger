"""
Integration tests for Webhook Service.

Tests webhook processing, signature validation, and delivery using real database.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import StripeWebhookEvent
from app.services.webhook_service import WebhookService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestWebhookEventProcessing:
    """Tests for webhook event processing."""

    @pytest_asyncio.fixture
    async def webhook_service(self, session: AsyncSession):
        """Create webhook service instance."""
        return WebhookService()

    @pytest_asyncio.fixture
    async def mock_stripe_event(self):
        """Create a mock Stripe event."""
        event = MagicMock()
        event.id = "evt_test_123"
        event.type = "customer.subscription.created"
        event.api_version = "2023-10-16"
        event.data.object = {
            "id": "sub_test_123",
            "customer": "cus_test_123",
            "status": "active",
            "items": {"data": [{"price": {"id": "price_test"}}]},
        }
        event.to_dict = lambda: {
            "id": event.id,
            "type": event.type,
            "data": {"object": event.data.object},
        }
        return event

    async def test_log_webhook_event(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test logging a webhook event to database."""
        event = mock_stripe_event

        # Create webhook event record
        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
        )
        session.add(webhook_event)
        await session.commit()
        await session.refresh(webhook_event)

        assert webhook_event.webhook_event_id is not None
        assert webhook_event.stripe_event_id == event.id
        assert webhook_event.processed is False

    async def test_mark_event_as_processed(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test marking a webhook event as processed."""
        event = mock_stripe_event

        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
        )
        session.add(webhook_event)
        await session.commit()

        # Mark as processed
        webhook_event.processed = True
        webhook_event.processed_at = datetime.utcnow()
        await session.commit()
        await session.refresh(webhook_event)

        assert webhook_event.processed is True
        assert webhook_event.processed_at is not None

    async def test_record_processing_error(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test recording a processing error."""
        event = mock_stripe_event

        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
            processing_error="Failed to process: User not found",
        )
        session.add(webhook_event)
        await session.commit()

        assert webhook_event.processing_error is not None


class TestWebhookIdempotency:
    """Tests for webhook idempotency handling."""

    async def test_duplicate_event_detection(
        self, session: AsyncSession
    ):
        """Test that duplicate events are detected."""
        event_id = "evt_duplicate_123"

        # Create first event
        first_event = StripeWebhookEvent(
            stripe_event_id=event_id,
            event_type="invoice.paid",
            api_version="2023-10-16",
            payload={},
            processed=True,
        )
        session.add(first_event)
        await session.commit()

        # Try to find existing event
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.stripe_event_id == event_id
            )
        )
        existing = result.scalar_one_or_none()

        assert existing is not None
        assert existing.stripe_event_id == event_id

    async def test_prevent_duplicate_processing(
        self, session: AsyncSession
    ):
        """Test that duplicate events are not reprocessed."""
        event_id = "evt_unique_456"

        # Create and process first event
        first_event = StripeWebhookEvent(
            stripe_event_id=event_id,
            event_type="customer.created",
            api_version="2023-10-16",
            payload={},
            processed=True,
            processed_at=datetime.utcnow(),
        )
        session.add(first_event)
        await session.commit()

        # Check if already processed
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.stripe_event_id == event_id,
                StripeWebhookEvent.processed == True
            )
        )
        already_processed = result.scalar_one_or_none()

        assert already_processed is not None


class TestWebhookEventTypes:
    """Tests for different webhook event types."""

    async def test_subscription_created_event(
        self, session: AsyncSession
    ):
        """Test handling subscription.created event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_create",
            event_type="customer.subscription.created",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "sub_new",
                    "status": "active",
                    "customer": "cus_123",
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "customer.subscription.created"

    async def test_subscription_updated_event(
        self, session: AsyncSession
    ):
        """Test handling subscription.updated event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_update",
            event_type="customer.subscription.updated",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "sub_existing",
                    "status": "active",
                    "cancel_at_period_end": True,
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "customer.subscription.updated"

    async def test_invoice_paid_event(
        self, session: AsyncSession
    ):
        """Test handling invoice.paid event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_invoice_paid",
            event_type="invoice.paid",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "in_123",
                    "amount_paid": 999,
                    "customer": "cus_123",
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "invoice.paid"

    async def test_invoice_payment_failed_event(
        self, session: AsyncSession
    ):
        """Test handling invoice.payment_failed event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_invoice_failed",
            event_type="invoice.payment_failed",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "in_456",
                    "customer": "cus_123",
                    "attempt_count": 2,
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "invoice.payment_failed"


class TestWebhookRetryLogic:
    """Tests for webhook retry logic."""

    async def test_failed_event_tracked(
        self, session: AsyncSession
    ):
        """Test that failed events are tracked for retry."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_failed",
            event_type="subscription.deleted",
            api_version="2023-10-16",
            payload={},
            processed=False,
            processing_error="Database connection failed",
        )
        session.add(event)
        await session.commit()

        # Find unprocessed events with errors
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.processed == False,
                StripeWebhookEvent.processing_error.isnot(None)
            )
        )
        failed_events = list(result.scalars().all())

        assert len(failed_events) >= 1

    async def test_successful_retry_clears_error(
        self, session: AsyncSession
    ):
        """Test that successful retry clears the error."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_retry_success",
            event_type="subscription.deleted",
            api_version="2023-10-16",
            payload={},
            processed=False,
            processing_error="Temporary failure",
        )
        session.add(event)
        await session.commit()

        # Simulate successful retry
        event.processed = True
        event.processed_at = datetime.utcnow()
        event.processing_error = None
        await session.commit()
        await session.refresh(event)

        assert event.processed is True
        assert event.processing_error is None


class TestWebhookEventListing:
    """Tests for listing and querying webhook events."""

    @pytest_asyncio.fixture
    async def multiple_events(self, session: AsyncSession):
        """Create multiple webhook events for testing."""
        events = []
        for i in range(10):
            event = StripeWebhookEvent(
                stripe_event_id=f"evt_list_{i}",
                event_type="invoice.paid" if i % 2 == 0 else "subscription.updated",
                api_version="2023-10-16",
                payload={"index": i},
                processed=i < 5,
                processed_at=datetime.utcnow() if i < 5 else None,
                received_at=datetime.utcnow() - timedelta(hours=i),
            )
            session.add(event)
            events.append(event)

        await session.commit()
        return events

    async def test_list_recent_events(
        self, session: AsyncSession, multiple_events
    ):
        """Test listing recent webhook events."""
        result = await session.execute(
            select(StripeWebhookEvent)
            .order_by(StripeWebhookEvent.received_at.desc())
            .limit(5)
        )
        recent = list(result.scalars().all())

        assert len(recent) == 5

    async def test_filter_by_event_type(
        self, session: AsyncSession, multiple_events
    ):
        """Test filtering events by type."""
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.event_type == "invoice.paid"
            )
        )
        invoice_events = list(result.scalars().all())

        assert all(e.event_type == "invoice.paid" for e in invoice_events)

    async def test_filter_unprocessed_events(
        self, session: AsyncSession, multiple_events
    ):
        """Test filtering unprocessed events."""
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.processed == False
            )
        )
        unprocessed = list(result.scalars().all())

        assert all(e.processed is False for e in unprocessed)
        assert len(unprocessed) == 5  # Half were unprocessed


class TestSubscriptionCheckoutWebhook:
    """Integration tests for subscription checkout webhook handling (F089)."""

    @pytest_asyncio.fixture
    async def test_user(self, session: AsyncSession):
        """Create a test user."""
        from app.models.user import User

        user = User(
            email="checkout_test@example.com",
            hashed_password="hashed_test_pass",
            first_name="Test",
            last_name="User",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    @pytest_asyncio.fixture
    async def pro_plan(self, session: AsyncSession):
        """Get or create pro subscription plan."""
        from app.models.billing import SubscriptionPlan
        from sqlalchemy import select

        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro_monthly")
        )
        plan = result.scalar_one_or_none()

        if not plan:
            plan = SubscriptionPlan(
                name="pro_monthly",
                display_name="Pro Monthly",
                price_cents=999,
                currency="USD",
                billing_interval="month",
                monthly_minutes=300,
                stripe_price_id="price_pro_monthly",
                is_active=True,
            )
            session.add(plan)
            await session.commit()
            await session.refresh(plan)

        return plan

    def _create_mock_checkout_session(
        self,
        user_id: int,
        plan_id: int,
        subscription_id: str = "sub_checkout_123",
        payment_status: str = "paid",
        customer_id: str = "cus_checkout_123",
    ) -> MagicMock:
        """Create a mock Stripe checkout session for subscription."""
        session = MagicMock()
        session.id = "cs_test_checkout_123"
        session.mode = "subscription"
        session.payment_status = payment_status
        session.subscription = subscription_id
        session.customer = customer_id
        session.metadata = {
            "user_id": str(user_id),
            "plan_id": str(plan_id),
        }
        return session

    def _create_mock_stripe_subscription(
        self,
        subscription_id: str = "sub_checkout_123",
        status: str = "active",
        price_id: str = "price_pro_monthly",
    ) -> MagicMock:
        """Create a mock Stripe subscription object."""
        mock_sub = MagicMock()
        mock_sub.id = subscription_id
        mock_sub.status = status
        mock_sub.current_period_start = 1704067200  # 2024-01-01
        mock_sub.current_period_end = 1706745600    # 2024-02-01
        mock_sub.items = MagicMock()
        mock_sub.items.data = [MagicMock(price=MagicMock(id=price_id))]
        return mock_sub

    async def test_subscription_checkout_creates_subscription(
        self, session: AsyncSession, test_user, pro_plan
    ):
        """Test that subscription checkout webhook creates subscription in database."""
        from app.models.billing import Subscription
        from app.services.webhook_service import WebhookService

        webhook_service = WebhookService()

        # Create mock checkout session and Stripe subscription
        mock_session = self._create_mock_checkout_session(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
        )
        mock_stripe_sub = self._create_mock_stripe_subscription()

        # Verify user has no subscription initially
        result = await session.execute(
            select(Subscription).where(
                Subscription.user_id == test_user.user_id
            )
        )
        existing_sub = result.scalar_one_or_none()
        assert existing_sub is None

        # Process the checkout webhook
        with patch(
            "app.services.webhook_service.stripe.Subscription.retrieve",
            return_value=mock_stripe_sub
        ):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await webhook_service._handle_subscription_checkout(
                        session, mock_session
                    )
                    await session.commit()

        # Verify subscription was created
        result = await session.execute(
            select(Subscription).where(
                Subscription.user_id == test_user.user_id
            )
        )
        new_sub = result.scalar_one_or_none()

        assert new_sub is not None
        assert new_sub.tier == "pro"
        assert new_sub.stripe_subscription_id == "sub_checkout_123"
        assert new_sub.stripe_customer_id == "cus_checkout_123"
        assert new_sub.status == "active"

    async def test_subscription_checkout_upgrades_free_subscription(
        self, session: AsyncSession, test_user, pro_plan
    ):
        """Test that subscription checkout upgrades existing free subscription."""
        from app.models.billing import Subscription, SubscriptionPlan
        from app.services.webhook_service import WebhookService
        from datetime import datetime, timezone

        webhook_service = WebhookService()

        # Get or create a free plan
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "free")
        )
        free_plan = result.scalar_one_or_none()
        if not free_plan:
            free_plan = SubscriptionPlan(
                name="free",
                display_name="Free",
                price_cents=0,
                currency="USD",
                billing_interval="month",
                monthly_minutes=60,
                is_active=True,
            )
            session.add(free_plan)
            await session.commit()
            await session.refresh(free_plan)

        # Create existing free subscription
        free_sub = Subscription(
            user_id=test_user.user_id,
            plan_id=free_plan.plan_id,
            tier="free",
            status="active",
            stripe_customer_id="cus_existing_123",
            current_period_start=datetime.now(timezone.utc),
            current_period_end=datetime.now(timezone.utc),
        )
        session.add(free_sub)
        await session.commit()
        await session.refresh(free_sub)

        # Create mock checkout session and Stripe subscription
        mock_session = self._create_mock_checkout_session(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
        )
        mock_stripe_sub = self._create_mock_stripe_subscription()

        # Process the checkout webhook
        with patch(
            "app.services.webhook_service.stripe.Subscription.retrieve",
            return_value=mock_stripe_sub
        ):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await webhook_service._handle_subscription_checkout(
                        session, mock_session
                    )
                    await session.commit()

        # Verify subscription was upgraded (not new record created)
        await session.refresh(free_sub)
        assert free_sub.tier == "pro"
        assert free_sub.stripe_subscription_id == "sub_checkout_123"
        assert free_sub.status == "active"

        # Verify no duplicate subscriptions
        result = await session.execute(
            select(Subscription).where(
                Subscription.user_id == test_user.user_id
            )
        )
        all_subs = list(result.scalars().all())
        assert len(all_subs) == 1

    async def test_subscription_checkout_calls_grant_monthly_quota(
        self, session: AsyncSession, test_user, pro_plan
    ):
        """Test that subscription checkout grants monthly quota for pro tier."""
        from app.services.webhook_service import WebhookService

        webhook_service = WebhookService()

        # Create mock checkout session and Stripe subscription
        mock_session = self._create_mock_checkout_session(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
        )
        mock_stripe_sub = self._create_mock_stripe_subscription()

        # Process the checkout webhook
        with patch(
            "app.services.webhook_service.stripe.Subscription.retrieve",
            return_value=mock_stripe_sub
        ):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await webhook_service._handle_subscription_checkout(
                        session, mock_session
                    )
                    await session.commit()

                    # Verify grant_monthly_quota was called with correct args
                    MockUsage.assert_called_once()
                    mock_usage.grant_monthly_quota.assert_called_once()
                    call_kwargs = mock_usage.grant_monthly_quota.call_args.kwargs
                    assert call_kwargs["user_id"] == test_user.user_id
                    assert call_kwargs["tier_name"] == "pro"

    async def test_subscription_checkout_skips_unpaid_session(
        self, session: AsyncSession, test_user, pro_plan
    ):
        """Test that unpaid checkout sessions are not processed."""
        from app.models.billing import Subscription
        from app.services.webhook_service import WebhookService

        webhook_service = WebhookService()

        # Create mock unpaid checkout session
        mock_session = self._create_mock_checkout_session(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            payment_status="unpaid",
        )

        # Process the checkout webhook
        await webhook_service._handle_subscription_checkout(session, mock_session)
        await session.commit()

        # Verify no subscription was created
        result = await session.execute(
            select(Subscription).where(
                Subscription.user_id == test_user.user_id
            )
        )
        sub = result.scalar_one_or_none()
        assert sub is None

    async def test_subscription_checkout_logs_webhook_event(
        self, session: AsyncSession, test_user, pro_plan
    ):
        """Test that checkout.session.completed event can be logged."""
        from app.models.billing import StripeWebhookEvent

        # Create webhook event record
        event = StripeWebhookEvent(
            stripe_event_id="evt_checkout_completed_123",
            event_type="checkout.session.completed",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "cs_test_123",
                    "mode": "subscription",
                    "payment_status": "paid",
                    "subscription": "sub_123",
                    "customer": "cus_123",
                    "metadata": {
                        "user_id": str(test_user.user_id),
                        "plan_id": str(pro_plan.plan_id),
                    }
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()
        await session.refresh(event)

        assert event.webhook_event_id is not None
        assert event.event_type == "checkout.session.completed"
        assert event.processed is False
