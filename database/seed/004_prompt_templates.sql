-- ============================================================================
-- 003_prompt_templates.sql - Core LLM Prompt Templates (DD-18)
-- ============================================================================
-- Purpose: Seeds the prompt_templates table with default LLM prompts
-- Idempotent: Uses ON CONFLICT DO NOTHING - safe to run multiple times
-- Dependencies: None
-- Note: Converted from backend/app/seeds/prompt_templates_seed.py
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

Respond ONLY with valid JSON. No additional text.',
    '{"podcast_title": "string", "podcast_description": "string", "podcast_topics": "string", "article_title": "string", "article_published": "string", "article_content": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 2. Topic Generation
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'topic_generation',
    'topic_generation',
    'Generate podcast topic from article cluster',
    NULL,
    'Based on the following news articles, generate a podcast topic.

Articles:
{articles_text}

Generate a compelling topic with:
1. A concise, engaging title (5-10 words)
2. A brief description (1-2 sentences) explaining what this topic covers

Respond in JSON format:
{{
    "title": "Topic Title Here",
    "description": "Brief description here"
}}',
    '{"articles_text": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 3. Script Intro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_intro',
    'script',
    'Generate podcast episode intro segment',
    NULL,
    'Generate a podcast intro for "{episode_title}".

Available speakers for this episode (for your reference only):
{caster_info}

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
    '{"episode_title": "string", "caster_info": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 4. Script News -- DEPRICATED
/*INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_news',
    'script',
    'Generate news summary segment script',
    NULL,
    'Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

Available speakers for this episode (for your reference only):
{caster_info}

News Articles:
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
    '{"target_duration": "int", "target_words": "int", "caster_info": "string", "articles_text": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;*/

-- 5. Script Topic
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
    '{"topic_title": "string", "topic_description": "string", "caster_info": "string", "articles_text": "string", "target_words": "int"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 6. Script Main Transition
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_main_transition',
    'script',
    'Generate main transition between segments',
    NULL,
    'Generate a transition from {from_type} to {to_type} segment.

Available speaker for this transition (for your reference only):
{caster_info}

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
    '{"from_type": "string", "to_type": "string", "caster_info": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 7. Script Quick Transition
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_quick_transition',
    'script',
    'Generate quick transition between topics',
    NULL,
    'Generate a quick transition between topics.

Available speaker for this transition (for your reference only):
{caster_info}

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
    '{"caster_info": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;

-- 8. Script Outro
INSERT INTO prompt_templates (
    template_name, template_type, description, system_prompt,
    user_prompt_template, variables, version, is_active
) VALUES (
    'script_outro',
    'script',
    'Generate podcast episode outro segment',
    NULL,
    'Generate a podcast outro for "{episode_title}".

Available speakers for this episode (for your reference only):
{caster_info}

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
    '{"episode_title": "string", "caster_info": "string"}'::json,
    1,
    1
) ON CONFLICT (template_name) DO NOTHING;



INSERT INTO prompt_templates (
            template_name,
            template_type,
            description,
            system_prompt,
            user_prompt_template,
            version,
            is_active
        )
        VALUES (
            'script_news_intro','script',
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
            1,1
 )  ON CONFLICT (template_name) DO NOTHING;


INSERT INTO prompt_templates (
            template_name,
            template_type,
            description,
            system_prompt,
            user_prompt_template,
            version,
            is_active
        )
        VALUES (
            'script_news_article','script',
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
            1,1
        )  ON CONFLICT (template_name) DO NOTHING;


INSERT INTO prompt_templates (
            template_name,
            template_type,
            description,
            system_prompt,
            user_prompt_template,
            version,
            is_active
        ) 
VALUES (
            'script_news_outro','script',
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
            1,1
        ) ON CONFLICT (template_name) DO NOTHING;


INSERT INTO prompt_templates (
            template_name,
            template_type,
            description,
            system_prompt,
            user_prompt_template,
            version,
            is_active
        ) 
VALUES (
            'script_news_headlines','script',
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
            1,1
        ) ON CONFLICT (template_name) DO NOTHING;

