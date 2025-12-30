-- ============================================================================
-- 021_f103_llm_enhancement_config.sql - F103 LLM Interaction Enhancement
-- ============================================================================
-- Purpose: Seeds prompt templates and configuration for F103 enhancements
-- Idempotent: Uses ON CONFLICT DO UPDATE to safely update existing records
-- Dependencies: 004_prompt_templates.sql (base templates)
-- ============================================================================

-- 1. Article Summarization Prompt (NEW)
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'article_summarize',
    'summarization',
    'Generate podcast-tailored article summaries for script generation',
    NULL,
    'You are a skilled content summarizer for a podcast production system.

**Podcast Context**:
- Podcast Name: {podcast_title}
- Description: {podcast_description}
- Content Focus: {content_areas}
- Production Guidelines: {description_llm}

**Article to Summarize**:
- Title: {article_title}
- Source: {source_name}
- Published: {published_date}
- Content:
{article_content}

**Task**: Create a podcast-ready summary that:
1. Captures the key facts, data, and quotes from the article
2. Highlights aspects relevant to the podcast''s focus areas
3. Includes proper attribution to sources
4. Is suitable for audio script generation
5. Preserves factual accuracy - do not invent details

**Output Format**:
Write a concise summary in {max_words} words or less. Use clear, conversational language suitable for spoken delivery. Include:
- Main story/development
- Key statistics or data points
- Notable quotes (with attribution)
- Why this matters to listeners

Write ONLY the summary text, no additional commentary.',
    '{"podcast_title": "string", "podcast_description": "string", "content_areas": "string", "description_llm": "string", "article_title": "string", "source_name": "string", "published_date": "string", "article_content": "string", "max_words": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    user_prompt_template = EXCLUDED.user_prompt_template,
    description = EXCLUDED.description,
    variables = EXCLUDED.variables,
    version = prompt_templates.version + 1;

-- 2. Update Script Topic to include research_text (F103 enhancement)
UPDATE prompt_templates
SET user_prompt_template = 'Generate a deep-dive discussion about: "{topic_title}"

Topic Description: {topic_description}

Available speakers for this episode (for your reference only):
{caster_info}

Related Articles:
{articles_text}

Web Research (Tavily):
{research_text}

Create engaging dialogue (~{target_words} words) where casters:
- Explore the topic in depth
- Discuss implications and perspectives
- Share insights and analysis
- Reference article facts AND web research findings
- Cite sources when referencing specific data or quotes

Production Guidelines:
{podcast_llm_instructions}

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Opens topic discussion]
Speaker 2: [Adds perspective]
Speaker 1: [Further analysis]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels
- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Make it informative but conversational
- Match the personality traits of each speaker
- Include insights from web research when available',
    variables = '{"topic_title": "string", "topic_description": "string", "caster_info": "string", "articles_text": "string", "research_text": "string", "target_words": "int", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_topic';

-- 3. Update Script News to include podcast context (enhancement)
UPDATE prompt_templates
SET user_prompt_template = 'Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

Available speakers for this episode (for your reference only):
{caster_info}

News Articles (with summaries):
{articles_text}

Production Guidelines:
{podcast_llm_instructions}

Create engaging dialogue where casters:
- Discuss 3-5 top news stories
- Provide context and analysis
- Have natural back-and-forth conversation
- Reference specific facts from the articles

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Discussion of first story]
Speaker 2: [Response or additional insight]
Speaker 1: [Next story]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels
- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Keep factual to the articles. Natural conversation style
- Match the personality traits of each speaker',
    version = version + 1
WHERE template_name = 'script_news';

-- 4. Add F103 configuration to podforger_config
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
SELECT
    template_name,
    template_type,
    version,
    is_active,
    LEFT(description, 60) as description_preview
FROM prompt_templates
WHERE template_name IN ('article_summarize', 'script_topic', 'script_news')
ORDER BY template_name;

SELECT
    module,
    config_key,
    config_value
FROM podforger_config
WHERE module IN ('classification', 'research')
ORDER BY module, config_key;
