"""F092: User profile deletion with soft delete

Revision ID: f092a1b2c3d4
Revises: f091e5f6g7h8
Create Date: 2025-12-19 10:00:00.000000

Adds soft delete functionality to users table:
- status enum column (active, deleted, suspended)
- deleted_at timestamp
- Index on status for efficient filtering
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'f092a1b2c3d4'
down_revision = 'f091e5f6g7h8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create UserStatus enum type (idempotent - check if exists first)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE user_status AS ENUM ('active', 'deleted', 'suspended');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Add status column with default 'active'
    op.add_column(
        'users',
        sa.Column(
            'status',
            sa.Enum('active', 'deleted', 'suspended', name='user_status'),
            nullable=False,
            server_default='active',
            comment='F092: User account status for soft delete'
        )
    )

    # Add deleted_at timestamp column
    op.add_column(
        'users',
        sa.Column(
            'deleted_at',
            sa.TIMESTAMP(timezone=True),
            nullable=True,
            comment='F092: Timestamp when user was soft deleted'
        )
    )

    # Create index on status for efficient filtering in public queries
    op.create_index(
        'ix_users_status',
        'users',
        ['status'],
        unique=False
    )

    # Create index on deleted_at for recovery queries
    op.create_index(
        'ix_users_deleted_at',
        'users',
        ['deleted_at'],
        unique=False
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_users_deleted_at', table_name='users')
    op.drop_index('ix_users_status', table_name='users')

    # Drop columns
    op.drop_column('users', 'deleted_at')
    op.drop_column('users', 'status')

    # Drop enum type (idempotent - ignore if doesn't exist)
    op.execute("DROP TYPE IF EXISTS user_status")
