"""
Prompt Templates Seed File.

Seeds the prompt_templates table with default LLM prompts
extracted from hardcoded service code (DD-18).

This seed file is IDEMPOTENT - safe to run multiple times.
"""

import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def seed_prompts(db_session: AsyncSession) -> None:
    """
    Seed prompt_templates table with default prompts.

    Uses ON CONFLICT DO NOTHING for idempotence - can safely run multiple times.

    Args:
        db_session: SQLAlchemy async session
    """

    prompts = [
        # 1. Article Classification
        {
            "template_name": "article_classification",
            "template_type": "classification",
            "description": "Article relevance classification for podcast topics",
            "system_prompt": None,
            "user_prompt_template": """You are an article classification system for a podcast generation platform.

**Podcast Information**:
- Name: {podcast_title}
- Description: {podcast_description}
- Topics of Interest: {podcast_topics}

**Article to Classify**:
- Title: {article_title}
- Published: {article_published}
- Content: {article_content}

**Task**: Determine if this article is relevant to the podcast's topics and would be valuable content for an episode.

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

Respond ONLY with valid JSON. No additional text.""",
            "variables": {
                "podcast_title": "string",
                "podcast_description": "string",
                "podcast_topics": "string",
                "article_title": "string",
                "article_published": "string",
                "article_content": "string",
            },
            "version": 1,
        },
        # 2. Topic Generation
        {
            "template_name": "topic_generation",
            "template_type": "topic_generation",
            "description": "Generate podcast topic from article cluster",
            "system_prompt": None,
            "user_prompt_template": """Based on the following news articles, generate a podcast topic.

Articles:
{articles_text}

Generate a compelling topic with:
1. A concise, engaging title (5-10 words)
2. A brief description (1-2 sentences) explaining what this topic covers

Respond in JSON format:
{{
    "title": "Topic Title Here",
    "description": "Brief description here"
}}""",
            "variables": {"articles_text": "string"},
            "version": 1,
        },
        # 3. Script Intro
        {
            "template_name": "script_intro",
            "template_type": "script",
            "description": "Generate podcast episode intro segment",
            "system_prompt": None,
            "user_prompt_template": """Generate a podcast intro for "{episode_title}".

Casters:
{caster_info}

Create a warm, welcoming intro (30-45 seconds) where the casters:
- Welcome the audience
- Briefly preview today's topics
- Set an engaging tone

CRITICAL: Format as multi-speaker dialogue using EXACTLY this format:
Speaker 1: [First caster's line]
Speaker 2: [Second caster's response]

IMPORTANT:
- Use "Speaker 1:", "Speaker 2:", "Speaker 3:" format
- No stage directions, no sound effects, no parentheticals
- Pure dialogue only
- Keep it natural and conversational""",
            "variables": {"episode_title": "string", "caster_info": "string"},
            "version": 1,
        },
        # 4. Script News
        {
            "template_name": "script_news",
            "template_type": "script",
            "description": "Generate news summary segment script",
            "system_prompt": None,
            "user_prompt_template": """Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

Casters:
{caster_info}

News Articles:
{articles_text}

Create engaging dialogue where casters:
- Discuss 3-5 top news stories
- Provide context and analysis
- Have natural back-and-forth conversation

CRITICAL: Format using EXACTLY this format:
Speaker 1: [Discussion of first story]
Speaker 2: [Response or additional insight]
Speaker 1: [Next story]

IMPORTANT:
- Use "Speaker 1:", "Speaker 2:", "Speaker 3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Keep factual to the articles. Natural conversation style.""",
            "variables": {
                "target_duration": "int",
                "target_words": "int",
                "caster_info": "string",
                "articles_text": "string",
            },
            "version": 1,
        },
        # 5. Script Topic
        {
            "template_name": "script_topic",
            "template_type": "script",
            "description": "Generate topic deep-dive discussion segment",
            "system_prompt": None,
            "user_prompt_template": """Generate a deep-dive discussion about: "{topic_title}"

Topic Description: {topic_description}

Casters:
{caster_info}

Related Articles:
{articles_text}

Create engaging dialogue (~{target_words} words) where casters:
- Explore the topic in depth
- Discuss implications and perspectives
- Share insights and analysis
- Reference article facts

CRITICAL: Format using EXACTLY this format:
Speaker 1: [Opens topic discussion]
Speaker 2: [Adds perspective]
Speaker 1: [Further analysis]

IMPORTANT:
- Use "Speaker 1:", "Speaker 2:", "Speaker 3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Make it informative but conversational.""",
            "variables": {
                "topic_title": "string",
                "topic_description": "string",
                "caster_info": "string",
                "articles_text": "string",
                "target_words": "int",
            },
            "version": 1,
        },
        # 6. Script Main Transition
        {
            "template_name": "script_main_transition",
            "template_type": "script",
            "description": "Generate main transition between segments",
            "system_prompt": None,
            "user_prompt_template": """Generate a transition from {from_type} to {to_type} segment.

Caster:
{caster_info}

Create a brief, smooth transition (10-15 seconds) that:
- Concludes the previous segment
- Introduces what's coming next
- Maintains energy and flow

CRITICAL: Format using EXACTLY this format:
Speaker 1: [Transition line]

IMPORTANT:
- Use "Speaker 1:" format
- No stage directions, no sound effects
- Pure dialogue only
- Keep it brief and natural.""",
            "variables": {
                "from_type": "string",
                "to_type": "string",
                "caster_info": "string",
            },
            "version": 1,
        },
        # 7. Script Quick Transition
        {
            "template_name": "script_quick_transition",
            "template_type": "script",
            "description": "Generate quick transition between topics",
            "system_prompt": None,
            "user_prompt_template": """Generate a quick transition between topics.

Caster:
{caster_info}

Create a very brief segue (5-8 seconds).

CRITICAL: Format using EXACTLY this format:
Speaker 1: [Quick transition]

IMPORTANT:
- Use "Speaker 1:" format
- No stage directions, no sound effects
- Pure dialogue only
- Examples: "Next up...", "Moving on...", "Let's talk about..."
""",
            "variables": {"caster_info": "string"},
            "version": 1,
        },
        # 8. Script Outro
        {
            "template_name": "script_outro",
            "template_type": "script",
            "description": "Generate podcast episode outro segment",
            "system_prompt": None,
            "user_prompt_template": """Generate a podcast outro for "{episode_title}".

Casters:
{caster_info}

Create a warm closing (20-30 seconds) where casters:
- Recap key points briefly
- Thank listeners
- Sign off with personality

CRITICAL: Format using EXACTLY this format:
Speaker 1: [Recap]
Speaker 2: [Thanks/sign-off]
Speaker 1: [Final farewell]

IMPORTANT:
- Use "Speaker 1:", "Speaker 2:", "Speaker 3:" format
- No stage directions, no sound effects
- Pure dialogue only
- Natural and friendly tone.""",
            "variables": {"episode_title": "string", "caster_info": "string"},
            "version": 1,
        },
    ]

    # Insert prompts (IDEMPOTENT - ON CONFLICT DO NOTHING)
    for prompt in prompts:
        await db_session.execute(
            text("""
                INSERT INTO prompt_templates
                (template_name, template_type, description, system_prompt,
                 user_prompt_template, variables, version, is_active)
                VALUES
                (:template_name, :template_type, :description, :system_prompt,
                 :user_prompt_template, CAST(:variables AS JSON), :version, 1)
                ON CONFLICT (template_name) DO NOTHING
            """),
            {
                "template_name": prompt["template_name"],
                "template_type": prompt["template_type"],
                "description": prompt["description"],
                "system_prompt": prompt["system_prompt"],
                "user_prompt_template": prompt["user_prompt_template"],
                "variables": json.dumps(prompt["variables"]),
                "version": prompt["version"],
            },
        )

    await db_session.commit()
