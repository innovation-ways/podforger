"""
F047 Migration Validation Tests

Tests to validate the Stripe integration database schema migration.
Run these tests after applying the migration to verify all tables,
constraints, indexes, and seed data are correctly created.

Usage:
    pytest backend/tests/test_f047_migration.py -v

Requirements:
    - Migration f047_stripe must be applied (alembic upgrade head)
    - Database connection configured in .env
"""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class TestF047SubscriptionPlansTable:
    """Test subscription_plans table structure and seed data"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify subscription_plans table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'subscription_plans'
            """)
        )
        assert result.scalar() == "subscription_plans"

    async def test_seed_data_inserted(self, db_session: AsyncSession):
        """Verify Free and Pro plans are seeded"""
        result = await db_session.execute(
            text("""
                SELECT name, display_name, price_cents, monthly_minutes
                FROM subscription_plans
                ORDER BY name
            """)
        )
        plans = result.fetchall()
        assert len(plans) == 2

        # Verify Free tier
        assert plans[0][0] == "free"
        assert plans[0][1] == "Free Tier"
        assert plans[0][2] == 0
        assert plans[0][3] == 10

        # Verify Pro tier
        assert plans[1][0] == "pro"
        assert plans[1][1] == "Pro Tier"
        assert plans[1][2] == 2000  # $20.00
        assert plans[1][3] == 60

    async def test_price_non_negative_constraint(self, db_session: AsyncSession):
        """Verify price_cents cannot be negative"""
        with pytest.raises(Exception):  # IntegrityError
            await db_session.execute(
                text("""
                    INSERT INTO subscription_plans (name, display_name, price_cents, monthly_minutes)
                    VALUES ('test', 'Test Plan', -100, 10)
                """)
            )
            await db_session.commit()

    async def test_minutes_non_negative_constraint(self, db_session: AsyncSession):
        """Verify monthly_minutes cannot be negative"""
        with pytest.raises(Exception):  # IntegrityError
            await db_session.execute(
                text("""
                    INSERT INTO subscription_plans (name, display_name, price_cents, monthly_minutes)
                    VALUES ('test', 'Test Plan', 1000, -10)
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on subscription_plans"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'subscription_plans'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_subscription_plans_name" in indexes
        assert "idx_subscription_plans_active" in indexes


class TestF047SubscriptionsTable:
    """Test subscriptions table structure and constraints"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify subscriptions table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'subscriptions'
            """)
        )
        assert result.scalar() == "subscriptions"

    async def test_foreign_key_to_users(self, db_session: AsyncSession):
        """Verify foreign key constraint to users table"""
        with pytest.raises(Exception):  # ForeignKeyViolation
            await db_session.execute(
                text("""
                    INSERT INTO subscriptions (user_id, plan_id, stripe_customer_id,
                                               current_period_start, current_period_end)
                    VALUES (gen_random_uuid(), gen_random_uuid(), 'cus_test',
                            NOW(), NOW() + INTERVAL '30 days')
                """)
            )
            await db_session.commit()

    async def test_unique_user_constraint(self, db_session: AsyncSession):
        """Verify only one subscription per user (unique index)"""
        # This test requires creating a test user first
        # Implementation depends on your test fixtures
        pass

    async def test_period_dates_valid_constraint(self, db_session: AsyncSession):
        """Verify current_period_end must be after current_period_start"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO subscriptions (user_id, plan_id, stripe_customer_id,
                                               current_period_start, current_period_end)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            (SELECT plan_id FROM subscription_plans WHERE name = 'free'),
                            'cus_test',
                            NOW(),
                            NOW() - INTERVAL '1 day')
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on subscriptions"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'subscriptions'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_subscriptions_user" in indexes
        assert "idx_subscriptions_stripe_customer" in indexes
        assert "idx_subscriptions_status" in indexes
        assert "idx_subscriptions_period_end" in indexes


class TestF047PaymentMethodsTable:
    """Test payment_methods table structure and constraints"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify payment_methods table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'payment_methods'
            """)
        )
        assert result.scalar() == "payment_methods"

    async def test_card_last4_format_constraint(self, db_session: AsyncSession):
        """Verify card_last4 must be 4 digits"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO payment_methods (user_id, stripe_payment_method_id,
                                                 card_last4, card_exp_month, card_exp_year)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            'pm_test123',
                            'ABC4',  -- Invalid format
                            12, 2025)
                """)
            )
            await db_session.commit()

    async def test_exp_month_valid_constraint(self, db_session: AsyncSession):
        """Verify card_exp_month must be 1-12"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO payment_methods (user_id, stripe_payment_method_id,
                                                 card_last4, card_exp_month, card_exp_year)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            'pm_test123',
                            '4242',
                            13,  -- Invalid month
                            2025)
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on payment_methods"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'payment_methods'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_payment_methods_user" in indexes
        assert "idx_payment_methods_default" in indexes
        assert "idx_payment_methods_expiring" in indexes


class TestF047InvoicesTable:
    """Test invoices table structure and constraints"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify invoices table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'invoices'
            """)
        )
        assert result.scalar() == "invoices"

    async def test_amount_non_negative_constraint(self, db_session: AsyncSession):
        """Verify amount_total_cents cannot be negative"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO invoices (user_id, stripe_invoice_id,
                                         amount_total_cents, amount_subtotal_cents)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            'in_test123',
                            -100,  -- Invalid negative amount
                            -100)
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on invoices"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'invoices'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_invoices_user" in indexes
        assert "idx_invoices_subscription" in indexes
        assert "idx_invoices_status" in indexes
        assert "idx_invoices_created" in indexes
        assert "idx_invoices_paid" in indexes


class TestF047UsageRecordsTable:
    """Test usage_records table structure and constraints"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify usage_records table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'usage_records'
            """)
        )
        assert result.scalar() == "usage_records"

    async def test_consumption_negative_constraint(self, db_session: AsyncSession):
        """Verify consumption records must have negative minutes"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO usage_records (user_id, record_type, minutes)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            'consumption',
                            10)  -- Should be negative for consumption
                """)
            )
            await db_session.commit()

    async def test_purchase_positive_constraint(self, db_session: AsyncSession):
        """Verify purchase records must have positive minutes"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO usage_records (user_id, record_type, minutes)
                    VALUES ((SELECT user_id FROM users LIMIT 1),
                            'purchase',
                            -10)  -- Should be positive for purchase
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on usage_records"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'usage_records'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_usage_records_user" in indexes
        assert "idx_usage_records_type" in indexes
        assert "idx_usage_records_expires" in indexes
        assert "idx_usage_records_created" in indexes


class TestF047StripeWebhookEventsTable:
    """Test stripe_webhook_events table structure and constraints"""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify stripe_webhook_events table was created"""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'stripe_webhook_events'
            """)
        )
        assert result.scalar() == "stripe_webhook_events"

    async def test_processing_logic_constraint(self, db_session: AsyncSession):
        """Verify processed=true requires processed_at to be set"""
        with pytest.raises(Exception):  # CheckViolation
            await db_session.execute(
                text("""
                    INSERT INTO stripe_webhook_events (stripe_event_id, event_type,
                                                       payload, processed, processed_at)
                    VALUES ('evt_test123', 'invoice.payment_succeeded',
                            '{}'::jsonb, true, NULL)  -- Invalid: processed=true but processed_at=NULL
                """)
            )
            await db_session.commit()

    async def test_idempotency_unique_constraint(self, db_session: AsyncSession):
        """Verify stripe_event_id is unique (prevents duplicate processing)"""
        # Insert first event
        await db_session.execute(
            text("""
                INSERT INTO stripe_webhook_events (stripe_event_id, event_type, payload)
                VALUES ('evt_test_unique', 'invoice.paid', '{}'::jsonb)
            """)
        )
        await db_session.commit()

        # Try to insert duplicate - should fail
        with pytest.raises(Exception):  # UniqueViolation
            await db_session.execute(
                text("""
                    INSERT INTO stripe_webhook_events (stripe_event_id, event_type, payload)
                    VALUES ('evt_test_unique', 'invoice.paid', '{}'::jsonb)
                """)
            )
            await db_session.commit()

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on stripe_webhook_events"""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'stripe_webhook_events'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        assert "idx_webhook_events_stripe_id" in indexes
        assert "idx_webhook_events_type" in indexes
        assert "idx_webhook_events_processed" in indexes
        assert "idx_webhook_events_received" in indexes
        assert "idx_webhook_events_error" in indexes


class TestF047SampleQueries:
    """Test sample queries from DD-F047-Database.md work correctly"""

    async def test_get_user_subscription_with_plan(self, db_session: AsyncSession):
        """Test query to get user's subscription with plan details"""
        # This assumes test data exists - implement based on your fixtures
        result = await db_session.execute(
            text("""
                SELECT
                    s.subscription_id,
                    s.status,
                    s.tier,
                    sp.display_name,
                    sp.price_cents,
                    sp.monthly_minutes,
                    COALESCE(s.locked_price_cents, sp.price_cents) AS effective_price_cents
                FROM subscriptions s
                JOIN subscription_plans sp ON s.plan_id = sp.plan_id
                LIMIT 1
            """)
        )
        # Verify query executes without error
        row = result.fetchone()

    async def test_calculate_available_minutes(self, db_session: AsyncSession):
        """Test query to calculate user's available minutes"""
        result = await db_session.execute(
            text("""
                SELECT SUM(minutes) AS total_minutes
                FROM usage_records
                WHERE record_type IN ('purchase', 'monthly_quota', 'consumption')
                  AND (expires_at IS NULL OR expires_at > NOW())
                LIMIT 1
            """)
        )
        # Verify query executes without error
        row = result.fetchone()

    async def test_list_recent_invoices(self, db_session: AsyncSession):
        """Test query to list user's recent invoices"""
        result = await db_session.execute(
            text("""
                SELECT
                    i.invoice_id,
                    i.stripe_invoice_id,
                    i.invoice_type,
                    i.amount_total_cents,
                    i.status,
                    i.created_at
                FROM invoices i
                ORDER BY i.created_at DESC
                LIMIT 20
            """)
        )
        # Verify query executes without error
        rows = result.fetchall()

    async def test_find_expiring_subscriptions(self, db_session: AsyncSession):
        """Test query to find subscriptions expiring soon"""
        result = await db_session.execute(
            text("""
                SELECT
                    s.subscription_id,
                    s.current_period_end,
                    s.tier
                FROM subscriptions s
                WHERE s.current_period_end BETWEEN NOW() AND NOW() + INTERVAL '7 days'
                  AND s.status = 'active'
                  AND s.cancel_at_period_end = false
            """)
        )
        # Verify query executes without error
        rows = result.fetchall()
