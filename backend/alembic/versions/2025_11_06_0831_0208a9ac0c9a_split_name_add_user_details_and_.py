"""split_name_add_user_details_and_preferences

Revision ID: 0208a9ac0c9a
Revises: 5867b2db248f
Create Date: 2025-11-06 08:31:43.679286

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0208a9ac0c9a'
down_revision = '5867b2db248f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Step 1: Add new user fields (before dropping full_name to preserve data)
    op.add_column('users', sa.Column('first_name', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('last_name', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('timezone', sa.String(length=50), nullable=False, server_default='UTC'))
    op.add_column('users', sa.Column('country', sa.CHAR(length=2), nullable=True))
    op.add_column('users', sa.Column('preferred_language', sa.String(length=10), nullable=False, server_default='en'))

    # Avatar storage fields
    op.add_column('users', sa.Column('avatar_data', sa.LargeBinary(), nullable=True))
    op.add_column('users', sa.Column('avatar_mime_type', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('avatar_updated_date', sa.TIMESTAMP(), nullable=True))

    # Step 2: Migrate existing full_name data to first_name/last_name
    # This uses PostgreSQL string functions to split on first space
    op.execute("""
        UPDATE users
        SET
            first_name = CASE
                WHEN full_name IS NOT NULL AND POSITION(' ' IN full_name) > 0
                THEN SPLIT_PART(full_name, ' ', 1)
                ELSE full_name
            END,
            last_name = CASE
                WHEN full_name IS NOT NULL AND POSITION(' ' IN full_name) > 0
                THEN SUBSTRING(full_name FROM POSITION(' ' IN full_name) + 1)
                ELSE NULL
            END
        WHERE full_name IS NOT NULL
    """)

    # Step 3: Drop full_name column (data has been migrated)
    op.drop_column('users', 'full_name')

    # Step 4: Add constraints to users table
    op.create_check_constraint(
        'check_country_code',
        'users',
        sa.text("country IS NULL OR LENGTH(country) = 2")
    )
    op.create_check_constraint(
        'check_language_code',
        'users',
        sa.text("preferred_language ~ '^[a-z]{2}(-[A-Z]{2})?$'")
    )

    # Step 5: Create user_preferences table
    op.create_table(
        'user_preferences',
        sa.Column('preference_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),

        # Display preferences
        sa.Column('theme', sa.String(length=20), nullable=False, server_default='system'),

        # Email notification preferences
        sa.Column('email_on_episode_complete', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('email_on_episode_error', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('email_on_podcast_invite', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('email_weekly_digest', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('email_marketing', sa.Boolean(), nullable=False, server_default='false'),

        # Timestamps
        sa.Column('created_date', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_date', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),

        sa.PrimaryKeyConstraint('preference_id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.UniqueConstraint('user_id', name='uq_user_preferences_user_id')
    )

    # Add constraint for theme values
    op.create_check_constraint(
        'check_theme',
        'user_preferences',
        sa.text("theme IN ('light', 'dark', 'system')")
    )

    # Create index for fast lookups
    op.create_index('idx_user_preferences_user_id', 'user_preferences', ['user_id'])

    # Step 6: Create default preferences for all existing users
    op.execute("""
        INSERT INTO user_preferences (user_id)
        SELECT user_id FROM users
        ON CONFLICT (user_id) DO NOTHING
    """)


def downgrade() -> None:
    # Drop user_preferences table and its constraints/indexes
    op.drop_index('idx_user_preferences_user_id', table_name='user_preferences')
    op.drop_constraint('check_theme', 'user_preferences', type_='check')
    op.drop_table('user_preferences')

    # Add back full_name column
    op.add_column('users', sa.Column('full_name', sa.String(length=200), nullable=True))

    # Reconstruct full_name from first_name and last_name
    op.execute("""
        UPDATE users
        SET full_name = CASE
            WHEN first_name IS NOT NULL AND last_name IS NOT NULL
            THEN CONCAT(first_name, ' ', last_name)
            WHEN first_name IS NOT NULL
            THEN first_name
            WHEN last_name IS NOT NULL
            THEN last_name
            ELSE NULL
        END
    """)

    # Drop new user fields
    op.drop_constraint('check_language_code', 'users', type_='check')
    op.drop_constraint('check_country_code', 'users', type_='check')

    op.drop_column('users', 'avatar_updated_date')
    op.drop_column('users', 'avatar_mime_type')
    op.drop_column('users', 'avatar_data')
    op.drop_column('users', 'preferred_language')
    op.drop_column('users', 'country')
    op.drop_column('users', 'timezone')
    op.drop_column('users', 'last_name')
    op.drop_column('users', 'first_name')
