# F025 Database Code Review Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Database
**Phase**: Code Review
**Related Docs**: `DD-F025-Database.md`, `F025-Database-Implementation-Prompt.md`

---

## Instructions for Code Reviewer

You are conducting a comprehensive code review of the database implementation for F025: Public/Private Episode Publishing Control. Your goal is to identify issues, verify compliance with specifications, and ensure quality standards are met.

### Review Scope

Review the following deliverables from the database implementation:

1. **Migration File**: `backend/alembic/versions/2025_11_20_*_add_episode_publishing_fields_for_f025.py`
2. **SQLAlchemy Model**: `backend/app/models/episode.py`
3. **Pydantic Schemas**: `backend/app/schemas/episode.py`
4. **Documentation**: `docs/db_datamodel.md`

### Review Criteria

Your review must cover these areas with specific focus points:

---

## 1. Architecture & Design Quality (30 points)

### 1.1 Schema Design
- [ ] **Column Types Correct**: `is_public` is `BOOLEAN NOT NULL`, `published_at` is `TIMESTAMP NULL`
- [ ] **Default Values Appropriate**: `is_public` defaults to `false`, `published_at` defaults to `NULL`
- [ ] **Naming Conventions**: Column names follow snake_case convention
- [ ] **Nullable Logic**: `published_at` is nullable, `is_public` is not nullable
- [ ] **Check Constraint Logic**: Constraint correctly prevents `published_at` without `is_public = true`

**Questions to Ask**:
- Why is `is_public` NOT NULL instead of nullable?
- Is the default value of `false` appropriate for existing episodes?
- Does the check constraint allow all valid states and prevent all invalid states?

### 1.2 Index Strategy
- [ ] **Partial Indexes Used**: Indexes use `WHERE is_public = true` to reduce size
- [ ] **Index Columns Correct**: Includes `is_public` and `published_at DESC` for sorting
- [ ] **Index Names Descriptive**: Names clearly indicate purpose (e.g., `idx_episodes_is_public_published_at`)
- [ ] **No Redundant Indexes**: No overlap with existing indexes

**Questions to Ask**:
- Will these indexes support the expected query patterns (public episode listing)?
- Is the DESC ordering on `published_at` necessary for the use case?
- Are partial indexes better than full indexes for this use case?

### 1.3 Migration Quality
- [ ] **Both Upgrade and Downgrade**: Both `upgrade()` and `downgrade()` functions implemented
- [ ] **Downgrade Reverses Upgrade**: Downgrade exactly undoes upgrade changes
- [ ] **Idempotent**: Migration can be run multiple times without errors
- [ ] **No Data Loss**: Downgrade doesn't destroy critical data (acceptable for F025)
- [ ] **Transaction Safety**: Migration uses transactions appropriately

**Questions to Ask**:
- Can this migration be safely rolled back in production?
- What happens to episodes if migration is rolled back? (Answer: `is_public` data is lost, acceptable)
- Are there any race conditions during migration?

---

## 2. Security Review (20 points)

### 2.1 SQL Injection Prevention
- [ ] **Parameterized Queries**: All SQL uses SQLAlchemy constructs (no raw SQL strings)
- [ ] **No User Input in Schema**: Column names and constraints don't use user input
- [ ] **Safe Default Values**: Default values are hardcoded literals

**Red Flags**:
- ❌ Any use of string interpolation in SQL: `f"ALTER TABLE {table_name} ..."`
- ❌ Any raw SQL execution without parameterization

### 2.2 Data Privacy
- [ ] **Privacy by Default**: New field `is_public` defaults to `false` (private)
- [ ] **No Automatic Publishing**: Existing episodes remain private after migration
- [ ] **Access Control in Database**: Access control is enforced in backend (not database layer)

**Questions to Ask**:
- Do existing episodes become public after migration? (Should be NO)
- Is there any risk of accidental data exposure?

### 2.3 Audit Trail
- [ ] **Audit Integration**: Changes to `is_public` will be logged by backend (not database triggers)
- [ ] **No Database Triggers**: No triggers added (audit logging handled in backend)

---

## 3. Performance Review (15 points)

### 3.1 Query Performance
- [ ] **Indexes Support Queries**: Partial indexes on `(is_public, published_at DESC)` support common queries
- [ ] **Index Selectivity**: Partial indexes reduce index size (only public episodes)
- [ ] **No N+1 Potential**: Schema changes don't introduce N+1 query patterns

**Test Queries**:
```sql
-- Query 1: Get public episodes (should use idx_episodes_is_public_published_at)
EXPLAIN ANALYZE
SELECT * FROM episodes
WHERE is_public = true
ORDER BY published_at DESC
LIMIT 50;
-- Expected: Index Scan using idx_episodes_is_public_published_at

-- Query 2: Get user's public episodes (should use idx_episodes_podcast_public)
EXPLAIN ANALYZE
SELECT * FROM episodes
WHERE podcast_id = 1 AND is_public = true
ORDER BY published_at DESC;
-- Expected: Index Scan using idx_episodes_podcast_public
```

### 3.2 Migration Performance
- [ ] **Fast Migration**: Migration should complete in <5 seconds for 10,000 episodes
- [ ] **No Table Locks**: Migration doesn't lock table for extended periods
- [ ] **Concurrent Safe**: Migration uses `CONCURRENTLY` for index creation if needed (not critical for F025)

**Questions to Ask**:
- How long will this migration take on a table with 100,000 episodes?
- Does the migration block other operations during execution?

### 3.3 Storage Impact
- [ ] **Minimal Storage**: Two new columns add ~9 bytes per row (BOOLEAN + TIMESTAMP)
- [ ] **Index Size Acceptable**: Partial indexes are smaller than full table indexes

---

## 4. Code Quality & Best Practices (15 points)

### 4.1 Code Style
- [ ] **PEP 8 Compliance**: Python code follows PEP 8 style guidelines
- [ ] **Consistent Naming**: Uses snake_case for columns, classes follow PascalCase
- [ ] **Clear Comments**: Migration has docstring explaining purpose
- [ ] **Type Hints**: SQLAlchemy model uses proper type hints

### 4.2 SQLAlchemy Model
- [ ] **Model Fields Match Schema**: Model exactly matches database columns
- [ ] **Relationships Intact**: No breaking changes to existing relationships
- [ ] **Constraints in Model**: Check constraint defined in `__table_args__`
- [ ] **Server Defaults**: Uses `server_default` for `is_public` field

**Example**:
```python
# GOOD
is_public = Column(Boolean, nullable=False, default=False, server_default="false")

# BAD (missing server_default)
is_public = Column(Boolean, nullable=False, default=False)
```

### 4.3 Pydantic Schemas
- [ ] **Types Match Database**: `is_public: bool`, `published_at: Optional[datetime]`
- [ ] **New Response Schema**: `EpisodePublishResponse` schema created
- [ ] **from_attributes Configured**: `Config.from_attributes = True` for Pydantic V2
- [ ] **No Breaking Changes**: Existing schemas still work

---

## 5. Testing & Validation (10 points)

### 5.1 Migration Testing
- [ ] **Upgrade Tested**: `alembic upgrade head` succeeds
- [ ] **Downgrade Tested**: `alembic downgrade -1` succeeds and removes columns
- [ ] **Constraint Validated**: Check constraint prevents invalid states (tested with INSERT)
- [ ] **Indexes Created**: Both partial indexes exist after upgrade

### 5.2 Data Integrity
- [ ] **Existing Data Safe**: Migration doesn't break existing episodes
- [ ] **Default Values Applied**: All existing episodes have `is_public = false`
- [ ] **No Orphaned Data**: No foreign key violations after migration

---

## 6. Documentation Review (10 points)

### 6.1 Database Documentation
- [ ] **db_datamodel.md Updated**: Episodes table section includes new fields
- [ ] **Field Descriptions Clear**: Each field has clear description of purpose
- [ ] **Constraints Documented**: Check constraint and indexes documented
- [ ] **F025 Markers Added**: Changes marked with **[F025]** annotation
- [ ] **Table Count Correct**: Header still shows 18 tables (no new tables added)

### 6.2 Migration Documentation
- [ ] **Docstring Exists**: Migration file has clear docstring
- [ ] **Revision IDs Correct**: `revision` and `down_revision` IDs match Alembic state
- [ ] **Date Correct**: Migration date matches when it was created

---

## Code Review Checklist

Use this checklist during your review:

```markdown
## F025 Database Code Review

**Reviewer**: [Your Name]
**Date**: [Review Date]
**Branch**: feature/f025-database-publishing-fields

### 1. Architecture & Design Quality (30 points)
- [ ] Schema design is sound and follows best practices
- [ ] Indexes are appropriate for expected query patterns
- [ ] Migration can be safely upgraded and downgraded
- **Score**: __/30
- **Comments**:

### 2. Security Review (20 points)
- [ ] No SQL injection vulnerabilities
- [ ] Privacy by default (is_public = false)
- [ ] No accidental data exposure risks
- **Score**: __/20
- **Comments**:

### 3. Performance Review (15 points)
- [ ] Indexes support common queries efficiently
- [ ] Migration completes in acceptable time
- [ ] No performance regressions for existing queries
- **Score**: __/15
- **Comments**:

### 4. Code Quality & Best Practices (15 points)
- [ ] Code follows PEP 8 and project conventions
- [ ] SQLAlchemy model matches database schema
- [ ] Pydantic schemas have correct types
- **Score**: __/15
- **Comments**:

### 5. Testing & Validation (10 points)
- [ ] Migration upgrade/downgrade tested
- [ ] Check constraint validated
- [ ] Existing data remains intact
- **Score**: __/10
- **Comments**:

### 6. Documentation Review (10 points)
- [ ] docs/db_datamodel.md updated correctly
- [ ] Migration has clear docstring
- [ ] All changes marked with [F025]
- **Score**: __/10
- **Comments**:

---

### Overall Assessment

**Total Score**: __/100

**Recommendation**:
- [ ] ✅ **APPROVE**: Ready to merge (score ≥ 90, no critical issues)
- [ ] ⚠️ **APPROVE WITH MINOR CHANGES**: Merge after addressing comments (score 80-89, no critical issues)
- [ ] ❌ **REQUEST CHANGES**: Must fix issues before merge (score < 80 or critical issues found)
- [ ] 🚫 **REJECT**: Major architectural problems, start over (score < 60)

**Critical Issues** (must fix before merge):
1. [Issue description]
2. [Issue description]

**Non-Critical Issues** (should fix but not blocking):
1. [Issue description]
2. [Issue description]

**Suggestions** (nice-to-have improvements):
1. [Suggestion]
2. [Suggestion]

---

**Next Steps**:
- If APPROVED: Proceed to backend implementation
- If CHANGES REQUESTED: Use `F025-Database-Code-Fix-Prompt.md` to address issues
```

---

## Common Issues and How to Identify Them

### Issue 1: Check Constraint Too Restrictive

**Symptom**: Constraint prevents valid states.

**How to Test**:
```sql
-- This should SUCCEED but might fail if constraint is wrong
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test', 'completed', true, NULL);
```

**Fix**: Modify constraint to allow `is_public = true AND published_at IS NULL`.

### Issue 2: Missing Index for Common Query

**Symptom**: Public episode queries are slow.

**How to Test**:
```sql
EXPLAIN ANALYZE
SELECT * FROM episodes WHERE is_public = true ORDER BY published_at DESC LIMIT 50;
-- Should show "Index Scan" not "Seq Scan"
```

**Fix**: Verify index `idx_episodes_is_public_published_at` exists and is being used.

### Issue 3: SQLAlchemy Model Out of Sync

**Symptom**: Python code throws attribute errors.

**How to Test**:
```python
from backend.app.models.episode import Episode
print(Episode.__table__.columns.keys())
# Should include 'is_public' and 'published_at'
```

**Fix**: Update `Episode` model to match database schema exactly.

### Issue 4: Pydantic Schema Type Mismatch

**Symptom**: Validation errors when serializing episodes.

**How to Test**:
```python
from backend.app.schemas.episode import EpisodeResponse
schema = EpisodeResponse(
    episode_id=1,
    podcast_id=1,
    title="Test",
    status="completed",
    is_public=True,  # Should be bool, not string
    published_at="2025-11-20T14:30:00Z"  # Should be datetime
)
```

**Fix**: Ensure types match: `is_public: bool`, `published_at: Optional[datetime]`.

### Issue 5: Migration Downgrade Incomplete

**Symptom**: After downgrade, indexes or constraints remain.

**How to Test**:
```bash
alembic downgrade -1
# Check if indexes still exist
docker compose exec postgres psql -U podforger -d podforger -c "\\d episodes"
```

**Fix**: Add missing `op.drop_index()` and `op.drop_constraint()` calls in `downgrade()`.

---

## Performance Testing Commands

Run these to verify performance is acceptable:

```bash
# 1. Check index usage
docker compose exec postgres psql -U podforger -d podforger -c "
EXPLAIN ANALYZE
SELECT * FROM episodes
WHERE is_public = true
ORDER BY published_at DESC
LIMIT 50;
"

# 2. Check index size
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT
    indexname,
    pg_size_pretty(pg_relation_size(schemaname||'.'||indexname)) as size
FROM pg_indexes
WHERE tablename = 'episodes'
  AND indexname IN ('idx_episodes_is_public_published_at', 'idx_episodes_podcast_public');
"

# 3. Check constraint overhead
docker compose exec postgres psql -U podforger -d podforger -c "
EXPLAIN ANALYZE
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test', 'completed', true, CURRENT_TIMESTAMP);
"
# Should be <1ms
```

---

## Review Report Template

After completing your review, create a summary report:

```markdown
# F025 Database Code Review Report

**Date**: 2025-11-20
**Reviewer**: [Your Name]
**Branch**: feature/f025-database-publishing-fields
**Files Reviewed**:
- backend/alembic/versions/2025_11_20_*_add_episode_publishing_fields_for_f025.py
- backend/app/models/episode.py
- backend/app/schemas/episode.py
- docs/db_datamodel.md

## Summary

[2-3 sentence overview of implementation quality]

## Score Breakdown

| Category | Score | Max | Notes |
|----------|-------|-----|-------|
| Architecture & Design | __/30 | 30 | [Comments] |
| Security | __/20 | 20 | [Comments] |
| Performance | __/15 | 15 | [Comments] |
| Code Quality | __/15 | 15 | [Comments] |
| Testing | __/10 | 10 | [Comments] |
| Documentation | __/10 | 10 | [Comments] |
| **TOTAL** | **__/100** | **100** | |

## Critical Issues (Must Fix)

1. **[Issue Title]**
   - **Severity**: Critical
   - **Location**: [File:Line]
   - **Problem**: [Description]
   - **Fix**: [Required action]

## Non-Critical Issues (Should Fix)

1. **[Issue Title]**
   - **Severity**: Minor
   - **Location**: [File:Line]
   - **Problem**: [Description]
   - **Suggestion**: [Recommended fix]

## Recommendations

1. [Recommendation]
2. [Recommendation]

## Approval Status

- [ ] ✅ **APPROVED** - Ready to merge
- [ ] ⚠️ **APPROVED WITH CHANGES** - Fix minor issues
- [ ] ❌ **CHANGES REQUIRED** - Must address critical issues
- [ ] 🚫 **REJECTED** - Major problems, start over

## Next Steps

[What should happen next based on approval status]
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 1-2 hours
