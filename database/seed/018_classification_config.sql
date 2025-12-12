-- F088: Integrated Classification Configuration
-- Created: 2025-12-11
-- Description: Configuration values for article classification integration with episode generation
--
-- This seed file contains:
-- 1. Configuration settings in podforger_config for classification module
--
-- Run after: all base seed files (001-017)

-- ============================================================
-- SECTION 1: Configuration Settings
-- ============================================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    -- Default limit for classification batches
    ('classification', 'default_classification_limit', '50', 'integer',
     'Maximum number of articles to classify in a single batch during episode generation', true),

    -- Minimum relevant articles threshold for news segments
    ('classification', 'min_relevant_articles_for_news', '3', 'integer',
     'Minimum number of relevant classified articles required to include news segment in episode', true),

    -- Classification timeout in seconds
    ('classification', 'classification_timeout_seconds', '120', 'integer',
     'Maximum time allowed for classification batch to complete before timing out', true),

    -- Enable/disable auto-classification before episode generation
    ('classification', 'auto_classify_before_generation', 'true', 'boolean',
     'Whether to automatically classify unclassified articles before episode generation', true),

    -- Maximum age of articles to consider for classification (days)
    ('classification', 'max_article_age_days', '7', 'integer',
     'Maximum age in days for articles to be considered for classification', true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    value_type = EXCLUDED.value_type,
    description = EXCLUDED.description,
    updated_date = NOW();

-- ============================================================
-- VERIFICATION QUERY (for manual verification after running)
-- ============================================================
-- SELECT module, config_key, config_value, value_type
-- FROM podforger_config
-- WHERE module = 'classification'
-- ORDER BY config_key;
