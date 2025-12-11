-- ============================================================================
-- 006_subscription_tiers.sql - Subscription Plans and Tier Configurations
-- ============================================================================
-- Purpose: Seeds subscription_plans (pricing) and tier_configurations (features)
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: None (base tables, no foreign keys)
-- ============================================================================

-- ============================================================================
-- SUBSCRIPTION PLANS - Pricing Configuration
-- ============================================================================
-- Stores pricing info: cost, billing interval, stripe IDs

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
    'Free Tier',
    'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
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
    updated_at = CURRENT_TIMESTAMP;

-- Pro Plan: $10/month, 240 minutes
-- F089: Added plan_group_id = 1 to link with pro_annual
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
    'Pro Tier',
    'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
    1000,  -- $10.00
    'USD',
    'month',
    240,
    NULL,  -- Populate when Stripe product created
    NULL,
    true,
    1,     -- F089: Link to pro_annual via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
    updated_at = CURRENT_TIMESTAMP;

-- ============================================================================
-- F089: Pro Annual Plan - $100/year (17% savings vs monthly)
-- ============================================================================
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
    'Pro Tier (Annual)',
    'Save 17% with annual billing. All Pro features: publish to public libraries, 240 minutes of audio per month, longer episodes, and extended retention.',
    10000,  -- $100.00/year
    'USD',
    'year',
    240,
    NULL,  -- Populate when Stripe product created
    NULL,
    true,
    1,     -- F089: Link to pro monthly via plan_group_id
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (name) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    description = EXCLUDED.description,
    price_cents = EXCLUDED.price_cents,
    monthly_minutes = EXCLUDED.monthly_minutes,
    plan_group_id = EXCLUDED.plan_group_id,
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
    'Free Tier',
    'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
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
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

-- Pro Tier: Full features, public publishing enabled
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
    'Pro Tier',
    'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
    240,    -- 240 minutes/month
    NULL,   -- Unlimited podcasts
    60,     -- Max 60 min/episode
    365,    -- 365 days retention
    true,   -- CAN publish to public libraries
    true,   -- Has analytics
    false,  -- No YouTube integration (future feature)
    true,   -- Has RSS feeds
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
    sort_order = EXCLUDED.sort_order,
    updated_at = CURRENT_TIMESTAMP;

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

-- F089: Verify plan groups (monthly/annual variants)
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
    has_analytics,
    has_rss_feeds,
    sort_order
FROM tier_configurations
WHERE is_active = true
ORDER BY sort_order;
*/