"""F110: Add openai_compatible provider to llm_configurations

Revision ID: f110_openai_compatible_provider
Revises: f109b_shutdown_status
Create Date: 2026-01-19

Adds 'openai_compatible' to the allowed provider values in llm_configurations table.
This enables support for Cerebras, Groq, and other OpenAI-compatible API providers.

The openai_compatible provider allows connecting to any provider implementing
the OpenAI Chat Completions API standard with custom base_url configuration.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "f110_openai_compatible_provider"
down_revision = "f109b_shutdown_status"
branch_labels = None
depends_on = None

# Old provider values (without openai_compatible)
OLD_PROVIDERS = "('ollama', 'openai', 'anthropic')"

# New provider values (with openai_compatible)
NEW_PROVIDERS = "('ollama', 'openai', 'anthropic', 'openai_compatible')"


def upgrade() -> None:
    """Add openai_compatible to provider constraint."""

    # Drop existing provider constraint
    op.execute(
        "ALTER TABLE llm_configurations DROP CONSTRAINT IF EXISTS ck_llm_configurations_ck_llm_provider"
    )

    # Create new constraint with openai_compatible provider
    op.create_check_constraint(
        "ck_llm_configurations_ck_llm_provider",
        "llm_configurations",
        f"provider_name IN {NEW_PROVIDERS}",
    )


def downgrade() -> None:
    """Remove openai_compatible from provider constraint."""

    # First, update any 'openai_compatible' providers to 'openai'
    op.execute(
        "UPDATE llm_configurations SET provider_name = 'openai' WHERE provider_name = 'openai_compatible'"
    )

    # Drop new constraint
    op.execute(
        "ALTER TABLE llm_configurations DROP CONSTRAINT IF EXISTS ck_llm_configurations_ck_llm_provider"
    )

    # Create old constraint without openai_compatible
    op.create_check_constraint(
        "ck_llm_configurations_ck_llm_provider",
        "llm_configurations",
        f"provider_name IN {OLD_PROVIDERS}",
    )
