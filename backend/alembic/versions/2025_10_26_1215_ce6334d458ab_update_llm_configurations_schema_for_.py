"""update_llm_configurations_schema_for_dd10

Revision ID: ce6334d458ab
Revises: eef0643d81a5
Create Date: 2025-10-26 12:15:54.904520

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ce6334d458ab'
down_revision = 'eef0643d81a5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add is_default_for_context column
    op.add_column('llm_configurations',
                  sa.Column('is_default_for_context', sa.Boolean(), server_default='false', nullable=False))

    # Add updated_date column
    op.add_column('llm_configurations',
                  sa.Column('updated_date', sa.TIMESTAMP(timezone=True), nullable=True))

    # Add additional_parameters JSON column
    op.add_column('llm_configurations',
                  sa.Column('additional_parameters', sa.JSON(), nullable=True))

    # Migrate existing 'topic_research' values to 'topic_generation'
    op.execute("UPDATE llm_configurations SET usage_context = 'topic_generation' WHERE usage_context = 'topic_research'")

    # Update usage_context default value
    op.alter_column('llm_configurations', 'usage_context',
                    existing_type=sa.String(100),
                    nullable=False,
                    server_default='default')

    # Update priority default from 0 to 1
    op.alter_column('llm_configurations', 'priority',
                    existing_type=sa.Integer(),
                    server_default='1')

    # Update usage_context check constraint
    # Drop old constraint if exists (use raw SQL to handle long constraint names)
    op.execute("ALTER TABLE llm_configurations DROP CONSTRAINT IF EXISTS ck_llm_configurations_ck_llm_usage_context")
    op.execute("ALTER TABLE llm_configurations ADD CONSTRAINT ck_llm_configurations_ck_llm_usage_context CHECK (usage_context IN ('classification', 'topic_generation', 'script_generation', 'content_extraction', 'default'))")

    # Add unique index for default per context
    op.create_index(
        'ix_llm_configurations_default_per_context',
        'llm_configurations',
        ['usage_context'],
        unique=True,
        postgresql_where=sa.text('is_default_for_context = true AND is_active = true')
    )


def downgrade() -> None:
    # Drop unique index
    op.drop_index('ix_llm_configurations_default_per_context', table_name='llm_configurations')

    # Revert usage_context check constraint (use raw SQL)
    op.execute("ALTER TABLE llm_configurations DROP CONSTRAINT IF EXISTS ck_llm_configurations_ck_llm_usage_context")
    op.execute("ALTER TABLE llm_configurations ADD CONSTRAINT ck_llm_configurations_ck_llm_usage_context CHECK (usage_context IS NULL OR usage_context IN ('classification', 'topic_generation', 'script_generation', 'topic_research', 'default'))")

    # Revert priority default
    op.alter_column('llm_configurations', 'priority',
                    existing_type=sa.Integer(),
                    server_default='0')

    # Revert usage_context nullable
    op.alter_column('llm_configurations', 'usage_context',
                    existing_type=sa.String(100),
                    nullable=True,
                    server_default=None)

    # Drop new columns
    op.drop_column('llm_configurations', 'additional_parameters')
    op.drop_column('llm_configurations', 'updated_date')
    op.drop_column('llm_configurations', 'is_default_for_context')
