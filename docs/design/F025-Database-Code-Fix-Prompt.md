# F025 Database Code Fix Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Database
**Phase**: Code Fix (Post-Review)
**Related Docs**: `DD-F025-Database.md`, `F025-Database-Code-Review-Prompt.md`

---

## Instructions for AI Agent

You are fixing issues identified during the code review of F025 database implementation. You have received a code review report with specific issues to address.

### Your Mission

Fix all issues identified in the code review report while maintaining the integrity of the implementation and following TDD principles.

### Prerequisites

1. **Review the Code Review Report**: Read the review report thoroughly to understand all issues
2. **Understand Issue Priority**:
   - **Critical Issues**: Must fix (blocking merge)
   - **Non-Critical Issues**: Should fix (improve quality)
   - **Suggestions**: Nice-to-have (optional)

3. **Verify Current State**:
   ```bash
   # Check current branch
   git branch

   # Check migration status
   cd backend
   alembic current

   # Verify database state
   docker compose exec postgres psql -U podforger -d podforger -c "\d episodes"
   ```

---

## Common Issues and Fixes

### Issue 1: Check Constraint Too Restrictive or Too Permissive

**Problem**: Constraint doesn't allow valid states OR allows invalid states.

**Symptoms**:
- Valid INSERT statements fail with constraint violation
- Invalid INSERT statements succeed when they shouldn't

**Correct Constraint Logic**:
```python
# CORRECT: Allows all valid states, prevents all invalid states
CheckConstraint(
    "(is_public = false AND published_at IS NULL) OR (is_public = true)",
    name="check_published_at_requires_public"
)

# Valid states:
# 1. is_public = false, published_at = NULL  ✓
# 2. is_public = true, published_at = NULL   ✓
# 3. is_public = true, published_at = <date> ✓

# Invalid state:
# 4. is_public = false, published_at = <date> ✗
```

**Fix Steps**:
```bash
# 1. Rollback migration
alembic downgrade -1

# 2. Edit migration file, update constraint logic
# File: backend/alembic/versions/2025_11_20_*_add_episode_publishing_fields_for_f025.py

# 3. Test constraint manually before re-applying
docker compose exec postgres psql -U podforger -d podforger -c "
-- Test the constraint logic
SELECT
    CASE
        WHEN (false = false AND NULL IS NULL) THEN 'Valid: private, no date'
        ELSE 'Invalid'
    END AS test1,
    CASE
        WHEN (true = true) THEN 'Valid: public, no date'
        ELSE 'Invalid'
    END AS test2,
    CASE
        WHEN (true = true) THEN 'Valid: public, with date'
        ELSE 'Invalid'
    END AS test3,
    CASE
        WHEN (false = false AND CURRENT_TIMESTAMP IS NULL) OR (false = true) THEN 'Invalid'
        ELSE 'Valid: private with date blocked'
    END AS test4;
"

# 4. Re-apply migration
alembic upgrade head

# 5. Verify constraint works
# (Run test cases from F025-Database-Implementation-Prompt.md Step 5)
```

---

### Issue 2: Missing or Incorrect Index

**Problem**: Index not created, wrong columns, or missing partial WHERE clause.

**Symptoms**:
- `EXPLAIN ANALYZE` shows "Seq Scan" instead of "Index Scan"
- Index exists but isn't being used
- Query performance is slow

**Correct Index Definitions**:
```python
# Index 1: Public episodes ordered by published date
op.create_index(
    'idx_episodes_is_public_published_at',
    'episodes',
    ['is_public', sa.text('published_at DESC')],
    unique=False,
    postgresql_where=sa.text('is_public = true')  # Critical: partial index
)

# Index 2: Podcast's public episodes
op.create_index(
    'idx_episodes_podcast_public',
    'episodes',
    ['podcast_id', 'is_public', sa.text('published_at DESC')],
    unique=False,
    postgresql_where=sa.text('is_public = true')  # Critical: partial index
)
```

**Fix Steps**:
```bash
# 1. Check if indexes exist
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'episodes'
  AND indexname LIKE 'idx_episodes_%public%';
"

# 2. If wrong, drop and recreate
alembic downgrade -1

# 3. Edit migration file with correct index definitions

# 4. Re-apply migration
alembic upgrade head

# 5. Verify index is used
docker compose exec postgres psql -U podforger -d podforger -c "
EXPLAIN ANALYZE
SELECT * FROM episodes
WHERE is_public = true
ORDER BY published_at DESC
LIMIT 50;
"
# Should show: Index Scan using idx_episodes_is_public_published_at
```

---

### Issue 3: SQLAlchemy Model Doesn't Match Schema

**Problem**: Python model fields don't match database columns exactly.

**Symptoms**:
- AttributeError when accessing `episode.is_public` or `episode.published_at`
- Type errors in application code
- Model tests fail

**Correct Model Definition**:
```python
# File: backend/app/models/episode.py

from sqlalchemy import Boolean, Column, TIMESTAMP, CheckConstraint

class Episode(Base):
    __tablename__ = "episodes"

    # ... existing columns ...

    # NEW fields (must match database exactly)
    is_public = Column(
        Boolean,
        nullable=False,           # NOT NULL in DB
        default=False,            # Python default
        server_default="false"    # Database default (CRITICAL)
    )

    published_at = Column(
        TIMESTAMP,
        nullable=True,            # NULL in DB
        default=None              # Python default
    )

    # ... existing relationships ...

    __table_args__ = (
        # ... existing constraints ...
        CheckConstraint(
            "(is_public = false AND published_at IS NULL) OR (is_public = true)",
            name="check_published_at_requires_public"
        ),
    )
```

**Common Mistakes**:
```python
# WRONG: Missing server_default
is_public = Column(Boolean, nullable=False, default=False)
# Problem: Database won't have default value

# WRONG: Wrong type
is_public = Column(Integer, nullable=False, default=0)
# Problem: Should be Boolean, not Integer

# WRONG: Wrong nullable setting
published_at = Column(TIMESTAMP, nullable=False)
# Problem: Should be nullable=True
```

**Fix Steps**:
```bash
# 1. Edit backend/app/models/episode.py

# 2. Test model can be imported
cd backend
python -c "from app.models.episode import Episode; print(Episode.__table__.columns.keys())"
# Should include 'is_public' and 'published_at'

# 3. Test model fields have correct types
python -c "
from app.models.episode import Episode
print(f'is_public type: {Episode.is_public.type}')
print(f'is_public nullable: {Episode.is_public.nullable}')
print(f'published_at nullable: {Episode.published_at.nullable}')
"
# Expected:
#   is_public type: BOOLEAN
#   is_public nullable: False
#   published_at nullable: True
```

---

### Issue 4: Pydantic Schema Type Mismatch

**Problem**: Pydantic schema fields have wrong types or missing fields.

**Symptoms**:
- Validation errors when serializing episodes
- Type errors in API responses
- Tests fail with validation errors

**Correct Schema Definitions**:
```python
# File: backend/app/schemas/episode.py

from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class EpisodeResponse(BaseModel):
    """Schema for episode responses."""
    episode_id: int
    podcast_id: int
    title: str
    description: Optional[str] = None
    status: str
    audio_url: Optional[str] = None
    audio_duration: Optional[int] = None
    scheduled_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    is_active: bool

    # NEW fields for F025
    is_public: bool                      # NOT optional
    published_at: Optional[datetime] = None  # Optional

    class Config:
        from_attributes = True  # Pydantic V2

# NEW schema for publish/unpublish responses
class EpisodePublishResponse(BaseModel):
    """Schema for publish/unpublish responses."""
    episode_id: int
    is_public: bool
    published_at: Optional[datetime] = None
    message: str

    class Config:
        from_attributes = True
```

**Common Mistakes**:
```python
# WRONG: is_public is Optional
is_public: Optional[bool] = None
# Problem: is_public is NOT NULL in database, should not be optional

# WRONG: published_at is not Optional
published_at: datetime
# Problem: published_at can be NULL in database, must be Optional

# WRONG: Wrong Config for Pydantic V2
class Config:
    orm_mode = True  # This is Pydantic V1
# Fix: Use from_attributes = True for Pydantic V2
```

**Fix Steps**:
```bash
# 1. Edit backend/app/schemas/episode.py

# 2. Test schema can be imported
cd backend
python -c "from app.schemas.episode import EpisodeResponse, EpisodePublishResponse; print('OK')"

# 3. Test schema validation
python -c "
from app.schemas.episode import EpisodeResponse
from datetime import datetime

# Test valid data
episode = EpisodeResponse(
    episode_id=1,
    podcast_id=1,
    title='Test',
    status='completed',
    created_at=datetime.utcnow(),
    updated_at=datetime.utcnow(),
    is_active=True,
    is_public=True,
    published_at=datetime.utcnow()
)
print('Valid episode created:', episode.episode_id)

# Test with None published_at (should work)
episode2 = EpisodeResponse(
    episode_id=2,
    podcast_id=1,
    title='Test 2',
    status='completed',
    created_at=datetime.utcnow(),
    updated_at=datetime.utcnow(),
    is_active=True,
    is_public=False,
    published_at=None  # Should be allowed
)
print('Valid episode with None published_at:', episode2.episode_id)
"
```

---

### Issue 5: Documentation Not Updated or Incorrect

**Problem**: `docs/db_datamodel.md` not updated or has wrong information.

**Symptoms**:
- Documentation doesn't mention new fields
- Field descriptions are inaccurate
- Table count is wrong
- Missing [F025] markers

**Correct Documentation Format**:
```markdown
# docs/db_datamodel.md

**Last Updated**: 2025-11-20
**Version**: 2.1
**Total Tables**: 18 (unchanged, F025 adds columns only)

## Tables

### Episodes Table

**Purpose**: Stores podcast episodes with generation status and publishing control.

**Columns**:
- **episode_id** (PK, SERIAL): Unique identifier
- **podcast_id** (FK, INTEGER): Links to podcasts table
- **title** (VARCHAR(200)): Episode title
- **description** (TEXT): Episode description
- **status** (VARCHAR(20)): Episode generation status
- **audio_url** (TEXT): S3/storage URL for generated audio file
- **audio_duration** (INTEGER): Duration in seconds
- **scheduled_date** (DATE): When to publish the episode
- **created_at** (TIMESTAMP): When episode was created
- **updated_at** (TIMESTAMP): Last modification time
- **is_active** (BOOLEAN): Soft delete flag
- **is_public** (BOOLEAN, NOT NULL, DEFAULT false): Controls episode visibility. `true` = publicly accessible by all authenticated users, `false` = only owner can access. **Added in F025**.
- **published_at** (TIMESTAMP, NULL): Timestamp when episode was first published publicly. Set when `is_public` changes from `false` to `true`, reset to `NULL` when unpublished. **Added in F025**.

**Constraints**:
- CHECK: `status` must be one of the valid episode states
- CHECK: `published_at` can only be set when `is_public = true` **[F025]**

**Indexes**:
- `idx_episodes_podcast_id` ON (podcast_id)
- `idx_episodes_status` ON (status)
- `idx_episodes_scheduled_date` ON (scheduled_date)
- `idx_episodes_is_public_published_at` ON (is_public, published_at DESC) WHERE is_public = true **[F025]**
- `idx_episodes_podcast_public` ON (podcast_id, is_public, published_at DESC) WHERE is_public = true **[F025]**

**Relationships**:
- belongs_to: podcasts (via podcast_id)
- has_many: segments
- has_many: topics
- many_to_many: articles (via episode_articles)
```

**Fix Steps**:
```bash
# 1. Edit docs/db_datamodel.md

# 2. Verify all fields documented
# - is_public with full description
# - published_at with full description
# - Both constraints listed
# - Both new indexes listed with [F025] markers

# 3. Verify table count is correct (18, not 19)

# 4. Add [F025] markers to all new content

# 5. Update "Last Updated" date and version
```

---

### Issue 6: Migration Downgrade Incomplete

**Problem**: Downgrade doesn't fully reverse upgrade changes.

**Symptoms**:
- After downgrade, columns/indexes/constraints still exist
- `alembic downgrade -1` fails with errors
- Database state is inconsistent after downgrade

**Correct Downgrade Implementation**:
```python
def downgrade() -> None:
    """Remove is_public and published_at columns from episodes table."""

    # CRITICAL: Order matters! Drop dependencies first

    # Step 1: Drop indexes (depend on columns)
    op.drop_index(
        'idx_episodes_podcast_public',
        table_name='episodes',
        postgresql_where=sa.text('is_public = true')
    )
    op.drop_index(
        'idx_episodes_is_public_published_at',
        table_name='episodes',
        postgresql_where=sa.text('is_public = true')
    )

    # Step 2: Drop check constraint (depends on columns)
    op.drop_constraint(
        'check_published_at_requires_public',
        'episodes',
        type_='check'
    )

    # Step 3: Drop columns (must be last)
    op.drop_column('episodes', 'published_at')
    op.drop_column('episodes', 'is_public')
```

**Common Mistakes**:
```python
# WRONG: Wrong order (drops columns before constraints)
def downgrade() -> None:
    op.drop_column('episodes', 'is_public')
    op.drop_column('episodes', 'published_at')
    op.drop_constraint(...)  # FAILS: constraint already gone with column
    op.drop_index(...)       # FAILS: index already gone with column

# WRONG: Missing postgresql_where parameter
op.drop_index('idx_episodes_is_public_published_at', table_name='episodes')
# Should include: postgresql_where=sa.text('is_public = true')
```

**Fix Steps**:
```bash
# 1. Edit migration file, fix downgrade() function order

# 2. Test downgrade
alembic downgrade -1

# 3. Verify everything removed
docker compose exec postgres psql -U podforger -d podforger -c "
-- Check columns removed
SELECT column_name FROM information_schema.columns
WHERE table_name = 'episodes' AND column_name IN ('is_public', 'published_at');
-- Expected: 0 rows

-- Check indexes removed
SELECT indexname FROM pg_indexes
WHERE tablename = 'episodes' AND indexname LIKE '%public%';
-- Expected: 0 rows

-- Check constraints removed
SELECT conname FROM pg_constraint
WHERE conname = 'check_published_at_requires_public';
-- Expected: 0 rows
"

# 4. Re-apply migration
alembic upgrade head
```

---

## Fix Verification Checklist

After fixing all issues, verify:

```bash
# 1. Migration upgrade works
alembic downgrade base
alembic upgrade head
echo "✓ Migration upgrade successful"

# 2. Migration downgrade works
alembic downgrade -1
alembic upgrade head
echo "✓ Migration downgrade successful"

# 3. Columns exist with correct types
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'episodes' AND column_name IN ('is_public', 'published_at');
"
# Expected:
#   is_public | boolean | NO | false
#   published_at | timestamp without time zone | YES | NULL

# 4. Constraint works correctly
docker compose exec postgres psql -U podforger -d podforger -c "
-- Should FAIL
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test Fail', 'completed', false, CURRENT_TIMESTAMP);
"
# Expected: ERROR: check constraint violation

docker compose exec postgres psql -U podforger -d podforger -c "
-- Should SUCCEED
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test Success', 'completed', true, CURRENT_TIMESTAMP);
DELETE FROM episodes WHERE title IN ('Test Fail', 'Test Success');
"
# Expected: INSERT 0 1

# 5. Indexes exist and are used
docker compose exec postgres psql -U podforger -d podforger -c "
EXPLAIN ANALYZE
SELECT * FROM episodes WHERE is_public = true ORDER BY published_at DESC LIMIT 50;
"
# Expected: "Index Scan using idx_episodes_is_public_published_at"

# 6. SQLAlchemy model works
cd backend
python -c "from app.models.episode import Episode; print('✓ Model imports successfully')"

# 7. Pydantic schemas work
python -c "from app.schemas.episode import EpisodeResponse, EpisodePublishResponse; print('✓ Schemas import successfully')"

# 8. Documentation updated
grep -A 20 "### Episodes Table" docs/db_datamodel.md | grep -E "(is_public|published_at)"
# Expected: Both fields documented with [F025] markers
```

---

## Git Workflow After Fixes

```bash
# 1. Stage all fixes
git add backend/alembic/versions/2025_11_20_*_add_episode_publishing_fields_for_f025.py
git add backend/app/models/episode.py
git add backend/app/schemas/episode.py
git add docs/db_datamodel.md

# 2. Commit fixes
git commit -m "fix(db): Address code review issues for F025 database implementation

Fixes applied based on code review feedback:
- [Issue 1]: Fixed check constraint to allow all valid states
- [Issue 2]: Corrected partial index definitions with WHERE clause
- [Issue 3]: Updated SQLAlchemy model with server_default
- [Issue 4]: Fixed Pydantic schemas to use Optional correctly
- [Issue 5]: Updated documentation with field descriptions
- [Issue 6]: Fixed downgrade order to drop dependencies first

All verification tests pass:
✓ Migration upgrade/downgrade works
✓ Constraint validation correct
✓ Indexes created and used
✓ Models and schemas import successfully
✓ Documentation complete

Related: F025 Public/Private Episode Publishing Control"

# 3. Push changes
git push origin feature/f025-database-publishing-fields

# 4. Request re-review
# Comment on PR: "Addressed all code review issues. Ready for re-review."
```

---

## Re-Review Request Template

After fixing issues, request re-review with this template:

```markdown
## Code Review Issues - Fixed ✓

I've addressed all issues from the code review. Here's a summary of changes:

### Critical Issues Fixed

1. **[Issue 1 Title]**
   - **Problem**: [Description]
   - **Fix Applied**: [What you changed]
   - **Verification**: [How you tested it]

2. **[Issue 2 Title]**
   - **Problem**: [Description]
   - **Fix Applied**: [What you changed]
   - **Verification**: [How you tested it]

### Non-Critical Issues Fixed

1. **[Issue Title]**
   - **Fix Applied**: [What you changed]

### Verification Results

All tests pass:
- ✅ Migration upgrade/downgrade: Successful
- ✅ Constraint validation: Correct (invalid states blocked, valid states allowed)
- ✅ Index usage: Confirmed via EXPLAIN ANALYZE
- ✅ Model/schema imports: No errors
- ✅ Documentation: Complete with [F025] markers

### Ready for Re-Review

Please re-review the implementation. All code review issues have been addressed.
```

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 30 minutes - 2 hours (depending on number of issues)
