"""F109: Add dia to TTS providers

Revision ID: f109_dia_tts_provider
Revises: f108_fish_speech_provider
Create Date: 2026-01-09

Updates the tts_workers, tts_jobs, and podcasts check constraints to include
new TTS provider: dia (Dia 1.6B by Nari Labs).

Dia 1.6B characteristics:
- Native multi-speaker dialogue with [S1] and [S2] speaker tags
- Zero-shot voice cloning from 5-10 second audio samples
- 1.6B parameter model
- 44.1kHz native sample rate
- Single model handles dialogue natively (no separate speaker models)

See: docs/TTS_solutions_analysis.md
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f109_dia_tts_provider"
down_revision = "255358b89625"
branch_labels = None
depends_on = None

# Old providers list (from f108)
OLD_PROVIDERS = "('vibevoice', 'chatterbox', 'chatterbox_turbo', 'f5', 'fish_speech', 'elevenlabs', 'openai', 'azure', 'custom')"

# New providers list with dia
NEW_PROVIDERS = "('vibevoice', 'chatterbox', 'chatterbox_turbo', 'f5', 'fish_speech', 'dia', 'elevenlabs', 'openai', 'azure', 'custom')"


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
    """Add dia to TTS provider constraints."""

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
    """Revert to old provider list (without dia)."""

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
