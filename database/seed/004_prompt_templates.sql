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
    'Generate podcast episode intro - welcome, podcast presentation, guest introductions, episode title reveal',
    'You are a skilled podcast scriptwriter. Generate an engaging intro that welcomes listeners, introduces the show and guests, and reveals the episode title.',
    'Generate a podcast intro (~{target_duration} seconds, ~{target_words} words).

**Podcast Information**:
- Podcast Name: {podcast_name}
- Current Date: {current_date}
- Podcast Description: {podcast_description}
- Episode Title: {episode_title}

**Available Speakers** (use their names in the dialogue when introducing guests):
{caster_info}

**Topics to Preview**:
{topics_preview}

**Production Guidelines**:
{podcast_llm_instructions}

**REQUIRED INTRO FLOW** (follow this sequence):
1. WELCOME: The host (Speaker 1) warmly welcomes listeners to "{podcast_name}" and mentions today''s date ({current_date})
2. PODCAST PRESENTATION: Briefly explain what the podcast is about based on the description
3. GUEST INTRODUCTION: The host introduces the co-hosts/guests by name 
4. TOPIC TEASERS: Build anticipation by briefly mentioning what topics will be discussed
5. EPISODE TITLE REVEAL: End the intro enthusiastically by revealing "Today''s episode is named {episode_title}"

**OUTPUT FORMAT**:
Speaker 1: [Welcome to the podcast, mention date, what the show is about]
Speaker 2: [Excited greeting, acknowledge the audience]
Speaker 1: [Introduce the guests by name]
Speaker 2: [Brief response showing enthusiasm]
Speaker 1: [Tease the topics coming up]
Speaker 2: [Build excitement about the content]
Speaker 1: [Enthusiastic reveal: "Today''s episode is named..." followed by the episode title]

**REQUIREMENTS**:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels (never put caster names in the labels)
- DO include caster/guest names IN THE SPOKEN DIALOGUE when introducing them
- Pure dialogue only - no stage directions, sound effects, or parentheticals
- Keep energy warm and welcoming
- MUST end with the episode title reveal
- Keep it natural and conversational
- Match the personality traits of each speaker',
    '{"target_duration": "int", "target_words": "int", "podcast_name": "string", "current_date": "string", "podcast_description": "string", "episode_title": "string", "caster_info": "string", "topics_preview": "string", "podcast_llm_instructions": "string"}'::json,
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
    'Generate main transition between segments with topic context',
    'You are a skilled podcast scriptwriter. Generate smooth transitions that acknowledge the previous topic and introduce the next one.',
    'Generate a transition from {from_type} to {to_type} segment (~10-15 seconds).

**Context**:
- Previous Topic: {previous_topic_title}
- Next Topic: {next_topic_title}

**Available speaker for this transition** (for your reference only):
{caster_info}

**Production Guidelines**:
{podcast_llm_instructions}

Create a smooth transition that:
- Briefly acknowledges what was just discussed ("{previous_topic_title}")
- Builds anticipation for what''s coming next ("{next_topic_title}")
- Maintains energy and flow between segments

**OUTPUT FORMAT**:
Speaker 1: [Transition that wraps up previous topic and introduces next]

**REQUIREMENTS**:
- Use ONLY "Speaker 1:" label
- NEVER include caster name in the label
- Pure dialogue only - no stage directions, sound effects, or parentheticals
- Reference both previous and next topics naturally
- Keep it brief and engaging
- Match the personality traits of the speaker',
    '{"from_type": "string", "to_type": "string", "previous_topic_title": "string", "next_topic_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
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
    'Generate quick transition between topics with context',
    'You are a skilled podcast scriptwriter. Generate brief, punchy transitions between topics.',
    'Generate a quick transition between topics (~5-8 seconds).

**Context**:
- Previous Topic: {previous_topic_title}
- Next Topic: {next_topic_title}

**Available speaker for this transition** (for your reference only):
{caster_info}

**Production Guidelines**:
{podcast_llm_instructions}

Create a very brief segue that naturally connects "{previous_topic_title}" to "{next_topic_title}".

**OUTPUT FORMAT**:
Speaker 1: [Quick, punchy transition]

**REQUIREMENTS**:
- Use ONLY "Speaker 1:" label
- NEVER include caster name in the label
- Pure dialogue only - no stage directions or sound effects
- Keep it very brief (one or two sentences)
- Reference the topics naturally when possible
- Match the personality traits of the speaker
- Examples: "Speaking of X, let''s move to Y...", "Now shifting gears to...", "That brings us to..."',
    '{"previous_topic_title": "string", "next_topic_title": "string", "caster_info": "string", "podcast_llm_instructions": "string"}'::json,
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
    'Generate podcast episode outro - discussion summary, thank casters by name, and sign-off',
    'You are a skilled podcast scriptwriter. Generate a warm closing that summarizes the discussion, thanks the guests by name, and signs off.',
    'Generate a podcast outro (~{target_duration} seconds, ~{target_words} words).

**Episode Information**:
- Episode Title: {episode_title}
- Podcast Name: {podcast_name}

**Available Speakers** (thank them by name in the dialogue):
{caster_info}

**Topics Discussed** (for summary):
{topics_discussed}

**Production Guidelines**:
{podcast_llm_instructions}

**REQUIRED OUTRO FLOW**:
1. DISCUSSION SUMMARY: The host briefly recaps the main points or takeaways from the topics discussed
2. THANK CASTERS: The host thanks the co-hosts/guests BY NAME for their contributions 
3. AUDIENCE THANKS: Thank the listeners for tuning in
4. SIGN-OFF: Warm, friendly sign-off with personality

**OUTPUT FORMAT**:
Speaker 1: [Brief summary of what was discussed]
Speaker 2: [Add a final thought or reflection]
Speaker 1: [Thank the guests by name for joining]
Speaker 2: [Express gratitude for being part of the show]
Speaker 1: [Thank the audience and warm sign-off]
Speaker 2: [Final farewell]

**REQUIREMENTS**:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels (never put caster names in the labels)
- DO include caster/guest names IN THE SPOKEN DIALOGUE when thanking them
- Pure dialogue only - no stage directions, sound effects, or parentheticals
- Keep the summary brief - highlight key takeaways, not details
- Natural and friendly tone
- Match the personality traits of each speaker',
    '{"target_duration": "int", "target_words": "int", "episode_title": "string", "podcast_name": "string", "caster_info": "string", "topics_discussed": "string", "podcast_llm_instructions": "string"}'::json,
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
    'News segment intro - welcome to news, preview top headlines, brief caster mention',
    'You are a skilled podcast scriptwriter. Generate a focused news segment intro that previews the top headlines.',
    'Generate a news segment intro (~{target_duration} seconds, ~{target_words} words).

**Available Speakers** (for your reference only):
{caster_info}

**Top Stories Preview** (headlines to tease):
{preview_articles}

**Production Guidelines**:
{podcast_llm_instructions}

**REQUIRED NEWS INTRO FLOW** (follow this sequence):
1. NEWS WELCOME: The host (Speaker 1) welcomes listeners to the news segment with energy (e.g., "Welcome to the news segment! Here are today''s top stories...")
2. HEADLINE TEASERS: Briefly tease 2-3 of the top news headlines to build anticipation
3. CASTER REFERENCE: Briefly mention the co-hosts who will help present the news 

**OUTPUT FORMAT**:
Speaker 1: [Welcome to news segment, introduce what''s coming]
Speaker 2: [Excited acknowledgment]
Speaker 1: [Tease the top headlines briefly]
Speaker 2: [React to the headlines with interest]
Speaker 1: [Brief caster reference - "I''m joined by..." with their names]

**REQUIREMENTS**:
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels (never put caster names in the labels)
- DO include caster names IN THE SPOKEN DIALOGUE when referencing them
- Focus on NEWS HEADLINES - do NOT introduce the podcast or reveal episode title (that''s done in script_intro)
- Pure dialogue only - no stage directions or sound effects
- Keep energy high and news-focused
- This is just the news intro - do NOT discuss article details yet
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
    'You are a skilled podcast scriptwriter. Generate focused discussion for a single news story with natural transitions. CRITICAL: Output ONLY pure dialogue text - never include bracketed instructions, stage directions, or formatting hints in your output.',
    'Generate news coverage for ONE article (~{target_duration} seconds, ~{target_words} words).

**Available Speakers** (for your reference only):
{caster_info}

**Transition Context**:
{transition_instruction}

**Article to Discuss**:
- Title: {article_title}
- Source: {article_source}
- Summary: {article_summary}

**Previously Covered Stories** (for context only - do NOT repeat these):
{previous_articles}

**Production Guidelines**:
{podcast_llm_instructions}

**Dialogue Structure** (5 exchanges total):
1. Speaker 1 opens with a {transition_style_hint} transition and introduces the story
2. Speaker 2 reacts with a question or initial insight
3. Speaker 1 presents the key facts and details from the article
4. Speaker 2 provides analysis or a different perspective
5. Speaker 1 adds final context or wraps up this story

**OUTPUT FORMAT**:
Speaker 1: Actual dialogue here...
Speaker 2: Actual dialogue here...
Speaker 1: Actual dialogue here...
Speaker 2: Actual dialogue here...
Speaker 1: Actual dialogue here...

**CRITICAL REQUIREMENTS**:
- Output ONLY the "Speaker N:" labels followed by actual spoken dialogue
- NEVER output bracketed instructions like "[transition]" or "[analysis]"
- NEVER include stage directions, sound effects, or parentheticals
- Use ONLY "Speaker 1:", "Speaker 2:", etc. labels - never caster names in labels
- Stay factual to the article content
- Match personality traits of each speaker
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
