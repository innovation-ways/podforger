# F049-Database-Code-Review-Prompt

**Task**: Review database verification for F049: Usage Tracking and Quota Enforcement
**Component**: Database (Schema Review)
**Agent Type**: Code Review Agent
**Workflow**: Workflow A - Phase 4: Code Review

---

## Context

Review the database verification performed for F049. Since no new tables are created (using existing `usage_records` from F047), the review focuses on verification completeness.

**Design Documents**:
- Read `docs/design/DD-F049-Database.md` for schema requirements
- Read `claudedocs/F049-Database-Verification-Report.md` for verification results

---

## Review Checklist

### 1. Schema Verification
- [ ] Verification report confirms `usage_records` table exists
- [ ] All 8 columns present: `usage_record_id`, `user_id`, `invoice_id`, `record_type`, `minutes`, `expires_at`, `episode_id`, `description`, `created_at`
- [ ] `record_type` CHECK constraint includes all 5 types: `purchase`, `consumption`, `monthly_quota`, `manual_grant`, `expired`
- [ ] Correct data types (UUID for IDs, INTEGER for minutes, TIMESTAMP for dates)

### 2. Index Verification
- [ ] 5 required indexes verified:
  - [ ] Primary key on `usage_record_id`
  - [ ] `idx_usage_records_user_id` on `user_id`
  - [ ] `idx_usage_records_episode_id` on `episode_id`
  - [ ] `idx_usage_records_created_at` on `created_at`
  - [ ] `idx_usage_records_expires_at` on `expires_at` (partial index with WHERE clause)

### 3. Performance Verification
- [ ] Monthly usage query runs in <10ms
- [ ] A la carte balance query runs in <10ms
- [ ] Idempotency check query runs in <5ms
- [ ] Query plans use indexes (no sequential scans)

### 4. Foreign Key Constraints
- [ ] `user_id` references `users(user_id)` ON DELETE CASCADE
- [ ] `invoice_id` references `invoices(invoice_id)` ON DELETE SET NULL
- [ ] `episode_id` references `episodes(episode_id)` ON DELETE SET NULL

### 5. Migration Review (if created)
- [ ] Migration only adds missing indexes (no table creation)
- [ ] Upgrade and downgrade functions are correct
- [ ] Migration is idempotent (safe to run multiple times)

---

## Review Report Template

**File**: `claudedocs/F049-Database-Code-Review-Report.md`

```markdown
# F049 Database Code Review Report

**Date**: [Date]
**Reviewer**: [Agent]
**Status**: ✅ APPROVED | ⚠️ NEEDS CHANGES | ❌ REJECTED

## Summary
[Brief summary of review findings]

## Schema Verification
- [ ] ✅ Table structure correct
- [ ] ✅ All columns present
- [ ] ✅ Correct data types
- [ ] ✅ CHECK constraints valid

## Index Verification
- [ ] ✅ All 5 indexes exist
- [ ] ✅ Index definitions correct
- [ ] ✅ Partial index for expires_at includes WHERE clause

## Performance Verification
- [ ] ✅ Monthly usage query: [X]ms (target: <10ms)
- [ ] ✅ A la carte balance query: [X]ms (target: <10ms)
- [ ] ✅ Idempotency check query: [X]ms (target: <5ms)

## Foreign Key Constraints
- [ ] ✅ user_id FK verified
- [ ] ✅ invoice_id FK verified
- [ ] ✅ episode_id FK verified

## Issues Found
[List any issues, or write "None"]

## Recommendations
[List any recommendations, or write "None"]

## Approval Decision
- [ ] ✅ APPROVED - Ready for backend implementation
- [ ] ⚠️ NEEDS CHANGES - Minor fixes required
- [ ] ❌ REJECTED - Major issues found

## Next Steps
[What needs to happen next]
```

---

## Approval Criteria

**APPROVED** if:
- ✅ All required indexes exist
- ✅ All performance targets met (<10ms, <5ms)
- ✅ All foreign key constraints verified
- ✅ No schema discrepancies found

**NEEDS CHANGES** if:
- ⚠️ Minor index missing (can be added via migration)
- ⚠️ Query performance slightly below target (can be optimized)

**REJECTED** if:
- ❌ `usage_records` table missing or wrong structure
- ❌ Critical indexes missing
- ❌ Performance targets significantly missed (>50ms)
