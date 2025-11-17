"""DD-F004: Add podcast wizard tables and update existing schemas

Revision ID: ddf004_wizard_tables
Revises: 59876b8b3807
Create Date: 2025-11-06 23:05:00.000000

Changes:
- Create podforger_config table with seed data
- Create casters_ref table (master caster templates)
- Update podcasts.user_id to NOT NULL
- Update podcasts.episode_frequency constraint to include weekly_custom and monthly
- Add caster_ref_id FK and avatar fields to casters table

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'ddf004_wizard_tables'
down_revision = '59876b8b3807'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ========== 1. Create podforger_config table ==========
    op.create_table(
        'podforger_config',
        sa.Column('config_id', sa.Integer(), nullable=False),
        sa.Column('module', sa.String(50), nullable=False),
        sa.Column('config_key', sa.String(100), nullable=False),
        sa.Column('config_value', sa.Text(), nullable=False),
        sa.Column('value_type', sa.String(20), nullable=False, server_default='string'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_editable', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('config_id'),
        sa.UniqueConstraint('module', 'config_key', name='uq_podforger_config_module_key'),
        sa.CheckConstraint("value_type IN ('string', 'integer', 'float', 'boolean', 'json')", name='ck_podforger_config_value_type')
    )

    # Create indexes for podforger_config
    op.create_index('idx_podforger_config_module', 'podforger_config', ['module'])
    op.create_index('idx_podforger_config_key', 'podforger_config', ['config_key'])

    # Insert seed data for podforger_config
    op.execute("""
        INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
        VALUES
            ('global', 'episode_launch_minutes_before', '30', 'integer', 'Minutes to launch episode generation before scheduled publication time', true),
            ('global', 'max_cover_image_size_mb', '4', 'integer', 'Maximum cover image upload size in megabytes', true),
            ('global', 'max_avatar_size_mb', '2', 'integer', 'Maximum caster avatar upload size in megabytes', true),
            ('global', 'max_voice_sample_size_mb', '5', 'integer', 'Maximum voice sample upload size in megabytes', true),
            ('global', 'supported_image_types', '["image/jpeg", "image/png", "image/webp"]', 'json', 'Supported cover image MIME types', true),
            ('global', 'supported_audio_types', '["audio/mpeg", "audio/wav", "audio/ogg"]', 'json', 'Supported voice sample MIME types', true),
            ('wizard', 'default_segment_overhead_minutes', '3', 'integer', 'Default fixed overhead for transitions between segments', false)
    """)

    # ========== 2. Create casters_ref table ==========
    op.create_table(
        'casters_ref',
        sa.Column('caster_ref_id', sa.Integer(), nullable=False),
        sa.Column('content_area_slug', sa.String(50), nullable=False),
        sa.Column('caster_name', sa.String(100), nullable=False),
        sa.Column('caster_bio', sa.Text(), nullable=False),
        sa.Column('personality_traits', sa.Text(), nullable=True),
        sa.Column('expertise_areas', postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column('voice_filename', sa.String(255), nullable=False),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('avatar', sa.LargeBinary(), nullable=True),
        sa.Column('avatar_content_type', sa.String(50), nullable=True),
        sa.Column('voice_sample', sa.LargeBinary(), nullable=True),
        sa.Column('voice_sample_content_type', sa.String(50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('caster_ref_id'),
        sa.ForeignKeyConstraint(
            ['content_area_slug'],
            ['content_areas.slug'],
            name='fk_casters_ref_content_area',
            ondelete='CASCADE'
        ),
        sa.UniqueConstraint('content_area_slug', 'caster_name', name='uq_casters_ref_area_name'),
        sa.CheckConstraint(
            "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL",
            name='ck_casters_ref_avatar_content_type'
        ),
        sa.CheckConstraint(
            "voice_sample_content_type IN ('audio/mpeg', 'audio/wav', 'audio/ogg') OR voice_sample_content_type IS NULL",
            name='ck_casters_ref_voice_sample_content_type'
        )
    )

    # Create indexes for casters_ref
    op.create_index('idx_casters_ref_content_area', 'casters_ref', ['content_area_slug'])
    op.create_index('idx_casters_ref_active', 'casters_ref', ['is_active'])
    op.create_index('idx_casters_ref_language', 'casters_ref', ['language_code'])

    # ========== 3. Update podcasts table ==========
    # Make user_id NOT NULL (ensure no NULL values exist first)
    op.execute("UPDATE podcasts SET user_id = 1 WHERE user_id IS NULL")
    op.alter_column('podcasts', 'user_id', nullable=False)

    # Update episode_frequency check constraint to include new values
    op.drop_constraint('ck_podcasts_episode_frequency', 'podcasts', type_='check')
    op.create_check_constraint(
        'ck_podcasts_episode_frequency',
        'podcasts',
        "episode_frequency IN ('daily', 'weekly', 'weekly_custom', 'monthly', 'manual')"
    )

    # ========== 4. Update casters table ==========
    # Add caster_ref_id foreign key (nullable - custom casters don't need it)
    op.add_column('casters', sa.Column('caster_ref_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_casters_caster_ref',
        'casters',
        'casters_ref',
        ['caster_ref_id'],
        ['caster_ref_id'],
        ondelete='SET NULL'
    )

    # Add avatar override fields
    op.add_column('casters', sa.Column('avatar', sa.LargeBinary(), nullable=True))
    op.add_column('casters', sa.Column('avatar_content_type', sa.String(50), nullable=True))

    # Add check constraint for avatar content type
    op.create_check_constraint(
        'ck_casters_avatar_content_type',
        'casters',
        "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL"
    )

    # Create index for caster_ref_id lookup
    op.create_index('idx_casters_caster_ref_id', 'casters', ['caster_ref_id'])


def downgrade() -> None:
    # ========== 4. Revert casters table changes ==========
    op.drop_index('idx_casters_caster_ref_id', table_name='casters')
    op.drop_constraint('ck_casters_avatar_content_type', 'casters', type_='check')
    op.drop_column('casters', 'avatar_content_type')
    op.drop_column('casters', 'avatar')
    op.drop_constraint('fk_casters_caster_ref', 'casters', type_='foreignkey')
    op.drop_column('casters', 'caster_ref_id')

    # ========== 3. Revert podcasts table changes ==========
    op.drop_constraint('ck_podcasts_episode_frequency', 'podcasts', type_='check')
    op.create_check_constraint(
        'ck_podcasts_episode_frequency',
        'podcasts',
        "episode_frequency IN ('daily', 'weekly', 'manual')"
    )
    op.alter_column('podcasts', 'user_id', nullable=True)

    # ========== 2. Drop casters_ref table ==========
    op.drop_index('idx_casters_ref_language', table_name='casters_ref')
    op.drop_index('idx_casters_ref_active', table_name='casters_ref')
    op.drop_index('idx_casters_ref_content_area', table_name='casters_ref')
    op.drop_table('casters_ref')

    # ========== 1. Drop podforger_config table ==========
    op.drop_index('idx_podforger_config_key', table_name='podforger_config')
    op.drop_index('idx_podforger_config_module', table_name='podforger_config')
    op.drop_table('podforger_config')
