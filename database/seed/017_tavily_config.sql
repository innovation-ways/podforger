-- F086: Tavily Research Configuration
-- Created: 2025-12-09
-- Description: Configuration and prompt templates for Tavily web search integration
--
-- This seed file contains:
-- 1. Configuration settings in podforger_config for research module
-- 2. Prompt template for topic research summary (DD-18 compliance)
--
-- Run after: all base seed files (001-016)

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
-- SECTION 2: Prompt Template (DD-18 Compliance)
-- ============================================================
-- CRITICAL: All LLM prompts MUST be in prompt_templates table, NOT hardcoded in code
-- The TopicResearchService._generate_summary() method loads this template

INSERT INTO prompt_templates (
    template_name,
    template_type,
    description,
    system_prompt,
    user_prompt_template,
    variables,
    version,
    is_active
) VALUES (
    'topic_research_summary',
    'research',
    'Summarizes web page content for topic research to use in podcast scripts',
    NULL,
    'Summarize the following web page content in 2-3 paragraphs.
Focus on information relevant to the podcast topic: "{topic_title}"

Topic Context: {topic_description}

The summary will be used to help write a podcast script, so:
- Extract key facts, statistics, and quotes
- Note any expert opinions or official statements
- Highlight recent developments or news
- Focus on information that would be interesting to podcast listeners

Web Page Title: {page_title}
URL: {page_url}

Content:
{page_content}

Provide a concise, informative summary:',
    '{"topic_title": "string", "topic_description": "string", "page_title": "string", "page_url": "string", "page_content": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- ============================================================
-- VERIFICATION QUERY (for manual verification after running)
-- ============================================================
-- SELECT template_name, template_type, is_active
-- FROM prompt_templates
-- WHERE template_name = 'topic_research_summary';
--
-- SELECT module, config_key, config_value
-- FROM podforger_config
-- WHERE module = 'research';
