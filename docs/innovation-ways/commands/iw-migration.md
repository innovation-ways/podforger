---
description: Create Alembic migration and update db_datamodel.md together
allowed-tools: Read, Grep, Glob, Edit, Write, Bash(alembic:*), Bash(cd:*)
argument-hint: <migration-description>
---

# Database Migration with Documentation Sync

Create migration for: **$ARGUMENTS**

## Critical Rule

> **MUST** create Alembic migration AND update `docs/db_datamodel.md` in the SAME commit.
> These two must always stay in sync.

## Step 1: Understand Current Schema

Read the current database documentation:
@docs/db_datamodel.md

## Step 2: Analyze Required Changes

Based on "$ARGUMENTS", determine:
- **Tables to create**: [List]
- **Columns to add**: [List]
- **Columns to modify**: [List]
- **Indexes to add**: [List]
- **Constraints to add**: [List]

## Step 3: Check for Conflicts

Look for potential issues:
- Does the table already exist?
- Are there foreign key dependencies?
- Will this break existing data?

## Step 4: Create Migration File

Generate the Alembic migration:

```bash
cd backend && alembic revision -m "$ARGUMENTS"
```

Then I'll edit the generated file to include:

```python
"""$ARGUMENTS

Revision ID: [auto-generated]
Revises: [previous]
Create Date: [timestamp]
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '[auto]'
down_revision = '[auto]'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # [Migration operations]
    pass


def downgrade() -> None:
    # [Reverse operations - REQUIRED]
    pass
```

## Step 5: Update db_datamodel.md

Update the documentation to reflect the schema changes:
- Add new tables to the appropriate section
- Update existing table definitions
- Add relationship descriptions
- Update the ER diagram if significant changes

## Step 6: Validate Consistency

Verify that:
- [ ] Migration upgrade() matches db_datamodel.md
- [ ] Migration downgrade() reverses all changes
- [ ] All foreign keys reference existing tables
- [ ] Indexes are appropriate for query patterns

## Step 7: Test Migration

Offer to test the migration:

```bash
# Apply migration
cd backend && alembic upgrade head

# Verify it can be rolled back
cd backend && alembic downgrade -1

# Re-apply to confirm
cd backend && alembic upgrade head
```

## Step 8: Summary

Report:
- Migration file created: `backend/alembic/versions/YYYY_MM_DD_HHMM_$ARGUMENTS.py`
- Documentation updated: `docs/db_datamodel.md`
- Changes summary: [List of changes]
- Ready to commit: Both files should be committed together

**Next step**: Run `/iw:commit` to commit both changes together.
