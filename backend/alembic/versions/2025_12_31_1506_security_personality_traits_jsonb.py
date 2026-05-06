"""Migrate personality_traits from TEXT to JSONB for security.

This migration addresses a MEDIUM security issue where ast.literal_eval()
was used to parse personality_traits stored as TEXT. JSONB provides:
- Native JSON storage without parsing security risks
- Better query performance for JSON operations
- Built-in validation of JSON structure

Revision ID: security_traits_jsonb
Revises: f103_article_summary
Create Date: 2025-12-31 15:06:00
"""

import ast
import json
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

# revision identifiers, used by Alembic.
revision = "security_traits_jsonb"
down_revision = "f103_article_summary"
branch_labels = None
depends_on = None


def parse_personality_traits(traits_str: str | None) -> dict[str, Any] | None:
    """
    Parse personality_traits string to dict.

    Handles multiple formats:
    1. None/empty -> None
    2. Dict string '{"key": "value"}' -> dict
    3. Plain text 'enthusiastic, analytical' -> {"description": "..."}
    """
    if not traits_str:
        return None

    traits_str = traits_str.strip()

    # Try to parse as Python dict string (from str(dict))
    if traits_str.startswith("{"):
        try:
            return ast.literal_eval(traits_str)
        except (ValueError, SyntaxError):
            pass

    # Plain text description - wrap in dict structure
    if traits_str:
        return {"description": traits_str}

    return None


def upgrade() -> None:
    """Migrate personality_traits from TEXT to JSONB in both tables."""
    conn = op.get_bind()

    # ============================================
    # Part 1: Migrate casters table
    # ============================================

    # Add new JSONB column
    op.add_column(
        "casters",
        sa.Column("personality_traits_new", JSONB, nullable=True),
    )

    # Migrate data from TEXT to JSONB
    result = conn.execute(
        sa.text(
            "SELECT caster_id, personality_traits FROM casters "
            "WHERE personality_traits IS NOT NULL"
        )
    )

    for row in result:
        caster_id, traits_str = row
        traits_dict = parse_personality_traits(traits_str)
        if traits_dict is not None:
            conn.execute(
                sa.text(
                    "UPDATE casters SET personality_traits_new = :traits "
                    "WHERE caster_id = :id"
                ),
                {"traits": json.dumps(traits_dict), "id": caster_id},
            )

    # Drop old column and rename new one
    op.drop_column("casters", "personality_traits")
    op.alter_column(
        "casters",
        "personality_traits_new",
        new_column_name="personality_traits",
    )

    # ============================================
    # Part 2: Migrate casters_ref table
    # ============================================

    # Add new JSONB column
    op.add_column(
        "casters_ref",
        sa.Column("personality_traits_new", JSONB, nullable=True),
    )

    # Migrate data from TEXT to JSONB
    result = conn.execute(
        sa.text(
            "SELECT caster_ref_id, personality_traits FROM casters_ref "
            "WHERE personality_traits IS NOT NULL"
        )
    )

    for row in result:
        caster_ref_id, traits_str = row
        traits_dict = parse_personality_traits(traits_str)
        if traits_dict is not None:
            conn.execute(
                sa.text(
                    "UPDATE casters_ref SET personality_traits_new = :traits "
                    "WHERE caster_ref_id = :id"
                ),
                {"traits": json.dumps(traits_dict), "id": caster_ref_id},
            )

    # Drop old column and rename new one
    op.drop_column("casters_ref", "personality_traits")
    op.alter_column(
        "casters_ref",
        "personality_traits_new",
        new_column_name="personality_traits",
    )


def downgrade() -> None:
    """Revert JSONB back to TEXT."""
    conn = op.get_bind()

    # ============================================
    # Part 1: Revert casters table
    # ============================================

    # Add TEXT column back
    op.add_column(
        "casters",
        sa.Column("personality_traits_old", sa.Text, nullable=True),
    )

    # Migrate JSONB back to TEXT string representation
    result = conn.execute(
        sa.text(
            "SELECT caster_id, personality_traits FROM casters "
            "WHERE personality_traits IS NOT NULL"
        )
    )

    for row in result:
        caster_id, traits_json = row
        if traits_json is not None:
            # Convert back to string representation
            conn.execute(
                sa.text(
                    "UPDATE casters SET personality_traits_old = :traits "
                    "WHERE caster_id = :id"
                ),
                {"traits": str(traits_json), "id": caster_id},
            )

    # Drop JSONB column and rename TEXT column
    op.drop_column("casters", "personality_traits")
    op.alter_column(
        "casters",
        "personality_traits_old",
        new_column_name="personality_traits",
    )

    # ============================================
    # Part 2: Revert casters_ref table
    # ============================================

    # Add TEXT column back
    op.add_column(
        "casters_ref",
        sa.Column("personality_traits_old", sa.Text, nullable=True),
    )

    # Migrate JSONB back to TEXT string representation
    result = conn.execute(
        sa.text(
            "SELECT caster_ref_id, personality_traits FROM casters_ref "
            "WHERE personality_traits IS NOT NULL"
        )
    )

    for row in result:
        caster_ref_id, traits_json = row
        if traits_json is not None:
            conn.execute(
                sa.text(
                    "UPDATE casters_ref SET personality_traits_old = :traits "
                    "WHERE caster_ref_id = :id"
                ),
                {"traits": str(traits_json), "id": caster_ref_id},
            )

    # Drop JSONB column and rename TEXT column
    op.drop_column("casters_ref", "personality_traits")
    op.alter_column(
        "casters_ref",
        "personality_traits_old",
        new_column_name="personality_traits",
    )
