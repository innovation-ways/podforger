"""
Tier Configuration Seed File.

Seeds the tier_configurations and subscription_plans tables with default pricing tiers.

This seed file is IDEMPOTENT - safe to run multiple times.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def seed_tier_configurations(db_session: AsyncSession) -> None:
    """
    Seed tier_configurations and subscription_plans tables with default tiers.

    Uses ON CONFLICT DO UPDATE for idempotence - can safely run multiple times.

    Args:
        db_session: SQLAlchemy async session
    """

    # ========================================================================
    # SUBSCRIPTION PLANS - Pricing Configuration
    # ========================================================================

    # Free Plan: $0/month, 30 minutes
    await db_session.execute(
        text("""
            INSERT INTO subscription_plans (
                name, display_name, description, price_cents, currency,
                billing_interval, monthly_minutes, stripe_price_id,
                stripe_product_id, is_active, created_at, updated_at
            ) VALUES (
                'free', 'Free Tier',
                'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
                0, 'USD', 'month', 30, NULL, NULL, true,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                price_cents = EXCLUDED.price_cents,
                monthly_minutes = EXCLUDED.monthly_minutes,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Plan: $10/month, 240 minutes
    await db_session.execute(
        text("""
            INSERT INTO subscription_plans (
                name, display_name, description, price_cents, currency,
                billing_interval, monthly_minutes, stripe_price_id,
                stripe_product_id, is_active, plan_group_id, created_at, updated_at
            ) VALUES (
                'pro', 'Pro Tier',
                'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
                1000, 'USD', 'month', 240, NULL, NULL, true, 1,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                price_cents = EXCLUDED.price_cents,
                monthly_minutes = EXCLUDED.monthly_minutes,
                plan_group_id = EXCLUDED.plan_group_id,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Annual Plan: $100/year (17% savings)
    await db_session.execute(
        text("""
            INSERT INTO subscription_plans (
                name, display_name, description, price_cents, currency,
                billing_interval, monthly_minutes, stripe_price_id,
                stripe_product_id, is_active, plan_group_id, created_at, updated_at
            ) VALUES (
                'pro_annual', 'Pro Tier (Annual)',
                'Save 17% with annual billing. All Pro features: publish to public libraries, 240 minutes of audio per month, longer episodes, and extended retention.',
                10000, 'USD', 'year', 240, NULL, NULL, true, 1,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                price_cents = EXCLUDED.price_cents,
                monthly_minutes = EXCLUDED.monthly_minutes,
                plan_group_id = EXCLUDED.plan_group_id,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Max Plan: $50/month, 650 minutes
    await db_session.execute(
        text("""
            INSERT INTO subscription_plans (
                name, display_name, description, price_cents, currency,
                billing_interval, monthly_minutes, stripe_price_id,
                stripe_product_id, is_active, plan_group_id, created_at, updated_at
            ) VALUES (
                'pro_max', 'Pro Max',
                'Maximum power for serious creators. 650 minutes of audio, 50 podcasts, and all premium features.',
                5000, 'USD', 'month', 650, NULL, NULL, true, 2,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                price_cents = EXCLUDED.price_cents,
                monthly_minutes = EXCLUDED.monthly_minutes,
                plan_group_id = EXCLUDED.plan_group_id,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Max Annual Plan: $500/year (17% savings)
    await db_session.execute(
        text("""
            INSERT INTO subscription_plans (
                name, display_name, description, price_cents, currency,
                billing_interval, monthly_minutes, stripe_price_id,
                stripe_product_id, is_active, plan_group_id, created_at, updated_at
            ) VALUES (
                'pro_max_annual', 'Pro Max (Annual)',
                'Save 17% with annual billing. All Pro Max features: 650 minutes of audio per month, 50 podcasts, and all premium features.',
                50000, 'USD', 'year', 650, NULL, NULL, true, 2,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                price_cents = EXCLUDED.price_cents,
                monthly_minutes = EXCLUDED.monthly_minutes,
                plan_group_id = EXCLUDED.plan_group_id,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # ========================================================================
    # TIER CONFIGURATIONS - Feature Gates
    # ========================================================================

    # Free Tier: Limited features, no public publishing
    await db_session.execute(
        text("""
            INSERT INTO tier_configurations (
                tier_name, display_name, description,
                monthly_minutes_quota, max_podcasts, max_episode_duration_minutes,
                retention_days, can_publish_publicly, has_analytics,
                has_youtube_integration, has_rss_feeds, is_active, sort_order,
                created_at, updated_at
            ) VALUES (
                'free', 'Free Tier',
                'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
                30, 3, 15, 60, false, false, false, false, true, 1,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (tier_name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
                max_podcasts = EXCLUDED.max_podcasts,
                max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
                retention_days = EXCLUDED.retention_days,
                can_publish_publicly = EXCLUDED.can_publish_publicly,
                has_analytics = EXCLUDED.has_analytics,
                has_youtube_integration = EXCLUDED.has_youtube_integration,
                has_rss_feeds = EXCLUDED.has_rss_feeds,
                sort_order = EXCLUDED.sort_order,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Tier: Full features, public publishing enabled
    await db_session.execute(
        text("""
            INSERT INTO tier_configurations (
                tier_name, display_name, description,
                monthly_minutes_quota, max_podcasts, max_episode_duration_minutes,
                retention_days, can_publish_publicly, has_analytics,
                has_youtube_integration, has_rss_feeds, is_active, sort_order,
                created_at, updated_at
            ) VALUES (
                'pro', 'Pro Tier',
                'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
                240, NULL, 60, 365, true, true, false, true, true, 2,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (tier_name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
                max_podcasts = EXCLUDED.max_podcasts,
                max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
                retention_days = EXCLUDED.retention_days,
                can_publish_publicly = EXCLUDED.can_publish_publicly,
                has_analytics = EXCLUDED.has_analytics,
                has_youtube_integration = EXCLUDED.has_youtube_integration,
                has_rss_feeds = EXCLUDED.has_rss_feeds,
                sort_order = EXCLUDED.sort_order,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    # Pro Max Tier: Maximum power for serious creators
    await db_session.execute(
        text("""
            INSERT INTO tier_configurations (
                tier_name, display_name, description,
                monthly_minutes_quota, max_podcasts, max_episode_duration_minutes,
                retention_days, can_publish_publicly, has_analytics,
                has_youtube_integration, has_rss_feeds, is_active, sort_order,
                created_at, updated_at
            ) VALUES (
                'pro_max', 'Pro Max',
                'Maximum power for serious creators. 650 minutes of audio, 50 podcasts, and all premium features.',
                650, 50, 60, 365, true, true, false, true, true, 3,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (tier_name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                description = EXCLUDED.description,
                monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
                max_podcasts = EXCLUDED.max_podcasts,
                max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
                retention_days = EXCLUDED.retention_days,
                can_publish_publicly = EXCLUDED.can_publish_publicly,
                has_analytics = EXCLUDED.has_analytics,
                has_youtube_integration = EXCLUDED.has_youtube_integration,
                has_rss_feeds = EXCLUDED.has_rss_feeds,
                sort_order = EXCLUDED.sort_order,
                updated_at = CURRENT_TIMESTAMP
        """)
    )

    await db_session.commit()
