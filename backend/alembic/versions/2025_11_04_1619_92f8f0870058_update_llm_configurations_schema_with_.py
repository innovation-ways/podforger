"""update llm_configurations schema with missing fields

Revision ID: 92f8f0870058
Revises: a7b8c9d0e1f2
Create Date: 2025-11-04 16:19:52.590776

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '92f8f0870058'
down_revision = 'a7b8c9d0e1f2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add missing columns to llm_configurations table
    # (other fields already exist from previous migrations)
    op.add_column('llm_configurations', sa.Column('api_endpoint', sa.String(length=500), nullable=True))
    op.add_column('llm_configurations', sa.Column('api_key_env_var', sa.String(length=200), nullable=True))


def downgrade() -> None:
    # Remove added columns
    op.drop_column('llm_configurations', 'api_key_env_var')
    op.drop_column('llm_configurations', 'api_endpoint')
