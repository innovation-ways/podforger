"""f104_news_segment_refactor

Revision ID: 341c418c4fc0
Revises: security_traits_jsonb
Create Date: 2026-01-03 15:12:06.224093

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '341c418c4fc0'
down_revision = 'security_traits_jsonb'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add presentation_order to episode_articles and news configuration."""

    # 1. Add presentation_order column to episode_articles
    op.add_column(
        'episode_articles',
        sa.Column('presentation_order', sa.Integer(), nullable=True, default=None)
    )

    # 2. Create partial index for efficient ordering queries
    op.execute("""
        CREATE INDEX idx_episode_articles_presentation_order
        ON episode_articles(episode_id, presentation_order)
        WHERE presentation_order IS NOT NULL
    """)

    # 3. Insert news configuration values
    op.execute("""
        INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
        VALUES
            ('news', 'news_article_duration', '90', 'integer',
             'Duration in seconds for each individual news article presentation', true),
            ('news', 'news_intro_duration', '30', 'integer',
             'Duration in seconds for news segment intro', true),
            ('news', 'news_outro_duration', '20', 'integer',
             'Duration in seconds for news segment outro', true),
            ('news', 'news_intro_preview_count', '5', 'integer',
             'Number of top articles to preview in news intro', true),
            ('news', 'news_transition_styles',
             '["contrast", "connection", "breaking", "deep_dive", "lighter_note", "geographic", "timeline", "expert_angle"]',
             'json',
             'Available transition styles for variety between news articles', false)
        ON CONFLICT (module, config_key) DO UPDATE
        SET config_value = EXCLUDED.config_value,
            description = EXCLUDED.description,
            is_editable = EXCLUDED.is_editable
    """)

    # 4. Insert new prompt templates
    op.execute("""
        INSERT INTO prompt_templates (
            template_name,
            template_description,
            system_prompt_template,
            user_prompt_template,
            usage_context,
            is_active
        )
        VALUES (
            'script_news_intro',
            'News segment intro - welcome, guest introduction, preview top stories',
            'You are a skilled podcast scriptwriter. Generate engaging intro dialogue for a news segment.',
            E'Generate a news segment intro (~{target_duration} seconds, ~{target_words} words).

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
            'script_generation',
            true
        )
        ON CONFLICT (template_name) DO UPDATE
        SET template_description = EXCLUDED.template_description,
            system_prompt_template = EXCLUDED.system_prompt_template,
            user_prompt_template = EXCLUDED.user_prompt_template,
            is_active = EXCLUDED.is_active
    """)

    op.execute("""
        INSERT INTO prompt_templates (
            template_name,
            template_description,
            system_prompt_template,
            user_prompt_template,
            usage_context,
            is_active
        )
        VALUES (
            'script_news_article',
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
            'script_generation',
            true
        )
        ON CONFLICT (template_name) DO UPDATE
        SET template_description = EXCLUDED.template_description,
            system_prompt_template = EXCLUDED.system_prompt_template,
            user_prompt_template = EXCLUDED.user_prompt_template,
            is_active = EXCLUDED.is_active
    """)

    op.execute("""
        INSERT INTO prompt_templates (
            template_name,
            template_description,
            system_prompt_template,
            user_prompt_template,
            usage_context,
            is_active
        )
        VALUES (
            'script_news_outro',
            'News segment outro - wrap up covered stories and transition',
            'You are a skilled podcast scriptwriter. Generate a brief outro wrapping up the news segment.',
            E'Generate a news segment outro (~{target_duration} seconds, ~{target_words} words).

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
            'script_generation',
            true
        )
        ON CONFLICT (template_name) DO UPDATE
        SET template_description = EXCLUDED.template_description,
            system_prompt_template = EXCLUDED.system_prompt_template,
            user_prompt_template = EXCLUDED.user_prompt_template,
            is_active = EXCLUDED.is_active
    """)

    op.execute("""
        INSERT INTO prompt_templates (
            template_name,
            template_description,
            system_prompt_template,
            user_prompt_template,
            usage_context,
            is_active
        )
        VALUES (
            'script_news_headlines',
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
            'script_generation',
            true
        )
        ON CONFLICT (template_name) DO UPDATE
        SET template_description = EXCLUDED.template_description,
            system_prompt_template = EXCLUDED.system_prompt_template,
            user_prompt_template = EXCLUDED.user_prompt_template,
            is_active = EXCLUDED.is_active
    """)

    # 5. Deactivate legacy script_news template
    op.execute("""
        UPDATE prompt_templates
        SET is_active = false,
            template_description = '[DEPRECATED F104] ' || template_description
        WHERE template_name = 'script_news'
        AND is_active = true
    """)


def downgrade() -> None:
    """Rollback presentation_order and news configuration."""

    # 1. Remove presentation_order column and index
    op.execute("DROP INDEX IF EXISTS idx_episode_articles_presentation_order")
    op.drop_column('episode_articles', 'presentation_order')

    # 2. Remove news configuration values
    op.execute("""
        DELETE FROM podforger_config
        WHERE module = 'news'
        AND config_key IN ('news_article_duration', 'news_intro_duration', 'news_outro_duration',
                          'news_intro_preview_count', 'news_transition_styles')
    """)

    # 3. Remove new prompt templates
    op.execute("""
        DELETE FROM prompt_templates
        WHERE template_name IN ('script_news_intro', 'script_news_article', 'script_news_outro', 'script_news_headlines')
    """)

    # 4. Reactivate old script_news template
    op.execute("""
        UPDATE prompt_templates
        SET is_active = true,
            template_description = REPLACE(template_description, '[DEPRECATED F104] ', '')
        WHERE template_name = 'script_news'
    """)
