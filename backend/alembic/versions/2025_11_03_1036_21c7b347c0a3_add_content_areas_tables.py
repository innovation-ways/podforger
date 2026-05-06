"""add_content_areas_tables

Revision ID: 21c7b347c0a3
Revises: 36111cf5b8bd
Create Date: 2025-11-03 10:36:55.203358

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '21c7b347c0a3'
down_revision = '36111cf5b8bd'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create content_areas table
    op.create_table(
        'content_areas',
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('slug', sa.String(100), nullable=False, unique=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('icon_name', sa.String(50), nullable=True),
        sa.Column('display_order', sa.Integer(), server_default='0'),
        sa.Column('is_active', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('content_area_id')
    )

    # Create podcast_content_areas junction table
    op.create_table(
        'podcast_content_areas',
        sa.Column('podcast_content_area_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['content_area_id'], ['content_areas.content_area_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('podcast_content_area_id'),
        sa.UniqueConstraint('podcast_id', 'content_area_id')
    )

    # Create content_area_rss_sources junction table
    op.create_table(
        'content_area_rss_sources',
        sa.Column('content_area_rss_source_id', sa.Integer(), nullable=False),
        sa.Column('content_area_id', sa.Integer(), nullable=False),
        sa.Column('rss_source_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['content_area_id'], ['content_areas.content_area_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['rss_source_id'], ['rss_sources.rss_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('content_area_rss_source_id'),
        sa.UniqueConstraint('content_area_id', 'rss_source_id')
    )

    # Create indexes
    op.create_index('idx_podcast_content_areas_podcast', 'podcast_content_areas', ['podcast_id'])
    op.create_index('idx_podcast_content_areas_content_area', 'podcast_content_areas', ['content_area_id'])
    op.create_index('idx_content_area_rss_sources_area', 'content_area_rss_sources', ['content_area_id'])
    op.create_index('idx_content_area_rss_sources_rss', 'content_area_rss_sources', ['rss_source_id'])

    # Add columns to podcasts table
    op.add_column('podcasts', sa.Column('cover_image_url', sa.String(500), nullable=True))
    op.add_column('podcasts', sa.Column('status', sa.String(20), server_default='active'))
    op.add_column('podcasts', sa.Column('archived_at', sa.TIMESTAMP(timezone=True), nullable=True))

    # Add user_id column to podcasts table (for multi-user support)
    op.add_column('podcasts', sa.Column('user_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_podcasts_user_id',
        'podcasts',
        'users',
        ['user_id'],
        ['user_id'],
        ondelete='CASCADE'
    )

    # Add check constraint for status
    op.create_check_constraint(
        'podcasts_status_check',
        'podcasts',
        "status IN ('active', 'archived')"
    )

    # Seed initial content areas
    op.execute("""
        INSERT INTO content_areas (name, slug, description, icon_name, display_order, is_active) VALUES
        ('Tech & AI', 'tech-ai', 'Technology news, artificial intelligence, and software development', 'tech', 1, true),
        ('Gardening', 'gardening', 'Gardening tips, plant care, and landscaping', 'gardening', 2, true),
        ('Home Renovations', 'home-renovations', 'DIY home improvement, renovation projects, and interior design', 'home', 3, true),
        ('Finance & Investing', 'finance-investing', 'Personal finance, stock market, and investment strategies', 'finance', 4, true),
        ('Health & Fitness', 'health-fitness', 'Wellness, exercise, nutrition, and mental health', 'health', 5, true),
        ('Business & Entrepreneurship', 'business-entrepreneurship', 'Startups, business strategies, and entrepreneurial insights', 'business', 6, true);
    """)


def downgrade() -> None:
    op.drop_index('idx_content_area_rss_sources_rss')
    op.drop_index('idx_content_area_rss_sources_area')
    op.drop_index('idx_podcast_content_areas_content_area')
    op.drop_index('idx_podcast_content_areas_podcast')

    op.drop_constraint('fk_podcasts_user_id', 'podcasts', type_='foreignkey')
    op.drop_constraint('podcasts_status_check', 'podcasts', type_='check')

    op.drop_table('content_area_rss_sources')
    op.drop_table('podcast_content_areas')
    op.drop_table('content_areas')

    op.drop_column('podcasts', 'user_id')
    op.drop_column('podcasts', 'archived_at')
    op.drop_column('podcasts', 'status')
    op.drop_column('podcasts', 'cover_image_url')
