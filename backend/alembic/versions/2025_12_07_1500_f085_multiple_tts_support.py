"""F085: Multiple TTS Provider Support

Revision ID: f085_multi_tts
Revises: f084_minute_packages
Create Date: 2025-12-07

Adds tts_provider column to tts_jobs table for multi-provider job routing.
Note: podcasts.tts_provider already exists from DD-F007 Phase 3.

Changes:
1. Add tts_provider column to tts_jobs table (default: 'vibevoice')
2. Add CHECK constraint for valid providers on tts_jobs
3. Add composite index for worker polling on tts_jobs
4. Update podcasts CHECK constraint to include 'chatterbox' (if needed)

See: docs/design/DD-F085-Multiple-TTS-Support.md
"""
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f085_multi_tts"
down_revision = "f084_minute_packages"
branch_labels = None
depends_on = None

# Valid TTS providers list
VALID_PROVIDERS = "('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')"


def column_exists(table_name: str, column_name: str) -> bool:
    """Check if a column exists in a table."""
    conn = op.get_bind()
    result = conn.execute(sa.text(f"""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = '{table_name}' AND column_name = '{column_name}'
        )
    """))
    return result.scalar()


def constraint_exists(constraint_name: str) -> bool:
    """Check if a constraint exists."""
    conn = op.get_bind()
    result = conn.execute(sa.text(f"""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.table_constraints
            WHERE constraint_name = '{constraint_name}'
        )
    """))
    return result.scalar()


def index_exists(index_name: str) -> bool:
    """Check if an index exists."""
    conn = op.get_bind()
    result = conn.execute(sa.text(f"""
        SELECT EXISTS (
            SELECT 1 FROM pg_indexes
            WHERE indexname = '{index_name}'
        )
    """))
    return result.scalar()


def upgrade() -> None:
    """Add tts_provider support to tts_jobs table."""

    # 1. Add tts_provider column to tts_jobs table (if not exists)
    if not column_exists('tts_jobs', 'tts_provider'):
        op.add_column(
            'tts_jobs',
            sa.Column(
                'tts_provider',
                sa.String(50),
                nullable=False,
                server_default='vibevoice',
                comment='F085: TTS provider to process this job (denormalized from podcast)'
            )
        )

    # 2. Add CHECK constraint for tts_jobs.tts_provider (if not exists)
    if not constraint_exists('ck_tts_jobs_provider'):
        op.create_check_constraint(
            'ck_tts_jobs_provider',
            'tts_jobs',
            f"tts_provider IN {VALID_PROVIDERS}"
        )

    # 3. Add composite index for efficient worker polling (if not exists)
    # Workers query: WHERE tts_provider = 'X' AND status = 'pending' ORDER BY submitted_at
    if not index_exists('idx_tts_jobs_provider_status_submitted'):
        op.create_index(
            'idx_tts_jobs_provider_status_submitted',
            'tts_jobs',
            ['tts_provider', 'status', 'submitted_at'],
            postgresql_where=sa.text("status = 'pending'")
        )

    # 4. Update podcasts CHECK constraint if it exists but doesn't include 'chatterbox'
    # Note: F007 migration creates ck_podcasts_tts_provider with all providers including 'chatterbox'
    # This section handles legacy databases that may have the old 'check_tts_provider' constraint
    if constraint_exists('check_tts_provider'):
        op.drop_constraint('check_tts_provider', 'podcasts', type_='check')
        # Only create new constraint if we dropped the old one
        if not constraint_exists('ck_podcasts_tts_provider'):
            op.create_check_constraint(
                'ck_podcasts_tts_provider',
                'podcasts',
                f"tts_provider IN {VALID_PROVIDERS}"
            )


def downgrade() -> None:
    """Remove tts_provider column and constraints from tts_jobs."""

    # 1. Drop composite index
    if index_exists('idx_tts_jobs_provider_status_submitted'):
        op.drop_index('idx_tts_jobs_provider_status_submitted', 'tts_jobs')

    # 2. Drop CHECK constraint from tts_jobs
    if constraint_exists('ck_tts_jobs_provider'):
        op.drop_constraint('ck_tts_jobs_provider', 'tts_jobs', type_='check')

    # 3. Drop tts_provider column from tts_jobs
    if column_exists('tts_jobs', 'tts_provider'):
        op.drop_column('tts_jobs', 'tts_provider')

    # 4. Restore original podcasts constraint (without 'chatterbox')
    if constraint_exists('ck_podcasts_tts_provider'):
        op.drop_constraint('ck_podcasts_tts_provider', 'podcasts', type_='check')

    # Restore original constraint name and values
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure', 'custom')"
    )
