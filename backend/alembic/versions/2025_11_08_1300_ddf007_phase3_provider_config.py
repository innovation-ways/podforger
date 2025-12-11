"""DD-F007 Phase 3: Provider Extensibility

Revision ID: ddf007_phase3_provider_config
Revises: ddf007_phase2_quality_ops
Create Date: 2025-11-08 13:00:00.000000

Changes:
- Add tts_provider to podcasts (vibevoice, elevenlabs, openai, azure)
- Add tts_model_version to podcasts (e.g., "7b" for VibeVoice)
- Add tts_provider_config to podcasts (JSONB for provider-specific settings)
- Set vibevoice as default for existing podcasts

This enables per-podcast TTS provider configuration and multi-provider support.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'ddf007_phase3_provider_config'
down_revision = 'ddf007_phase2_quality_ops'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add provider configuration to podcasts"""

    # Add tts_provider column
    op.add_column(
        'podcasts',
        sa.Column(
            'tts_provider',
            sa.String(50),
            nullable=False,
            server_default='vibevoice'
        )
    )

    # Add tts_model_version column
    op.add_column(
        'podcasts',
        sa.Column(
            'tts_model_version',
            sa.String(50),
            nullable=True
        )
    )

    # Add tts_provider_config JSONB column
    op.add_column(
        'podcasts',
        sa.Column(
            'tts_provider_config',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True
        )
    )

    # Add check constraint for supported providers
    # Note: 'chatterbox' added in F085 migration
    op.create_check_constraint(
        'ck_podcasts_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')"
    )

    # Set default model version for existing podcasts using vibevoice
    op.execute("""
        UPDATE podcasts
        SET tts_model_version = '7b'
        WHERE tts_provider = 'vibevoice' AND tts_model_version IS NULL
    """)


def downgrade() -> None:
    """Remove provider configuration from podcasts"""

    op.drop_constraint('ck_podcasts_tts_provider', 'podcasts')
    op.drop_column('podcasts', 'tts_provider_config')
    op.drop_column('podcasts', 'tts_model_version')
    op.drop_column('podcasts', 'tts_provider')
