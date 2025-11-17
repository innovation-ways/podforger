"""merge_heads

Revision ID: ab798b1d42af
Revises: fix_rss_sources_admin, ddf007_phase3_provider_config
Create Date: 2025-11-08 11:47:54.868898

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ab798b1d42af'
down_revision = ('fix_rss_sources_admin', 'ddf007_phase3_provider_config')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
