-- ============================================================================
-- 007_subscription_tiers.sql - Subscription Plans and Tier Configurations
-- ============================================================================
-- Purpose: Seeds subscription_plans (pricing) and tier_configurations (features)
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: None (base tables, no foreign keys)
-- ============================================================================

-- ============================================================================
-- SUBSCRIPTION PLANS - Pricing Configuration
-- ============================================================================
-- Stores pricing info: cost, billing interval, stripe IDs

delete from subscription_plans where 1=1;

-- Free Plan: $0/month, 30 minutes
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    created_at,
    updated_at
) VALUES (
    'free',
    'Free',
    'Get started with podcast generation. Create up to 30 minutes of audio per month.',
    0,
    'USD',
    'month',
    30,
    NULL,  -- No Stripe ID for free tier
    NULL,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Plan Monthly: $10/month, 120 minutes
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    plan_group_id,
    created_at,
    updated_at
) VALUES (
    'pro',
    'Pro',
    'Unlock more power. Publish to public libraries, 120 minutes of audio, longer episodes, and extended retention.',
    1000,  -- $10.00
    'USD',
    'month',
    120,
    'price_1StXPkDozgz5KpmvzrWSgAfc',  -- Populate when Stripe product created
    'prod_TrFv1eUIVS1g05',
    true,
    1,     -- Link to pro_annual via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Plan Annual: $100/year (17% savings vs monthly)
-- Links to Pro monthly via plan_group_id = 1
-- Effective monthly cost: $8.33/month vs $10/month = 17% savings
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    plan_group_id,
    created_at,
    updated_at
) VALUES (
    'pro_annual',
    'Pro (Annual)',
    'Save 17% with annual billing. All Pro features: publish to public libraries, 120 minutes of audio per month, longer episodes, and extended retention.',
    10000,  -- $100.00/year
    'USD',
    'year',
    120,
    'price_1StXQlDozgz5KpmvrC41Xczx',  -- Populate when Stripe product created
    'prod_TrFw5IGl17D83y',
    true,
    1,     -- Link to pro monthly via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Max Plan Monthly: $50/month, 650 minutes
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    plan_group_id,
    created_at,
    updated_at
) VALUES (
    'pro_max',
    'Pro Max',
    'Maximum power for serious creators. 650 minutes of audio, 50 podcasts, and all premium features.',
    5000,  -- $50.00
    'USD',
    'month',
    650,
    'price_1StXRCDozgz5KpmvMoR2YKQr',  -- Populate when Stripe product created
    'prod_TrFxOJKLJM6Y1e',
    true,
    2,     -- Link to pro_max_annual via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Max Plan Annual: $500/year (17% savings vs monthly)
-- Links to Pro Max monthly via plan_group_id = 2
-- Effective monthly cost: $41.67/month vs $50/month = 17% savings
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    is_active,
    plan_group_id,
    created_at,
    updated_at
) VALUES (
    'pro_max_annual',
    'Pro Max (Annual)',
    'Save 17% with annual billing. All Pro Max features: 650 minutes of audio per month, 50 podcasts, and all premium features.',
    50000,  -- $500.00/year
    'USD',
    'year',
    650,
    'price_1StXRsDozgz5KpmvW9xpFSLT',  -- Populate when Stripe product created
    'prod_TrFxnur5Kb8iCz',
    true,
    2,     -- Link to pro_max monthly via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

-- ============================================================================
-- TIER CONFIGURATIONS - Feature Gates
-- ============================================================================
-- Stores feature limits: quotas, max values, boolean feature flags

-- Free Tier: Limited features, no public publishing
INSERT INTO tier_configurations (
    tier_name,
    display_name,
    description,
    monthly_minutes_quota,
    max_podcasts,
    max_episode_duration_minutes,
    retention_days,
    can_publish_publicly,
    has_analytics,
    has_youtube_integration,
    has_rss_feeds,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'free',
    'Free',
    'Get started with podcast generation. Create up to 30 minutes of audio per month.',
    30,     -- 30 minutes/month
    3,      -- Max 3 podcasts
    15,     -- Max 15 min/episode
    60,     -- 60 days retention
    false,  -- Cannot publish to public libraries
    false,  -- No analytics
    false,  -- No YouTube integration
    false,  -- No RSS feeds
    true,
    1,      -- Display first
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (tier_name) DO UPDATE SET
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
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Tier: 120 minutes, 10 podcasts, public publishing
INSERT INTO tier_configurations (
    tier_name,
    display_name,
    description,
    monthly_minutes_quota,
    max_podcasts,
    max_episode_duration_minutes,
    retention_days,
    can_publish_publicly,
    has_analytics,
    has_youtube_integration,
    has_rss_feeds,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'pro',
    'Pro',
    'Unlock more power. Publish to public libraries, 120 minutes of audio, longer episodes, and extended retention.',
    120,    -- 120 minutes/month
    10,     -- Max 10 podcasts
    60,     -- Max 60 min/episode
    365,    -- 365 days retention
    true,   -- CAN publish to public libraries
    false,  -- No analytics (not implemented yet)
    false,  -- No YouTube integration (future feature)
    false,  -- No RSS feeds (not implemented yet)
    true,
    2,      -- Display second
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (tier_name) DO UPDATE SET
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
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Max Tier: 650 minutes, 50 podcasts, all features
INSERT INTO tier_configurations (
    tier_name,
    display_name,
    description,
    monthly_minutes_quota,
    max_podcasts,
    max_episode_duration_minutes,
    retention_days,
    can_publish_publicly,
    has_analytics,
    has_youtube_integration,
    has_rss_feeds,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'pro_max',
    'Pro Max',
    'Maximum power for serious creators. 650 minutes of audio, 50 podcasts, and all premium features.',
    650,    -- 650 minutes/month
    50,     -- Max 50 podcasts
    60,     -- Max 60 min/episode
    365,    -- 365 days retention
    true,   -- CAN publish to public libraries
    false,  -- No analytics (not implemented yet)
    false,  -- No YouTube integration (future feature)
    false,  -- No RSS feeds (not implemented yet)
    true,
    3,      -- Display third
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (tier_name) DO UPDATE SET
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
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- ============================================================================
-- MINUTE PACKAGES - A La Carte Purchases
-- ============================================================================
-- Configurable minute bundles for one-time purchases

-- Packet I: 120 minutes for $15
INSERT INTO minute_packages (
    name,
    display_name,
    description,
    minutes,
    price_cents,
    savings_percent,
    is_popular,
    expires_months,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'packet_i',
    '120 Minutes',
    'Starter pack for extra minutes',
    120,
    1500,  -- $15.00
    NULL,  -- No savings badge
    false,
    12,
    true,
    1,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    minutes = EXCLUDED.minutes,
    price_cents = EXCLUDED.price_cents,
    savings_percent = EXCLUDED.savings_percent,
    is_popular = EXCLUDED.is_popular,
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Packet II: 250 minutes for $30
INSERT INTO minute_packages (
    name,
    display_name,
    description,
    minutes,
    price_cents,
    savings_percent,
    is_popular,
    expires_months,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'packet_ii',
    '250 Minutes',
    'Most popular choice',
    250,
    3000,  -- $30.00
    NULL,  -- No savings badge
    true,  -- Popular badge
    12,
    true,
    2,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    minutes = EXCLUDED.minutes,
    price_cents = EXCLUDED.price_cents,
    savings_percent = EXCLUDED.savings_percent,
    is_popular = EXCLUDED.is_popular,
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Packet III: 1000 minutes for $100
INSERT INTO minute_packages (
    name,
    display_name,
    description,
    minutes,
    price_cents,
    savings_percent,
    is_popular,
    expires_months,
    is_active,
    sort_order,
    created_at,
    updated_at
) VALUES (
    'packet_iii',
    '1000 Minutes',
    'Best value for power users',
    1000,
    10000,  -- $100.00
    20,     -- 20% savings badge
    false,
    12,
    true,
    3,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    minutes = EXCLUDED.minutes,
    price_cents = EXCLUDED.price_cents,
    savings_percent = EXCLUDED.savings_percent,
    is_popular = EXCLUDED.is_popular,
    is_active = EXCLUDED.is_active,
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Deactivate old packages (if they exist)
UPDATE minute_packages SET is_active = false WHERE name IN ('starter', 'standard', 'bulk');

-- ============================================================================
-- Verification Queries
-- ============================================================================
/*
-- All subscription plans with pricing
SELECT
    name,
    display_name,
    price_cents / 100.0 AS price_usd,
    monthly_minutes,
    billing_interval,
    plan_group_id,
    is_active
FROM subscription_plans
ORDER BY price_cents;

-- Plan groups (monthly/annual variants)
SELECT
    plan_group_id,
    name,
    billing_interval,
    price_cents / 100.0 AS price_usd,
    CASE
        WHEN billing_interval = 'year' THEN price_cents / 12.0 / 100.0
        ELSE price_cents / 100.0
    END AS effective_monthly_usd
FROM subscription_plans
WHERE plan_group_id IS NOT NULL
ORDER BY plan_group_id, billing_interval;

-- Tier configurations with features
SELECT
    tier_name,
    display_name,
    monthly_minutes_quota,
    max_podcasts,
    max_episode_duration_minutes,
    retention_days,
    can_publish_publicly,
    sort_order
FROM tier_configurations
WHERE is_active = true
ORDER BY sort_order;

-- Minute packages
SELECT
    name,
    display_name,
    minutes,
    price_cents / 100.0 AS price_usd,
    price_cents / minutes / 100.0 AS price_per_minute,
    savings_percent,
    is_popular
FROM minute_packages
WHERE is_active = true
ORDER BY sort_order;
*/
