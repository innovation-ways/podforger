-- Scheduled Tasks Seed Data
-- Run after migrations to populate default schedules
-- All dates use dynamic expressions for portability
-- Idempotent: safe to run multiple times

-- RSS Fetch All Sources - Every Hour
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
