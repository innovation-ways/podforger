"""f088_add_episode_generation_job_type

Revision ID: f394c5ed62e2
Revises: f085b_tts_workers_provider
Create Date: 2025-12-11 22:00:35.946269

F088: Add 'episode_generation' to classification_jobs.job_type constraint.
This enables integrated article classification during episode generation workflow.
"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'f394c5ed62e2'
down_revision = 'f085b_tts_workers_provider'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # F088: Add 'episode_generation' as valid job_type for classification_jobs
    # This allows classification jobs to be created during episode generation workflow
    op.execute("""
        ALTER TABLE classification_jobs
        DROP CONSTRAINT IF EXISTS ck_classification_jobs_ck_classification_job_type
    """)
    op.create_check_constraint(
        'ck_classification_jobs_ck_classification_job_type',
        'classification_jobs',
        "job_type IN ('scheduled', 'manual', 'backfill', 'episode_generation')"
    )


def downgrade() -> None:
    # Remove 'episode_generation' from job_type constraint
    op.drop_constraint(
        'ck_classification_jobs_ck_classification_job_type',
        'classification_jobs',
        type_='check'
    )
    op.create_check_constraint(
        'ck_classification_jobs_ck_classification_job_type',
        'classification_jobs',
        "job_type IN ('scheduled', 'manual', 'backfill')"
    )
