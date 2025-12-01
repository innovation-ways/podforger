-- ============================================================================
-- 001_llm_configurations.sql - Core LLM Configuration Seed Data
-- ============================================================================
-- Purpose: Seeds the llm_configurations table with default LLM model configs
-- Idempotent: Uses ON CONFLICT DO NOTHING - safe to run multiple times
-- Dependencies: None (base table, no foreign keys)
-- ============================================================================

-- Multi-model LLM configuration for different tasks
-- Dev: Ollama (self-hosted, free)
-- Prod: Can switch to OpenAI/Anthropic by updating priority

-- Script Generation - Creative dialogue writing (higher temperature)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Script Generation',
    'ollama',
    'gemma3:12b',
    'script_generation',
    0.85,
    4096,
    0.95,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- Article Classification - Fast, consistent (lower temperature)
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:4B - Classification',
    'ollama',
    'gemma3:4b',
    'classification',
    0.3,
    1024,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- Topic Generation - Balanced creativity and accuracy
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Topic Generation',
    'ollama',
    'gemma3:12b',
    'topic_generation',
    0.7,
    2048,
    0.92,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- Content Extraction - For article content processing
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Content Extraction',
    'ollama',
    'gemma3:12b',
    'content_extraction',
    0.3,
    4096,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- Default fallback configuration
INSERT INTO llm_configurations (
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    max_tokens,
    top_p,
    cost_per_1k_input_tokens,
    cost_per_1k_output_tokens,
    priority,
    is_active,
    created_date
) VALUES (
    'Ollama Gemma3:12B - Default',
    'ollama',
    'gemma3:12b',
    'default',
    0.7,
    2048,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    config_name,
    provider_name,
    model_name,
    usage_context,
    temperature,
    is_active
FROM llm_configurations
ORDER BY usage_context;
