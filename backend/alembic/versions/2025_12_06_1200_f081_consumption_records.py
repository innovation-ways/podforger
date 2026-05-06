"""F081: Add consumption_records table for credit source tracking

Revision ID: f081_consumption_records
Revises: f080_feedback
Create Date: 2025-12-06

This migration creates the consumption_records table for F081: Credit Consumption
Priority System. Tracks the source breakdown of credit consumption (monthly vs
a-la-carte) with FIFO support for a-la-carte purchases.

Features:
- Source type tracking (monthly or alacarte)
- FIFO tracking via source_usage_record_id linking to purchases
- Cascade delete when parent usage_record is deleted
- Set NULL on source purchase deletion (preserves consumption history)

See: docs/design/DD-F081-Credit-Consumption-Priority.md
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f081_consumption_records'
down_revision = 'f080_feedback'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create consumption_records table
    op.create_table(
        'consumption_records',
        sa.Column('consumption_record_id', sa.Integer(), nullable=False),
        sa.Column('usage_record_id', sa.Integer(), nullable=False),
        sa.Column('source_type', sa.String(20), nullable=False),
        sa.Column('source_usage_record_id', sa.Integer(), nullable=True),
        sa.Column('minutes', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('consumption_record_id'),
        sa.ForeignKeyConstraint(
            ['usage_record_id'],
            ['usage_records.usage_record_id'],
            ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['source_usage_record_id'],
            ['usage_records.usage_record_id'],
            ondelete='SET NULL'
        ),
        sa.CheckConstraint(
            "source_type IN ('monthly', 'alacarte')",
            name='ck_consumption_records_valid_source_type'
        ),
        sa.CheckConstraint(
            'minutes > 0',
            name='ck_consumption_records_positive_minutes'
        )
    )

    # Create indexes for efficient queries
    op.create_index(
        'idx_consumption_records_usage',
        'consumption_records',
        ['usage_record_id']
    )
    op.create_index(
        'idx_consumption_records_source',
        'consumption_records',
        ['source_type']
    )
    op.create_index(
        'idx_consumption_records_source_usage',
        'consumption_records',
        ['source_usage_record_id']
    )

    # Add table comment
    op.execute("""
        COMMENT ON TABLE consumption_records IS
        'Tracks consumption source breakdown (monthly vs a-la-carte) for F081'
    """)


def downgrade() -> None:
    op.drop_index('idx_consumption_records_source_usage', 'consumption_records')
    op.drop_index('idx_consumption_records_source', 'consumption_records')
    op.drop_index('idx_consumption_records_usage', 'consumption_records')
    op.drop_table('consumption_records')
