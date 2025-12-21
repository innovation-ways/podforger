-- ============================================================================
-- 019_f095_prompt_template_updates.sql - F095 Prompt Template Updates
-- ============================================================================
-- Purpose: Add podcast_llm_instructions variable to all prompt templates
-- Idempotent: Uses UPDATE, safe to run multiple times
-- Dependencies: 004_prompt_templates.sql
-- ============================================================================

-- 1. Update article_classification
UPDATE prompt_templates
SET user_prompt_template = 'You are an article classification system for a podcast generation platform.

**Podcast Information**:
- Name: {podcast_title}
- Description: {podcast_description}
- Topics of Interest: {podcast_topics}
- Generation Instructions: {podcast_llm_instructions}

**Article to Classify**:
- Title: {article_title}
- Published: {article_published}
- Content: {article_content}

**Task**: Determine if this article is relevant to the podcast''s topics and would be valuable content for an episode.

**Output Format** (JSON):
{{
    "is_relevant": true/false,
    "confidence_score": 0-100,
    "reasoning": "Brief explanation of decision",
    "extracted_topics": ["topic1", "topic2", ...],
    "sentiment_score": 0-100
}}

**Guidelines**:
- is_relevant: true if article aligns with podcast topics, false otherwise
- confidence_score: 0-100, how confident you are in the decision
- reasoning: 1-2 sentence explanation
- extracted_topics: Key topics/themes from article (max 5)
- sentiment_score: 0=very negative, 50=neutral, 100=very positive
- If Generation Instructions are provided, use them to better understand what content the podcast owner values and how to weight relevance scoring

Respond ONLY with valid JSON. No additional text.',
    variables = '{"podcast_title": "string", "podcast_description": "string", "podcast_topics": "string", "podcast_llm_instructions": "string", "article_title": "string", "article_published": "string", "article_content": "string"}'::json,
    version = version + 1
WHERE template_name = 'article_classification';

-- 2. Update topic_generation
UPDATE prompt_templates
SET user_prompt_template = 'Based on the following news articles, generate a podcast topic.

**Podcast Context**:
- Generation Instructions: {podcast_llm_instructions}

**Articles**:
{articles_text}

Generate a compelling topic that aligns with the podcast''s generation instructions (if provided). Consider:
1. A concise, engaging title (5-10 words)
2. A brief description (1-2 sentences) explaining what this topic covers
3. The style and focus preferences from the generation instructions

Respond in JSON format:
{{
    "title": "Topic Title Here",
    "description": "Brief description here"
}}',
    variables = '{"articles_text": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'topic_generation';

-- 3. Update script_intro
UPDATE prompt_templates
SET user_prompt_template = 'Generate a podcast intro for "{episode_title}".

**Available speakers for this episode** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone, style, language level, and content focus of the dialogue.

Create a warm, welcoming intro (30-45 seconds) where the casters:
- Welcome the audience
- Briefly preview today''s topics
- Set an engaging tone

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [First caster''s line]
Speaker 2: [Second caster''s response]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels
- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue
- No stage directions, no sound effects, no parentheticals
- Pure dialogue only
- Keep it natural and conversational
- Match the personality traits of each speaker',
    variables = '{"episode_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_intro';

-- 4. Update script_news
UPDATE prompt_templates
SET user_prompt_template = 'Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

**Available speakers for this episode** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone, style, language level, and content focus of the dialogue.

**News Articles**:
{articles_text}

Create engaging dialogue where casters:
- Discuss 3-5 top news stories
- Provide context and analysis
- Have natural back-and-forth conversation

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
    variables = '{"target_duration": "int", "target_words": "int", "caster_info": "string", "articles_text": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_news';

-- 5. Update script_topic
UPDATE prompt_templates
SET user_prompt_template = 'Generate a deep-dive discussion about: "{topic_title}"

**Topic Description**: {topic_description}

**Available speakers for this episode** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone, style, language level, and content focus of the dialogue.

**Related Articles**:
{articles_text}

Create engaging dialogue (~{target_words} words) where casters:
- Explore the topic in depth
- Discuss implications and perspectives
- Share insights and analysis
- Reference article facts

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
- Match the personality traits of each speaker',
    variables = '{"topic_title": "string", "topic_description": "string", "caster_info": "string", "articles_text": "string", "target_words": "int", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_topic';

-- 6. Update script_main_transition
UPDATE prompt_templates
SET user_prompt_template = 'Generate a transition from {from_type} to {to_type} segment.

**Available speaker for this transition** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone and style.

Create a brief, smooth transition (10-15 seconds) that:
- Concludes the previous segment
- Introduces what''s coming next
- Maintains energy and flow

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Transition line]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:" label
- NEVER include caster name in the output unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Keep it brief and natural
- Match the personality traits of the speaker',
    variables = '{"from_type": "string", "to_type": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_main_transition';

-- 7. Update script_quick_transition
UPDATE prompt_templates
SET user_prompt_template = 'Generate a quick transition between topics.

**Available speaker for this transition** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone and style.

Create a very brief segue (5-8 seconds).

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Quick transition]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:" label
- NEVER include caster name in the output unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Match the personality traits of the speaker
- Examples: "Next up...", "Moving on...", "Let''s talk about..."',
    variables = '{"caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_quick_transition';

-- 8. Update script_outro
UPDATE prompt_templates
SET user_prompt_template = 'Generate a podcast outro for "{episode_title}".

**Available speakers for this episode** (for your reference only):
{caster_info}

**Podcast Generation Instructions** (if provided):
{podcast_llm_instructions}

Use these instructions to guide the tone, style, and sign-off approach.

Create a warm closing (20-30 seconds) where casters:
- Recap key points briefly
- Thank listeners
- Sign off with personality

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Recap]
Speaker 2: [Thanks/sign-off]
Speaker 1: [Final farewell]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels
- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Natural and friendly tone
- Match the personality traits of each speaker',
    variables = '{"episode_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    version = version + 1
WHERE template_name = 'script_outro';

-- ============================================================================
-- Verification Query
-- ============================================================================
-- Run this to verify updates were applied:
-- SELECT
--     template_name,
--     version,
--     variables::text LIKE '%podcast_llm_instructions%' as has_llm_instructions
-- FROM prompt_templates
-- ORDER BY template_name;
