"""fix_payment_methods_add_subscription_id

Revision ID: f7b25aa03f4f
Revises: dbe71a0925fb
Create Date: 2025-11-20 11:58:53.025536

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f7b25aa03f4f"
down_revision = "dbe71a0925fb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add missing subscription_id column to payment_methods table
    # This column was missing from the original F047 migration
    op.add_column(
        "payment_methods",
        sa.Column("subscription_id", sa.Integer(), nullable=True),
    )

    # Add foreign key constraint
    op.create_foreign_key(
        "fk_payment_methods_subscription_id",
        "payment_methods",
        "subscriptions",
        ["subscription_id"],
        ["subscription_id"],
        ondelete="CASCADE",
    )

    # Add index on subscription_id for performance
    op.create_index("idx_payment_methods_subscription", "payment_methods", ["subscription_id"])

    # Also add payment_type column which was in the model but missing from migration
    op.add_column(
        "payment_methods",
        sa.Column("payment_type", sa.String(50), nullable=False, server_default="card"),
    )


def downgrade() -> None:
    # Drop the payment_type column
    op.drop_column("payment_methods", "payment_type")

    # Drop the index
    op.drop_index("idx_payment_methods_subscription", "payment_methods")

    # Drop the foreign key constraint
    op.drop_constraint("fk_payment_methods_subscription_id", "payment_methods", type_="foreignkey")

    # Drop the subscription_id column
    op.drop_column("payment_methods", "subscription_id")
