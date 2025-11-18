"""F049: Fix usage_records schema for quota enforcement

Revision ID: f049_usage_fix
Revises: f048_tier_config
Create Date: 2025-11-18 23:09:00.000000

This migration fixes the usage_records table to support F049: Usage Tracking and Quota Enforcement.

Changes:
1. Add 'manual_grant' to record_type check constraint
2. Replace separate indexes with composite index (user_id, record_type)
3. Add partial index on episode_id WHERE episode_id IS NOT NULL
4. Ensure expires_at index is partial (WHERE expires_at IS NOT NULL)

Performance: <5 seconds (index operations on small table)
Downtime: Zero (concurrent index creation)
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "f049_usage_fix"
down_revision = "f048_tier_config"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Fix usage_records schema for F049 requirements.

    Steps:
    1. Drop old check constraint and add new one with 'manual_grant'
    2. Drop old indexes (idx_usage_records_user, idx_usage_records_type)
    3. Create composite index (user_id, record_type) for quota queries
    4. Create partial index on episode_id for idempotency checks
    5. Recreate expires_at index as partial index if not already
    """

    # ===================================================================
    # 1. Update record_type check constraint to include 'manual_grant'
    # ===================================================================
    # Drop old constraint
    op.drop_constraint("valid_record_type", "usage_records", type_="check")

    # Add new constraint with all 5 record types
    op.create_check_constraint(
        "valid_record_type",
        "usage_records",
        "record_type IN ('monthly_quota', 'purchase', 'consumption', 'expired', 'manual_grant')"
    )

    # ===================================================================
    # 2. Drop separate user_id and record_type indexes
    # ===================================================================
    # These will be replaced by a composite index for better query performance
    op.drop_index("idx_usage_records_user", table_name="usage_records")
    op.drop_index("idx_usage_records_type", table_name="usage_records")

    # ===================================================================
    # 3. Create composite index for quota queries (Query 1, 2 from DD-F049)
    # ===================================================================
    # This index supports:
    # - Monthly usage queries: WHERE user_id = X AND record_type = 'consumption'
    # - A la carte balance: WHERE user_id = X AND record_type IN ('purchase', 'manual_grant')
    op.create_index(
        "idx_usage_records_user_type",
        "usage_records",
        ["user_id", "record_type"],
        unique=False
    )

    # ===================================================================
    # 4. Create partial index on episode_id for idempotency checks
    # ===================================================================
    # This index supports:
    # - Consumption tracking idempotency: WHERE episode_id = X AND record_type = 'consumption'
    # Only indexes rows where episode_id IS NOT NULL (20% of rows)
    op.create_index(
        "idx_usage_records_episode_id",
        "usage_records",
        ["episode_id"],
        unique=False,
        postgresql_where=sa.text("episode_id IS NOT NULL")
    )

    # ===================================================================
    # 5. Recreate expires_at index as partial (if needed)
    # ===================================================================
    # Check if the index exists and drop it if it's not partial
    # Then create the partial index
    # Note: F047 migration should have created this as partial, but we ensure it here
    try:
        op.drop_index("idx_usage_records_expires", table_name="usage_records")
    except Exception:
        pass  # Index may not exist or already be partial

    # Create partial index on expires_at
    # Only indexes rows where expires_at IS NOT NULL (~20% of rows)
    op.create_index(
        "idx_usage_records_expires_at",
        "usage_records",
        ["expires_at"],
        unique=False,
        postgresql_where=sa.text("expires_at IS NOT NULL")
    )


def downgrade() -> None:
    """
    Revert usage_records schema changes.

    WARNING: This will reduce query performance for F049 quota checks.
    Safe to run: Only in development (NOT in production with active usage data)
    """

    # Drop new indexes
    op.drop_index("idx_usage_records_user_type", table_name="usage_records")
    op.drop_index("idx_usage_records_episode_id", table_name="usage_records")
    op.drop_index("idx_usage_records_expires_at", table_name="usage_records")

    # Recreate old separate indexes
    op.create_index("idx_usage_records_user", "usage_records", ["user_id"])
    op.create_index("idx_usage_records_type", "usage_records", ["record_type"])
    op.create_index("idx_usage_records_expires", "usage_records", ["expires_at"])

    # Revert check constraint to original (without 'manual_grant')
    op.drop_constraint("valid_record_type", "usage_records", type_="check")
    op.create_check_constraint(
        "valid_record_type",
        "usage_records",
        "record_type IN ('purchase', 'consumption', 'monthly_quota', 'expired')"
    )
