# F049-Database-Implementation-Prompt

**Task**: Verify database schema for F049: Usage Tracking and Quota Enforcement
**Component**: Database (Schema Verification, No New Tables)
**Agent Type**: Implementation Agent
**Workflow**: Workflow A - Phase 1: Database

---

## Context

F049 requires NO NEW DATABASE TABLES. All functionality uses existing tables from F047 (Stripe Integration):
- `usage_records` - Already exists from F047
- `subscriptions` - Already exists from F047
- `tier_configurations` - Already exists from F048

**Design Documents**:
- Read `docs/design/DD-F049-Database.md` for complete schema verification requirements

---

## Your Task

Verify that the existing database schema supports F049 requirements:

### Step 1: Verify `usage_records` Table Schema

**Expected Schema**:
```sql
CREATE TABLE usage_records (
    usage_record_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    invoice_id UUID REFERENCES invoices(invoice_id) ON DELETE SET NULL,
    record_type VARCHAR(20) NOT NULL CHECK (record_type IN ('purchase', 'consumption', 'monthly_quota', 'manual_grant', 'expired')),
    minutes INTEGER NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE,
    episode_id UUID REFERENCES episodes(episode_id) ON DELETE SET NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Verification Query**:
```sql
-- Run this query to verify table structure
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'usage_records'
ORDER BY ordinal_position;
```

### Step 2: Verify Indexes

**Required Indexes** (should already exist from F047):
```sql
-- Verify these indexes exist
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'usage_records';

-- Expected indexes:
-- 1. PRIMARY KEY on usage_record_id (auto-created)
-- 2. idx_usage_records_user_id ON user_id (for quota queries)
-- 3. idx_usage_records_episode_id ON episode_id (for idempotency check)
-- 4. idx_usage_records_created_at ON created_at (for history queries)
-- 5. idx_usage_records_expires_at ON expires_at WHERE expires_at IS NOT NULL (for expiration checks)
```

### Step 3: Test Critical Queries

Run these queries to verify performance:

**Query 1: Monthly Usage (must run <10ms)**:
```sql
EXPLAIN ANALYZE
SELECT COALESCE(SUM(ABS(minutes)), 0) AS monthly_used
FROM usage_records ur
JOIN subscriptions s ON ur.user_id = s.user_id
WHERE ur.user_id = :user_id
  AND ur.record_type = 'consumption'
  AND ur.created_at BETWEEN s.current_period_start AND s.current_period_end
  AND s.status = 'active';
```

**Query 2: A La Carte Balance (must run <10ms)**:
```sql
EXPLAIN ANALYZE
SELECT COALESCE(SUM(minutes), 0) AS alacarte_balance
FROM usage_records
WHERE user_id = :user_id
  AND record_type IN ('purchase', 'manual_grant')
  AND minutes > 0
  AND (expires_at IS NULL OR expires_at > NOW());
```

**Query 3: Idempotency Check (must run <5ms)**:
```sql
EXPLAIN ANALYZE
SELECT usage_record_id
FROM usage_records
WHERE episode_id = :episode_id
  AND record_type = 'consumption'
LIMIT 1;
```

### Step 4: Verify Foreign Key Constraints

```sql
-- Verify foreign keys exist
SELECT
    tc.table_name,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
  ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage AS ccu
  ON ccu.constraint_name = tc.constraint_name
WHERE tc.table_name = 'usage_records'
  AND tc.constraint_type = 'FOREIGN KEY';
```

---

## Expected Deliverables

1. **Verification Report** (`claudedocs/F049-Database-Verification-Report.md`):
   - Confirm `usage_records` table exists with correct schema
   - Confirm all 5 required indexes exist
   - Confirm query performance meets targets (<10ms for balance queries)
   - Confirm foreign key constraints are in place

2. **NO MIGRATION NEEDED**: If schema is correct, no migration file should be created

3. **IF INDEXES ARE MISSING**: Create migration to add missing indexes only

---

## Acceptance Criteria

- ✅ `usage_records` table exists with correct schema (8 columns)
- ✅ All 5 required indexes exist
- ✅ Monthly usage query runs in <10ms
- ✅ A la carte balance query runs in <10ms
- ✅ Idempotency check query runs in <5ms
- ✅ Foreign key constraints verified (user_id, invoice_id, episode_id)
- ✅ Verification report documents all checks

---

## If Schema Issues Found

**Only if the schema is incorrect or indexes are missing**, create a migration:

```bash
alembic revision -m "f049_verify_usage_records_indexes"
```

**Migration Template** (only if needed):
```python
"""F049: Verify usage_records indexes

Revision ID: <generated>
Revises: <previous>
Create Date: <generated>
"""
from alembic import op

def upgrade():
    # Add any missing indexes
    # Example:
    # op.create_index('idx_usage_records_expires_at', 'usage_records', ['expires_at'],
    #                 postgresql_where=sa.text('expires_at IS NOT NULL'))
    pass

def downgrade():
    # Drop added indexes
    pass
```

**IMPORTANT**: Only create a migration if indexes are actually missing. Most likely, no migration is needed since F047 should have created all required indexes.
