-- ============================================================================
-- 004_scheduled_tasks.sql - Core Scheduled Task Definitions
-- ============================================================================
-- Purpose: Seeds the scheduled_tasks table with default background tasks
-- Idempotent: Uses WHERE NOT EXISTS - safe to run multiple times
-- Dependencies: None
-- ============================================================================

-- RSS Fetch All Sources - Every Hour
-- Fetches new articles from all active RSS sources
INSERT INTO scheduled_tasks (
    task_type,
    payload_template,
    cron_expression,
    is_active,
    description,
    next_run,
    run_count,
    created_date,
    updated_date
)
SELECT
    'rss_fetch_all',
    '{}'::jsonb,
    '0 * * * *',
    true,
    'Fetch all active RSS sources every hour',
    date_trunc('hour', CURRENT_TIMESTAMP) + INTERVAL '1 hour',
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM scheduled_tasks
    WHERE task_type = 'rss_fetch_all'
    AND cron_expression = '0 * * * *'
);

-- Cleanup Old Articles - Daily at 3 AM
-- Removes articles older than retention period
INSERT INTO scheduled_tasks (
    task_type,
    payload_template,
    cron_expression,
    is_active,
    description,
    next_run,
    run_count,
    created_date,
    updated_date
)
SELECT
    'cleanup_old_articles',
    '{"retention_days": 30}'::jsonb,
    '0 3 * * *',
    true,
    'Clean up articles older than 30 days',
    date_trunc('day', CURRENT_TIMESTAMP) + INTERVAL '1 day' + INTERVAL '3 hours',
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM scheduled_tasks
    WHERE task_type = 'cleanup_old_articles'
);

-- Cleanup Temp Files - Daily at 4 AM
-- Removes temporary audio files and processing artifacts
INSERT INTO scheduled_tasks (
    task_type,
    payload_template,
    cron_expression,
    is_active,
    description,
    next_run,
    run_count,
    created_date,
    updated_date
)
SELECT
    'cleanup_temp_files',
    '{"max_age_hours": 24}'::jsonb,
    '0 4 * * *',
    true,
    'Clean up temporary files older than 24 hours',
    date_trunc('day', CURRENT_TIMESTAMP) + INTERVAL '1 day' + INTERVAL '4 hours',
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM scheduled_tasks
    WHERE task_type = 'cleanup_temp_files'
);

-- F082: Monthly Quota Grant for Annual Subscribers - Daily at 00:10 UTC
-- Grants monthly minutes to annual subscribers on their anniversary date
INSERT INTO scheduled_tasks (
    task_type,
    payload_template,
    cron_expression,
    is_active,
    description,
    next_run,
    run_count,
    created_date,
    updated_date
)
SELECT
    'grant_monthly_quota',
    '{}'::jsonb,
    '10 0 * * *',
    true,
    'Grant monthly minutes to annual subscribers on their anniversary',
    date_trunc('day', CURRENT_TIMESTAMP) + INTERVAL '1 day' + INTERVAL '10 minutes',
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM scheduled_tasks
    WHERE task_type = 'grant_monthly_quota'
);

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    task_type,
    cron_expression,
    description,
    is_active,
    next_run
FROM scheduled_tasks
ORDER BY task_type;
