"""Add tts_jobs table for async TTS job tracking

Revision ID: a7b8c9d0e1f2
Revises: fcc830c64c71
Create Date: 2025-11-04 09:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a7b8c9d0e1f2'
down_revision = 'fcc830c64c71'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create tts_jobs table with indexes and constraints"""

    # First, create the update_updated_at_column function if it doesn't exist
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
    """)

    op.create_table(
        'tts_jobs',
        sa.Column('job_id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('segment_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('script_text', sa.Text(), nullable=False),
        sa.Column('voice_files', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('num_speakers', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('audio_file_path', sa.Text(), nullable=True),
        sa.Column('audio_duration_seconds', sa.Float(), nullable=True),
        sa.Column('audio_file_size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('submitted_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('processing_time_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),

        sa.PrimaryKeyConstraint('job_id', name='pk_tts_jobs'),
        sa.ForeignKeyConstraint(
            ['segment_id'],
            ['episode_segments.segment_id'],
            name='fk_tts_jobs_segment_id',
            ondelete='CASCADE'
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='tts_jobs_status_check'
        ),
        sa.CheckConstraint(
            'num_speakers >= 1 AND num_speakers <= 4',
            name='tts_jobs_num_speakers_check'
        ),
        sa.CheckConstraint(
            'retry_count >= 0',
            name='tts_jobs_retry_count_check'
        ),
        sa.CheckConstraint(
            'max_retries >= 0',
            name='tts_jobs_max_retries_check'
        ),
    )

    # Create indexes for performance
    op.create_index('idx_tts_jobs_status', 'tts_jobs', ['status'])
    op.create_index('idx_tts_jobs_segment_id', 'tts_jobs', ['segment_id'])
    op.create_index('idx_tts_jobs_submitted_at', 'tts_jobs', ['submitted_at'])

    # Create trigger for updated_at auto-update
    op.execute("""
        CREATE TRIGGER update_tts_jobs_updated_at
        BEFORE UPDATE ON tts_jobs
        FOR EACH ROW
        EXECUTE FUNCTION update_updated_at_column();
    """)


def downgrade() -> None:
    """Drop tts_jobs table and related objects"""
    op.execute("DROP TRIGGER IF EXISTS update_tts_jobs_updated_at ON tts_jobs")
    op.drop_index('idx_tts_jobs_submitted_at', table_name='tts_jobs')
    op.drop_index('idx_tts_jobs_segment_id', table_name='tts_jobs')
    op.drop_index('idx_tts_jobs_status', table_name='tts_jobs')
    op.drop_table('tts_jobs')
