"""add_podcast_filtering_fields_to_topics

Revision ID: f0feed83e9f2
Revises: be812a368e3e
Create Date: 2025-10-28 08:44:34.999597

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f0feed83e9f2'
down_revision = 'be812a368e3e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add podcast_id column (nullable initially to allow migration of existing data)
    op.add_column('topics', sa.Column('podcast_id', sa.Integer(), nullable=True))

    # Add topic_source column with CHECK constraint
    op.add_column('topics', sa.Column(
        'topic_source',
        sa.String(length=20),
        nullable=True,
        server_default='llm'
    ))

    # Add is_used column
    op.add_column('topics', sa.Column(
        'is_used',
        sa.Boolean(),
        nullable=False,
        server_default='false'
    ))

    # Add used_in_episode_id column (nullable, can be NULL if not used yet)
    op.add_column('topics', sa.Column('used_in_episode_id', sa.Integer(), nullable=True))

    # Add status column with CHECK constraint
    op.add_column('topics', sa.Column(
        'status',
        sa.String(length=20),
        nullable=False,
        server_default='active'
    ))

    # Add CHECK constraints
    op.create_check_constraint(
        'ck_topics_topic_source',
        'topics',
        "topic_source IN ('manual', 'llm', 'search')"
    )

    op.create_check_constraint(
        'ck_topics_status',
        'topics',
        "status IN ('active', 'used', 'archived')"
    )

    # Add foreign key constraints
    op.create_foreign_key(
        'fk_topics_podcast_id',
        'topics',
        'podcasts',
        ['podcast_id'],
        ['podcast_id'],
        ondelete='CASCADE'
    )

    op.create_foreign_key(
        'fk_topics_used_in_episode_id',
        'topics',
        'episodes',
        ['used_in_episode_id'],
        ['episode_id'],
        ondelete='SET NULL'
    )

    # Create indexes for performance
    op.create_index('ix_topics_podcast_id', 'topics', ['podcast_id'])
    op.create_index('ix_topics_status', 'topics', ['status'])
    op.create_index('ix_topics_topic_source', 'topics', ['topic_source'])

    # Migrate existing topics to podcast_id=1 (if any exist)
    # Note: In production, verify podcast_id=1 exists before running this
    op.execute("""
        UPDATE topics
        SET podcast_id = 1
        WHERE podcast_id IS NULL
    """)

    # Now make podcast_id NOT NULL after migration
    op.alter_column('topics', 'podcast_id', nullable=False)


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_topics_topic_source', 'topics')
    op.drop_index('ix_topics_status', 'topics')
    op.drop_index('ix_topics_podcast_id', 'topics')

    # Drop foreign key constraints
    op.drop_constraint('fk_topics_used_in_episode_id', 'topics', type_='foreignkey')
    op.drop_constraint('fk_topics_podcast_id', 'topics', type_='foreignkey')

    # Drop CHECK constraints
    op.drop_constraint('ck_topics_status', 'topics', type_='check')
    op.drop_constraint('ck_topics_topic_source', 'topics', type_='check')

    # Drop columns in reverse order
    op.drop_column('topics', 'status')
    op.drop_column('topics', 'used_in_episode_id')
    op.drop_column('topics', 'is_used')
    op.drop_column('topics', 'topic_source')
    op.drop_column('topics', 'podcast_id')
