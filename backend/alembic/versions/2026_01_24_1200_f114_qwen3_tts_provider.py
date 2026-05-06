"""F114: Add qwen3 to TTS providers

Revision ID: f114_qwen3_tts_provider
Revises: f113_content_area_default_covers
Create Date: 2026-01-24

Updates the tts_workers, tts_jobs, and podcasts check constraints to include
new TTS provider: qwen3 (Qwen3-TTS by Alibaba).

Qwen3-TTS characteristics:
- Multi-language support (10 languages: Chinese, English, German, Japanese, Korean, etc.)
- 9 premium preset voices with instruction control (CustomVoice variant)
- Voice cloning from 3-10 second audio samples (Base variant)
- Voice design from text descriptions (VoiceDesign variant)
- Natural language instruction control for emotion, tone, prosody
- 97ms first-packet latency (industry-leading)
- 1.7B and 0.6B parameter versions

Model variants:
- 1.7B-CustomVoice: 9 premium speakers with instruction control (recommended for podcasts)
- 0.6B-CustomVoice: Lighter weight version with same speakers
- 1.7B-Base: Voice cloning from reference audio
- 0.6B-Base: Lighter weight cloning
- 1.7B-VoiceDesign: Create voices from text descriptions

See: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f114_qwen3_tts_provider"
down_revision = "f113_default_covers"
branch_labels = None
depends_on = None

# Old providers list (from f109)
OLD_PROVIDERS = "('vibevoice', 'chatterbox', 'chatterbox_turbo', 'f5', 'fish_speech', 'dia', 'elevenlabs', 'openai', 'azure', 'custom')"

# New providers list with qwen3
NEW_PROVIDERS = "('vibevoice', 'chatterbox', 'chatterbox_turbo', 'f5', 'fish_speech', 'dia', 'qwen3', 'elevenlabs', 'openai', 'azure', 'custom')"


def constraint_exists(constraint_name: str) -> bool:
    """Check if a constraint exists."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text(f"""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.table_constraints
            WHERE constraint_name = '{constraint_name}'
        )
    """)
    )
    return result.scalar()


def upgrade() -> None:
    """Add qwen3 to TTS provider constraints."""

    # 1. Update tts_workers provider constraint
    # Note: Some constraints have doubled prefixes (e.g., ck_tts_workers_ck_tts_workers_provider)
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_ck_tts_workers_provider"
    )
    op.execute("ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_provider")

    op.create_check_constraint(
        "ck_tts_workers_provider", "tts_workers", f"tts_provider IN {NEW_PROVIDERS}"
    )

    # 2. Update tts_jobs provider constraint
    op.execute("ALTER TABLE tts_jobs DROP CONSTRAINT IF EXISTS ck_tts_jobs_ck_tts_jobs_provider")
    op.execute("ALTER TABLE tts_jobs DROP CONSTRAINT IF EXISTS ck_tts_jobs_provider")

    op.create_check_constraint(
        "ck_tts_jobs_provider", "tts_jobs", f"tts_provider IN {NEW_PROVIDERS}"
    )

    # 3. Update podcasts table tts provider constraint
    # Handle both the doubled prefix and single prefix constraint names
    op.execute("ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS ck_podcasts_ck_podcasts_tts_provider")
    op.execute("ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS ck_podcasts_tts_provider")

    op.create_check_constraint(
        "ck_podcasts_tts_provider", "podcasts", f"tts_provider IN {NEW_PROVIDERS}"
    )


def downgrade() -> None:
    """Revert to old provider list (without qwen3)."""

    # 1. Revert tts_workers constraint
    if constraint_exists("ck_tts_workers_provider"):
        op.drop_constraint("ck_tts_workers_provider", "tts_workers", type_="check")

    op.create_check_constraint(
        "ck_tts_workers_provider", "tts_workers", f"tts_provider IN {OLD_PROVIDERS}"
    )

    # 2. Revert tts_jobs constraint
    if constraint_exists("ck_tts_jobs_provider"):
        op.drop_constraint("ck_tts_jobs_provider", "tts_jobs", type_="check")

    op.create_check_constraint(
        "ck_tts_jobs_provider", "tts_jobs", f"tts_provider IN {OLD_PROVIDERS}"
    )

    # 3. Revert podcasts constraint
    if constraint_exists("ck_podcasts_tts_provider"):
        op.drop_constraint("ck_podcasts_tts_provider", "podcasts", type_="check")

    op.create_check_constraint(
        "ck_podcasts_tts_provider", "podcasts", f"tts_provider IN {OLD_PROVIDERS}"
    )
