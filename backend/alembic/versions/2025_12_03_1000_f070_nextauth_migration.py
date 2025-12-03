"""F070: NextAuth.js migration - Add Google OAuth and password reset tokens

Revision ID: f070_nextauth_migration
Revises: drop_casters_reference
Create Date: 2025-12-03

This migration:
1. Adds google_id column to users table for OAuth account linking
2. Creates password_reset_tokens table for secure password reset flow
3. Modifies user_sessions table to support NextAuth.js session format
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f070_nextauth_migration'
down_revision: Union[str, None] = 'drop_casters_reference'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema for NextAuth.js integration."""

    # 1. Add google_id column to users table
    op.add_column(
        'users',
        sa.Column('google_id', sa.String(length=255), nullable=True)
    )

    # Create unique partial index on google_id (only for non-null values)
    op.execute("""
        CREATE UNIQUE INDEX ix_users_google_id
        ON users(google_id)
        WHERE google_id IS NOT NULL
    """)

    # 2. Create password_reset_tokens table
    op.create_table(
        'password_reset_tokens',
        sa.Column('token_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token', sa.String(length=255), nullable=False),
        sa.Column(
            'expires_at',
            sa.TIMESTAMP(timezone=True),
            nullable=False
        ),
        sa.Column(
            'used_at',
            sa.TIMESTAMP(timezone=True),
            nullable=True
        ),
        sa.Column(
            'created_at',
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text('NOW()'),
            nullable=False
        ),
        sa.PrimaryKeyConstraint('token_id', name='pk_password_reset_tokens'),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.user_id'],
            name='fk_password_reset_tokens_user_id',
            ondelete='CASCADE'
        ),
        sa.UniqueConstraint('token', name='uq_password_reset_tokens_token')
    )

    # Create indexes for password_reset_tokens
    op.create_index(
        'ix_password_reset_tokens_token',
        'password_reset_tokens',
        ['token']
    )
    op.create_index(
        'ix_password_reset_tokens_user_id',
        'password_reset_tokens',
        ['user_id']
    )

    # Create partial index for unexpired tokens (efficient cleanup queries)
    op.execute("""
        CREATE INDEX ix_password_reset_tokens_expires_at
        ON password_reset_tokens(expires_at)
        WHERE used_at IS NULL
    """)

    # 3. Modify user_sessions table for NextAuth.js compatibility
    # Add session_type column with default
    op.add_column(
        'user_sessions',
        sa.Column(
            'session_type',
            sa.String(length=20),
            server_default='nextauth',
            nullable=False
        )
    )

    # Add csrf_token column
    op.add_column(
        'user_sessions',
        sa.Column('csrf_token', sa.String(length=255), nullable=True)
    )

    # Modify session_token column to support longer NextAuth.js tokens
    # First check current type and alter if needed
    op.execute("""
        ALTER TABLE user_sessions
        ALTER COLUMN session_token TYPE VARCHAR(500)
    """)

    # Add check constraint for session_type
    op.execute("""
        ALTER TABLE user_sessions
        ADD CONSTRAINT ck_user_sessions_type
        CHECK (session_type IN ('nextauth', 'api_key', 'legacy_jwt'))
    """)


def downgrade() -> None:
    """Revert NextAuth.js migration changes."""

    # 3. Revert user_sessions changes
    op.execute("""
        ALTER TABLE user_sessions DROP CONSTRAINT IF EXISTS ck_user_sessions_type
    """)
    op.drop_column('user_sessions', 'csrf_token')
    op.drop_column('user_sessions', 'session_type')

    # Revert session_token column length
    op.execute("""
        ALTER TABLE user_sessions
        ALTER COLUMN session_token TYPE VARCHAR(255)
    """)

    # 2. Drop password_reset_tokens table
    op.execute('DROP INDEX IF EXISTS ix_password_reset_tokens_expires_at')
    op.drop_index('ix_password_reset_tokens_user_id', table_name='password_reset_tokens')
    op.drop_index('ix_password_reset_tokens_token', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')

    # 1. Remove google_id from users
    op.execute('DROP INDEX IF EXISTS ix_users_google_id')
    op.drop_column('users', 'google_id')
