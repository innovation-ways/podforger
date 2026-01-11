"""F107: Add f5 and chatterbox_turbo to TTS providers

Revision ID: f107_tts_providers_update
Revises: f106_scheduled_visibility
Create Date: 2026-01-06

Updates the tts_workers and tts_jobs check constraints to include
new TTS providers: f5 and chatterbox_turbo.

Changes:
1. Update ck_tts_workers_provider to include 'f5', 'chatterbox_turbo'
2. Update ck_tts_jobs_provider to include 'f5', 'chatterbox_turbo'

See: docs/TTS_solutions_analysis.md
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f107_tts_providers_update"
down_revision = "f106_scheduled_visibility"
branch_labels = None
depends_on = None

# Old providers list
OLD_PROVIDERS = "('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')"

# New providers list with f5 and chatterbox_turbo
NEW_PROVIDERS = "('vibevoice', 'chatterbox', 'chatterbox_turbo', 'f5', 'elevenlabs', 'openai', 'azure', 'custom')"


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
    """Add f5 and chatterbox_turbo to TTS provider constraints."""

    # 1. Update tts_workers provider constraint
    # The actual constraint name in DB is: ck_tts_workers_ck_tts_workers_provider
    op.execute(
        "ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_ck_tts_workers_provider"
    )
    op.execute("ALTER TABLE tts_workers DROP CONSTRAINT IF EXISTS ck_tts_workers_provider")

    op.create_check_constraint(
        "ck_tts_workers_provider", "tts_workers", f"tts_provider IN {NEW_PROVIDERS}"
    )

    # 2. Update tts_jobs provider constraint
    # The actual constraint name in DB is: ck_tts_jobs_ck_tts_jobs_provider
    op.execute("ALTER TABLE tts_jobs DROP CONSTRAINT IF EXISTS ck_tts_jobs_ck_tts_jobs_provider")
    op.execute("ALTER TABLE tts_jobs DROP CONSTRAINT IF EXISTS ck_tts_jobs_provider")

    op.create_check_constraint(
        "ck_tts_jobs_provider", "tts_jobs", f"tts_provider IN {NEW_PROVIDERS}"
    )

    # 3. Update podcasts table tts provider constraint if exists
    # Note: Alembic creates constraints with pattern: ck_{table}_{constraint_name}
    # so the actual name is ck_podcasts_ck_podcasts_tts_provider
    op.execute("ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS ck_podcasts_ck_podcasts_tts_provider")
    op.execute("ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS ck_podcasts_tts_provider")

    op.create_check_constraint(
        "ck_podcasts_tts_provider", "podcasts", f"tts_provider IN {NEW_PROVIDERS}"
    )


def downgrade() -> None:
    """Revert to old provider list."""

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
