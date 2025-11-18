# F049-Database-Code-Fix-Prompt

**Task**: Fix database issues for F049: Usage Tracking and Quota Enforcement
**Component**: Database (Schema Fixes)
**Agent Type**: Code Fix Agent
**Workflow**: Workflow A - Phase 4: Code Review Fixes

---

## Context

Address issues found during F049 database code review.

**Review Report**: Read `claudedocs/F049-Database-Code-Review-Report.md` for issues to fix

---

## Common Issues & Fixes

### Issue 1: Missing Index

**Problem**: One or more required indexes missing from `usage_records` table

**Fix**: Create migration to add missing indexes

```bash
alembic revision -m "f049_add_missing_usage_records_indexes"
```

**Migration Template**:
```python
"""F049: Add missing usage_records indexes

Revision ID: <generated>
Revises: <previous>
Create Date: <generated>
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add missing indexes identified in review

    # Example: Add expires_at partial index if missing
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_usage_records_expires_at
        ON usage_records(expires_at)
        WHERE expires_at IS NOT NULL
    """)

    # Example: Add created_at index if missing
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_usage_records_created_at
        ON usage_records(created_at)
    """)

def downgrade():
    op.execute("DROP INDEX IF EXISTS idx_usage_records_expires_at")
    op.execute("DROP INDEX IF EXISTS idx_usage_records_created_at")
```

---

### Issue 2: Query Performance Below Target

**Problem**: Queries running slower than target (<10ms)

**Diagnosis Steps**:
```sql
-- Check if indexes are being used
EXPLAIN ANALYZE
SELECT COALESCE(SUM(ABS(minutes)), 0)
FROM usage_records
WHERE user_id = 'test-user-id'
  AND record_type = 'consumption';

-- Look for "Seq Scan" in output (bad) vs "Index Scan" (good)
```

**Possible Fixes**:

1. **Add composite index** if queries filter on multiple columns:
```sql
CREATE INDEX idx_usage_records_user_record_type
ON usage_records(user_id, record_type);
```

2. **Update table statistics**:
```sql
ANALYZE usage_records;
```

3. **Increase shared_buffers** (DBA task - document recommendation):
```
# postgresql.conf
shared_buffers = 256MB  # Increase from default
```

---

### Issue 3: Foreign Key Constraint Missing

**Problem**: Foreign key constraint not found during verification

**Fix**: Add missing constraint via migration

```python
def upgrade():
    # Add missing FK constraint
    op.create_foreign_key(
        'fk_usage_records_episode_id',
        'usage_records',
        'episodes',
        ['episode_id'],
        ['episode_id'],
        ondelete='SET NULL'
    )

def downgrade():
    op.drop_constraint('fk_usage_records_episode_id', 'usage_records', type_='foreignkey')
```

---

### Issue 4: CHECK Constraint Missing record_type Value

**Problem**: `record_type` CHECK constraint doesn't include all 5 required types

**Fix**: Drop and recreate CHECK constraint

```python
def upgrade():
    # Drop old constraint
    op.drop_constraint('usage_records_record_type_check', 'usage_records', type_='check')

    # Create new constraint with all 5 types
    op.create_check_constraint(
        'usage_records_record_type_check',
        'usage_records',
        "record_type IN ('purchase', 'consumption', 'monthly_quota', 'manual_grant', 'expired')"
    )

def downgrade():
    # Restore original constraint
    op.drop_constraint('usage_records_record_type_check', 'usage_records', type_='check')
    op.create_check_constraint(
        'usage_records_record_type_check',
        'usage_records',
        "record_type IN ('purchase', 'consumption', 'monthly_quota')"  # Original from F047
    )
```

---

## Testing Fixes

After applying fixes, re-run verification:

```bash
# Apply migration
alembic upgrade head

# Re-run verification queries
psql -U podforger -d podforger -f backend/tests/sql/verify_usage_records_schema.sql

# Re-test performance
psql -U podforger -d podforger -f backend/tests/sql/test_quota_query_performance.sql
```

---

## Expected Deliverables

1. **Migration File** (if schema changes needed): `backend/alembic/versions/YYYY_MM_DD_HHMM_<revision>_f049_fix_<issue>.py`
2. **Verification Report**: `claudedocs/F049-Database-Fix-Verification-Report.md`
3. **Updated Code Review Report**: Mark issues as resolved

---

## Acceptance Criteria

- ✅ All issues from code review report resolved
- ✅ Migration applied successfully on dev environment
- ✅ All verification queries pass
- ✅ Performance targets met (<10ms, <5ms)
- ✅ No breaking changes to existing F047/F048 functionality
