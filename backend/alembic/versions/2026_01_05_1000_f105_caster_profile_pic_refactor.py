"""F105: Caster Profile Picture Refactor

Add profile_pic column to casters and casters_ref tables.
Remove binary avatar and voice_sample columns.

Revision ID: f105_profile_pic
Revises: 341c418c4fc0
Create Date: 2026-01-05 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f105_profile_pic"
down_revision: str | None = "341c418c4fc0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """
    Add profile_pic column to both tables and remove binary columns.

    Order of operations:
    1. Add profile_pic column to both tables (nullable)
    2. Drop constraints that reference columns being removed
    3. Drop avatar/voice_sample binary columns
    """
    # === Step 1: Add profile_pic column to casters table ===
    op.add_column(
        "casters",
        sa.Column(
            "profile_pic",
            sa.String(255),
            nullable=True,
            comment="Profile picture filename (stored in frontend/public/assets/caster_pics/)",
        ),
    )

    # === Step 2: Add profile_pic column to casters_ref table ===
    op.add_column(
        "casters_ref",
        sa.Column(
            "profile_pic",
            sa.String(255),
            nullable=True,
            comment="Profile picture filename (stored in frontend/public/assets/caster_pics/)",
        ),
    )

    # === Step 3: Drop constraints from casters table ===
    op.drop_constraint("ck_casters_avatar_content_type", "casters", type_="check")

    # === Step 4: Drop avatar columns from casters table ===
    op.drop_column("casters", "avatar")
    op.drop_column("casters", "avatar_content_type")

    # === Step 5: Drop constraints from casters_ref table ===
    op.drop_constraint("ck_casters_ref_avatar_content_type", "casters_ref", type_="check")
    op.drop_constraint("ck_casters_ref_voice_sample_content_type", "casters_ref", type_="check")

    # === Step 6: Drop avatar and voice_sample columns from casters_ref table ===
    op.drop_column("casters_ref", "avatar")
    op.drop_column("casters_ref", "avatar_content_type")
    op.drop_column("casters_ref", "voice_sample")
    op.drop_column("casters_ref", "voice_sample_content_type")


def downgrade() -> None:
    """
    Restore original schema with binary columns.

    Order of operations:
    1. Add back binary columns to both tables
    2. Add back constraints
    3. Drop profile_pic columns
    """
    # === Step 1: Add back avatar columns to casters table ===
    op.add_column(
        "casters",
        sa.Column("avatar", sa.LargeBinary(), nullable=True),
    )
    op.add_column(
        "casters",
        sa.Column("avatar_content_type", sa.String(50), nullable=True),
    )

    # === Step 2: Add back constraint to casters table ===
    op.create_check_constraint(
        "ck_casters_avatar_content_type",
        "casters",
        "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL",
    )

    # === Step 3: Add back binary columns to casters_ref table ===
    op.add_column(
        "casters_ref",
        sa.Column("avatar", sa.LargeBinary(), nullable=True),
    )
    op.add_column(
        "casters_ref",
        sa.Column("avatar_content_type", sa.String(50), nullable=True),
    )
    op.add_column(
        "casters_ref",
        sa.Column("voice_sample", sa.LargeBinary(), nullable=True),
    )
    op.add_column(
        "casters_ref",
        sa.Column("voice_sample_content_type", sa.String(50), nullable=True),
    )

    # === Step 4: Add back constraints to casters_ref table ===
    op.create_check_constraint(
        "ck_casters_ref_avatar_content_type",
        "casters_ref",
        "avatar_content_type IN ('image/jpeg', 'image/png', 'image/webp') OR avatar_content_type IS NULL",
    )
    op.create_check_constraint(
        "ck_casters_ref_voice_sample_content_type",
        "casters_ref",
        "voice_sample_content_type IN ('audio/mpeg', 'audio/wav', 'audio/ogg') OR voice_sample_content_type IS NULL",
    )

    # === Step 5: Drop profile_pic columns ===
    op.drop_column("casters", "profile_pic")
    op.drop_column("casters_ref", "profile_pic")
