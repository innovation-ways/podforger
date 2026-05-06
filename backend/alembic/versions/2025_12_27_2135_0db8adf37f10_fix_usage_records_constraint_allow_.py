"""fix_usage_records_constraint_allow_expired_negative

Fix the consumption_negative check constraint to allow both 'consumption'
and 'expired' record types to have negative minutes, as per the model
documentation and test specifications.

Previous constraint only allowed 'consumption' to be negative, but 'expired'
records also represent minute deductions and should be negative.

Revision ID: 0db8adf37f10
Revises: 105f3cf68f34
Create Date: 2025-12-27 21:35:41.867850

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0db8adf37f10'
down_revision = '105f3cf68f34'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the old constraint
    op.drop_constraint('consumption_negative', 'usage_records', type_='check')

    # Create the new constraint that allows both consumption and expired to be negative
    op.create_check_constraint(
        'consumption_negative',
        'usage_records',
        "(record_type IN ('consumption', 'expired') AND minutes < 0) OR "
        "(record_type NOT IN ('consumption', 'expired') AND minutes > 0)"
    )


def downgrade() -> None:
    # Drop the new constraint
    op.drop_constraint('consumption_negative', 'usage_records', type_='check')

    # Restore the old constraint
    op.create_check_constraint(
        'consumption_negative',
        'usage_records',
        "(record_type = 'consumption' AND minutes < 0) OR "
        "(record_type != 'consumption' AND minutes > 0)"
    )
