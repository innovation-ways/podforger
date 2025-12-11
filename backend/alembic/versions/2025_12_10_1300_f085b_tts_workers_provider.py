"""F085b: Add tts_provider column to tts_workers table

Revision ID: f085b_tts_workers_provider
Revises: f086_tavily
Create Date: 2025-12-10

Adds tts_provider column to tts_workers table to track which TTS provider
each worker supports. This is required for multi-provider job routing.

Changes:
1. Add tts_provider column to tts_workers (default: 'vibevoice')
2. Update check constraint for worker status to include 'starting'

See: docs/design/DD-F085-Multiple-TTS-Support.md
"""
import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = 'f085b_tts_workers_provider'
down_revision = 'f086_tavily'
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


def upgrade() -> None:
    """Add tts_provider column to tts_workers table."""

    # 1. Add tts_provider column to tts_workers table (if not exists)
    if not column_exists('tts_workers', 'tts_provider'):
        op.add_column(
            'tts_workers',
            sa.Column(
                'tts_provider',
                sa.String(50),
                nullable=False,
                server_default='vibevoice',
                comment='F085b: TTS provider this worker supports'
            )
        )

    # 2. Add CHECK constraint for valid providers (if not exists)
    if not constraint_exists('ck_tts_workers_provider'):
        op.create_check_constraint(
            'ck_tts_workers_provider',
            'tts_workers',
            f"tts_provider IN {VALID_PROVIDERS}"
        )

    # 3. Update worker status check constraint to include 'starting'
    # First drop old constraint if it exists
    if constraint_exists('check_worker_status'):
        op.drop_constraint('check_worker_status', 'tts_workers', type_='check')

    # Create updated constraint with 'starting' status
    if not constraint_exists('ck_tts_workers_status'):
        op.create_check_constraint(
            'ck_tts_workers_status',
            'tts_workers',
            "status IN ('idle', 'processing', 'offline', 'error', 'starting')"
        )


def downgrade() -> None:
    """Remove tts_provider column from tts_workers table."""

    # 1. Drop new status constraint and restore old one
    if constraint_exists('ck_tts_workers_status'):
        op.drop_constraint('ck_tts_workers_status', 'tts_workers', type_='check')

    if not constraint_exists('check_worker_status'):
        op.create_check_constraint(
            'check_worker_status',
            'tts_workers',
            "status IN ('idle', 'processing', 'offline', 'error')"
        )

    # 2. Drop CHECK constraint from tts_workers
    if constraint_exists('ck_tts_workers_provider'):
        op.drop_constraint('ck_tts_workers_provider', 'tts_workers', type_='check')

    # 3. Drop tts_provider column from tts_workers
    if column_exists('tts_workers', 'tts_provider'):
        op.drop_column('tts_workers', 'tts_provider')
