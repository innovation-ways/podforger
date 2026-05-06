"""add_missing_classification_columns

Revision ID: 17205d509735
Revises: 800891356c13
Create Date: 2025-11-24 15:49:36.201068

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY


# revision identifiers, used by Alembic.
revision = '17205d509735'
down_revision = '800891356c13'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add langfuse_trace_id column
    op.add_column(
        'rss_article_classifications',
        sa.Column('langfuse_trace_id', sa.String(255), nullable=True)
    )

    # Add extracted_topics column (ARRAY of strings)
    op.add_column(
        'rss_article_classifications',
        sa.Column('extracted_topics', ARRAY(sa.String), nullable=True)
    )

    # Update status check constraint to include 'error' value
    # Use raw SQL to drop constraint since the exact name may vary
    op.execute("""
        ALTER TABLE rss_article_classifications
        DROP CONSTRAINT IF EXISTS "ck_rss_article_classifications_ck_classification_status"
    """)
    op.create_check_constraint(
        'ck_rss_article_classifications_ck_classification_status',
        'rss_article_classifications',
        "status IN ('pending', 'completed', 'failed', 'error')"
    )


def downgrade() -> None:
    # Revert status check constraint
    op.drop_constraint(
        'ck_rss_article_classifications_ck_classification_status',
        'rss_article_classifications',
        type_='check'
    )
    op.create_check_constraint(
        'ck_rss_article_classifications_ck_classification_status',
        'rss_article_classifications',
        "status IN ('pending', 'completed', 'failed')"
    )

    # Remove extracted_topics column
    op.drop_column('rss_article_classifications', 'extracted_topics')

    # Remove langfuse_trace_id column
    op.drop_column('rss_article_classifications', 'langfuse_trace_id')
