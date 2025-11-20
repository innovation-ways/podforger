# F025 Database Implementation Prompt

**Feature**: Public/Private Episode Publishing Control
**Module**: Database
**Phase**: Implementation (TDD Red-Green-Refactor)
**Related Docs**: `DD-F025-Database.md`, `DD-F025-Overview.md`

---

## Instructions for AI Agent

You are a database implementation specialist working on F025: Public/Private Episode Publishing Control for PodForger. Your task is to implement the database schema changes specified in `DD-F025-Database.md`.

### Your Mission

Implement the database migration to add `is_public` and `published_at` fields to the `episodes` table, following Test-Driven Development (TDD) principles.

### Prerequisites

1. Read the following documents thoroughly:
   - `docs/design/DD-F025-Database.md` (database design specification)
   - `docs/design/DD-F025-Overview.md` (feature overview)
   - `docs/db_datamodel.md` (current database schema)
   - `docs/AI_DEVELOPMENT_GUIDELINE.md` (TDD requirements)

2. Verify your environment:
   ```bash
   # Ensure database is running
   docker compose ps postgres

   # Check current migration state
   cd backend
   alembic current

   # Verify you're on the main branch
   git branch
   ```

### Implementation Steps (TDD Red-Green-Refactor)

#### Step 1: 🔴 RED - Create Migration File

Create a new Alembic migration file:

```bash
cd backend
alembic revision -m "add_episode_publishing_fields_for_f025"
```

This will create a file like:
`backend/alembic/versions/2025_11_20_XXXX_add_episode_publishing_fields_for_f025.py`

#### Step 2: 🔴 RED - Write Migration Code

Edit the newly created migration file and implement according to `DD-F025-Database.md` Section 3.1:

**Key Requirements**:
- Add `is_public BOOLEAN NOT NULL DEFAULT false` column
- Add `published_at TIMESTAMP NULL` column
- Add check constraint: `check_published_at_requires_public`
- Add partial index: `idx_episodes_is_public_published_at`
- Add partial index: `idx_episodes_podcast_public`

**Reference**: Copy implementation from `DD-F025-Database.md`, Section 3.1 "Alembic Migration File"

#### Step 3: 🟢 GREEN - Test Migration Upgrade

Run the migration:

```bash
# Apply migration
alembic upgrade head

# Verify migration applied
alembic current

# Check new columns exist
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'episodes'
  AND column_name IN ('is_public', 'published_at');
"

# Expected output:
#  column_name  |            data_type             | is_nullable | column_default
# --------------+----------------------------------+-------------+----------------
#  is_public    | boolean                          | NO          | false
#  published_at | timestamp without time zone      | YES         | NULL

# Verify indexes created
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'episodes'
  AND indexname IN ('idx_episodes_is_public_published_at', 'idx_episodes_podcast_public');
"
```

**Expected Result**: Migration succeeds, columns and indexes are created correctly.

#### Step 4: 🟢 GREEN - Test Migration Downgrade

Test the rollback:

```bash
# Downgrade migration
alembic downgrade -1

# Verify columns removed
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT column_name
FROM information_schema.columns
WHERE table_name = 'episodes'
  AND column_name IN ('is_public', 'published_at');
"

# Expected output: 0 rows (columns removed)

# Re-apply migration
alembic upgrade head
```

**Expected Result**: Downgrade succeeds, columns are removed. Re-upgrade succeeds, columns are re-created.

#### Step 5: 🟢 GREEN - Test Check Constraint

Verify the check constraint works:

```bash
# Test 1: Try to set published_at without is_public (should FAIL)
docker compose exec postgres psql -U podforger -d podforger -c "
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test Episode 1', 'completed', false, CURRENT_TIMESTAMP);
"

# Expected: ERROR: new row violates check constraint "check_published_at_requires_public"

# Test 2: Set is_public = true without published_at (should SUCCEED)
docker compose exec postgres psql -U podforger -d podforger -c "
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test Episode 2', 'completed', true, NULL);
"

# Expected: INSERT 0 1 (success)

# Test 3: Set is_public = true WITH published_at (should SUCCEED)
docker compose exec postgres psql -U podforger -d podforger -c "
INSERT INTO episodes (podcast_id, title, status, is_public, published_at)
VALUES (1, 'Test Episode 3', 'completed', true, CURRENT_TIMESTAMP);
"

# Expected: INSERT 0 1 (success)

# Clean up test data
docker compose exec postgres psql -U podforger -d podforger -c "
DELETE FROM episodes WHERE title LIKE 'Test Episode%';
"
```

**Expected Result**: Constraint validation works correctly (Test 1 fails, Tests 2 and 3 succeed).

#### Step 6: 🟢 GREEN - Update SQLAlchemy Model

Edit `backend/app/models/episode.py` and add the new fields according to `DD-F025-Database.md` Section 7.1:

```python
# Add new columns
is_public = Column(Boolean, nullable=False, default=False, server_default="false")
published_at = Column(TIMESTAMP, nullable=True, default=None)

# Add check constraint to __table_args__
CheckConstraint(
    "(is_public = false AND published_at IS NULL) OR (is_public = true)",
    name="check_published_at_requires_public"
),
```

#### Step 7: 🟢 GREEN - Update Pydantic Schemas

Edit `backend/app/schemas/episode.py` and add the new fields according to `DD-F025-Database.md` Section 7.2:

**EpisodeResponse**:
```python
is_public: bool
published_at: Optional[datetime] = None
```

**EpisodePublishResponse** (NEW schema):
```python
class EpisodePublishResponse(BaseModel):
    episode_id: int
    is_public: bool
    published_at: Optional[datetime] = None
    message: str

    class Config:
        from_attributes = True
```

#### Step 8: 🔵 REFACTOR - Update Documentation

Update `docs/db_datamodel.md` according to `DD-F025-Database.md` Section 8:

**Update Episodes Table Section**:
- Add `is_public` field description
- Add `published_at` field description
- Add constraints documentation
- Add new indexes documentation
- Mark changes with **[F025]** annotation

**Update Document Header**:
```markdown
**Last Updated**: 2025-11-20
**Version**: 2.1
**Total Tables**: 18 (unchanged, F025 adds columns only)
```

#### Step 9: 🧪 Verify Everything

Run final verification:

```bash
# 1. Verify migration state
alembic current

# 2. Verify database schema
docker compose exec postgres psql -U podforger -d podforger -c "\\d episodes"

# 3. Verify Python model imports
cd backend
python -c "from app.models.episode import Episode; print(Episode.__table__.columns.keys())"
# Should include 'is_public' and 'published_at'

# 4. Verify Pydantic schema
python -c "from app.schemas.episode import EpisodeResponse, EpisodePublishResponse; print(EpisodeResponse.__fields__.keys())"
# Should include 'is_public' and 'published_at'
```

---

## Acceptance Criteria

✅ **Migration Created**: Alembic migration file exists in `backend/alembic/versions/`
✅ **Columns Added**: `is_public` (BOOLEAN NOT NULL DEFAULT false) and `published_at` (TIMESTAMP NULL) exist in `episodes` table
✅ **Check Constraint**: `check_published_at_requires_public` constraint prevents invalid states
✅ **Indexes Created**: `idx_episodes_is_public_published_at` and `idx_episodes_podcast_public` partial indexes exist
✅ **Migration Upgrade**: `alembic upgrade head` succeeds without errors
✅ **Migration Downgrade**: `alembic downgrade -1` successfully removes columns and indexes
✅ **Constraint Validation**: Check constraint correctly prevents `published_at` without `is_public = true`
✅ **SQLAlchemy Model**: `Episode` model updated with new fields and constraint
✅ **Pydantic Schemas**: `EpisodeResponse` and `EpisodePublishResponse` schemas updated
✅ **Documentation**: `docs/db_datamodel.md` updated with new fields and indexes
✅ **No Breaking Changes**: Existing episodes default to `is_public = false`, `published_at = NULL`

---

## Deliverables

Submit the following files:

1. **Migration File**: `backend/alembic/versions/2025_11_20_XXXX_add_episode_publishing_fields_for_f025.py`
2. **Updated Model**: `backend/app/models/episode.py`
3. **Updated Schemas**: `backend/app/schemas/episode.py`
4. **Updated Documentation**: `docs/db_datamodel.md`

---

## Common Issues and Solutions

### Issue 1: Migration Fails with "column already exists"

**Cause**: Migration was partially applied before.

**Solution**:
```bash
# Check current state
alembic current

# If needed, manually drop columns
docker compose exec postgres psql -U podforger -d podforger -c "
ALTER TABLE episodes DROP COLUMN IF EXISTS is_public;
ALTER TABLE episodes DROP COLUMN IF EXISTS published_at;
"

# Re-run migration
alembic downgrade base
alembic upgrade head
```

### Issue 2: Check Constraint Violation on Existing Data

**Cause**: Existing episodes have inconsistent data.

**Solution**:
```bash
# Clean up before migration
docker compose exec postgres psql -U podforger -d podforger -c "
UPDATE episodes SET published_at = NULL WHERE is_public = false;
"
```

### Issue 3: Index Creation Fails

**Cause**: Index name conflict or insufficient permissions.

**Solution**:
```bash
# Drop existing indexes
docker compose exec postgres psql -U podforger -d podforger -c "
DROP INDEX IF EXISTS idx_episodes_is_public_published_at;
DROP INDEX IF EXISTS idx_episodes_podcast_public;
"

# Re-run migration
alembic downgrade -1
alembic upgrade head
```

---

## Quality Checklist

Before marking this task as complete, verify:

- [ ] Migration file follows Alembic naming conventions
- [ ] Both `upgrade()` and `downgrade()` functions implemented
- [ ] Check constraint prevents invalid states (tested)
- [ ] Partial indexes use `WHERE` clause correctly
- [ ] SQLAlchemy model matches database schema exactly
- [ ] Pydantic schemas have correct types and defaults
- [ ] Documentation updated with [F025] markers
- [ ] No existing episodes are broken (default values applied)
- [ ] Git commit message follows project conventions
- [ ] All verification steps pass

---

## Git Workflow

```bash
# Create feature branch
git checkout -b feature/f025-database-publishing-fields

# Stage changes
git add backend/alembic/versions/2025_11_20_*_add_episode_publishing_fields_for_f025.py
git add backend/app/models/episode.py
git add backend/app/schemas/episode.py
git add docs/db_datamodel.md

# Commit with descriptive message
git commit -m "feat(db): Add is_public and published_at fields to episodes table for F025

- Add Alembic migration with is_public (BOOLEAN) and published_at (TIMESTAMP) columns
- Add check constraint to ensure published_at only set when is_public = true
- Add partial indexes for efficient public episode queries
- Update Episode SQLAlchemy model with new fields and constraint
- Update EpisodeResponse and EpisodePublishResponse Pydantic schemas
- Update docs/db_datamodel.md with new fields and indexes

Related: F025 Public/Private Episode Publishing Control
Migration tested: upgrade ✓, downgrade ✓, constraint validation ✓"

# Push to remote
git push origin feature/f025-database-publishing-fields
```

---

## Next Steps

After completing this database implementation:

1. **Code Review**: Submit for code review using `F025-Database-Code-Review-Prompt.md`
2. **Backend Implementation**: Proceed to `F025-Backend-Implementation-Prompt.md`
3. **Integration Testing**: Verify backend can use new database fields

---

**Prompt Version**: 1.0
**Last Updated**: 2025-11-20
**Estimated Time**: 1-2 hours
