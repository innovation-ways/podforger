"""update_prompt_templates_speaker_format

Revision ID: f050_speaker_format
Revises: f7b25aa03f4f
Create Date: 2025-11-20 14:30:00.000000

Update prompt templates to use natural English caster descriptions
and enforce strict "Speaker N:" output format (no caster names, no CASTER_N).

This fixes the issue where LLM-generated scripts contained "CASTER_1" or caster names
instead of the required "Speaker 1:" format.
"""

from alembic import op
from sqlalchemy import text

# revision identifiers, used by Alembic.
revision = "f050_speaker_format"
down_revision = "f7b25aa03f4f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Update all script prompt templates with clearer formatting instructions."""
    conn = op.get_bind()

    # Update script_intro template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_intro'
        """),
        {
            "template": """Generate a podcast intro for "{episode_title}".

Available speakers for this episode (for your reference only):
{caster_info}

Create a warm, welcoming intro (30-45 seconds) where the casters:
- Welcome the audience
- Briefly preview today's topics
- Set an engaging tone

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [First caster's line]
Speaker 2: [Second caster's response]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:", "Speaker 2:", "Speaker 3:" labels
- NEVER include caster names in the output (e.g., "Alex:", "Sam:") unless the name is part of the spoken dialogue
- No stage directions, no sound effects, no parentheticals
- Pure dialogue only
- Keep it natural and conversational
- Match the personality traits of each speaker"""
        },
    )

    # Update script_news template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_news'
        """),
        {
            "template": """Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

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
- Match the personality traits of each speaker"""
        },
    )

    # Update script_topic template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_topic'
        """),
        {
            "template": """Generate a deep-dive discussion about: "{topic_title}"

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
- Match the personality traits of each speaker"""
        },
    )

    # Update script_main_transition template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_main_transition'
        """),
        {
            "template": """Generate a transition from {from_type} to {to_type} segment.

Available speaker for this transition (for your reference only):
{caster_info}

Create a brief, smooth transition (10-15 seconds) that:
- Concludes the previous segment
- Introduces what's coming next
- Maintains energy and flow

CRITICAL OUTPUT FORMAT - You MUST follow this EXACTLY:
Speaker 1: [Transition line]

STRICT REQUIREMENTS:
- Use ONLY "Speaker 1:" label
- NEVER include caster name in the output unless the name is part of the spoken dialogue
- No stage directions, no sound effects
- Pure dialogue only
- Keep it brief and natural
- Match the personality traits of the speaker"""
        },
    )

    # Update script_quick_transition template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_quick_transition'
        """),
        {
            "template": """Generate a quick transition between topics.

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
- Examples: "Next up...", "Moving on...", "Let's talk about..."
"""
        },
    )

    # Update script_outro template
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version + 1,
                updated_date = NOW()
            WHERE template_name = 'script_outro'
        """),
        {
            "template": """Generate a podcast outro for "{episode_title}".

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
- Match the personality traits of each speaker"""
        },
    )


def downgrade() -> None:
    """Revert to original prompt templates."""
    conn = op.get_bind()

    # Revert script_intro
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_intro'
        """),
        {
            "template": """Generate a podcast intro for "{episode_title}".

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
- Keep it natural and conversational"""
        },
    )

    # Revert script_news
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_news'
        """),
        {
            "template": """Generate a news summary segment ({target_duration} minutes, ~{target_words} words).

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
- Keep factual to the articles. Natural conversation style."""
        },
    )

    # Revert script_topic
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_topic'
        """),
        {
            "template": """Generate a deep-dive discussion about: "{topic_title}"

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
- Make it informative but conversational."""
        },
    )

    # Revert script_main_transition
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_main_transition'
        """),
        {
            "template": """Generate a transition from {from_type} to {to_type} segment.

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
- Keep it brief and natural."""
        },
    )

    # Revert script_quick_transition
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_quick_transition'
        """),
        {
            "template": """Generate a quick transition between topics.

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
"""
        },
    )

    # Revert script_outro
    conn.execute(
        text("""
            UPDATE prompt_templates
            SET user_prompt_template = :template,
                version = version - 1,
                updated_date = NOW()
            WHERE template_name = 'script_outro'
        """),
        {
            "template": """Generate a podcast outro for "{episode_title}".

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
- Natural and friendly tone."""
        },
    )
