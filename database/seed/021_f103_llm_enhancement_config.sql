-- ============================================================================
-- 021_f103_llm_enhancement_config.sql - F103 LLM Interaction Enhancement Config
-- ============================================================================
-- Purpose: Seeds configuration for F103 enhancements
-- Idempotent: Uses ON CONFLICT DO UPDATE to safely update existing records
-- Dependencies: 004_prompt_templates.sql (base templates)
-- Note: Prompt templates have been consolidated into 004_prompt_templates.sql
-- ============================================================================

-- F103 configuration in podforger_config
INSERT INTO podforger_config (module, config_key, config_value, value_type, description)
VALUES
    ('classification', 'max_article_summary_size', '1000', 'integer', 'Maximum words for article summaries (F103)'),
    ('classification', 'summarization_enabled', 'true', 'boolean', 'Enable article summarization in episode generation (F103)'),
    ('research', 'include_research_in_topic_scripts', 'true', 'boolean', 'Include Tavily research in topic segment scripts (F103)')
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- ============================================================================
-- Verification Query
-- ============================================================================
-- SELECT
--     module,
--     config_key,
--     config_value
-- FROM podforger_config
-- WHERE module IN ('classification', 'research')
-- ORDER BY module, config_key;
