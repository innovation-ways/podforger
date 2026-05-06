-- ============================================================================
-- 024_f112_article_summarization_config.sql - Article Summarization LLM Config
-- ============================================================================
-- Purpose: Adds LLM configurations for parallel article summarization (F112)
-- Feature: F112 - Parallel Article Summarization with Global Rate Limiter
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: llm_configurations table, podforger_config table
-- ============================================================================
-- Provider Strategy:
-- - Cerebras as PRIMARY (priority 10) - High quality 70B model for summaries
-- - Groq as FALLBACK (priority 20) - Fast 8B model as backup
-- - Shared rate limiter via global registry ensures concurrent episodes
--   don't exceed provider rate limits
-- ============================================================================
-- IMPORTANT: Configurations are created with is_active = false by default
-- Enable by setting is_active = true AND adding API keys to environment
-- ============================================================================

-- =============================================================================
-- CEREBRAS as PRIMARY for article_summarization (quality model)
-- Model: llama-3.3-70b - High quality output for nuanced summaries
-- Free tier: ~1M tokens/day, ~30 RPM limit (using 25 for safety margin)
-- =============================================================================

INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    api_key_env_var,
    additional_parameters,
    temperature,
    max_tokens,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Cerebras llama-3.3-70b - Article Summarization',
    'openai_compatible',
    'llama-3.3-70b',
    'article_summarization',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.3,  -- Low temperature for consistent, factual summaries
    1500,
    0.0,
    0.0,
    10,  -- Primary (priority 10)
    false,  -- Disabled by default, enable when API key is set
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

-- =============================================================================
-- GROQ as FALLBACK for article_summarization (priority 20)
-- Model: llama-3.3-70b-versatile - Quality model for fallback
-- Free tier: ~500K-1M tokens/day
-- =============================================================================

INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    api_key_env_var,
    additional_parameters,
    temperature,
    max_tokens,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Groq llama-3.3-70b-versatile - Article Summarization Fallback',
    'openai_compatible',
    'llama-3.3-70b-versatile',
    'article_summarization',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.3,  -- Low temperature for consistent, factual summaries
    1500,
    0.0,
    0.0,
    20,  -- Fallback (priority 20)
    false,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

-- =============================================================================
-- Parallel summarization configuration
-- =============================================================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('article_summarization', 'max_concurrent', '5', 'integer',
     'Maximum concurrent article summarizations per episode. Higher values speed up summarization but increase provider load.', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('article_summarization', 'enabled', 'true', 'boolean',
     'Enable/disable article summarization during episode generation.', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- =============================================================================
-- Verification Queries
-- =============================================================================

-- Show article_summarization LLM configurations
SELECT
    config_name,
    provider_name,
    model_name,
    usage_context,
    priority,
    is_active,
    additional_parameters->>'provider_name' as cloud_provider,
    additional_parameters->>'rate_limit_rpm' as rate_limit_rpm
FROM llm_configurations
WHERE usage_context = 'article_summarization'
ORDER BY priority;

-- Show article_summarization config entries
SELECT module, config_key, config_value, value_type, description
FROM podforger_config
WHERE module = 'article_summarization'
ORDER BY config_key;
