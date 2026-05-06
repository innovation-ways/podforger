-- ============================================================================
-- 001_llm_configurations.sql - Core LLM Configuration Seed Data
-- ============================================================================
-- Purpose: Seeds the llm_configurations table with default LLM model configs
-- Idempotent: Uses ON CONFLICT DO NOTHING - safe to run multiple times
-- Dependencies: None (base table, no foreign keys)
-- ============================================================================
-- Model Selection (January 2026):
-- - Qwen2.5:3b-instruct for classification (best JSON reliability, fast)
-- - Qwen3:8B for creative/reasoning tasks (outperforms Gemma3:12B, less VRAM)
-- See docs/LLM_MODEL_ANALYSIS.md for detailed benchmarks and rationale
-- ============================================================================

-- Multi-model LLM configuration for different tasks
-- Dev: Ollama (self-hosted, free)
-- Prod: Can switch to OpenAI/Anthropic by updating priority

delete from llm_configurations where 1=1;
-- Script Generation - Creative dialogue writing (higher temperature)
-- Qwen3:8B chosen for superior creative writing benchmarks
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
    'Ollama Qwen3:8B - Script Generation',
    'ollama',
    'qwen3:8b',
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
-- Qwen2.5:3b chosen for superior JSON structured output reliability
-- and fast inference (~36 tok/s). See research: Qwen2.5 explicitly
-- optimized for structured JSON generation.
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
    'Ollama Qwen2.5:3b - Classification',
    'ollama',
    'qwen2.5:3b-instruct',
    'classification',
    0.0,
    1024,
    0.9,
    0.0,
    0.0,
    1,
    true,
    CURRENT_TIMESTAMP
) ON CONFLICT (config_name) DO NOTHING;

-- Topic Generation - Balanced creativity and accuracy
-- Qwen3:8B chosen for excellent reasoning (81.5 AIME score)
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
    'Ollama Qwen3:8B - Topic Generation',
    'ollama',
    'qwen3:8b',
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
-- Qwen3:8B chosen for factual accuracy and structured output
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
    'Ollama Qwen3:8B - Content Extraction',
    'ollama',
    'qwen3:8b',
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
-- Qwen3:8B as balanced fallback for undefined contexts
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
    'Ollama Qwen3:8B - Default',
    'ollama',
    'qwen3:8b',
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
