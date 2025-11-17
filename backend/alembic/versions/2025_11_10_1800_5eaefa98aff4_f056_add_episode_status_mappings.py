"""F056: Add episode_status_mappings table

Maps internal episode status values to user-friendly display statuses with icons and colors.

Revision ID: 5eaefa98aff4
Revises: c5715cd1a9e6
Create Date: 2025-11-10 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5eaefa98aff4'
down_revision = 'c5715cd1a9e6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create episode_status_mappings table with index"""
    # Create table
    op.execute("""
    CREATE TABLE episode_status_mappings (
        mapping_id SERIAL PRIMARY KEY,
        db_status VARCHAR(50) NOT NULL UNIQUE,
        display_status VARCHAR(50) NOT NULL,
        description TEXT,
        icon VARCHAR(50),
        color VARCHAR(50),
        created_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
        updated_date TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
    );
    """)

    # Create index on db_status for fast lookups
    op.execute("""
    CREATE INDEX idx_episode_status_mappings_db_status
    ON episode_status_mappings(db_status);
    """)

    # Add table comment
    op.execute("""
    COMMENT ON TABLE episode_status_mappings IS
    'Maps internal episode status values to user-friendly display values for frontend presentation';
    """)


def downgrade() -> None:
    """Drop episode_status_mappings table and index"""
    # Drop index
    op.execute("DROP INDEX IF EXISTS idx_episode_status_mappings_db_status;")

    # Drop table
    op.execute("DROP TABLE IF EXISTS episode_status_mappings;")
