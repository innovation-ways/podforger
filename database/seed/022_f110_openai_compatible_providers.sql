-- ============================================================================
-- 022_f110_openai_compatible_providers.sql - OpenAI-Compatible LLM Providers
-- ============================================================================
-- Purpose: Adds Cerebras and Groq LLM configurations for cloud-based inference
-- Feature: F110 - OpenAI-Compatible LLM Client
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: llm_configurations table, podforger_config table
-- ============================================================================
-- Provider Isolation Strategy:
-- - Groq for classification/content_extraction (high volume, fast 8B model)
-- - Cerebras for script/topic generation (quality 70B model)
-- - Each provider is the other's fallback to ensure redundancy
-- ============================================================================
-- IMPORTANT: Configurations are created with is_active = false by default
-- Enable by setting is_active = true AND adding API keys to environment
-- ============================================================================

-- =============================================================================
-- GROQ as PRIMARY for classification/extraction (high volume, fast model)
-- Model: llama-3.1-8b-instant - Fast inference, good for structured tasks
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
    'Groq llama-3.1-8b-instant - Classification',
    'openai_compatible',
    'llama-3.1-8b-instant',
    'classification',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.3,
    1024,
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
    'Groq llama-3.1-8b-instant - Content Extraction',
    'openai_compatible',
    'llama-3.1-8b-instant',
    'content_extraction',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.3,
    4096,
    0.0,
    0.0,
    10,  -- Primary (priority 10)
    false,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

-- =============================================================================
-- CEREBRAS as PRIMARY for script/topic generation (quality model)
-- Model: llama-3.3-70b - High quality output for creative tasks
-- Free tier: ~1M tokens/day, ~30 RPM limit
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
    'Cerebras llama-3.3-70b - Script Generation',
    'openai_compatible',
    'llama-3.3-70b',
    'script_generation',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.85,
    4096,
    0.0,
    0.0,
    10,  -- Primary (priority 10)
    false,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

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
    'Cerebras llama-3.3-70b - Topic Generation',
    'openai_compatible',
    'llama-3.3-70b',
    'topic_generation',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.7,
    2048,
    0.0,
    0.0,
    10,  -- Primary (priority 10)
    false,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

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
    'Cerebras llama-3.3-70b - Default',
    'openai_compatible',
    'llama-3.3-70b',
    'default',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.7,
    2048,
    0.0,
    0.0,
    10,  -- Primary (priority 10)
    false,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO UPDATE
SET additional_parameters = EXCLUDED.additional_parameters,
    api_key_env_var = EXCLUDED.api_key_env_var,
    priority = EXCLUDED.priority,
    temperature = EXCLUDED.temperature,
    max_tokens = EXCLUDED.max_tokens;

-- =============================================================================
-- CEREBRAS as FALLBACK for classification/extraction (priority 20)
-- Model: llama3.1-8b - Smaller model for fallback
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
    'Cerebras llama3.1-8b - Classification Fallback',
    'openai_compatible',
    'llama3.1-8b',
    'classification',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.3,
    1024,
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
    'Cerebras llama3.1-8b - Content Extraction Fallback',
    'openai_compatible',
    'llama3.1-8b',
    'content_extraction',
    'CEREBRAS_API_KEY',
    '{"base_url": "https://api.cerebras.ai/v1", "rate_limit_rpm": 25, "provider_name": "cerebras"}'::jsonb,
    0.3,
    4096,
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
-- GROQ as FALLBACK for script/topic generation (priority 20)
-- Model: llama-3.3-70b-versatile - Quality model for fallback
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
    'Groq llama-3.3-70b-versatile - Script Generation Fallback',
    'openai_compatible',
    'llama-3.3-70b-versatile',
    'script_generation',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.85,
    4096,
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
    'Groq llama-3.3-70b-versatile - Topic Generation Fallback',
    'openai_compatible',
    'llama-3.3-70b-versatile',
    'topic_generation',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.7,
    2048,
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
    'Groq llama-3.3-70b-versatile - Default Fallback',
    'openai_compatible',
    'llama-3.3-70b-versatile',
    'default',
    'GROQ_API_KEY',
    '{"base_url": "https://api.groq.com/openai/v1", "rate_limit_rpm": 25, "provider_name": "groq"}'::jsonb,
    0.7,
    2048,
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
-- Rate limiting and 429 error handling configuration
-- =============================================================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('llm', 'openai_compatible_default_rpm', '25', 'integer',
     'Default rate limit (requests per minute) for OpenAI-compatible providers. Set below actual limit (30) for safety margin.', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('llm', 'openai_compatible_backoff_base', '2.0', 'float',
     'Base for exponential backoff on 429 rate limit errors. Wait time = base^attempt + jitter', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('llm', 'openai_compatible_backoff_max_retries', '3', 'integer',
     'Maximum retries on 429 before falling back to next provider', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('llm', 'openai_compatible_health_check_interval', '300', 'integer',
     'Interval in seconds between provider health checks', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable, created_date, updated_date)
VALUES
    ('llm', 'openai_compatible_backoff_jitter_max', '1.0', 'float',
     'Maximum jitter (seconds) added to backoff to prevent thundering herd', true, CURRENT_DATE, CURRENT_DATE)
ON CONFLICT (module, config_key) DO UPDATE
SET config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- =============================================================================
-- Verification Queries
-- =============================================================================

-- Show all OpenAI-compatible configurations
SELECT
    config_name,
    provider_name,
    model_name,
    usage_context,
    priority,
    is_active,
    additional_parameters->>'provider_name' as cloud_provider,
    additional_parameters->>'base_url' as base_url
FROM llm_configurations
WHERE provider_name = 'openai_compatible'
ORDER BY usage_context, priority;

-- Show LLM-related podforger_config entries
SELECT module, config_key, config_value, value_type, description
FROM podforger_config
WHERE module = 'llm'
ORDER BY config_key;
