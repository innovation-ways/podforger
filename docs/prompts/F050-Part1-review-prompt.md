# Code Review Prompt: F050-Part1 - Database Schema & Backend Models

**Feature ID**: F050-Part1
**Design Document**: `docs/design/F050-Part1-Database-Schema.md`
**Implementation Prompt**: `docs/prompts/F050-Part1-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with performing a comprehensive code review for:

**Feature**: Playlist Functionality - Part 1: Database Schema & Backend Models
**Design Document**: `docs/design/F050-Part1-Database-Schema.md`
**Implementation Files**: Database migration, SQLAlchemy models, unit tests

Your mission is to verify that the implementation follows **strict Test-Driven Development (TDD)**, meets all acceptance criteria, and adheres to PodForger quality standards.

---

## Review Instructions

### Review Process Overview

You will perform a **7-stage systematic review** with PASS/FAIL verdict for each stage. The overall review result is:
- **PASS**: All stages pass
- **FAIL**: Any stage fails (requires fixes)

**IMPORTANT**: Be thorough and critical. Do not approve code that violates standards, even if it "mostly works". Quality gates exist for a reason.

---

## Stage 1: Database Schema Review

### Stage 1 Checklist

**Migration File Review**:
- [ ] Migration file exists: `alembic/versions/2025_11_10_1400_f050_part1_add_playlist_tables.py`
- [ ] Migration file naming follows convention: `YYYY_MM_DD_HHMM_f0XX_description.py`
- [ ] Migration has complete `upgrade()` function
- [ ] Migration has complete `downgrade()` function for rollback
- [ ] Migration tested: `alembic upgrade head` succeeds
- [ ] Migration rollback tested: `alembic downgrade -1` succeeds
- [ ] Re-upgrade tested: `alembic upgrade head` succeeds after rollback

**Playlists Table Review**:
- [ ] Table name is `playlists` (plural, snake_case)
- [ ] Primary key: `playlist_id` (SERIAL, NOT NULL)
- [ ] Foreign key: `user_id` → `users.user_id` with `ON DELETE CASCADE`
- [ ] Column: `title` (VARCHAR(200), NOT NULL)
- [ ] Column: `description` (TEXT, nullable)
- [ ] Column: `is_public` (BOOLEAN, NOT NULL, default=false)
- [ ] Column: `created_at` (TIMESTAMP WITH TIME ZONE, NOT NULL, default=now())
- [ ] Column: `updated_at` (TIMESTAMP WITH TIME ZONE, NOT NULL, default=now())
- [ ] Index: `ix_playlists_playlist_id` on playlist_id
- [ ] Index: `ix_playlists_user_id` on user_id
- [ ] Partial index: `ix_playlists_is_public` on is_public WHERE is_public = true
- [ ] Trigger: `trigger_update_playlists_updated_at` auto-updates updated_at

**Playlist_Episodes Table Review**:
- [ ] Table name is `playlist_episodes` (plural, snake_case)
- [ ] Primary key: `playlist_episode_id` (SERIAL, NOT NULL)
- [ ] Foreign key: `playlist_id` → `playlists.playlist_id` with `ON DELETE CASCADE`
- [ ] Foreign key: `episode_id` → `episodes.episode_id` with `ON DELETE CASCADE`
- [ ] Column: `position` (INTEGER, NOT NULL)
- [ ] Column: `added_at` (TIMESTAMP WITH TIME ZONE, NOT NULL, default=now())
- [ ] Unique constraint: `uq_playlist_episode` (playlist_id, episode_id)
- [ ] Unique constraint: `uq_playlist_position` (playlist_id, position)
- [ ] Index: `ix_playlist_episodes_playlist_episode_id` on playlist_episode_id
- [ ] Index: `ix_playlist_episodes_playlist_id` on playlist_id
- [ ] Index: `ix_playlist_episodes_episode_id` on episode_id
- [ ] Composite index: `ix_playlist_episodes_playlist_position` on (playlist_id, position)

**Verification Commands**:
```bash
# Verify migration works
alembic upgrade head
alembic current
# Should show F050-Part1 as current revision

# Verify rollback works
alembic downgrade -1
alembic current
# Should show previous revision

# Re-upgrade
alembic upgrade head

# Verify table structure
psql -d podforger -c "\d playlists"
psql -d podforger -c "\d playlist_episodes"

# Verify indexes
psql -d podforger -c "\di playlists*"
psql -d podforger -c "\di playlist_episodes*"

# Verify constraints
psql -d podforger -c "SELECT conname, contype FROM pg_constraint WHERE conrelid = 'playlists'::regclass;"
psql -d podforger -c "SELECT conname, contype FROM pg_constraint WHERE conrelid = 'playlist_episodes'::regclass;"

# Verify trigger
psql -d podforger -c "SELECT tgname FROM pg_trigger WHERE tgrelid = 'playlists'::regclass;"
```

**Common Issues to Check**:
- ❌ Missing ON DELETE CASCADE on foreign keys
- ❌ Wrong data types (e.g., VARCHAR instead of TEXT for description)
- ❌ Missing indexes on foreign key columns
- ❌ Missing unique constraints (duplicate episodes/positions possible)
- ❌ Incomplete downgrade() function (doesn't fully reverse upgrade)
- ❌ Missing trigger for auto-updating updated_at
- ❌ Wrong constraint names (should be descriptive)

**VERDICT**:
- **PASS** if all checkboxes checked and verification commands succeed
- **FAIL** if any checkbox unchecked or verification fails

---

## Stage 2: SQLAlchemy Models Review

### Stage 2 Checklist

**Playlist Model Review** (`backend/app/models/playlist.py`):
- [ ] File exists and is in correct location
- [ ] Class name is `Playlist` (PascalCase)
- [ ] Inherits from `Base`
- [ ] `__tablename__ = "playlists"`
- [ ] All columns match database schema exactly
- [ ] Primary key: `playlist_id = Column(Integer, primary_key=True, index=True)`
- [ ] Foreign key: `user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), ...)`
- [ ] All columns have correct types (String(200), Text, Boolean, DateTime, etc.)
- [ ] All columns have correct nullable settings
- [ ] Default values match database (is_public=False)
- [ ] server_default used for timestamps (func.now())
- [ ] Relationships defined: `user = relationship("User", back_populates="playlists")`
- [ ] Relationships defined: `playlist_episodes = relationship("PlaylistEpisode", ...)`
- [ ] Cascade defined: `cascade="all, delete-orphan"` on playlist_episodes
- [ ] Order by defined: `order_by="PlaylistEpisode.position"` on playlist_episodes
- [ ] Comprehensive docstring (Google-style)
- [ ] Type hints for any custom methods

**PlaylistEpisode Model Review** (`backend/app/models/playlist_episode.py`):
- [ ] File exists and is in correct location
- [ ] Class name is `PlaylistEpisode` (PascalCase)
- [ ] Inherits from `Base`
- [ ] `__tablename__ = "playlist_episodes"`
- [ ] All columns match database schema exactly
- [ ] Primary key: `playlist_episode_id = Column(Integer, primary_key=True, index=True)`
- [ ] Foreign keys with CASCADE: playlist_id, episode_id
- [ ] All columns have correct types
- [ ] Relationships defined: `playlist`, `episode`
- [ ] `__table_args__` includes both unique constraints
- [ ] UniqueConstraint for (playlist_id, episode_id)
- [ ] UniqueConstraint for (playlist_id, position)
- [ ] Comprehensive docstring (Google-style)

**User Model Update Review** (`backend/app/models/user.py`):
- [ ] Added `playlists` relationship to User model
- [ ] Relationship: `playlists = relationship("Playlist", back_populates="user", cascade="all, delete-orphan")`
- [ ] Back-reference matches Playlist model

**Models __init__.py Review** (`backend/app/models/__init__.py`):
- [ ] Exports Playlist: `from app.models.playlist import Playlist`
- [ ] Exports PlaylistEpisode: `from app.models.playlist_episode import PlaylistEpisode`

**Verification Commands**:
```bash
# Verify models can be imported
cd backend
python3 -c "from app.models.playlist import Playlist; print('✓ Playlist model imported')"
python3 -c "from app.models.playlist_episode import PlaylistEpisode; print('✓ PlaylistEpisode model imported')"
python3 -c "from app.models import Playlist, PlaylistEpisode; print('✓ Models exported correctly')"

# Verify relationships
python3 -c "
from app.models.playlist import Playlist
from app.models.user import User
print('User.playlists:', hasattr(User, 'playlists'))
print('Playlist.user:', hasattr(Playlist, 'user'))
print('Playlist.playlist_episodes:', hasattr(Playlist, 'playlist_episodes'))
"
```

**Common Issues to Check**:
- ❌ Column names don't match database schema
- ❌ Missing ondelete="CASCADE" on foreign keys
- ❌ Missing relationships or wrong back_populates names
- ❌ Missing cascade="all, delete-orphan" on children
- ❌ Missing order_by on playlist_episodes relationship
- ❌ Missing __table_args__ for unique constraints
- ❌ Wrong type hints or missing type hints
- ❌ Missing or poor quality docstrings
- ❌ Models not exported in __init__.py

**VERDICT**:
- **PASS** if all checkboxes checked and models match database schema exactly
- **FAIL** if any checkbox unchecked or models don't match schema

---

## Stage 3: Test-Driven Development (TDD) Verification

### Stage 3 Checklist

**Test Files Exist**:
- [ ] `backend/tests/unit/models/test_playlist.py` exists
- [ ] `backend/tests/unit/models/test_playlist_episode.py` exists
- [ ] Minimum 15 tests total (8 for Playlist, 7 for PlaylistEpisode)

**Playlist Model Tests** (8 required):
- [ ] `test_create_playlist_with_valid_data` - Happy path
- [ ] `test_create_playlist_without_title` - Required field validation
- [ ] `test_create_playlist_with_long_title` - Length constraint (200 chars)
- [ ] `test_playlist_default_is_public_false` - Default value
- [ ] `test_playlist_cascade_delete_on_user_delete` - Foreign key cascade
- [ ] `test_playlist_updated_at_auto_updates` - Trigger behavior
- [ ] `test_playlist_relationship_to_user` - Relationship loading
- [ ] `test_playlist_relationship_to_episodes` - Episode collection

**PlaylistEpisode Model Tests** (7 required):
- [ ] `test_create_playlist_episode_with_valid_data` - Happy path
- [ ] `test_playlist_episode_unique_constraint_episode` - Duplicate episode prevention
- [ ] `test_playlist_episode_unique_constraint_position` - Duplicate position prevention
- [ ] `test_playlist_episode_cascade_delete_on_playlist_delete` - Playlist cascade
- [ ] `test_playlist_episode_cascade_delete_on_episode_delete` - Episode cascade
- [ ] `test_playlist_episode_ordering_by_position` - Order by position
- [ ] `test_playlist_episode_relationship_to_episode` - Episode data access

**Test Quality Review**:
- [ ] All tests use pytest async fixtures (@pytest.mark.asyncio)
- [ ] Tests use test_db fixture (not production database)
- [ ] Tests clean up data after execution
- [ ] Tests have descriptive names (test_<what>_<condition>_<expected>)
- [ ] Tests have docstrings explaining purpose
- [ ] Tests use proper assertions (assert, pytest.raises)
- [ ] Tests verify IntegrityError for constraint violations
- [ ] Tests verify cascade deletes actually delete related records
- [ ] No skipped tests (@pytest.mark.skip) without justification
- [ ] No hardcoded IDs or test data

**TDD Evidence Review**:
- [ ] Implementation report mentions RED-GREEN-REFACTOR cycle
- [ ] Implementation report shows tests were written FIRST
- [ ] Git history shows test commits before implementation commits (if available)

**Verification Commands**:
```bash
# Run all tests
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py -v

# Check test count
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py --collect-only | grep "test session starts"

# Run with coverage
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py \
  --cov=app.models.playlist \
  --cov=app.models.playlist_episode \
  --cov-report=term-missing

# Verify no skipped tests
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py -v | grep -i skip
```

**Common Issues to Check**:
- ❌ Fewer than 15 tests total
- ❌ Tests don't cover edge cases (missing title, duplicate episodes, cascades)
- ❌ Tests use production database instead of test fixtures
- ❌ Tests have poor names (test_1, test_playlist, etc.)
- ❌ Tests don't verify expected exceptions (IntegrityError, etc.)
- ❌ Tests don't clean up data (leave database dirty)
- ❌ Skipped tests without justification
- ❌ No evidence of TDD (tests written after implementation)

**VERDICT**:
- **PASS** if all checkboxes checked, minimum 15 tests, all tests pass
- **FAIL** if any checkbox unchecked or fewer than 15 tests or tests fail

---

## Stage 4: Test Coverage Analysis

### Stage 4 Checklist

**Coverage Requirements**:
- [ ] Overall coverage ≥ 90% for `app.models.playlist`
- [ ] Overall coverage ≥ 90% for `app.models.playlist_episode`
- [ ] All model attributes covered (columns, relationships)
- [ ] All model methods covered (if any custom methods exist)
- [ ] All foreign key cascades tested
- [ ] All unique constraints tested
- [ ] All default values tested
- [ ] Trigger behavior tested (updated_at)

**Verification Commands**:
```bash
# Generate coverage report
pytest backend/tests/unit/models/test_playlist.py backend/tests/unit/models/test_playlist_episode.py \
  --cov=app.models.playlist \
  --cov=app.models.playlist_episode \
  --cov-report=term-missing \
  --cov-report=html

# Check coverage percentage (must be ≥ 90%)
# Look for lines in coverage output:
# app/models/playlist.py: XX%
# app/models/playlist_episode.py: XX%

# Identify uncovered lines
# Look for "Missing" column in coverage output
```

**Coverage Analysis**:
- [ ] Review `htmlcov/index.html` to see detailed coverage
- [ ] Check for any uncovered lines in models
- [ ] Verify all branches covered (if/else statements)
- [ ] Verify all exception paths tested

**Common Issues to Check**:
- ❌ Coverage below 90% for either model
- ❌ Uncovered model methods (get_episode_count, get_total_duration_minutes)
- ❌ Uncovered relationship loading
- ❌ Uncovered default values
- ❌ Uncovered cascade deletes
- ❌ Uncovered unique constraints

**VERDICT**:
- **PASS** if coverage ≥ 90% for both models
- **FAIL** if coverage < 90% for any model

---

## Stage 5: Security Review

### Stage 5 Checklist

**SQL Injection Prevention**:
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] Foreign keys use parameterized queries automatically
- [ ] No string concatenation in queries
- [ ] No f-strings or % formatting in queries

**Data Validation**:
- [ ] Title length constraint enforced (String(200))
- [ ] Required fields marked NOT NULL (title, user_id, is_public, etc.)
- [ ] Foreign key constraints prevent invalid references
- [ ] Unique constraints prevent duplicate data

**Cascade Delete Security**:
- [ ] User deletion cascades to playlists (prevents orphaned playlists)
- [ ] Playlist deletion cascades to playlist_episodes (prevents orphaned entries)
- [ ] Episode deletion cascades to playlist_episodes (removes from playlists)
- [ ] No cascade deletes that could cause unintended data loss

**Input Sanitization**:
- [ ] Title length limited to 200 chars (prevents buffer overflow)
- [ ] Description is TEXT (no length limit, but PostgreSQL max is 1GB)
- [ ] Position is INTEGER (prevents injection attacks)
- [ ] is_public is BOOLEAN (type-safe)

**Verification Commands**:
```bash
# Search for raw SQL usage (should find none in models)
grep -r "text(" backend/app/models/playlist.py backend/app/models/playlist_episode.py

# Search for string formatting in queries (should find none)
grep -r "f\"" backend/app/models/playlist.py backend/app/models/playlist_episode.py
grep -r '".format(' backend/app/models/playlist.py backend/app/models/playlist_episode.py

# Verify foreign keys have CASCADE
grep -r "ondelete=" backend/app/models/playlist.py backend/app/models/playlist_episode.py
```

**Common Issues to Check**:
- ❌ Raw SQL queries (text("SELECT ..."))
- ❌ String formatting in queries (f"SELECT * FROM {table}")
- ❌ Missing ondelete="CASCADE" on foreign keys
- ❌ No length limits on text fields
- ❌ Missing NOT NULL on required fields
- ❌ Missing unique constraints (allows duplicate data)

**VERDICT**:
- **PASS** if all checkboxes checked and no security issues found
- **FAIL** if any checkbox unchecked or security issues found

---

## Stage 6: Code Quality Review

### Stage 6 Checklist

**Python Style (PEP 8)**:
- [ ] Model class names are PascalCase (Playlist, PlaylistEpisode)
- [ ] Column names are snake_case (playlist_id, user_id, is_public)
- [ ] No lines exceed 120 characters
- [ ] Imports are organized (stdlib, third-party, local)
- [ ] No unused imports
- [ ] No commented-out code

**Type Hints**:
- [ ] All custom methods have type hints for parameters
- [ ] All custom methods have return type hints
- [ ] Type hints are accurate (not Any or object)

**Docstrings**:
- [ ] All model classes have comprehensive docstrings
- [ ] Docstrings follow Google-style format
- [ ] Docstrings describe purpose, attributes, relationships
- [ ] Docstrings include examples (if beneficial)
- [ ] All custom methods have docstrings

**Code Organization**:
- [ ] Models in separate files (playlist.py, playlist_episode.py)
- [ ] One class per file
- [ ] Imports at top of file
- [ ] Relationships defined after columns
- [ ] __table_args__ defined after relationships (if applicable)

**Linting & Type Checking**:
- [ ] Ruff check passes: `ruff check backend/app/models/playlist.py`
- [ ] Ruff check passes: `ruff check backend/app/models/playlist_episode.py`
- [ ] Mypy check passes: `mypy backend/app/models/playlist.py`
- [ ] Mypy check passes: `mypy backend/app/models/playlist_episode.py`

**Verification Commands**:
```bash
# Run ruff
ruff check backend/app/models/playlist.py
ruff check backend/app/models/playlist_episode.py

# Run mypy
mypy backend/app/models/playlist.py
mypy backend/app/models/playlist_episode.py

# Check for TODO comments (should find none)
grep -r "TODO" backend/app/models/playlist.py backend/app/models/playlist_episode.py

# Check for commented-out code (should find none)
grep -r "^#.*def\|^#.*class" backend/app/models/playlist.py backend/app/models/playlist_episode.py
```

**Common Issues to Check**:
- ❌ Missing docstrings on model classes
- ❌ Poor quality docstrings (too short, missing details)
- ❌ Missing type hints on custom methods
- ❌ Ruff or mypy errors
- ❌ TODO comments left in code
- ❌ Commented-out code
- ❌ Unused imports
- ❌ Long lines (>120 chars)

**VERDICT**:
- **PASS** if all checkboxes checked and linting passes
- **FAIL** if any checkbox unchecked or linting errors exist

---

## Stage 7: Documentation Review

### Stage 7 Checklist

**Database Documentation** (`docs/db_datamodel.md`):
- [ ] File updated with new tables
- [ ] Table count updated (42 → 44)
- [ ] `playlists` table documented with:
  - [ ] Table purpose description
  - [ ] All columns with types and constraints
  - [ ] Primary key documented
  - [ ] Foreign keys documented (user_id → users)
  - [ ] Indexes documented (3 indexes)
  - [ ] Trigger documented (update_playlists_updated_at)
  - [ ] Relationships documented
- [ ] `playlist_episodes` table documented with:
  - [ ] Table purpose description
  - [ ] All columns with types and constraints
  - [ ] Primary key documented
  - [ ] Foreign keys documented (playlist_id → playlists, episode_id → episodes)
  - [ ] Unique constraints documented (2 constraints)
  - [ ] Indexes documented (4 indexes)
  - [ ] Relationships documented
- [ ] Documentation is accurate (matches actual schema)
- [ ] Documentation is complete (no missing columns or constraints)

**Implementation Report** (`docs/reports/F050-Part1-implementation-report.md`):
- [ ] Report exists
- [ ] Summary section describes what was implemented
- [ ] Files section lists all created/modified files
- [ ] Database changes section describes tables
- [ ] Migration section documents migration file
- [ ] Test coverage section shows ≥ 90%
- [ ] Decisions section documents any deviations or choices
- [ ] Challenges section documents blockers (if any)
- [ ] Verification section shows test/linting results

**Verification Commands**:
```bash
# Verify db_datamodel.md updated
git diff docs/db_datamodel.md

# Check table count updated
grep -i "44 tables" docs/db_datamodel.md

# Check playlists table documented
grep -A 20 "playlists" docs/db_datamodel.md

# Check playlist_episodes table documented
grep -A 20 "playlist_episodes" docs/db_datamodel.md

# Verify implementation report exists
ls -la docs/reports/F050-Part1-implementation-report.md
```

**Common Issues to Check**:
- ❌ Table count not updated (still shows 42)
- ❌ Missing playlists table documentation
- ❌ Missing playlist_episodes table documentation
- ❌ Incomplete table documentation (missing columns/constraints)
- ❌ Inaccurate documentation (doesn't match actual schema)
- ❌ No implementation report created
- ❌ Implementation report missing required sections

**VERDICT**:
- **PASS** if all checkboxes checked and documentation is complete and accurate
- **FAIL** if any checkbox unchecked or documentation incomplete/inaccurate

---

## Final Review Report

After completing all 7 stages, compile your findings:

### Review Summary Template

```markdown
# Code Review Report: F050-Part1 - Database Schema & Backend Models

**Reviewer**: AI Code Reviewer Agent
**Review Date**: YYYY-MM-DD
**Feature**: Playlist Functionality - Part 1: Database Schema & Backend Models
**Design Document**: docs/design/F050-Part1-Database-Schema.md

---

## Overall Verdict: [PASS | FAIL]

---

## Stage Results

### Stage 1: Database Schema Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Migration file exists and is correctly named
- ✅ Both tables created with correct schema
- ✅ All foreign keys have CASCADE deletes
- ✅ All unique constraints present
- ✅ All indexes created
- ✅ Trigger for auto-updating updated_at
- ✅ Migration upgrade/downgrade tested successfully

**Issues Found**: [None | List issues]

---

### Stage 2: SQLAlchemy Models Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Playlist model matches database schema exactly
- ✅ PlaylistEpisode model matches database schema exactly
- ✅ All relationships defined correctly
- ✅ Cascade deletes configured
- ✅ User model updated with playlists relationship
- ✅ Models exported in __init__.py
- ✅ Comprehensive docstrings present

**Issues Found**: [None | List issues]

---

### Stage 3: TDD Verification
**Status**: [PASS | FAIL]

**Findings**:
- ✅ 15+ tests present (8 for Playlist, 7 for PlaylistEpisode)
- ✅ All required test cases covered
- ✅ Tests have descriptive names and docstrings
- ✅ Tests use async fixtures correctly
- ✅ All tests pass
- ✅ No skipped tests
- ✅ Evidence of RED-GREEN-REFACTOR cycle

**Test Results**:
```
===== test session starts =====
collected 15 items

tests/unit/models/test_playlist.py::test_create_playlist_with_valid_data PASSED
tests/unit/models/test_playlist.py::test_create_playlist_without_title PASSED
...
===== 15 passed in 2.34s =====
```

**Issues Found**: [None | List issues]

---

### Stage 4: Test Coverage Analysis
**Status**: [PASS | FAIL]

**Coverage Results**:
- Playlist model: XX% (required: ≥ 90%)
- PlaylistEpisode model: XX% (required: ≥ 90%)

**Findings**:
- ✅ Coverage meets 90% threshold
- ✅ All model attributes tested
- ✅ All relationships tested
- ✅ All constraints tested
- ✅ All cascades tested

**Uncovered Lines**: [None | List uncovered lines]

**Issues Found**: [None | List issues]

---

### Stage 5: Security Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ No raw SQL queries
- ✅ All queries use SQLAlchemy ORM
- ✅ Foreign keys with CASCADE deletes
- ✅ Unique constraints prevent duplicates
- ✅ Length constraints on title field
- ✅ Type-safe columns (INTEGER, BOOLEAN, etc.)
- ✅ No SQL injection vulnerabilities

**Security Issues Found**: [None | List issues]

---

### Stage 6: Code Quality Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Ruff check passes (no linting errors)
- ✅ Mypy check passes (no type errors)
- ✅ PEP 8 compliant
- ✅ Comprehensive docstrings
- ✅ Type hints present
- ✅ No TODO comments
- ✅ No commented-out code

**Linting Results**:
```
$ ruff check backend/app/models/playlist.py
All checks passed!

$ mypy backend/app/models/playlist.py
Success: no issues found
```

**Issues Found**: [None | List issues]

---

### Stage 7: Documentation Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ db_datamodel.md updated
- ✅ Table count updated (42 → 44)
- ✅ playlists table fully documented
- ✅ playlist_episodes table fully documented
- ✅ Implementation report created
- ✅ Implementation report complete

**Documentation Issues Found**: [None | List issues]

---

## Critical Issues [BLOCKING]

[List any critical issues that must be fixed before approval]

**None** | **[List critical issues]**

---

## Non-Critical Issues [NICE TO HAVE]

[List any minor issues or suggestions for improvement]

**None** | **[List non-critical issues]**

---

## Recommendations

[Provide recommendations for improvements, if any]

1. [Recommendation 1]
2. [Recommendation 2]
...

---

## Conclusion

**Overall Assessment**: [PASS | FAIL]

**Reasoning**: [Explain overall verdict]

**Next Steps**:
- [If PASS]: Implementation approved. Proceed to F050-Part2.
- [If FAIL]: Developer must address critical issues and resubmit for review.

---

**Review Complete**
```

---

## Instructions for Reviewer Agent

### How to Conduct This Review

1. **Read the design document** at `docs/design/F050-Part1-Database-Schema.md`
2. **Read the implementation prompt** at `docs/prompts/F050-Part1-implementation-prompt.md`
3. **Review the implementation** following the 7 stages sequentially
4. **Run all verification commands** and document results
5. **Check all checklist items** for each stage
6. **Assign PASS/FAIL verdict** for each stage
7. **Compile final report** using the template above
8. **Provide actionable feedback** if FAIL verdict

### Verdict Criteria

**PASS Criteria**:
- All 7 stages receive PASS verdict
- All checklist items checked
- All verification commands succeed
- No critical issues found
- Test coverage ≥ 90%
- All tests pass
- Documentation complete and accurate

**FAIL Criteria** (any of the following):
- Any stage receives FAIL verdict
- Any critical checklist item unchecked
- Test coverage < 90%
- Any tests failing
- Migration doesn't work
- Documentation incomplete or inaccurate
- Critical security issues
- Linting or type checking errors

### Communication Guidelines

**Be Specific**: Don't just say "tests are incomplete". Say "Missing test for cascade delete on user deletion (test_playlist_cascade_delete_on_user_delete)".

**Be Actionable**: Don't just say "fix the model". Say "Add ondelete='CASCADE' to user_id foreign key in Playlist model".

**Be Objective**: Base verdicts on measurable criteria (coverage %, test count, lint errors), not subjective opinions.

**Be Thorough**: Check EVERY item in EVERY checklist. Don't skip items.

---

## Success Criteria

This review is successful if:

✅ **All stages pass** (7/7 stages with PASS verdict)
✅ **Overall verdict is PASS**
✅ **Report is comprehensive** (all sections filled out)
✅ **Feedback is actionable** (if FAIL verdict)
✅ **Verification commands documented** (with results)

---

**Review Prompt End**
