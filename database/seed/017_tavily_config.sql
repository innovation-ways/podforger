-- F086: Tavily Research Configuration
-- Created: 2025-12-09
-- Description: Configuration settings for Tavily web search integration
--
-- This seed file contains:
-- 1. Configuration settings in podforger_config for research module
--
-- Run after: all base seed files (001-016)
-- Note: Prompt templates have been consolidated into 004_prompt_templates.sql

-- ============================================================
-- SECTION 1: Configuration Settings
-- ============================================================

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('research', 'research_enabled', 'true', 'boolean', 'Enable/disable topic research via web search', true),
    ('research', 'tavily_results_count', '5', 'integer', 'Number of search results to fetch per topic (1-10)', true),
    ('research', 'tavily_search_depth', 'advanced', 'string', 'Tavily search depth: basic or advanced', true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description;

-- ============================================================
-- VERIFICATION QUERY (for manual verification after running)
-- ============================================================
-- SELECT module, config_key, config_value
-- FROM podforger_config
-- WHERE module = 'research';
