-- ============================================================================
-- 004_prompt_templates.sql - Core LLM Prompt Templates (DD-18)
-- ============================================================================
-- Purpose: Seeds the prompt_templates table with all LLM prompts
-- Idempotent: Uses ON CONFLICT DO UPDATE - safe to run multiple times
-- Dependencies: None
-- Note: This file is the SINGLE SOURCE OF TRUTH for all prompt templates
-- ============================================================================

-- 1. Article Classification
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'article_classification',
    'classification',
    'Article relevance classification for podcast topics',
    NULL,
    'You are an article classification system for a podcast generation platform.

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
    '{"podcast_title": "string", "podcast_description": "string", "podcast_topics": "string", "podcast_llm_instructions": "string", "article_title": "string", "article_published": "string", "article_content": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 2. Topic Generation (from article clusters)
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'topic_generation',
    'topic_generation',
    'Generate podcast topic from article cluster',
    NULL,
    'Based on the following news articles, generate a podcast topic.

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
    '{"articles_text": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 3. Topic Generation Standalone (without articles, from content areas/focus)
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'topic_generation_standalone',
    'topic_generation',
    'Generate podcast topic from content areas without article input',
    NULL,
    'Generate a compelling podcast discussion topic based on the following interests.

**User Interests (Content Areas)**: {content_areas}

**Specific Focus**: {topic_focus}

**Recent Topics (DO NOT repeat or create topics too similar to these)**:
{recent_topics}

Generate a fresh, engaging topic that:
1. Is relevant to the user''s interests and content areas
2. Is DIFFERENT from the recent topics listed above
3. Would make for an interesting podcast discussion
4. Is timely and relevant to current trends

Respond in JSON format:
{{
    "title": "Topic Title Here (5-10 words, engaging and specific)",
    "description": "Brief description here (1-2 sentences explaining what this topic covers)"
}}',
    '{"content_areas": "string", "topic_focus": "string", "recent_topics": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 4. Topic Research Summary (for Tavily web search results)
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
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
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 5. Article Summarize (for podcast-tailored article summaries)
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
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 6. Script Intro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_intro',
    'script',
    'Generate podcast episode intro segment',
    NULL,
    'Generate a podcast intro for "{episode_title}".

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
    '{"episode_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 7. Script Topic (deep-dive discussion with research support)
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_topic',
    'script',
    'Generate topic deep-dive discussion segment',
    NULL,
    'Generate a deep-dive discussion about: "{topic_title}"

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
    '{"topic_title": "string", "topic_description": "string", "caster_info": "string", "articles_text": "string", "research_text": "string", "target_words": "int", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 8. Script Main Transition
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_main_transition',
    'script',
    'Generate main transition between segments',
    NULL,
    'Generate a transition from {from_type} to {to_type} segment.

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
    '{"from_type": "string", "to_type": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 9. Script Quick Transition
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_quick_transition',
    'script',
    'Generate quick transition between topics',
    NULL,
    'Generate a quick transition between topics.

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
    '{"caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 10. Script Outro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_outro',
    'script',
    'Generate podcast episode outro segment',
    NULL,
    'Generate a podcast outro for "{episode_title}".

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
    '{"episode_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 11. Script News Intro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_news_intro',
    'script',
    'News segment intro - welcome, guest introduction, preview top stories',
    'You are a skilled podcast scriptwriter. Generate engaging intro dialogue for a news segment.',
    'Generate a news segment intro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Top Stories Preview (brief titles only):
{preview_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Welcome listeners warmly
- Briefly introduce themselves (if this is the start of a show)
- Tease the upcoming stories with enthusiasm
- Build anticipation for the news coverage

OUTPUT FORMAT:
Speaker 1: [Welcome and intro]
Speaker 2: [Response or co-host intro]
Speaker 1: [Story preview teaser]
Speaker 2: [Additional story teaser or excitement]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only - no stage directions or sound effects
- Keep energy high and engaging
- This is just the intro - do NOT discuss article details yet
- Keep it brief and punchy',
    '{"target_duration": "int", "target_words": "int", "caster_info": "string", "preview_articles": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 12. Script News Article
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_news_article',
    'script',
    'Individual news article discussion - one article at a time with transitions',
    'You are a skilled podcast scriptwriter. Generate focused discussion for a single news story with natural transitions.',
    E'Generate news coverage for ONE article (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

TRANSITION CONTEXT:
{transition_instruction}

ARTICLE TO DISCUSS:
Title: {article_title}
Source: {article_source}
Summary:
{article_summary}

Previously covered stories (for context only - do NOT repeat these):
{previous_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Start with a smooth transition from the previous topic
- Present the key facts from the article clearly
- Provide context, analysis, or interesting angles
- Have natural back-and-forth conversation
- Stay focused on THIS article only

OUTPUT FORMAT:
Speaker 1: [{transition_style_hint} transition and story introduction]
Speaker 2: [Initial reaction, question, or insight]
Speaker 1: [Key details and facts from article]
Speaker 2: [Analysis, perspective, or follow-up]
Speaker 1: [Additional context or wrap-up of this story]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Pure dialogue only - no stage directions
- Stay factual to the article content
- Match personality traits of speakers
- Do NOT introduce the podcast (already done in intro)
- Do NOT wrap up the entire segment (handled in outro)
- Keep the conversation natural and engaging',
    '{"target_duration": "int", "target_words": "int", "caster_info": "string", "transition_instruction": "string", "article_title": "string", "article_source": "string", "article_summary": "string", "previous_articles": "string", "transition_style_hint": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 13. Script News Outro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_news_outro',
    'script',
    'News segment outro - wrap up covered stories and transition',
    'You are a skilled podcast scriptwriter. Generate a brief outro wrapping up the news segment.',
    'Generate a news segment outro (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Stories Covered (titles only):
{covered_articles}

Production Guidelines:
{podcast_llm_instructions}

Create dialogue where hosts:
- Briefly acknowledge the stories covered (do NOT repeat details)
- Provide a closing thought, reflection, or takeaway
- Transition smoothly to what comes next

OUTPUT FORMAT:
Speaker 1: [Brief recap acknowledgment]
Speaker 2: [Closing thought or reflection]
Speaker 1: [Smooth transition or sign-off for news segment]

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- NEVER include caster names in labels
- Keep it brief - this is just a wrap-up
- Do NOT repeat story details extensively (listeners just heard them)
- Create smooth transition to the next segment
- End on a positive or thoughtful note',
    '{"target_duration": "int", "target_words": "int", "caster_info": "string", "covered_articles": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- 14. Script News Headlines
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_news_headlines',
    'script',
    'Headlines-only micro-segment when duration is too short for full coverage',
    'You are a skilled podcast scriptwriter. Generate a quick headlines-style news summary.',
    E'Generate a headlines-only news segment (~{target_duration} seconds, ~{target_words} words).

Available speakers: {caster_info}

Headlines to Cover:
{headlines}

Production Guidelines:
{podcast_llm_instructions}

Create BRIEF dialogue where hosts:
- Quickly run through the headlines
- Give ONE sentence per story maximum
- Keep energy high and pace fast
- This is a quick news update, not detailed coverage

OUTPUT FORMAT:
Speaker 1: [Intro and first headline]
Speaker 2: [Quick reaction]
Speaker 1: [Next headline]
Speaker 2: [Quick reaction]
...continue for all headlines...

REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels
- Maximum ONE sentence per headline
- Keep pace fast - these are just headlines
- No detailed discussion or analysis',
    '{"target_duration": "int", "target_words": "int", "caster_info": "string", "headlines": "string", "podcast_llm_instructions": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    description = EXCLUDED.description,
    user_prompt_template = EXCLUDED.user_prompt_template,
    variables = EXCLUDED.variables;

-- ============================================================================
-- Verification Query
-- ============================================================================
-- Run this to verify all templates are loaded:
-- SELECT template_name, template_type, version, is_active
-- FROM prompt_templates
-- ORDER BY template_name;
